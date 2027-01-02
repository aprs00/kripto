"""Paper-trading engine for Hyperliquid perps. Run once per hour (systemd timer):

    python -m kripto.paper run          # update data, accrue funding, rebalance due books, mark equity
    python -m kripto.paper status       # human/agent readable summary

Accounting: each book holds USD cash and signed coin sizes. Buying size q at price p: cash -= q*p.
Equity = cash + sum(q * mark). (Equivalent to perp PnL accounting.) Funding: cash -= q * mark * rate.
Fills: simulated taker orders that walk the LIVE L2 book (top 20 levels) + taker fee.
NOTHING here can place a real order: there are no keys and no exchange endpoint other than public /info.
Venues: HL here; Binance USDT-M perps in venue_bn.py (books named `main_bn` / `shadow:<entry>@bn`).
"""
from __future__ import annotations

import contextlib
import fcntl
import json
import math
import os
import sqlite3
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from . import collect, data
from . import maker as M
from .backtest import TAKER_FEE
from .hl import HL
from .strategies import REGISTRY

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "state" / "paper.db"
CFG = ROOT / "config" / "strategies.json"
RISK = ROOT / "config" / "risk.json"
LIVE_INTERVAL = "4h"
LIVE_UNIVERSE = int(os.environ.get("KRIPTO_LIVE_UNIVERSE", "60"))  # top coins by volume kept fresh (+ anything held)
MIN_NOTIONAL = 10.0        # HL minimum order value


def no_trade_frac() -> float:
    """LDD 11-29: the no-trade band every backtest is evaluated at (research.default_band(): HL $10 / start_equity = .01 of equity), applied
    live on EVERY venue and book size: a trade smaller than max(venue minimum, this x book equity) is not sent (closing trades always are).
    Before, Binance books skipped only trades < $5 (.005 at $1,000), so the bnall replica (band .01) never opened the smallest, most volatile
    alt targets that live held (AKE 11-13: -1 % short, +350 % day); main_bn mix 2021-26 SR 1.81 at .01 vs 1.64 at .005 (research/is3/ldd_d.json)."""
    try:
        return MIN_NOTIONAL / float(json.loads(RISK.read_text())["start_equity"])
    except Exception:
        return 0.01
HISTORY_DAYS = 220

SCHEMA = """
create table if not exists books(name text primary key, cash real, start_equity real, peak real,
    halted integer default 0, created text);
create table if not exists positions(book text, coin text, size real, primary key(book, coin));
create table if not exists fills(ts text, book text, coin text, size real, px real, mid real, fee real,
    slip_bps real, reason text);
create table if not exists equity(ts text, book text, equity real, gross real, n_pos integer);
create table if not exists funding(ts text, book text, coin text, amount real, rate real);
create table if not exists events(ts text, level text, msg text);
create table if not exists meta(k text primary key, v text);
create table if not exists rebalances(book text, bar text, primary key(book, bar));
create table if not exists targets(strategy text primary key, bar text, weights text);
create table if not exists universe(venue text, bar text, coins text, primary key(venue, bar));
create table if not exists sleeve(book text, coin text, size real, t0 integer, primary key(book, coin));
create table if not exists accounts(book text, venue text, transfer real, peak real, primary key(book, venue));
create table if not exists transfers(ts text, book text, src text, dst text, amount real);
create table if not exists pending(book text, coin text, size real, limit_px real, mid real, slip_bps real, ts text,
    primary key(book, coin));
create table if not exists maker_orders(book text, coin text, size real, limit_px real, mid real, slip_bps real, posted text,
    done text, kind text, px real);
"""


def now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


class Store:
    def __init__(self, path: Path = DB):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.c = sqlite3.connect(path)
        self.c.executescript(SCHEMA)

    def q(self, sql, *a):
        return self.c.execute(sql, a).fetchall()

    def x(self, sql, *a):
        self.c.execute(sql, a)
        self.c.commit()

    def event(self, level, msg):
        print(f"[{level}] {msg}", flush=True)
        self.x("insert into events values(?,?,?)", now_iso(), level, msg)

    def get_meta(self, k, default=None):
        r = self.q("select v from meta where k=?", k)
        return r[0][0] if r else default

    def set_meta(self, k, v):
        self.x("insert or replace into meta values(?,?)", k, str(v))

    def ensure_book(self, name, cash):
        if not self.q("select 1 from books where name=?", name):
            self.x("insert into books values(?,?,?,?,0,?)", name, cash, cash, cash, now_iso())
            self.event("INFO", f"created book {name} with ${cash:.2f}")

    def resize_untouched(self, name, cash):
        """A book that has never traded takes the configured starting equity (the main books moved from $200 to
        $1,000 on 2026-11-10). A book with any fill or position keeps its history and size."""
        row = self.q("select cash, start_equity from books where name=?", name)
        if not row or abs(row[0][1] - cash) < 1e-9 or abs(row[0][0] - row[0][1]) > 1e-9:
            return
        if self.q("select 1 from fills where book=? limit 1", name) or self.positions(name):
            return
        self.x("update books set cash=?, start_equity=?, peak=? where name=?", cash, cash, cash, name)
        self.x("delete from equity where book=?", name)  # flat rows at the old size would read as a fake jump
        self.event("INFO", f"resized untouched book {name} to ${cash:.2f}")

    def positions(self, book) -> dict[str, float]:
        return {c: s for c, s in self.q("select coin,size from positions where book=? and size!=0", book)}

    def cash(self, book) -> float:
        return self.q("select cash from books where name=?", book)[0][0]


