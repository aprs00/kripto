"""Binance USDT-M perps paper venue (owner direction 2026-11-09; design.md changelog, backlog B1).

Same accounting as the HL engine in paper.py. Differences: data and marks come from Binance PUBLIC endpoints
(kripto/bn.py, no keys, cannot trade), fills walk the live Binance depth (top 20 levels) + 5 bp taker fee,
sizes are rounded to the symbol's step size, and the min order is the symbol's MIN_NOTIONAL (mostly $5).
Books: `main_bn` (config/risk.json start_equity) and `shadow:<entry>@bn` for config entries with "venue": "bn".
Live panel = 4h klines (closed bars only) incl. taker buy quote volume (`taker_buy`), so `flow` can run live.
Funding is accrued from /fapi/v1/fundingRate (usually 8-hourly). The panel's `funding` (sum of the prints paying for each 4h bar,
the research loaders' convention) comes from an incremental cache of the same endpoint (FUND_DIR, last FUND_DAYS days, refreshed
after the trades at most once per closed 4h bar, so targets use prints up to one hour old). Added 2026-11-26 for blend_nested@bn
(carry, carry_trend). Bars before the cache start are NaN.
"""
from __future__ import annotations

import json
import math
import os
import time

import numpy as np
import pandas as pd

from . import data
from .bn import BN
from . import paper as P

TAKER_FEE_BN = 0.0005
LIVE_DIR = data.DATA / "bn" / "live_4h"
INFO_CACHE = data.DATA / "bn" / "live_exchange_info.json"
UNIVERSE = int(os.environ.get("KRIPTO_BN_UNIVERSE", "60"))
BAR_MS = 4 * 3600 * 1000
FUND_DIR = data.DATA / "bn" / "live_funding_bn"   # keyed by Binance coin name (venue_pair's cache is keyed by HL name)
FUND_DAYS = 60
DAY_MS = 86_400_000


def sym(coin: str) -> str:
    return coin + "USDT"


def symbol_filters(bn: BN, max_age_h: float = 24) -> dict[str, dict]:
    """coin -> {step, min_notional} for TRADING USDT perpetuals. exchangeInfo is cached on disk for a day."""
    info = None
    if INFO_CACHE.exists() and time.time() - INFO_CACHE.stat().st_mtime < max_age_h * 3600:
        info = json.loads(INFO_CACHE.read_text())
    if info is None:
        info = bn.exchange_info()
        INFO_CACHE.parent.mkdir(parents=True, exist_ok=True)
        INFO_CACHE.write_text(json.dumps(info))
    out = {}
    for x in info["symbols"]:
        if x.get("contractType") != "PERPETUAL" or x.get("quoteAsset") != "USDT" or x.get("status") != "TRADING":
            continue
        f = {g["filterType"]: g for g in x["filters"]}
        step = float((f.get("MARKET_LOT_SIZE") or f["LOT_SIZE"])["stepSize"])
        out[x["symbol"].removesuffix("USDT")] = {"step": step, "min_notional": float(f["MIN_NOTIONAL"]["notional"])}
    return out


def delisting_coins(filters: dict, now_ms: int | None = None) -> list[str]:
    """Coins (Binance names) in the delisting ledger whose settlement is still ahead and that still trade."""
    from .strategies import delist_events
    now = pd.Timestamp(now_ms or int(time.time() * 1000), unit="ms", tz="UTC")
    return sorted({e["coin"] for e in delist_events() if e["S"] > now and e["coin"] in filters})


def round_step(d: float, step: float) -> float:
    """Round a size toward zero to the exchange step (never trade more than asked)."""
    if step <= 0:
        return d
    n = math.floor(abs(d) / step + 1e-9)
    return math.copysign(round(n * step, 12), d)


