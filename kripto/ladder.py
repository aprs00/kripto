"""Resting-ladder paper book on Binance (InSilico T1 CONFIRMED, E2 a/b passed the incubation gate on the backtest; research/is3/notes.md).

    python -m kripto.ladder              # runs forever (systemd: kripto-ladder.service, Restart=always)
    python -m kripto.ladder universe     # today's causal top-20 -> state/ladder_universe.json (run as a child, ~0.4 GB once a day)

The frozen rule, simulated against the LIVE public 1-minute klines (paper only: no keys, no orders, HARD RULE 1):
* universe: top 20 Binance USDT perps by 30-day mean daily volume up to the last day bnall holds (clean bnall, all ages,
  TRADING perps only). Recomputed once a UTC day; never while bnall is being refreshed (data.refreshing marker).
* quote: after minute m closes, bid = close[m] * (1 - 30 sigma), sigma = std of the last 1440 1-min log returns (>= 720).
  No quote when 30 sigma is deeper than the symbol's PERCENT_PRICE band (1 - multiplierDown). A quote is valid only for
  minutes that OPEN after it was computed (wall clock), so minute m+1 is never judged by it: this is the one-bar-late
  version of the backtest (is3_e2 events_late, SR 2.14), not the same-close one.
* fill: a later minute whose low is <= bid * (1 - 30 bp) fills the bid (maker, 2 bp fee, no slippage). One position per coin
  per 60 minutes. Size 5% of the book's equity, step-rounded, skipped below the symbol's min notional (the $200 twin
  therefore cannot hold BTC/ETH, as in the backtest's small_acct). All fills of one minute are taken while < 5 are open.
* exit: taker, walking the live depth (+5 bp), at the first poll >= 61 minutes after the fill minute opened (its close + 60).
Books: shadow:ladder@bn (shadow_equity) and small:ladder@bn (small_equity); while ladder@bn is incubation/active with alloc > 0
also an overlay sleeve of main_bn and small:main_bn (books(); positions tracked in the `sleeve` table so paper.rebalance leaves them alone). book_venue -> "bn", so kripto.live marks them every
20 s and enforces the kill switch, and venue_bn accrues their funding. This loop respects `halted`. Heartbeat: meta.ladder_tick.
Bars (LT40S 2026-12-02): closed 1-min bars come from the public kline websocket (kripto.klws, one connection for every rule's coins + held coins);
REST klines (1.5 s client) only for the first history per coin and for a coin whose feed bar is late or has a hole (rest_fallbacks in the heartbeat).
Variations (LADV 2026-12-29): ladder_near@bn (k 20), ladder_slow@bn (240 min), ladder_target@bn (resting take-profit), own books only.
Books shadow:/small:ladder40@bn (RULES: top 40, <= 5 new fills a minute in volume-rank order) exist while config ladder40@bn is not retired.
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import time
from collections import deque
from pathlib import Path

import numpy as np

from . import paper as P
from . import venue_bn as V

ENTRY = "ladder@bn"
# SIZE 0.05 -> 0.029 (2026-11-23 E2d, rule fixed before the run): -50% on every fill of the largest historical same-minute batch (17) must stay above the 25% kill.
# SLOTS does NOT bound that batch (checked 2026-12-01 before a mistaken re-sizing to .25/(.5*5) = 10 %): the slot test runs once per minute, then EVERY bid hit
# in that minute fills, as resting orders would on the exchange (they cannot be cancelled inside the minute). So the batch can reach the whole quoted universe.
K, THROUGH, HOLD_MIN, SIZE, SLOTS, TOPN = 30.0, 30e-4, 60, 0.029, 5, 20
MAKER_FEE_BN = 0.0002
# SLT2P (insilico 2026-12-01, research/is3/slt2p.json, rule written before the run): a book whose SIZE order is below the $5 minimum (equity < $172.4,
# i.e. the $100 twin small:split@bn) would never fill. It orders SMALL_SIZE instead with at most SMALL_CAP NEW fills per minute bar: max open
# 4 + 5 = 9 x 50 % loss x 5 % = 22.5 % < the 25 % kill even standalone (E2d bound). Twin SR 1.39 -> 1.71 (2025-26), P(kill 1y) .23 -> .17.
# Live detail (found by the test): 5 % of $100 = $5.00 rounds DOWN below the $5 minimum on most steps, so a small-mode order is the larger of 5 % and the
# symbol minimum, rounded UP to the step, and skipped above SMALL_MAX of equity (9 x .5 x 5.5 % = 24.75 % < 25 %): the sleeve pauses below ~$91.
# LE3 (insilico 12-04, research/is3/le3_a.json): at LE2's observed -55.8 %/fill, 9 open x 5.5 % = 27.6 % > 25 %: SMALL_CAP 5 -> 4 (max open 8 -> 24.6 %);
# twin SR 2.66 / 1.70 vs 2.64 / 1.71 (explore 2023H2-24 / confirm), P(kill 1y) .171 vs .168: no measurable cost.
SMALL_SIZE, SMALL_CAP, SMALL_MAX, MIN_ORDER = 0.05, 4, 0.055, 5.0
WIN, MINP = 1440, 720
MIN_MS = 60_000
UNI_FILE = P.ROOT / "state" / "ladder_universe.json"
UNI_HIST = P.ROOT / "state" / "ladder_universe_hist.jsonl"
# LT40S (research 2026-12-02, spec research/is3/lt40s_spec.json): a second ladder rule as its own forward shadow book. Same quote/fill/exit rule;
# universe = volume ranks 1-40 and at most `cap` new fills per minute bar taken in volume-rank order (LT40's form d / LT40O), counted on the
# minute's hits as research's groupby(time).head(cap) does (a hit skipped for the minimum order still uses a place). No main-book money.
# LE2 (insilico 12-04, research/is3/le2_*.json): E2d's -50 %/fill was breached on 2025-10-10 (mean mark low of open fills -56 %); uncapped, a full
# book (19 open) at that loss = 30.7 % of equity at 2.9 % > the 25 % kill. ladder@bn now also takes at most 5 new fills a minute in volume-rank order
# (max open 9 -> 14.6 % at the observed loss, 26 % if every open fill went to zero); backtest SR 2.36 / 2.02 vs 2.26 / 2.08 uncapped.
# LE3 b (insilico 12-04, research/is3/le3_b.json; rule = LE2 c's 1.5x headroom, written before the run, applied by the NEXT research session 12-05):
# ladder@bn per-order size .029 -> .033 under cap 5 (max open 9 x -55.8 % x 3.3 % = 16.6 % < 25 % kill; backtest SR 2.36/2.02, 7.5/10.9 %/yr = the old
# uncapped live return at about half its stress). ladder40@bn keeps its frozen LT40S size .029 (top-40 observed loss -57.7 %: limit 3.2 %).
# LFL form C (research 12-05, research/is3/lfl.json, prereg in research/studies/lfl.py; built 2026-12-22 after the 12-07..12-22 login outage):
# ladder@bn sizes each fill by its index = open ladder positions at entry + 1 (rank order within a minute): fills 1-2 at .054, 3-9 at .027.
# sum .297 = 9 x .033, so the full-book stress is unchanged (9 open x -55.8 % = 16.6 % < 25 % kill); explore/confirm 8.8/18.3 vs 7.3/11.2 %/yr.
# Normal vs small mode is judged on the SMALLEST scheduled size. "size" stays the flat equivalent (docs, research replays before 12-22).
LFL_SCHED = (0.054, 0.054) + (0.027,) * 7
RULES = {ENTRY: {"topn": 20, "cap": 5, "size": 0.033, "sched": LFL_SCHED}, "ladder40@bn": {"topn": 40, "cap": 5, "size": SIZE},
         # LADV (2026-12-29, owner: several ladder variations; research/studies/ladv.py): each changes ONE lever of ladder@bn, own paper books only.
         # Optional keys: k (bid depth in sigma), hold (minutes), tp (resting take-profit at entry x (1 + tp x bid depth), filled when a later
         # 1-min CLOSE is > TP_THROUGH above it, maker fee; else the timer). Size .029 flat: LT40E's E2d bound passes for every one of these cells.
         "ladder_near@bn": {"topn": 20, "cap": 5, "size": SIZE, "k": 20.0},
         "ladder_slow@bn": {"topn": 20, "cap": 5, "size": SIZE, "hold": 240},
         "ladder_target@bn": {"topn": 20, "cap": 5, "size": SIZE, "tp": 0.5}}
TP_THROUGH = 3e-4


def rule_size(rule: str, idx: int) -> float:
    """Per-order size fraction of the idx-th open ladder position (0-based) under `rule`."""
    r = RULES[rule]
    sch = r.get("sched")
    return r["size"] if not sch else sch[min(idx, len(sch) - 1)]


def rule_k(rule: str) -> float:
    return RULES[rule].get("k", K)


def rule_hold(rule: str) -> int:
    return RULES[rule].get("hold", HOLD_MIN)


def bid_reason(k: float, o: int, target: float | None = None) -> str:
    """Fill reason of an entry; the LAST token is always the fill minute. 'ladder bid ...' is the k = K family (its coin lock reads that prefix);
    another depth has its own prefix, so one rule's fills never lock another depth's quotes. target = the take-profit price (restart-safe)."""
    return (f"ladder bid " if k == K else f"ladder k{k:g} bid ") + (f"tp={target!r} " if target else "") + str(o)


def rule_min_size(rule: str) -> float:
    r = RULES[rule]
    return min(r["sched"]) if r.get("sched") else r["size"]
TOPN_MAX = max(r["topn"] for r in RULES.values())
FEED_WAIT_S = 3.0            # wait at most this long for late websocket closed bars before REST fallback (the step starts 3 s after the minute)
FEED_STALE_S = 120           # websocket silent this long -> REST only, and only for ladder@bn's top 20 + held coins (keeps its minute on time)
DELISTED_BAND = 0.15


MAIN = "main_bn"
COMBO_RULE: dict[str, str] = {}      # combo book -> the ladder rule it carries (risk.combo_books[...]["ladder"]), filled by books()


def books(risk: dict, cfg: dict | None = None) -> dict[str, tuple[float | None, float]]:
    """book -> (cash to create it with, or None for a main book the hourly engine owns; sleeve fraction of its equity).
    The own books trade at fraction 1. When ladder@bn is incubation/active with alloc > 0 it is also an overlay sleeve of
    main_bn and small:main_bn (same account and ledger; the `sleeve` table keeps the hourly rebalance off its positions):
    orders of SIZE x alloc x the main book's whole equity (design.md 2026-11-27: the ladder is flat ~97% of the time and its
    per-order size is capped by the E2d kill-switch rule, so it shares the account's margin instead of carving out capital)."""
    out = {f"shadow:{ENTRY}": (risk.get("shadow_equity", risk["start_equity"]), 1.0),
           f"small:{ENTRY}": (risk.get("small_equity", 200.0), 1.0)}
    for e in RULES:
        if e != ENTRY and (cfg or {}).get(e, {}).get("status") in ("candidate", "incubation", "active"):
            out[f"shadow:{e}"] = (risk.get("shadow_equity", risk["start_equity"]), 1.0)
            out[f"small:{e}"] = (risk.get("small_equity", 200.0), 1.0)
    sc = (cfg or {}).get(ENTRY, {})
    if sc.get("status") in ("incubation", "active") and sc.get("alloc", 0) > 0:
        out[MAIN] = (None, float(sc["alloc"]))
        if risk.get("small_equity"):
            out[f"small:{MAIN}"] = (None, float(sc["alloc"]))
        for b in risk.get("alloc_books", {}).get(MAIN, {}):   # SVB6 b: the split's Binance book carries the same sleeve (svb_spec.json)
            out[b] = (None, float(sc["alloc"]))
            if risk.get("small_equity"):
                out[f"small:{b}"] = (None, float(sc["alloc"]))
        for b, x in (risk.get("combo_books") or {}).items():  # BEST1: ladder + other books in one account (paper.run_books creates it)
            COMBO_RULE[b] = x.get("ladder", ENTRY)
            m = float(x.get("ladder_mult", 1.0))              # PRO2: order size x m; only for a book whose own kill level covers 9 full orders at the observed worst loss
            out[b] = (None, m)
            if risk.get("small_equity"):
                out[f"small:{b}"] = (None, m)
    return out