@contextlib.contextmanager
def trade_lock():
    """Held by whatever is trading books (the hourly step, the live watcher's kill switch): one at a time across processes."""
    DB.parent.mkdir(parents=True, exist_ok=True)
    with open(DB.parent / "trade.lock", "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def load_cfg():
    return json.loads(CFG.read_text()), json.loads(RISK.read_text())


def venue_of(sc: dict) -> str:
    """Venue a config entry trades: "hl" (default) or "bn". Binance entries are named `<strategy>@bn`."""
    return sc.get("venue", "hl")


def book_venue(book: str) -> str:
    """hl, bn or pair. Binance books: main_bn, shadow:<entry>@bn and their small-account twins small:main_bn, small:<entry>@bn.
    Two-venue books (venue_pair.py): shadow:<entry>@pair / small:<entry>@pair, positions keyed `<COIN>@hl` / `<COIN>@bn`."""
    if book.endswith("@pair"):
        return "pair"
    return "bn" if book.endswith("_bn") or book.endswith("@bn") else "hl"


def strategy_fn(name: str, sc: dict):
    """Config entry -> registered strategy function (`strategy` field lets one strategy run on several venues)."""
    return REGISTRY.get(sc.get("strategy", name))


def held_coins(store: Store, venue: str, skip: tuple = ()) -> set[str]:
    """Coins (venue names) held by any book on `venue`, including the `venue` legs of two-venue (pair) books, so each
    venue's data refresh keeps every held coin fresh. skip = entries whose books are ignored (T6L: a strategy that needs no klines
    must not widen the panel the other strategies rank)."""
    out = set()
    for b, c in store.q("select book, coin from positions where size!=0"):
        if b.split(":", 1)[-1] in skip:
            continue
        if book_venue(b) == venue:
            out.add(c)
        elif book_venue(b) == "pair" and c.endswith("@" + venue):
            out.add(data.hl_to_bn(c[:-3]) if venue == "bn" else c[:-3])
    return out


# --------------------------------------------------------------------------- market data
META_FLAGS = ["name", "isDelisted", "onlyIsolated", "marginMode", "marginTableId", "maxLeverage", "szDecimals"]


def save_meta_flags(uni: pd.DataFrame, d: Path, now: pd.Timestamp) -> Path:
    """Insilico 11-29 (HL delisting precursor): every HL asset's flags INCLUDING delisted ones, hourly, in data/hl/meta/<YYYY-MM>.parquet.
    HL's own delistings replicate the Binance delisting short (DSV, t 5.9) but have no announcement feed; a flag that changes before
    isDelisted (onlyIsolated, marginMode, maxLeverage) would be one. Kept apart from ctx/: live_vs_backtest reads ctx's row order as the live universe."""
    snap = uni.reindex(columns=META_FLAGS).assign(ts=now.floor("min")).astype({k: str for k in META_FLAGS})
    d.mkdir(parents=True, exist_ok=True)
    p = d / f"{now:%Y-%m}.parquet"
    (pd.concat([pd.read_parquet(p), snap]) if p.exists() else snap).to_parquet(p)
    return p


def refresh_data(hl: HL, store: Store) -> list[str]:
    uni = data.hl_universe(hl)
    try:
        save_meta_flags(uni, data.DATA / "hl" / "meta", pd.Timestamp.now("UTC"))
    except Exception as e:                       # research data only: never blocks trading
        store.event("WARN", f"hl meta flags snapshot failed: {e!r}")
    uni = uni[~uni["isDelisted"]]
    coins = list(uni["name"][:LIVE_UNIVERSE])
    held = held_coins(store, "hl")
    coins = list(dict.fromkeys(coins + sorted(held)))
    data.hl_update_candles(coins, LIVE_INTERVAL, hl, log=lambda m: None)
    # context snapshot (funding/OI/premium) -> research dataset for HL-specific hypotheses
    snap = uni.assign(ts=pd.Timestamp.now("UTC").floor("min"))
    keep = [c for c in ["ts", "name", "funding", "premium", "openInterest", "oraclePx", "markPx", "midPx",
                        "dayNtlVlm", "maxLeverage"] if c in snap.columns]
    d = data.DATA / "hl" / "ctx"
    d.mkdir(parents=True, exist_ok=True)
    p = d / f"{pd.Timestamp.now('UTC'):%Y-%m}.parquet"
    snap = snap[keep].astype({k: str for k in keep if k not in ("ts", "dayNtlVlm")})
    (pd.concat([pd.read_parquet(p), snap]) if p.exists() else snap).to_parquet(p)
    return coins


def refresh_funding(hl: HL, coins: list[str]):
    """Stored HL funding history (pair books, research). Runs AFTER the HL trades (2026-11-25): one request per coin took ~3.5 min
    before the fills, and live HL fills ~11 min after the bar close drifted ≈ +10 bp against us (assumptions row 20). No live HL
    signal reads this hour's funding."""
    since = (pd.Timestamp.now("UTC") - pd.Timedelta(days=30)).strftime("%Y-%m-%d")  # live needs little; deep backfill is done offline
    data.hl_update_funding(coins, since, hl, log=lambda m: None)


def live_panel(coins: list[str]) -> dict:
    p = data.load_hl_panel(LIVE_INTERVAL, coins)
    cutoff = pd.Timestamp.now("UTC") - pd.Timedelta(days=HISTORY_DAYS)
    bar = pd.Timedelta(hours=4)
    # drop the still-forming candle: bar t is closed only once t + bar <= now
    closed = p["close"].index + bar <= pd.Timestamp.now("UTC")
    return {k: v.loc[closed & (v.index >= cutoff)] for k, v in p.items()}


# --------------------------------------------------------------------------- execution sim
L2_TTL = 180.0   # seconds a fetched order book may be reused by the other books trading the same coin in this run


def simulate_fill(hl: HL, coin: str, size: float, cache: dict | None = None) -> tuple[float, float, float]:
    """Walk the live book. Returns (avg_px, mid, slippage_bps). size>0 buy.
    `cache` ({coin: (time, book)}, one per run): books that trade the same coin within L2_TTL share one snapshot, so
    adding books (e.g. the $200 twins) does not add API calls."""
    hit = cache.get(coin) if cache is not None else None
    if hit and time.time() - hit[0] < L2_TTL:
        book = hit[1]
    else:
        book = hl.l2_book(coin)
        if cache is not None:
            cache[coin] = (time.time(), book)
        try:  # keep the book we already paid a request for (non-backfillable L2 data, T6a)
            collect.store_l2(book, coin)
        except Exception:
            pass
    bids, asks = book["levels"][0], book["levels"][1]
    mid = (float(bids[0]["px"]) + float(asks[0]["px"])) / 2
    levels = asks if size > 0 else bids
    remaining, cost = abs(size), 0.0
    for lv in levels:
        take = min(remaining, float(lv["sz"]))
        cost += take * float(lv["px"])
        remaining -= take
        if remaining <= 1e-12:
            break
    if remaining > 1e-12:  # deeper than visible book: punish with 2% beyond last level
        last = float(levels[-1]["px"])
        cost += remaining * last * (1.02 if size > 0 else 0.98)
    px = cost / abs(size)
    slip = (px / mid - 1) * 1e4 * (1 if size > 0 else -1)
    return px, mid, slip


# --------------------------------------------------------------------------- core steps
MAKER_FEE_HL, MAKER_THRU_BP_HL = 0.00015, 5.0   # T9Q frozen HL spec: maker 1.5 bp, trade-through > 5 bp


def post_maker_hl(hl: HL, store: Store, book: str, coin: str, d: float, l2: dict) -> None:
    """F2 maker book on HL (kripto/maker.py): post at the touch of the live L2 (shared snapshot of the run)."""
    _, mid, slip = simulate_fill(hl, coin, d, l2)
    bids, asks = l2[coin][1]["levels"][0], l2[coin][1]["levels"][1]
    M.post(store, book, coin, d, float(bids[0]["px"]) if d > 0 else float(asks[0]["px"]), mid, slip, now_iso())


def minutes_hl(hl: HL, coin: str, posted: pd.Timestamp) -> pd.DataFrame:
    t0 = int(posted.floor("1min").timestamp() * 1000)
    rows = hl.candles(coin, "1m", t0, t0 + (M.WINDOW_MIN + 5) * 60_000)
    return pd.DataFrame([[float(r["h"]), float(r["l"]), float(r["c"])] for r in rows], columns=["h", "l", "c"],
                        index=pd.to_datetime([int(r["t"]) for r in rows], unit="ms", utc=True))


def hl_held(store: Store) -> list[tuple]:
    return [tuple(r) for r in store.q("select book, coin, size from positions where size!=0") if book_venue(r[0]) == "hl"]


def book_funding(store: Store, rows: list[tuple], key: str, nowms: int) -> None:
    """rows = [(book, coin, print time ms, amount, rate)]. Cash, the funding ledger and the accrual clock move in ONE transaction: before
    2026-12-29 the clock moved last, so a crash in the loop booked the same payments again in the next hourly run."""
    with store.c:
        for book, c, t, amt, rate in rows:
            store.c.execute("update books set cash=cash+? where name=?", (amt, book))
            store.c.execute("insert into funding values(?,?,?,?,?)", (pd.Timestamp(int(t), unit="ms", tz="UTC").isoformat(), book, c, amt, rate))
        store.c.execute("insert or replace into meta values(?,?)", (key, str(nowms)))


def accrue_funding(hl: HL, store: Store, marks: dict[str, float], held: list[tuple] | None = None, nowms: int | None = None):
    """Funding since the last accrual on `held` (book, coin, size): the positions held over that period. run_once snapshots
    them BEFORE trading and accrues after the trades (so the API calls do not delay the fills); default = current positions."""
    last = int(store.get_meta("funding_accrued_ms", int(time.time() * 1000)))
    nowms = int(time.time() * 1000) if nowms is None else nowms
    held = hl_held(store) if held is None else held
    coins = sorted({c for _, c, _ in held})
    rates = {}
    for c in coins:
        rows = hl.funding_history(c, last + 1, nowms)
        rates[c] = [(r["time"], float(r["fundingRate"])) for r in rows]
    book_funding(store, [(book, c, t, -size * marks.get(c, 0.0) * rate, rate) for book, c, size in held for t, rate in rates.get(c, [])],
                 "funding_accrued_ms", nowms)


def sleeve(store: Store, book: str) -> dict[str, float]:
    """coin -> size an overlay sleeve (the ladder) holds inside `book`; the rest of the position belongs to the book's rebalance."""
    return {c: s for c, s in store.q("select coin, size from sleeve where book=? and size!=0", book)}


SETTLE_AFTER_RUNS = 3   # DLS: consecutive hourly runs a held coin may lack a mark before it is treated as delisted


def settle_unmarked(store: Store, venue: str, marks: dict[str, float], fee_rate: float, runs: int = SETTLE_AFTER_RUNS,
                    delisted=()) -> list[tuple]:
    """DLS (insilico 2026-11-28). A held coin that the venue stops quoting (delisted) used to be skipped by `rebalance` forever,
    valued at 0 in book_equity and it froze the peak / kill switch (`priced` false). Exchanges settle delisted contracts at a
    settlement price; here: keep the last mark of every held coin (meta last_marks_<venue>), count consecutive runs without a
    mark (meta unmarked_<venue>) and after `runs` of them close the position at the last mark, paying the taker fee, with a
    WARN event. Venue books only (not pair legs, not ladder-sleeve coins: those get a WARN and are left alone). Returns settled
    (book, coin, size, px). `delisted` (DLP, HL): coins the venue flags as delisted; HL keeps them in its meta with a frozen
    markPx (the settlement price) and an empty book, so they are settled at once at that mark instead of being traded."""
    held = [(b, c, sz) for b, c, sz in store.q("select book, coin, size from positions where size!=0") if book_venue(b) == venue]
    last = json.loads(store.get_meta(f"last_marks_{venue}", "{}"))
    miss = json.loads(store.get_meta(f"unmarked_{venue}", "{}"))
    for _, c, _ in held:
        if marks.get(c, 0.0) > 0:
            last[c] = float(marks[c])
    gone = {c for _, c, _ in held if not marks.get(c, 0.0) > 0}
    miss = {c: int(miss.get(c, 0)) + 1 for c in gone}
    for _, c, _ in held:
        if c in delisted and c in last:
            gone.add(c)
            miss[c] = max(miss.get(c, 0), runs)
    done = []
    for b, c, sz in held:
        if c not in gone or miss[c] < runs:
            continue
        if c not in last:
            store.event("WARN", f"{b}: {c} has no mark for {miss[c]} runs and no stored last mark; cannot settle")
            continue
        if sleeve(store, b).get(c):
            store.event("WARN", f"{b}: {c} unmarked {miss[c]} runs but held by an overlay sleeve; not settled")
            continue
        px = last[c]
        fee = abs(sz) * px * fee_rate
        with store.c:
            store.c.execute("update books set cash=cash+?-? where name=?", (sz * px, fee, b))
            store.c.execute("update positions set size=0 where book=? and coin=?", (b, c))
            store.c.execute("insert into fills values(?,?,?,?,?,?,?,?,?)", (now_iso(), b, c, -sz, px, px, fee, 0.0, "delisted_settle"))
        store.event("WARN", f"{b}: {c} not quoted for {miss[c]} runs (delisted?): settled {sz:+g} at last mark {px:g}")
        done.append((b, c, sz, px))
    held_now = {c for _, c, sz in store.q("select book, coin, size from positions where size!=0") if book_venue(_) == venue}
    store.set_meta(f"last_marks_{venue}", json.dumps({c: v for c, v in last.items() if c in held_now}))
    store.set_meta(f"unmarked_{venue}", json.dumps({c: n for c, n in miss.items() if c in held_now}))
    return done


def book_equity(store: Store, book: str, marks: dict[str, float]) -> tuple[float, float]:
    pos = store.positions(book)
    eq = store.cash(book) + sum(s * marks.get(c, 0.0) for c, s in pos.items())
    gross = sum(abs(s) * marks.get(c, 0.0) for c, s in pos.items())
    return eq, gross


def group_kill_check(equities: dict, state: dict, kill: float, confirm: int) -> tuple[bool, float, float]:
    """SVB2 (insilico 2026-12-01; research/is3/svb_spec.json): ONE drawdown kill on the combined equity of several books (the split's
    HL and Binance accounts are one owner's $1,000). Pure: `state` = {"peak": float, "breach": int} is updated in place and must be
    persisted by the caller. A member without an equity (None/NaN: no mark this tick) -> no decision and no state change, like
    live.py's nomark rule. Fires after `confirm` consecutive breaching calls (breach reset on fire). Returns (fire, peak, drawdown).
    Not wired into live.py / run_books yet (backlog SVB)."""
    vals = list(equities.values())
    if not vals or any(v is None or not np.isfinite(v) for v in vals):
        pk = float(state.get("peak", float("nan")))
        return False, pk, float("nan")
    tot = float(sum(vals))
    peak = max(float(state.get("peak", tot)), tot)
    state["peak"] = peak
    dd = tot / peak - 1 if peak > 0 else 0.0
    if tot < peak * (1 - kill):
        state["breach"] = int(state.get("breach", 0)) + 1
        if state["breach"] >= confirm:
            state["breach"] = 0
            return True, peak, dd
    else:
        state["breach"] = 0
    return False, peak, dd


def group_transfer_plan(equities: dict, band: float) -> tuple[str, str, float] | None:
    """SVB6 c / SPLM (insilico 2026-12-01, research/is3/splm.json): a two-account group (the $1,000 split) is put back to 50/50 when
    one member's share of the combined equity leaves [band, 1 - band] (SPLM: the 40-60 band, ~1 transfer a year). Pure.
    Returns (src, dst, amount) moving half the difference from the larger to the smaller member, or None (in band, not two
    members, or a member unpriced / not positive)."""
    if len(equities) != 2 or any(v is None or not np.isfinite(v) or v <= 0 for v in equities.values()):
        return None
    (a, ea), (b, eb) = sorted(equities.items(), key=lambda kv: -kv[1])
    if eb / (ea + eb) >= band:
        return None
    return a, b, (ea - eb) / 2


def apply_transfer(store, group: str, src: str, dst: str, amount: float) -> None:
    """Paper transfer between two books' cash (one transaction); each book's peak moves with its cash so a member's own drawdown
    is not distorted by the move; logged in `transfers` (book = the group name) and as an INFO event."""
    with store.c:   # sqlite3 connection as a context manager: commit all three or none
        store.c.execute("update books set cash=cash-?, peak=max(peak-?, 0) where name=?", (amount, amount, src))
        store.c.execute("update books set cash=cash+?, peak=peak+? where name=?", (amount, amount, dst))
        store.c.execute("insert into transfers values(?,?,?,?,?)", (now_iso(), group, src, dst, amount))
    store.event("INFO", f"group {group}: transfer {amount:.2f} {src} -> {dst} (back to 50/50, SPLM band)")


def apply_risk(w: pd.Series, risk: dict, venue: str | None = None, cap_mult: float = 1.0) -> pd.Series:
    """Clip every asset to max_asset_weight; on a single venue (hl / bn) also clip each non-major name to that venue's single-name caps
    (LE4 2026-12-04: one name may not alone take the book to the kill on the venue's worst observed 1-day move); then cap gross."""
    w = w.fillna(0.0).clip(-risk["max_asset_weight"], risk["max_asset_weight"])
    w = name_caps(w, risk, venue, cap_mult)
    g = w.abs().sum()
    if g > risk["max_gross"]:
        w = w * risk["max_gross"] / g
    return w


def name_caps(w, risk: dict, venue: str | None, mult: float = 1.0):
    """LE4: clip non-major names (risk.single_name_caps.majors exempt) to [-short, long] of `venue`; Series or DataFrame (rows = bars).
    mult (LE5): kill-group members are capped in units of the GROUP's equity (the 25 % kill is the group's): mult = group / own equity."""
    sc = risk.get("single_name_caps") or {}
    caps = dict(sc.get(venue)) if venue and sc.get(venue) else None
    if not caps:
        return w
    caps = {"short": caps["short"] * mult, "long": caps["long"] * mult}
    majors = set(sc.get("majors", []))
    names = w.index if isinstance(w, pd.Series) else w.columns
    alts = [c for c in names if c not in majors]
    w = w.copy()
    if isinstance(w, pd.Series):
        w[alts] = w[alts].clip(-caps["short"], caps["long"])
    else:
        w[alts] = w[alts].clip(lower=-caps["short"], upper=caps["long"])
    return w


def effective_min(min_notional: float, step: float, mark: float) -> float:
    """Smallest notional that can really be held: the venue minimum, rounded UP to a whole number of size steps
    (CTG 11-28: Binance BTC step .001 = $90 > the $50 minimum)."""
    if mark <= 0:
        return float("inf")
    if step <= 0:
        return float(min_notional)
    n = max(1, math.ceil(min_notional / (mark * step) - 1e-9))
    return n * step * mark


def venue_caps(risk: dict, venue: str | None, mult: float = 1.0) -> dict | None:
    """LE4/LE5: {"majors", "short", "long"} of a venue's single-name caps (x mult, see cap_mult), or None (no venue / no caps)."""
    sc = risk.get("single_name_caps") or {}
    v = sc.get(venue) if venue else None
    return {"majors": set(sc.get("majors", [])), "short": v["short"] * mult, "long": v["long"] * mult} if v else None


def cap_mult(store: "Store", book: str, risk: dict) -> float:
    """LE5: a risk.kill_groups member is killed on the GROUP's drawdown, so its single-name caps are fractions of the group's equity:
    mult = sum of the members' latest equity / this book's (>= 1). Other books 1. Twins: small:<book> follows its own group."""
    for members in risk.get("kill_groups", {}).values():
        if book in members:
            eq = {}
            for m in members:
                r = store.q("select equity from equity where book=? order by ts desc limit 1", m)
                eq[m] = float(r[0][0]) if r else 0.0
            return max(1.0, sum(eq.values()) / eq[book]) if eq.get(book, 0) > 0 else 1.0
    return 1.0


def round_targets_to_min(target_w: pd.Series, eq: float, mins: dict[str, float], caps: dict | None = None) -> pd.Series:
    """SMX rule for the small: twins (SMD/SMY/SMP 11-28; same rule as research.round_to_min): a target whose notional is at
    least half the coin's effective minimum is placed AT that minimum (sign kept), below half -> 0, at or above unchanged.
    mins = coin -> effective minimum notional ($). A $200 trader rounds up instead of silently dropping the names.
    caps (venue_caps; LE5 12-04): a round-up that would put a non-major name beyond its single-name cap is not made (-> 0):
    on a $100 account HL's $10 minimum is 10 % > the .068 short cap."""
    if target_w.empty or eq <= 0:
        return target_w
    out = target_w.astype(float).copy()
    for c, w in target_w.items():
        m = mins.get(c)
        if m is None or not np.isfinite(m) or w == 0 or pd.isna(w):
            continue
        n = abs(float(w)) * eq
        if n < m - 1e-9:
            up = n >= m / 2
            if up and caps and c not in caps["majors"] and m / eq > (caps["short"] if w < 0 else caps["long"]) + 1e-12:
                up = False
            out[c] = float(np.sign(w)) * (m / eq if up else 0.0)
    return out


def rounds_to_min(book: str, risk: dict) -> bool:
    """SMX: the small: twins round targets to the minimum order (round_targets_to_min); SRU 12-01: also any book listed in
    risk.round_min_books (split@hl: research/is3/sru.json, the pre-written rule passed on HL, not on Binance)."""
    return book.startswith("small:") or book in risk.get("round_min_books", [])


def rebalance(hl: HL, store: Store, book: str, target_w: pd.Series, marks: dict[str, float],
              meta_sz: dict[str, int], reason: str, *, round_size=None, fill=None,
              min_notional=None, fee_rate=TAKER_FEE, step=None, round_min: bool = False, post=None, caps: dict | None = None,
              band: float | None = None):
    """Trade `book` to target weights. HL defaults; another venue passes round_size(coin, d), fill(coin, d),
    min_notional(coin) and step(coin) (size increment). `fee_rate` is a number or fee_rate(coin) (two-venue books pay each
    leg its venue's fee). round_min (the small: twins, SMX): targets are first rounded with round_targets_to_min.
    post(coin, d) (F2 maker books, venue_bn.post_maker): the trade is posted as a resting order instead of filled now; a kill switch
    or retirement never posts (it flattens at taker)."""
    round_size = round_size or (lambda c, d: float(np.round(d, meta_sz.get(c, 4))))
    fill = fill or (lambda c, d: simulate_fill(hl, c, d))
    min_notional = min_notional or (lambda c: MIN_NOTIONAL)
    step = step or (lambda c: 10.0 ** -meta_sz.get(c, 4))
    eq, _ = book_equity(store, book, marks)
    # LDD: research's band, live (see no_trade_frac); band (T6L) = an entry whose evidence was computed at another band (config "band")
    band_usd = (no_trade_frac() if band is None else band) * eq
    if round_min and reason not in ("kill_switch", "retired"):
        target_w = round_targets_to_min(target_w, eq, {c: effective_min(min_notional(c), step(c), marks[c])
                                                       for c in target_w.index if c in marks}, caps)
    pos = store.positions(book)
    # Overlay sleeves (kripto/ladder.py trading inside a main book, same account): the part of a position the sleeve owns is
    # not this rebalance's to net. A kill switch or retirement closes everything, sleeve included, and drops the sleeve rows.
    sl = sleeve(store, book)
    if reason in ("kill_switch", "retired"):
        if sl:
            store.x("delete from sleeve where book=?", book)
    else:
        pos = {c: s - sl.get(c, 0.0) for c, s in pos.items()}
    coins = sorted(set(pos) | set(target_w[target_w != 0].index))
    for c in coins:
        if c not in marks:
            continue
        tgt_sz = float(target_w.get(c, 0.0)) * eq / marks[c]
        d = tgt_sz - pos.get(c, 0.0)
        d = round_size(c, d)
        cur = pos.get(c, 0.0)
        closing = abs(cur) > 1e-12 and (abs(tgt_sz) < 1e-12
                                         # TWC 11-28: a flip to the other side whose new size is below the minimum used to leave the old
                                         # side on (small:flow@bn kept DOGE +20 while its sibling was short): close it instead
                                         or (tgt_sz * cur < 0 and abs(tgt_sz) * marks[c] < min_notional(c)))
        if closing:
            d = -pos.get(c, 0.0)
        if d == 0 or (abs(d) * marks[c] < max(min_notional(c), band_usd) and not closing):
            continue
        if post is not None and reason not in ("kill_switch", "retired"):
            post(c, d)
            continue
        px, mid, slip = fill(c, d)
        fee = abs(d) * px * (fee_rate(c) if callable(fee_rate) else fee_rate)
        with store.c:   # ONE transaction per fill: the live watcher must never see cash moved without the position
            store.c.execute("update books set cash=cash-?-? where name=?", (d * px, fee, book))
            store.c.execute("insert into positions values(?,?,?) on conflict(book,coin) do update set "
                            "size=size+excluded.size", (book, c, d))
            store.c.execute("insert into fills values(?,?,?,?,?,?,?,?,?)",
                            (now_iso(), book, c, d, px, mid, fee, slip, reason))


def record_universe(store: Store, venue: str, panel: dict, last_bar: str):
    """The coins the strategies saw at this bar (first run of the bar wins), so scripts/live_vs_backtest.py can replay
    with the point-in-time universe: Binance's top-volume universe drifts, and a replay on today's list holds coins
    (e.g. AGT after its pump) that live could not have held then."""
    store.x("insert or ignore into universe values(?,?,?)", venue, last_bar, json.dumps(sorted(panel["close"].columns)))


def compute_targets(store: Store, entries: dict, panel: dict, last_bar: str) -> dict[str, pd.Series]:
    """Latest target weights per non-retired config entry (saved in `targets` for the main-book blend)."""
    strat_w: dict[str, pd.Series] = {}
    for name, sc in entries.items():
        fn = strategy_fn(name, sc)
        if sc.get("status") == "retired" or fn is None:
            continue
        try:
            w = fn(panel, **sc.get("params", {}))
            row = w.iloc[-1]
            if row.notna().any():
                row = row.fillna(0.0)
                strat_w[name] = row
                store.x("insert or replace into targets values(?,?,?)", name, last_bar,
                        json.dumps({k: float(v) for k, v in row.items() if v != 0}))
        except Exception as e:  # a broken strategy must not take the engine down
            store.event("ERROR", f"strategy {name} failed: {e!r}")
    return strat_w


def event_due(store: Store, book: str, spec, entries: dict, strat_w: dict[str, pd.Series]) -> bool:
    """Entries with "event_step": true (the delisting shorts) also trade BETWEEN bar closes, in the hourly step in which a name enters or leaves
    their target. Their rule is timed in hours from first sight; the one-rebalance-per-4h-bar guard made a notice first seen at 05:00 wait
    for 08:00 (DQLAT: about 4 instead of 10 % per event) and covered the 6-h book after 8 h (found 2026-12-29). Only names count, not sizes:
    a held short is not re-sized inside a bar."""
    if spec is None or not entries.get(spec[0], {}).get("event_step") or spec[0] not in strat_w:
        return False
    sl = sleeve(store, book)
    held = {c for c, s in store.positions(book).items() if abs(s - sl.get(c, 0.0)) > 1e-12}
    return held != {c for c, w in strat_w[spec[0]].items() if w}


def kill_frac(risk: dict, book: str) -> float:
    """Drawdown that halts a book: risk.kill_drawdown, or a combo book's own "kill" (conquer@bn runs at a vol where -25 % is an ordinary year)."""
    return float(risk.get("combo_books", {}).get(book.removeprefix("small:"), {}).get("kill", risk["kill_drawdown"]))


def combo_step(store: Store, book: str, x: dict, entries: dict, strat_w: dict, marks: dict, last_bar: str) -> tuple[pd.Series | None, bool]:
    """Targets of a combo book with "also" (event entries on top of a daily engine): (weights or None = nothing to do, is this the engine's own rebalance).
    A new engine row -> engine + events. Between those, only a name that entered or left the events trades: every other coin's target is what it holds now."""
    saved = {n: pd.Series(json.loads(w), dtype=float) for n, _, w in store.q("select * from targets")}
    live = lambda n: entries.get(n, {}).get("status", "retired") != "retired"
    base = saved.get(x["entry"], pd.Series(dtype=float)) if live(x["entry"]) else pd.Series(dtype=float)
    ev = pd.Series(dtype=float)
    for n in x["also"]:
        if live(n):
            ev = ev.add(strat_w.get(n, saved.get(n, pd.Series(dtype=float))), fill_value=0.0)
    ev = ev[ev != 0]
    fresh = x["entry"] in strat_w and not store.q("select 1 from rebalances where book=? and bar=?", book, last_bar)
    was = set(json.loads(store.get_meta(f"combo_events:{book}", "[]")))
    if not fresh and set(ev.index) == was:
        return None, False
    if fresh:
        tgt = base.add(ev, fill_value=0.0)
    else:
        eq, sl = book_equity(store, book, marks)[0], sleeve(store, book)
        tgt = pd.Series({c: (s - sl.get(c, 0.0)) * marks[c] / eq for c, s in store.positions(book).items() if marks.get(c, 0) > 0}, dtype=float)
        for c in set(ev.index) ^ was:
            tgt[c] = float(base.get(c, 0.0)) + float(ev.get(c, 0.0))
    store.set_meta(f"combo_events:{book}", json.dumps(sorted(ev.index)))
    return tgt, fresh


def run_books(store: Store, entries: dict, risk: dict, marks: dict[str, float], strat_w: dict[str, pd.Series],
              last_bar: str, main: str, reb) -> list[str]:
    """Kill switch, then rebalance each due book of one venue. `reb(book, target_weights, reason)` trades.
    main = allocation-weighted blend of that venue's incubation/active entries' latest targets.
    Three sizes of the same targets: `shadow:<entry>` (shadow_equity: measures the signal, min order barely binds),
    `main` (start_equity: the account the owner could fund) and, when risk.json has `small_equity`, the twins
    `small:<entry>` and `small:<main>`: the same thing in a small account, where the min order decides what can be held."""
    small = risk.get("small_equity")
    kinds = [("shadow:", risk.get("shadow_equity", risk["start_equity"]))] + ([("small:", small)] if small else [])
    for n, sc in entries.items():   # a retired entry's books are closed out once, not left holding stale positions
        if sc.get("status") != "retired":
            continue
        for prefix, _ in kinds:
            book = f"{prefix}{n}"
            if store.positions(book):
                reb(book, pd.Series(dtype=float), "retired")
                store.event("INFO", f"{book}: entry retired, positions closed")
            last = store.q("select n_pos from equity where book=? order by ts desc limit 1", book)
            npos = len(store.positions(book))
            if last and last[0][0] != npos:   # final equity row, so `status` shows the closed book and not its last live one
                eq, gross = book_equity(store, book, marks)
                store.x("insert into equity values(?,?,?,?,?)", now_iso(), book, eq, gross, npos)
    books, sizes = {}, {}
    for n, sc in entries.items():
        if sc.get("status") != "retired":
            for prefix, size in kinds:
                books[f"{prefix}{n}"], sizes[f"{prefix}{n}"] = (n,), size
    if main:   # two-venue books have no main book (main=None)
        books[main], sizes[main] = None, risk["start_equity"]
    if main and small:
        books[f"small:{main}"], sizes[f"small:{main}"] = None, small
    # SVB6 a (insilico 2026-12-01, research/is3/svb_spec.json): extra allocation books of the same mix, e.g. the steady-vol split
    # risk.alloc_books = {"main": {"split@hl": 500}, "main_bn": {"split@bn": 500}}; twins at small_equity x size / start_equity;
    # targets x main_scale[main] x split_scale. Absent key = nothing changes.
    extra = dict(risk.get("alloc_books", {}).get(main, {})) if main else {}
    for b, size in extra.items():
        books[b], sizes[b] = None, float(size)
        if small:
            books[f"small:{b}"], sizes[f"small:{b}"] = None, small * float(size) / float(risk["start_equity"])
    # F2 (backlog 2026-12-02): maker-execution shadow of a main book, same mix and scale, orders rest at the touch (venue_bn.post_maker).
    # risk.maker_books = {"main_bn": 1000.0} -> book mk:main_bn. No small twin (the measurement is the fee saving, not the min order).
    mk = {f"mk:{main}": float(risk["maker_books"][main])} if main and main in risk.get("maker_books", {}) else {}
    # F2 STOP (2027-01-02): risk.maker_retired = ["main_bn"] closes mk:<main> once: resting orders cancelled, positions flattened at
    # taker (reason "retired" never posts), a final equity row; the book then leaves the run (its history stays).
    if main and main in risk.get("maker_retired", []) and f"mk:{main}" not in mk:
        b = f"mk:{main}"
        M.cancel(store, b, now_iso(), "retired")
        if store.positions(b):
            reb(b, pd.Series(dtype=float), "retired")
            store.event("INFO", f"{b}: maker book retired, positions closed")
        last = store.q("select n_pos from equity where book=? order by ts desc limit 1", b)
        if last and last[0][0] != len(store.positions(b)):
            eq, gross = book_equity(store, b, marks)
            store.x("insert into equity values(?,?,?,?,?)", now_iso(), b, eq, gross, len(store.positions(b)))
    for b, size in mk.items():
        books[b], sizes[b] = None, size
    # BEST1 (2026-12-29, research/studies/best1.py): a book that trades ONE entry's targets and carries the ladder as an overlay sleeve in the same
    # account (kripto/ladder.py books()). risk.combo_books = {"best@bn": {"size": 1000, "entry": "delist_short6@bn"}}; twin at small_equity.
    combo = risk.get("combo_books", {}) if main == "main_bn" else {}
    for b, x in combo.items():
        if x["entry"] in entries:
            books[b], sizes[b] = (x["entry"],), float(x["size"])
            if small:
                books[f"small:{b}"], sizes[f"small:{b}"] = (x["entry"],), small
    grouped = {m for g in risk.get("kill_groups", {}).values() for m in g}   # members are killed together by kripto.live (group kill)
    for b in books:
        store.ensure_book(b, sizes[b])
        store.resize_untouched(b, sizes[b])

    for book, spec in books.items():
        sig_key = f"{book}_alloc_sig"   # "main_alloc_sig" / "main_bn_alloc_sig" as before; one per allocation book
        halted = store.q("select halted from books where name=?", book)[0][0]
        eq, _ = book_equity(store, book, marks)
        priced = all(marks.get(c, 0.0) > 0 for c in store.positions(book))   # a held coin without a mark would be valued at 0
        peak = max(store.q("select peak from books where name=?", book)[0][0], eq) if priced else \
            store.q("select peak from books where name=?", book)[0][0]
        store.x("update books set peak=? where name=?", peak, book)
        if not halted and priced and book not in grouped and eq < peak * (1 - kill_frac(risk, book)):
            store.event("ALERT", f"{book}: drawdown kill-switch at equity {eq:.2f} (peak {peak:.2f}); flattening")
            reb(book, pd.Series(dtype=float), "kill_switch")
            store.x("update books set halted=1 where name=?", book)
            continue
        if halted:
            continue
        x = combo.get(book.removeprefix("small:"), {})
        if x.get("also"):
            tgt, fresh = combo_step(store, book, x, entries, strat_w, marks, last_bar)
            if tgt is not None:
                reb(book, apply_risk(tgt, risk, "bn", cap_mult(store, book, risk)), f"bar {last_bar}" if fresh else "event")
            if fresh:
                store.x("insert or ignore into rebalances values(?,?)", book, last_bar)
            continue
        if store.q("select 1 from rebalances where book=? and bar=?", book, last_bar) and not event_due(store, book, spec, entries, strat_w):
            continue
        if spec is None:
            live = {n: sc for n, sc in entries.items()
                    if sc.get("status") in ("incubation", "active") and sc.get("alloc", 0) > 0}
            saved = {n: pd.Series(json.loads(w)) for n, _, w in store.q("select * from targets")}
            parts = [(sc["alloc"], saved[n]) for n, sc in live.items() if n in saved]
            tgt = pd.concat([a * w for a, w in parts], axis=1).fillna(0.0).sum(axis=1) if parts else pd.Series(dtype=float)
            # AL2b (design.md 2026-11-26): one monthly multiplier per main book (scripts.main_scale), so the mix of separately
            # vol-targeted books runs at the steady-mode vol; the small twin uses its big sibling's number. Absent = 1.
            base = book.removeprefix("small:").removeprefix("mk:")
            scale = float(risk.get("main_scale", {}).get(main if base in extra else base, 1.0)) * \
                (float(risk.get("split_scale", 1.0)) if base in extra else 1.0)
            tgt = tgt * scale
            alloc_sig = json.dumps({**{n: sc["alloc"] for n, sc in live.items()}, **({"_scale": scale} if scale != 1.0 else {})},
                                   sort_keys=True)
            changed = alloc_sig != store.get_meta(sig_key)
            fresh = any(n in strat_w for n in live)
            due = fresh or changed or (not parts and bool(store.positions(book)))
            store.set_meta(sig_key, alloc_sig)
        else:
            n = spec[0]
            if n not in strat_w and entries[n].get("status") != "retired":
                continue
            tgt, due = strat_w.get(n, pd.Series(dtype=float)), True      # a combo book whose entry is retired: its own positions are closed, the sleeve stays
        if due:
            reb(book, apply_risk(tgt, risk, {"main": "hl", "main_bn": "bn"}.get(main), cap_mult(store, book, risk)), f"bar {last_bar}")
            store.x("insert or ignore into rebalances values(?,?)", book, last_bar)
    return list(books)


def run_once():
    cfg, risk = load_cfg()
    store, hl = Store(), HL(min_interval=float(os.environ.get("KRIPTO_HL_INTERVAL", "3.0")))
    coins = refresh_data(hl, store)
    ctx = {r["name"]: r for r in hl.meta_and_ctxs()}
    marks = {c: float(r["markPx"]) for c, r in ctx.items() if r.get("markPx")}
    sz_dec = {c: int(r["szDecimals"]) for c, r in ctx.items()}
    if store.get_meta("funding_accrued_ms") is None:
        store.set_meta("funding_accrued_ms", int(time.time() * 1000))
    held_before, t_before = hl_held(store), int(time.time() * 1000)   # funding is accrued after the trades, on these

    panel = live_panel(coins)
    last_bar = str(panel["close"].index[-1])
    entries = {n: sc for n, sc in cfg.items() if venue_of(sc) == "hl"}
    record_universe(store, "hl", panel, last_bar)
    strat_w = compute_targets(store, entries, panel, last_bar)
    l2 = {}   # order books fetched in this run, shared by all books trading the same coin (see simulate_fill)
    def reb(book, tgt, reason):
        mk = book.startswith("mk:")
        if mk:   # F2: cancel-and-replace, orders still resting from the last rebalance are cancelled first
            M.cancel(store, book, now_iso(), reason)
        rebalance(hl, store, book, tgt, marks, sz_dec, reason, fill=lambda c, d: simulate_fill(hl, c, d, l2),
                  round_min=rounds_to_min(book, risk), caps=venue_caps(risk, "hl", cap_mult(store, book, risk)),
                  post=(lambda c, d: post_maker_hl(hl, store, book, c, d, l2)) if mk else None)
    with trade_lock():
        settle_unmarked(store, "hl", marks, TAKER_FEE, delisted={c for c, r in ctx.items() if r.get("isDelisted")})
        if any(book_venue(b) == "hl" for (b,) in store.q("select book from pending")):
            try:
                store.set_meta("hl_maker_last", json.dumps({"ts": now_iso(), **M.resolve(
                    store, lambda b: book_venue(b) == "hl", lambda c, t: minutes_hl(hl, c, t), marks,
                    MAKER_FEE_HL, TAKER_FEE, MAKER_THRU_BP_HL)}))
            except Exception as e:   # orders stay resting; never blocks the taker books
                store.event("ERROR", f"hl maker resolve failed: {e!r}")
        books = run_books(store, entries, risk, marks, strat_w, last_bar, "main", reb)
    store.set_meta("hl_trades_done", now_iso())   # fill-delay audit: trades finished, before funding/BN/pair/collector
    try:
        accrue_funding(hl, store, marks, held_before, t_before)
    except Exception as e:   # retried next run: funding_accrued_ms only moves on success
        store.event("ERROR", f"hl funding accrual failed: {e!r}")
    for b in books:
        eq, gross = book_equity(store, b, marks)
        store.x("insert into equity values(?,?,?,?,?)", now_iso(), b, eq, gross, len(store.positions(b)))
    store.set_meta("last_run", now_iso())
    store.set_meta("last_bar", last_bar)
    if os.environ.get("KRIPTO_BN", "1") == "1" and any(venue_of(sc) == "bn" for sc in cfg.values()):
        try:  # Binance paper venue; a failure here must never break HL trading
            from . import venue_bn
            bn_run = venue_bn.run(store, cfg, risk)
        except Exception as e:
            bn_run = None
            store.event("ERROR", f"binance venue failed: {e!r}")
    try:   # after both venues' trades, before the pair books (their HL legs accrue from these stored prints)
        refresh_funding(hl, coins)
    except Exception as e:
        store.event("WARN", f"hl funding refresh failed: {e!r}")
    if os.environ.get("KRIPTO_BN", "1") == "1" and any(venue_of(sc) == "bn" for sc in cfg.values()):
        if bn_run and any(venue_of(sc) == "pair" for sc in cfg.values()):
            try:  # two-venue books (X2); needs both venues' marks, never breaks either venue's own books
                from . import venue_pair
                venue_pair.run(store, cfg, risk, hl, bn_run, marks, sz_dec, coins,
                               hl_delisted={c for c, r in ctx.items() if r.get("isDelisted")})
            except Exception as e:
                store.event("ERROR", f"pair venue failed: {e!r}")
    if os.environ.get("KRIPTO_COLLECT", "1") == "1":  # T6a: non-backfillable HL data; never breaks trading
        try:
            n = collect.collect(hl, coins)
            store.set_meta("collect_last", json.dumps({"ts": now_iso(), **n}))
            if n.get("errors"):
                store.event("WARN", f"collector: {n}")
        except Exception as e:
            store.event("WARN", f"collector failed: {e!r}")


def collect_status(store: Store) -> str:
    """Non-backfillable data health (T6a): last collector pass + days held per dataset. A gap here is data lost forever."""
    last = store.get_meta("collect_last") or "never"
    hl = data.DATA / "hl"
    ctx_days = 0
    for f in sorted((hl / "ctx").glob("*.parquet")):
        try:
            ctx_days += pd.read_parquet(f, columns=["ts"])["ts"].astype(str).str[:10].nunique()
        except Exception:
            pass
    pos_days = len(list((hl / "positions").glob("*.jsonl")))
    l2_days = len(list((hl / "l2").glob("*.jsonl")))
    flow_days = len(list((hl / "flow").glob("*.parquet"))) + len(list((hl / "flow").glob("*.jsonl")))
    return (f"collector: last={last} | days held: ctx={ctx_days} positions={pos_days} l2={l2_days} flow={flow_days}\n"
            f"flow (websocket): {store.get_meta('flow_tick') or 'never'}\n"
            f"bn liquidations (websocket, since 2026-11-17): {store.get_meta('liq_tick') or 'never'}")


def status() -> str:
    store = Store()
    lines = [f"last_run={store.get_meta('last_run')} last_bar={store.get_meta('last_bar')} "
             f"bn_last_bar={store.get_meta('bn_last_bar')}",
             f"live watcher: {store.get_meta('live_tick') or 'never ran'}"]
    for name, start, halted in store.q("select name,start_equity,halted from books order by name"):
        r = store.q("select ts,equity,gross,n_pos from equity where book=? order by ts desc limit 1", name)
        if not r:
            continue
        ts, eq, gross, n = r[0]
        first = store.q("select ts from equity where book=? order by ts limit 1", name)[0][0]
        fund = store.q("select coalesce(sum(amount),0) from funding where book=?", name)[0][0]
        fees = store.q("select coalesce(sum(fee),0), count(*) from fills where book=?", name)[0]
        reb = store.q("select max(bar) from rebalances where book=?", name)[0][0]
        lines.append(f"{name:28s} eq=${eq:8.2f} ret={eq/start-1:+7.2%} gross={gross/eq if eq else 0:4.2f}x "
                     f"pos={n:2d} fees=${fees[0]:.2f} ({fees[1]} fills) funding=${fund:+.2f} "
                     f"lastreb={reb[:16] if reb else 'never'} {'HALTED ' if halted else ''}since {first[:10]}")
        acc = store.get_meta(f"accounts:{name}") if book_venue(name) == "pair" else None
        if acc:   # KS1: the two venue accounts of a pair book (design.md 2026-11-28)
            a = json.loads(acc)
            lines.append(f"{'':28s}   accounts: hl=${a['hl']:.2f} bn=${a['bn']:.2f} transfers={a['transfers']} (${a['moved']:.2f} moved)")
    lines.append(collect_status(store))
    ev = store.q("select ts,level,msg from events where level!='INFO' order by ts desc limit 10")
    if ev:
        lines.append("recent warnings/errors:")
        lines += [f"  {t} {l} {m}" for t, l, m in ev]
    return "\n".join(lines)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    if cmd == "run":
        try:
            run_once()
        except Exception as e:
            Store().event("ERROR", f"run failed: {e!r}")
            raise
        print(status())
    elif cmd == "status":
        print(status())