def refresh(bn: BN, filters: dict, held: set[str], history_days: int = P.HISTORY_DAYS, extra: list[str] = ()) -> list[str]:
    """Top-UNIVERSE coins by 24h quote volume (+ anything held, + `extra`, e.g. coins scheduled for delisting); incremental 4h kline cache on disk."""
    tick = [t for t in bn.ticker_24h() if t["symbol"].removesuffix("USDT") in filters and t["symbol"].endswith("USDT")]
    tick.sort(key=lambda t: float(t["quoteVolume"]), reverse=True)
    coins = [t["symbol"].removesuffix("USDT") for t in tick[:UNIVERSE]]
    if "BTC" not in coins:
        coins.append("BTC")  # beta reference for the hedged strategies
    coins = list(dict.fromkeys(coins + sorted(c for c in set(held) | set(extra) if c in filters)))
    LIVE_DIR.mkdir(parents=True, exist_ok=True)
    floor_ms = int((pd.Timestamp.now("UTC") - pd.Timedelta(days=history_days + 10)).timestamp() * 1000)
    for c in coins:
        f = LIVE_DIR / f"{c}.parquet"
        have = pd.read_parquet(f) if f.exists() else None
        start = int(have["t"].max()) if have is not None and len(have) else floor_ms  # refetch the last (forming) bar
        # small pages once cached: klines weight is set by `limit` (<100 → 1, >1000 → 10); page forward if behind
        limit = 99 if have is not None and len(have) else 1500
        rows = []
        while True:
            page = bn.klines(sym(c), "4h", start_ms=start, limit=limit)
            rows += page
            if len(page) < limit:
                break
            start = int(page[-1][0]) + 1
        if not rows:
            continue
        k = pd.DataFrame([r[:11] for r in rows],
                         columns=["t", "o", "h", "l", "c", "v", "T", "qv", "n", "tbv", "tbqv"])
        k = k[["t", "o", "h", "l", "c", "qv", "tbqv"]].astype(float)
        k["t"] = k["t"].astype("int64")
        d = pd.concat(([have] if have is not None else []) + [k])
        d = d.drop_duplicates("t", keep="last").sort_values("t")
        d = d[d["t"] >= floor_ms].reset_index(drop=True)
        tmp = f.with_suffix(".tmp")
        d.to_parquet(tmp)
        tmp.replace(f)
    return coins


def funding_cache_refresh(bn: BN, names: list[str], dirpath, to_symbol=None, now_ms: int | None = None,
                          days: int = FUND_DAYS) -> None:
    """Incremental per-coin cache of Binance funding prints (columns time, fundingRate), keeping the last 2*days days.
    One request per coin once filled. Shared with venue_pair (its cache is keyed by HL coin names)."""
    to_symbol = to_symbol or sym
    now_ms = now_ms or int(time.time() * 1000)
    dirpath.mkdir(parents=True, exist_ok=True)
    for c in names:
        f = dirpath / f"{c}.parquet"
        have = pd.read_parquet(f) if f.exists() else None
        start = int(have["time"].max()) + 1 if have is not None and len(have) else now_ms - days * DAY_MS
        rows = []
        while True:
            page = bn.funding_rate(to_symbol(c), start, now_ms)
            rows += page
            if len(page) < 1000:
                break
            start = int(page[-1]["fundingTime"]) + 1
        if not rows:
            continue
        df = pd.DataFrame({"time": [int(r["fundingTime"]) for r in rows],
                           "fundingRate": [float(r["fundingRate"]) for r in rows]})
        d = pd.concat(([have] if have is not None else []) + [df]).drop_duplicates("time", keep="last").sort_values("time")
        d = d[d["time"] >= now_ms - 2 * days * DAY_MS].reset_index(drop=True)
        tmp = f.with_suffix(".tmp")
        d.to_parquet(tmp)
        tmp.replace(f)


