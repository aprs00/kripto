"""F2 maker-execution books (backlog 2026-12-02; MBN/T9Q fill rules). A maker book (`mk:<main>`, risk.json maker_books) gets the same
targets as its main book, but every rebalance trade is POSTED as a resting order at the touch (best bid to buy, best ask to sell) and
filled later from the venue's 1-min candles: at the limit with the maker fee if a minute strictly after the posting minute trades
THROUGH it by more than thru_bp (queue position), otherwise the residue is taken at taker at minute +window (that minute's close,
worse by the taker slippage measured at posting). A new rebalance cancels orders still resting; a halted book's orders are dropped;
an order without candles for 6 h is taken at the mark. Paper only: nothing here can reach an exchange."""
from __future__ import annotations

from typing import Callable

import pandas as pd

WINDOW_MIN = 60
STALE = pd.Timedelta(hours=6)


def iso(t) -> str:
    return pd.Timestamp(t).strftime("%Y-%m-%dT%H:%M:%SZ")


def post(store, book: str, coin: str, d: float, touch: float, mid: float, slip: float, now_iso: str) -> None:
    store.x("insert or replace into pending values(?,?,?,?,?,?,?)", book, coin, d, touch, mid, slip, now_iso)


def cancel(store, book: str, now_iso: str, reason: str) -> int:
    gone = store.q("select count(*) from pending where book=?", book)[0][0]
    if gone:
        store.x("insert into maker_orders select book, coin, size, limit_px, mid, slip_bps, ts, ?, 'cancelled', null "
                "from pending where book=?", now_iso, book)
        store.x("delete from pending where book=?", book)
        store.event("INFO", f"{book}: {gone} resting orders cancelled by a new rebalance ({reason})")
    return gone


def outcome(side: float, limit: float, posted: pd.Timestamp, k: pd.DataFrame, now: pd.Timestamp,
            thru_bp: float, window: int = WINDOW_MIN):
    """Pure rule (known-answer tested). k = 1-min candles (index = minute open, cols h l c). Minutes strictly after the posting
    minute, closed by `now`, up to posting minute + window. Returns ("maker", fill_minute_end, limit) on the first trade-through,
    ("residue", minute_end, close) once minute +window is closed without one, or None (still resting)."""
    m0 = posted.floor("1min")
    w = k[(k.index > m0) & (k.index <= m0 + pd.Timedelta(minutes=window)) & (k.index + pd.Timedelta(minutes=1) <= now)]
    thr = limit * (1 - side * thru_bp / 1e4)
    hit = w[w["l"] < thr] if side > 0 else w[w["h"] > thr]
    if len(hit):
        return "maker", hit.index[0] + pd.Timedelta(minutes=1), limit
    last = m0 + pd.Timedelta(minutes=window)
    if len(w) and w.index[-1] == last:
        return "residue", last + pd.Timedelta(minutes=1), float(w["c"].iloc[-1])
    return None


def resolve(store, books: Callable[[str], bool], minutes: Callable[[str, pd.Timestamp], pd.DataFrame], marks: dict[str, float],
            maker_fee: float, taker_fee: float, thru_bp: float, now: pd.Timestamp | None = None, now_iso: str | None = None) -> dict:
    """Fill or keep each resting order of the books selected by `books(name)`. minutes(coin, posted) -> 1-min candle frame."""
    now = now or pd.Timestamp.now("UTC")
    now_iso = now_iso or iso(now)
    n = {"maker": 0, "residue": 0, "resting": 0, "dropped": 0}
    for book, coin, size, limit, mid, slip, ts in store.q("select * from pending"):
        if not books(book):
            continue
        halted = store.q("select halted from books where name=?", book)
        if not halted or halted[0][0]:
            store.x("insert into maker_orders values(?,?,?,?,?,?,?,?,?,?)", book, coin, size, limit, mid, slip, ts, now_iso, "dropped", None)
            store.x("delete from pending where book=? and coin=?", book, coin)
            n["dropped"] += 1
            continue
        posted = pd.Timestamp(ts)
        side = 1.0 if size > 0 else -1.0
        try:
            k = minutes(coin, posted)
        except Exception as e:
            store.event("WARN", f"{book}: 1-min candles for {coin} failed: {e!r}")
            k = pd.DataFrame(columns=["h", "l", "c"], index=pd.DatetimeIndex([], tz="UTC"))
        out = outcome(side, limit, posted, k, now, thru_bp)
        if out is None and now - posted > STALE and coin in marks:
            out = ("residue", now, marks[coin])
        if out is None:
            n["resting"] += 1
            continue
        kind, t, px = out
        if kind == "maker":
            fee = abs(size) * px * maker_fee
        else:
            px = px * (1 + side * max(slip, 0.0) / 1e4)
            fee = abs(size) * px * taker_fee
        slip_rec = side * (px / mid - 1) * 1e4
        reason = "maker" if kind == "maker" else "maker_residue"
        with store.c:   # one transaction: the live watcher never sees cash without the position
            store.c.execute("update books set cash=cash-?-? where name=?", (size * px, fee, book))
            store.c.execute("insert into positions values(?,?,?) on conflict(book,coin) do update set "
                            "size=size+excluded.size", (book, coin, size))
            store.c.execute("insert into fills values(?,?,?,?,?,?,?,?,?)",
                            (iso(t), book, coin, size, px, mid, fee, slip_rec, reason))
            store.c.execute("delete from pending where book=? and coin=?", (book, coin))
            store.c.execute("insert into maker_orders values(?,?,?,?,?,?,?,?,?,?)",
                            (book, coin, size, limit, mid, slip, ts, iso(t), reason, px))
        n[kind] += 1
    return n