def rule_of(book: str) -> str:
    """Which ladder rule a book trades: shadow:/small:ladder40@bn -> ladder40@bn; everything else (own books, sleeves of main books) -> ladder@bn."""
    if book.removeprefix("small:") in COMBO_RULE:
        return COMBO_RULE[book.removeprefix("small:")]
    return next((e for e in RULES if e != ENTRY and book.split(":", 1)[-1] == e), ENTRY)


def sigma(closes) -> float:
    """std (ddof 1) of the last WIN 1-min log returns, NaN with fewer than MINP (as pandas rolling(1440, min_periods=720).std())."""
    c = np.asarray(closes, dtype=float)[-(WIN + 1):]
    if len(c) < MINP + 1:
        return float("nan")
    r = np.diff(np.log(c))
    return float(np.std(r, ddof=1))


def bands(info: dict) -> dict[str, float]:
    out = {}
    for s in info.get("symbols", []):
        if s.get("contractType") != "PERPETUAL" or s.get("quoteAsset") != "USDT":
            continue
        for f in s.get("filters", []):
            if f.get("filterType") == "PERCENT_PRICE":
                out[s["symbol"].removesuffix("USDT")] = 1 - float(f["multiplierDown"])
    return out


def compute_universe() -> dict:
    """Top TOPN coins by 30-day mean daily volume through the last row of bnall (live-tradable perps only); `coins40` = top TOPN_MAX
    in rank order (LT40S). `coins` stays the top 20 (ladder@bn, scripts.ladder_replay read it)."""
    from . import data
    if (data.DATA / ".refreshing_bnall").exists():
        raise RuntimeError("bnall is being refreshed")
    v = data.load_panel("bnall", "1d")["volume"]
    v = v.loc[:, v.iloc[-1].notna() | v.iloc[-2].notna()]
    m = v.iloc[-30:].mean()[v.iloc[-30:].notna().sum() >= 20]
    info = json.loads(V.INFO_CACHE.read_text()) if V.INFO_CACHE.exists() else {"symbols": []}
    trading = {s["symbol"].removesuffix("USDT") for s in info["symbols"]
               if s.get("contractType") == "PERPETUAL" and s.get("quoteAsset") == "USDT" and s.get("status") == "TRADING"}
    m = m[[c for c in m.index if c in trading]] if trading else m
    ranked = list(m.sort_values(ascending=False).index)
    return {"data_end": str(v.index[-1].date()), "coins": ranked[:TOPN], "coins40": ranked[:TOPN_MAX]}