def funding_panel(coins: list[str], idx: pd.DatetimeIndex, dirpath=None) -> pd.DataFrame:
    """Per-bar funding (sum of prints; a print at tau pays for the period ending at tau, as in the research loaders) on
    the 4h grid `idx`; NaN where the cache has no prints yet."""
    dirpath = dirpath or FUND_DIR
    out = pd.DataFrame(np.nan, idx, coins)
    for c in coins:
        f = dirpath / f"{c}.parquet"
        if not f.exists():
            continue
        pr = pd.read_parquet(f, columns=["time", "fundingRate"])
        if pr.empty:
            continue
        ts = pd.to_datetime(pr["time"].astype("int64") - 1, unit="ms", utc=True).dt.floor("4h")
        s = pr.groupby(ts)["fundingRate"].sum()
        first = s.index.min()
        col = s.reindex(idx)
        col[(idx >= first) & col.isna()] = 0.0        # covered bars without a print paid nothing
        out[c] = col.to_numpy()
    return out


def live_panel(coins: list[str], now: pd.Timestamp | None = None) -> dict:
    now = now or pd.Timestamp.now("UTC")
    cols = {"close": "c", "high": "h", "low": "l", "volume": "qv", "taker_buy": "tbqv"}
    frames = {k: {} for k in cols}
    for c in coins:
        f = LIVE_DIR / f"{c}.parquet"
        if not f.exists():
            continue
        df = pd.read_parquet(f)
        df.index = pd.to_datetime(df["t"], unit="ms", utc=True)
        for k, col in cols.items():
            frames[k][c] = df[col]
    p = {k: pd.DataFrame(v).sort_index() for k, v in frames.items()}
    idx = pd.date_range(p["close"].index.min(), p["close"].index.max(), freq="4h")
    p = {k: v.reindex(idx) for k, v in p.items()}
    p["close"] = p["close"].where(p["volume"] > 0)
    p["funding"] = funding_panel(list(p["close"].columns), idx)
    closed = idx + pd.Timedelta(hours=4) <= now  # bar t is closed only once t + 4h <= now
    cutoff = now - pd.Timedelta(days=P.HISTORY_DAYS)
    return {k: v.loc[closed & (v.index >= cutoff)] for k, v in p.items()}


def simulate_fill(bn: BN, coin: str, size: float, cache: dict | None = None) -> tuple[float, float, float]:
    """Walk the live Binance book (top 20). Returns (avg_px, mid, slippage_bps). size>0 buy.
    `cache`: one dict per run; books trading the same coin within P.L2_TTL share one depth snapshot."""
    hit = cache.get(coin) if cache is not None else None
    if hit and time.time() - hit[0] < P.L2_TTL:
        book = hit[1]
    else:
        book = bn.depth(sym(coin), 20)
        if cache is not None:
            cache[coin] = (time.time(), book)
    bids = [(float(p), float(q)) for p, q in book["bids"]]
    asks = [(float(p), float(q)) for p, q in book["asks"]]
    mid = (bids[0][0] + asks[0][0]) / 2
    levels = asks if size > 0 else bids
    remaining, cost = abs(size), 0.0
    for px, q in levels:
        take = min(remaining, q)
        cost += take * px
        remaining -= take
        if remaining <= 1e-12:
            break
    if remaining > 1e-12:  # deeper than the visible book: punish with 2% beyond the last level
        cost += remaining * levels[-1][0] * (1.02 if size > 0 else 0.98)
    px = cost / abs(size)
    return px, mid, (px / mid - 1) * 1e4 * (1 if size > 0 else -1)


MAKER_FEE_BN = 0.0002
MAKER_THRU_BP = 3.0      # MBN/T9G frozen: a resting order fills only if the market trades THROUGH it by > 3 bp (queue position)
MAKER_WINDOW_MIN = 60    # minutes the order rests; the residue is then taken at taker (close of minute +60, the post-time taker slippage)


def post_maker(bn: BN, store: P.Store, book: str, coin: str, d: float, depth: dict | None = None) -> None:
    """F2 maker book: record a post-only order of size d at the touch (best bid to buy, best ask to sell) from the live depth
    (shared snapshot of the run). The taker slippage this order would have paid now is stored for the residue."""
    _, mid, slip = simulate_fill(bn, coin, d, depth)
    bk = depth[coin][1] if depth is not None and coin in depth else bn.depth(sym(coin), 20)
    touch = float(bk["bids"][0][0]) if d > 0 else float(bk["asks"][0][0])
    store.x("insert or replace into pending values(?,?,?,?,?,?,?)", book, coin, d, touch, mid, slip, P.now_iso())


def maker_outcome(side: float, limit: float, posted: pd.Timestamp, k: pd.DataFrame, now: pd.Timestamp,
                  thru_bp: float = MAKER_THRU_BP, window: int = MAKER_WINDOW_MIN):
    """Pure rule (known-answer tested). k = 1-min klines (index = minute open, cols h l c). Minutes strictly after the posting
    minute, closed by `now`, up to posting minute + window. Returns ("maker", fill_minute_end, limit) on the first trade-through,
    ("residue", minute_end, close) when minute +window is closed without one, or None (still resting)."""
    m0 = posted.floor("1min")
    w = k[(k.index > m0) & (k.index <= m0 + pd.Timedelta(minutes=window)) & (k.index + pd.Timedelta(minutes=1) <= now)]
    thr = limit * (1 - side * thru_bp / 1e4)
    hit = w[(w["l"] < thr)] if side > 0 else w[(w["h"] > thr)]
    if len(hit):
        t = hit.index[0]
        return "maker", t + pd.Timedelta(minutes=1), limit
    last = m0 + pd.Timedelta(minutes=window)
    if len(w) and w.index[-1] == last:
        return "residue", last + pd.Timedelta(minutes=1), float(w["c"].iloc[-1])
    return None


def resolve_pending(bn: BN, store: P.Store, marks: dict[str, float], now: pd.Timestamp | None = None) -> dict:
    """Fill or keep each resting order of the maker books from Binance 1-min klines (one request per pending order). Maker fill:
    at the limit, maker fee. Residue after the window: close of minute +window, worse by the post-time taker slippage, taker fee.
    A halted book's orders are dropped. An order whose klines stay empty for 6 h is taken at the mark (delisting / no data)."""
    now = now or pd.Timestamp.now("UTC")
    n = {"maker": 0, "residue": 0, "resting": 0, "dropped": 0}
    for book, coin, size, limit, mid, slip, ts in store.q("select * from pending"):
        halted = store.q("select halted from books where name=?", book)
        if not halted or halted[0][0]:
            store.x("insert into maker_orders values(?,?,?,?,?,?,?,?,?,?)", book, coin, size, limit, mid, slip, ts, P.now_iso(), "dropped", None)
            store.x("delete from pending where book=? and coin=?", book, coin)
            n["dropped"] += 1
            continue
        posted = pd.Timestamp(ts)
        side = 1.0 if size > 0 else -1.0
        try:
            rows = bn.klines(sym(coin), "1m", start_ms=int(posted.floor("1min").timestamp() * 1000),
                             limit=min(1500, MAKER_WINDOW_MIN + 5))
        except Exception as e:
            store.event("WARN", f"{book}: 1-min klines for {coin} failed: {e!r}")
            rows = []
        k = pd.DataFrame([[float(r[2]), float(r[3]), float(r[4])] for r in rows], columns=["h", "l", "c"],
                         index=pd.to_datetime([int(r[0]) for r in rows], unit="ms", utc=True))
        out = maker_outcome(side, limit, posted, k, now)
        if out is None and now - posted > pd.Timedelta(hours=6) and coin in marks:
            out = ("residue", now, marks[coin])
        if out is None:
            n["resting"] += 1
            continue
        kind, t, px = out
        if kind == "maker":
            fee, slip_rec = abs(size) * px * MAKER_FEE_BN, side * (px / mid - 1) * 1e4
        else:
            px = px * (1 + side * max(slip, 0.0) / 1e4)
            fee, slip_rec = abs(size) * px * TAKER_FEE_BN, side * (px / mid - 1) * 1e4
        with store.c:   # one transaction: the live watcher never sees cash without the position
            store.c.execute("update books set cash=cash-?-? where name=?", (size * px, fee, book))
            store.c.execute("insert into positions values(?,?,?) on conflict(book,coin) do update set "
                            "size=size+excluded.size", (book, coin, size))
            store.c.execute("insert into fills values(?,?,?,?,?,?,?,?,?)",
                            (t.strftime("%Y-%m-%dT%H:%M:%SZ"), book, coin, size, px, mid, fee, slip_rec,
                             "maker" if kind == "maker" else "maker_residue"))
            store.c.execute("delete from pending where book=? and coin=?", (book, coin))
            store.c.execute("insert into maker_orders values(?,?,?,?,?,?,?,?,?,?)",
                            (book, coin, size, limit, mid, slip, ts, t.strftime("%Y-%m-%dT%H:%M:%SZ"), kind, px))
        n[kind] += 1
    return n