class Ladder:
    def __init__(self, store: P.Store, bn, risk: dict, now_ms=None, cfg: dict | None = None):
        self.store, self.bn, self.risk, self.cfg = store, bn, risk, cfg or {}
        self.now_ms = now_ms or (lambda: int(time.time() * 1000))
        self.bars: dict[str, deque] = {}       # coin -> deque of (open_ms, low, close), closed minutes only
        self.quotes: dict[str, list] = {}      # coin -> [(valid_from_ms, bid)], newest last
        self.coins: list[str] = []            # union of every rule's universe (quotes, bars)
        self.universes: dict[str, list] = {}  # rule -> coins in volume-rank order; a rule missing here uses self.coins
        self.feed = None                      # kripto.klws.KlineFeed (LT40S): closed bars without REST polling
        self.rest_fallbacks = 0
        self.feed_wait_s = 0.0                # main() sets FEED_WAIT_S; tests keep 0 (fake clock)
        self.fallback_last: list[str] = []      # last few "<coin>:<none|late|hole>" (diagnosis)
        self.hit_at: dict[str, int] = {}      # coin -> open ms of its last hit (event lock), depth K
        self.xquotes: dict[float, dict] = {}  # LADV: quotes / last hits of the rules with another bid depth k
        self.xhit_at: dict[float, dict] = {}
        self.filters: dict = {}
        self.band: dict = {}
        self.depth: dict = {}

    # ---- ledger helpers -------------------------------------------------------------------------------------------
    def entries(self, book: str) -> dict[str, tuple[int, float]]:
        """Open ladder positions of `book`: coin -> (fill minute open ms, size), from the `sleeve` table (restart-safe)."""
        return {c: (int(t0), s) for c, s, t0 in self.store.q("select coin, size, t0 from sleeve where book=? and size!=0", book)}

    def migrate(self):
        """Own books opened before the sleeve table existed: their positions are all ladder positions."""
        for b in (f"shadow:{ENTRY}", f"small:{ENTRY}"):
            if self.store.q("select 1 from sleeve where book=?", b):
                continue
            for c, s in self.store.positions(b).items():
                r = self.store.q("select reason from fills where book=? and coin=? and reason like 'ladder bid %' order by ts desc limit 1",
                                 b, c)
                self.store.x("insert or replace into sleeve values(?,?,?,?)", b, c, s, int(r[0][0].split()[-1]) if r else 0)

    def _q(self, k: float) -> dict:
        return self.quotes if k == K else self.xquotes.setdefault(k, {})

    def _h(self, k: float) -> dict:
        return self.hit_at if k == K else self.xhit_at.setdefault(k, {})

    def locked_until(self, coin: str, k: float = K) -> int:
        """The 60-min lock runs from every HIT, filled or not (research: is3_e2 events_late / is3_lrp.replay set `last` on each event,
        before slots and caps). The fills table keeps it across restarts; self.hit_at adds hits no book took (slots full, capped out:
        LT40S 12-02, common for the capped top-40 book)."""
        r = self.store.q("select reason from fills where coin=? and reason like ? order by ts desc limit 1", coin,
                         bid_reason(k, 0)[:-1] + "%")
        t = max(int(r[0][0].split()[-1]) if r else -1, self._h(k).get(coin, -1))
        return t + HOLD_MIN * MIN_MS if t >= 0 else -1

    def _fill(self, book, c, d, px, mid, fee, slip, reason, t0=None):
        """One transaction: cash, position, fill and the sleeve row (t0 = fill minute on entry, None = exit)."""
        with self.store.c:
            self.store.c.execute("update books set cash=cash-?-? where name=?", (d * px, fee, book))
            self.store.c.execute("insert into positions values(?,?,?) on conflict(book,coin) do update set size=size+excluded.size",
                                 (book, c, d))
            self.store.c.execute("insert into fills values(?,?,?,?,?,?,?,?,?)", (P.now_iso(), book, c, d, px, mid, fee, slip, reason))
            if t0 is None:
                self.store.c.execute("delete from sleeve where book=? and coin=?", (book, c))
            else:
                self.store.c.execute("insert or replace into sleeve values(?,?,?,?)", (book, c, d, t0))

    def target(self, book: str, coin: str, t0: int) -> float | None:
        """Take-profit price of an open position, from its entry fill's reason."""
        r = self.store.q("select reason from fills where book=? and coin=? and size>0 order by ts desc limit 1", book, coin)
        w = r[0][0].split() if r else []
        return float(w[-2][3:]) if len(w) > 2 and w[-1] == str(t0) and w[-2].startswith("tp=") else None

    def all_marks(self, books) -> dict[str, float]:
        """Bar closes, plus Binance mark prices when a book holds coins outside the ladder universe (a main book)."""
        m = self.marks()
        if any(c not in m for b in books for c in self.store.positions(b)):
            try:
                m = {**{x["symbol"].removesuffix("USDT"): float(x["markPrice"]) for x in self.bn.premium_index()
                        if x["symbol"].endswith("USDT")}, **m}
            except Exception:
                pass
        return m

    def marks(self) -> dict[str, float]:
        return {c: b[-1][2] for c, b in self.bars.items() if b}

    # ---- market data ------------------------------------------------------------------------------------------------
    def update_bars(self, coin: str, now: int) -> list[tuple]:
        """Fetch closed 1-min bars of `coin` newer than what we hold. Returns the new ones (oldest first)."""
        b = self.bars.get(coin)
        if not b:
            limit = WIN + 2
        else:
            limit = int(min(1500, max(3, (now - b[-1][0]) // MIN_MS + 2)))
            if limit >= 1500:            # long gap: start over rather than leave a hole in sigma
                b, limit = None, WIN + 2
        if b and self.feed is not None:
            exp = now // MIN_MS * MIN_MS - MIN_MS          # open of the last minute that has closed
            fb = self.feed.new_bars(coin, b[-1][0])
            if not fb and b[-1][0] >= exp:
                return []
            if fb and fb[-1][0] >= exp and all(y[0] - x[0] == MIN_MS for x, y in zip([b[-1]] + fb[:-1], fb)):
                b.extend(fb)                               # the feed stores closed (k.x) bars only, contiguous with ours
                return fb
            self.rest_fallbacks += 1                       # late, missing or a hole: REST for this coin this minute
            self.fallback_last = (self.fallback_last + [f"{coin}:{'none' if not fb else 'late' if fb[-1][0] < exp else 'hole'}"])[-6:]
        rows = self.bn.klines(V.sym(coin), "1m", limit=limit)
        new = [(int(r[0]), float(r[3]), float(r[4])) for r in rows if int(r[6]) < now]   # close time passed = closed
        if not b:
            self.bars[coin] = deque(new, maxlen=WIN + 1)
            return []                    # history only: never judge fills on bars seen before any quote existed
        out = [x for x in new if x[0] > b[-1][0]]
        b.extend(out)
        return out

    # ---- one minute -------------------------------------------------------------------------------------------------
    def step(self) -> dict:
        now = self.now_ms()
        out = {"ts": P.now_iso(), "coins": len(self.coins), "quotes": 0, "fills": 0, "exits": 0, "errors": []}
        bk = books(self.risk, self.cfg)
        for b, (cash, _) in bk.items():
            if cash is not None:
                self.store.ensure_book(b, cash)
        bk = {b: frac for b, (_, frac) in bk.items() if self.store.q("select 1 from books where name=?", b)}
        for (b,) in self.store.q("select distinct book from sleeve where size!=0"):
            bk.setdefault(b, 0.0)        # a sleeve left after ladder@bn left the main book: no new fills, exits on schedule
        halted = {n for n, h in self.store.q("select name, halted from books") if h}
        self.quotes = {c: q for c, q in self.quotes.items() if c in self.coins}   # a coin that left the universe has no bid
        ks = [K] + sorted({rule_k(rule_of(b)) for b in bk} - {K})                 # K first: ladder@bn's own fills are booked before any variation's
        self.xquotes = {k: {c: q for c, q in v.items() if c in self.coins} for k, v in self.xquotes.items() if k in ks}
        # 1. exits first (frees slots: the backtest frees a slot whose exit time <= the new fill's minute)
        with P.trade_lock():
            for b in bk:
                for c, (t0, s) in self.entries(b).items():
                    if b in halted or now < t0 + (rule_hold(rule_of(b)) + 1) * MIN_MS:
                        continue
                    try:
                        px, mid, slip = V.simulate_fill(self.bn, c, -s, self.depth)
                    except Exception as e:
                        out["errors"].append(f"exit {c}: {e!r}"[:80])
                        continue
                    self._fill(b, c, -s, px, mid, abs(s) * px * V.TAKER_FEE_BN, slip, "ladder exit")
                    out["exits"] += 1
        # 2. new closed bars, judged against quotes placed before each bar opened
        hits: dict[tuple, list] = {}     # (minute open ms, k) -> [(coin, bid, bid depth)]
        news: dict[str, list] = {}
        held_all = {c for b in bk for c in self.entries(b)}
        base = set(self.universes.get(ENTRY, self.coins))
        feed_dead = self.feed is not None and self.feed.age_s() > FEED_STALE_S
        if self.feed is not None and not feed_dead and self.feed_wait_s > 0:   # 12-02: ~1 coin a minute's closed bar arrives > 3 s after the close
            exp, t_end = now // MIN_MS * MIN_MS - MIN_MS, time.time() + self.feed_wait_s
            while time.time() < t_end and any((self.feed.last_open(c) or 0) < exp for c in self.coins if c in self.bars):
                time.sleep(0.25)
        for c in sorted(set(self.coins) | held_all):
            if feed_dead and c not in base and c not in held_all and c in self.bars:
                continue                  # REST for 40 coins would take the whole minute: the wider book waits (its quotes go stale and drop)
            try:
                new = self.update_bars(c, now)
            except Exception as e:
                out["errors"].append(f"{c}: {e!r}"[:80])
                continue
            if new:
                news[c] = new
            for k in ks:
                for o, lo, _ in new:
                    q = [x for x in self._q(k).get(c, []) if x[0] <= o]
                    if q and lo <= q[-1][1] * (1 - THROUGH) and o > self.locked_until(c, k):
                        hits.setdefault((o, k), []).append((c, q[-1][1], q[-1][2] if len(q[-1]) > 2 else None))
                        self._h(k)[c] = o
                        break                 # one fill per coin per hour: later bars of this batch are inside the lock
        # 2b. resting take-profits (LADV): judged on closed bars after the entry minute, before new entries (frees the slot)
        for b in [x for x in bk if RULES[rule_of(x)].get("tp") and x not in halted]:
            with P.trade_lock():
                for c, (t0, s) in self.entries(b).items():
                    ask = self.target(b, c, t0) if c in news else None
                    if ask and any(o > t0 and cl > ask * (1 + TP_THROUGH) for o, _, cl in news[c]):
                        self._fill(b, c, -s, ask, news[c][-1][2], abs(s) * ask * MAKER_FEE_BN, 0.0, "ladder target")
                        out["exits"] += 1
        m_all = self.all_marks(bk) if hits else {}
        with P.trade_lock():
            for o, k in sorted(hits, key=lambda x: (x[0], x[1] != K, x[1])):
                for b, frac in bk.items():
                    if b in halted or rule_k(rule_of(b)) != k:
                        continue
                    held = self.entries(b)
                    if len(held) >= SLOTS:
                        continue
                    if not all(m_all.get(c, 0) > 0 for c in self.store.positions(b)):
                        out["errors"].append(f"{b}: no mark for a held coin, no ladder fill")
                        continue
                    eq, _ = P.book_equity(self.store, b, m_all)
                    rule = rule_of(b)
                    size, cap = (None, None) if rule_min_size(rule) * frac * eq >= MIN_ORDER else (SMALL_SIZE * frac, SMALL_CAP)
                    uni = self.universes.get(rule, self.coins)
                    rank = {c: i for i, c in enumerate(uni)}
                    mine = [x for x in hits[o, k] if x[0] in rank]
                    rcap = RULES[rule]["cap"]
                    if rcap is not None:      # LT40S: volume-rank order, at most rcap of the minute's hits (research head(cap) on events)
                        mine = sorted(mine, key=lambda x: rank[x[0]])[:rcap]
                    n_new = 0
                    for c, bid, dep in mine:
                        if c in held:
                            continue
                        if cap is not None and n_new >= cap:
                            break                 # SLT2P: arrival order within the minute (hits[o] is filled in coin order, as research's row order)
                        f = self.filters.get(c, {})
                        if cap is None:            # LFL: index = open ladder positions before this fill (held + new this minute)
                            d = V.round_step(rule_size(rule, len(held) + n_new) * frac * eq / bid, f.get("step", 0.0))
                        else:
                            st = f.get("step", 0.0)
                            want = max(size * eq, f.get("min_notional", 5.0)) / bid
                            d = math.ceil(want / st - 1e-9) * st if st > 0 else want
                            if d * bid > SMALL_MAX * frac * eq:
                                continue
                        if d <= 0 or d * bid < f.get("min_notional", 5.0):
                            continue
                        self._fill(b, c, d, bid, self.bars[c][-1][2], d * bid * MAKER_FEE_BN, 0.0,
                                   bid_reason(k, o, bid * (1 + RULES[rule]["tp"] * dep) if RULES[rule].get("tp") and dep else None), t0=o)
                        out["fills"] += 1
                        n_new += 1
        # 3. new quotes from the latest close, valid for minutes opening after now
        for c in self.coins:
            b = self.bars.get(c)
            if not b or b[-1][0] < now - 2 * MIN_MS - 1:      # stale: no quote rather than a quote on old data
                for k in ks:
                    self._q(k).pop(c, None)
                continue
            sg = sigma([x[2] for x in b])
            for k in ks:
                qd = self._q(k)
                if not (sg > 0) or k * sg > self.band.get(c, DELISTED_BAND):
                    qd.pop(c, None)
                    continue
                qd[c] = (qd.get(c, []) + [(now, b[-1][2] * (1 - k * sg), k * sg)])[-3:]
                out["quotes"] += k == K
        self.depth.clear()
        if self.feed is not None:
            out["ws_age_s"] = round(min(self.feed.age_s(), 1e6), 1)
            out["ws_errors"] = len(self.feed.errors)
            out["rest_fallbacks"] = self.rest_fallbacks
            out["fallback_last"] = self.fallback_last
        if out["fills"] or out["exits"]:
            m = self.all_marks(bk)
            for b in bk:
                if all(c in m for c in self.store.positions(b)):
                    eq, gross = P.book_equity(self.store, b, m)
                    self.store.x("insert into equity values(?,?,?,?,?)", out["ts"], b, eq, gross, len(self.store.positions(b)))
        self.store.set_meta("ladder_tick", json.dumps(out))
        return out


def refresh_universe(bn) -> dict:
    """Once a UTC day, in a child process (frees the panel's RAM). Keeps yesterday's list when it cannot run."""
    old = json.loads(UNI_FILE.read_text()) if UNI_FILE.exists() else {}
    today = time.strftime("%Y-%m-%d", time.gmtime())
    if old.get("day") == today and "coins40" in old:
        return old
    V.symbol_filters(bn)                 # refreshes the exchangeInfo cache (daily)
    r = subprocess.run([sys.executable, "-m", "kripto.ladder", "universe"], cwd=P.ROOT, capture_output=True, text=True, timeout=600)
    if r.returncode != 0:
        print(f"{P.now_iso()} universe refresh failed: {r.stderr.strip()[-200:]}", flush=True)
        return old
    return json.loads(UNI_FILE.read_text())


def main():
    from .bn import BN
    if len(sys.argv) > 1 and sys.argv[1] == "universe":
        u = compute_universe()
        u["day"] = time.strftime("%Y-%m-%d", time.gmtime())
        UNI_FILE.parent.mkdir(parents=True, exist_ok=True)
        UNI_FILE.write_text(json.dumps(u))
        with open(UNI_HIST, "a") as fh:      # point-in-time universe per day (12-05: the replay tracker needs the list that was live that day)
            fh.write(json.dumps(u) + "\n")
        print(json.dumps(u))
        return
    bn = BN(min_interval=float(os.environ.get("KRIPTO_LADDER_INTERVAL", "1.5")))
    store = P.Store()
    _, risk = P.load_cfg()
    L = Ladder(store, bn, risk)
    from . import klws
    L.migrate()
    print(f"ladder started: k={K} through={THROUGH * 1e4:.0f}bp hold={HOLD_MIN}m size={ {r: v.get('sched', v['size']) for r, v in RULES.items()} } slots={SLOTS}", flush=True)
    last_note = ""
    while True:
        try:
            cfg, L.risk = P.load_cfg()
            L.cfg = cfg
            st = cfg.get(ENTRY, {}).get("status")
            if st is None:
                time.sleep(60)
                continue
            u = refresh_universe(bn) if st != "retired" else {}
            unis = {e: (u.get("coins40") or u.get("coins", []))[:r["topn"]] for e, r in RULES.items()
                    if e == ENTRY or any(rule_of(b) == e for b in books(L.risk, cfg))}
            L.universes = unis
            L.coins = list(dict.fromkeys(c for v in unis.values() for c in v))   # retired: no quotes, open positions still exit on schedule
            want = sorted(set(L.coins) | {c for (c,) in store.q("select distinct coin from sleeve where size!=0")})
            if want and (L.feed is None or sorted(L.feed.coins) != want):
                if L.feed is not None:
                    L.feed.stop()
                L.feed = klws.KlineFeed(want).start()
                L.feed_wait_s = FEED_WAIT_S
                print(f"{P.now_iso()} kline feed (re)started: {len(want)} coins", flush=True)
            L.filters = V.symbol_filters(bn)
            L.band = bands(json.loads(V.INFO_CACHE.read_text()))
            out = L.step()
            note = f"errors={out['errors']}" if out["errors"] else ""
            if out["fills"] or out["exits"] or note != last_note:
                print(f"{out['ts']} fills={out['fills']} exits={out['exits']} quotes={out['quotes']} {note or 'ok'}", flush=True)
                last_note = note
        except Exception as e:
            print(f"{P.now_iso()} ladder step failed: {e!r}", flush=True)
        t = time.time()
        time.sleep(max(1.0, 60 - t % 60 + 3))      # next run 3 s after the next minute boundary


if __name__ == "__main__":
    main()