def accrue_funding(bn: BN, store: P.Store, marks: dict[str, float]):
    key = "bn_funding_accrued_ms"
    nowms = int(time.time() * 1000)
    last = int(store.get_meta(key, nowms))
    held = [r for r in store.q("select book, coin, size from positions where size!=0") if P.book_venue(r[0]) == "bn"]
    rates = {c: [(int(r["fundingTime"]), float(r["fundingRate"]), float(r.get("markPrice") or 0) or marks.get(c, 0.0))
                 for r in bn.funding_rate(sym(c), last + 1, nowms)]
             for c in sorted({c for _, c, _ in held})}
    for book, c, size in held:
        for t, rate, mk in rates.get(c, []):
            amt = -size * mk * rate
            store.x("update books set cash=cash+? where name=?", amt, book)
            store.x("insert into funding values(?,?,?,?,?)",
                    pd.Timestamp(t, unit="ms", tz="UTC").isoformat(), book, c, amt, rate)
    store.set_meta(key, nowms)


def run(store: P.Store, cfg: dict, risk: dict, bn: BN | None = None) -> dict:
    """One hourly step for every Binance config entry (venue "bn") plus the `main_bn` book. Returns the run's client,
    coins, marks and symbol filters (the two-venue pair books reuse them instead of asking again)."""
    bn = bn or BN(min_interval=float(os.environ.get("KRIPTO_BN_INTERVAL", "1.0")))
    entries = {n: sc for n, sc in cfg.items() if P.venue_of(sc) == "bn"}
    # DQL (insilico 11-30): exchangeInfo refreshed ~hourly (weight 1), so a scheduled delisting is first seen within an hour (daily: 15 h median late)
    filters = symbol_filters(bn, max_age_h=0.9)
    # DQB (1)(2) 2026-11-30: coins with a scheduled delisting still ahead join the kline universe (96 % are outside the top 60) and
    # get their funding history BEFORE the targets (delist_short's entry bucket needs trailing-3-d funding)
    try:   # DSQ d (insilico 11-28): forward ledger of scheduled delistings; reads the cached exchangeInfo only, no request.
           # DQT 12-01: recorded BEFORE the targets (was after them), so delist_short enters in the step that first sees the deliveryDate, not one hour later
        from scripts import delist_ledger
        for sym in delist_ledger.record():
            store.event("INFO", f"delist ledger: {sym} scheduled for delisting (deliveryDate set)")
    except Exception as e:
        store.event("WARN", f"delist ledger record failed: {e!r}")
    dl = delisting_coins(filters)
    coins = refresh(bn, filters, P.held_coins(store, "bn"), extra=dl)
    try:
        miss = [c for c in dl if not (FUND_DIR / f"{c}.parquet").exists()]
        if miss:
            funding_cache_refresh(bn, miss, FUND_DIR)
    except Exception as e:
        store.event("WARN", f"bn funding cache for delisting coins failed: {e!r}")
    marks = {x["symbol"].removesuffix("USDT"): float(x["markPrice"]) for x in bn.premium_index()
             if x["symbol"].endswith("USDT") and x["symbol"].removesuffix("USDT") in filters}
    if store.get_meta("bn_funding_accrued_ms") is None:
        store.set_meta("bn_funding_accrued_ms", int(time.time() * 1000))
    accrue_funding(bn, store, marks)

    panel = live_panel(coins)
    last_bar = str(panel["close"].index[-1])
    P.record_universe(store, "bn", panel, last_bar)
    strat_w = P.compute_targets(store, entries, panel, last_bar)

    depth = {}   # depth snapshots of this run, shared by all books trading the same coin

    def reb(book, tgt, reason):
        mk = book.startswith("mk:")
        if mk:   # cancel-and-replace: orders still resting from the last rebalance are cancelled before new ones post
            gone = store.q("select count(*) from pending where book=?", book)[0][0]
            if gone:
                store.x("insert into maker_orders select book, coin, size, limit_px, mid, slip_bps, ts, ?, 'cancelled', null "
                        "from pending where book=?", P.now_iso(), book)
                store.x("delete from pending where book=?", book)
                store.event("INFO", f"{book}: {gone} resting orders cancelled by a new rebalance ({reason})")
        P.rebalance(None, store, book, tgt, marks, {}, reason,
                    round_size=lambda c, d: round_step(d, filters.get(c, {}).get("step", 0.0)),
                    fill=lambda c, d: simulate_fill(bn, c, d, depth),
                    min_notional=lambda c: filters.get(c, {}).get("min_notional", 5.0),
                    step=lambda c: filters.get(c, {}).get("step", 0.0),
                    fee_rate=TAKER_FEE_BN, round_min=P.rounds_to_min(book, risk),
                    post=(lambda c, d: post_maker(bn, store, book, c, d, depth)) if mk else None)

    with P.trade_lock():
        P.settle_unmarked(store, "bn", marks, TAKER_FEE_BN)
        if store.q("select 1 from pending limit 1"):
            try:
                store.set_meta("bn_maker_last", json.dumps({"ts": P.now_iso(), **resolve_pending(bn, store, marks)}))
            except Exception as e:   # a failed check leaves the orders resting; never blocks the taker books
                store.event("ERROR", f"maker resolve failed: {e!r}")
        books = P.run_books(store, entries, risk, marks, strat_w, last_bar, "main_bn", reb)
    for b in books:
        eq, gross = P.book_equity(store, b, marks)
        store.x("insert into equity values(?,?,?,?,?)", P.now_iso(), b, eq, gross, len(store.positions(b)))
    store.set_meta("bn_last_run", P.now_iso())
    store.set_meta("bn_last_bar", last_bar)
    if store.get_meta("bn_funding_cache_bar") != last_bar:      # after the trades: never delays a fill
        try:
            live = panel["close"].iloc[-1].dropna().index      # coins still quoted (the panel keeps delisted/dropped columns)
            funding_cache_refresh(bn, sorted(set(live) | set(P.held_coins(store, "bn"))), FUND_DIR)
            store.set_meta("bn_funding_cache_bar", last_bar)
        except Exception as e:                                   # a stale cache only ages the carry signal
            store.event("WARN", f"bn funding cache refresh failed: {e!r}")
    try:   # LBH c (insilico 11-29): first sight of new Binance perps (listing lead time), cached exchangeInfo only, no request
        from scripts import delist_ledger
        for sym in delist_ledger.record_listings():
            store.event("INFO", f"listing ledger: new perp {sym} first seen")
    except Exception as e:
        store.event("WARN", f"listing ledger record failed: {e!r}")
    return {"bn": bn, "coins": coins, "marks": marks, "filters": filters}
