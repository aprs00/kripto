"""DSQ d (insilico 2026-11-28): forward ledger of scheduled Binance perp delistings, frozen rule DSQ_post_announcement_short (research/is3/prereg.json).

record(): reads the cached exchangeInfo (data/bn/live_exchange_info.json, refreshed by the trader once a day; NO request here). Every TRADING USDT perpetual
  whose deliveryDate is set (< year 2100) is added with first_seen = the cache's fetch time (file mtime: the schedule was public then) and S = deliveryDate.
  The hourly Binance step calls it after its trades (never breaks trading).
score(): for records whose S-24h has passed: one 1h-klines and one fundingRate request (public, whitelisted in kripto/bn.py). Frozen rule: short at the close
  of the first full hour after first_seen, cover at the close of the hour ending S-24h; trade only if the trailing-3-d mean funding at entry is in
  [-10, +5) bp/day; P&L = -ret + funding received - 2 x (5 bp fee + backtest.slippage_model's cost at the trailing 7-d $ volume). Untraded records keep their
  numbers too (the other buckets are the comparison). DQV2 12-01: + one 1m-klines request per event for the step-entry rule the books trade
  (step_* to S-24h, h6_* = the 6-h variant), report only. Ledger: research/delist_ledger.json (committed; the retro runs --score and quotes it).
usage: python -m scripts.delist_ledger [--score] [--books]
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
INFO = ROOT / "data" / "bn" / "live_exchange_info.json"
LEDGER = ROOT / "research" / "delist_ledger.json"
FAR = 4_000_000_000_000          # Binance uses 4133404800000 (2100-12-25) for 'no delivery'
H = 3_600_000
FEE = 5e-4
BUCKET = (-10.0, 5.0)            # bp/day, trailing-3-d mean funding at entry
START_MS = 1_795_909_200_000     # 2026-11-28 23:40 UTC, the ledger's first record() (DSR b: a settlement after this that was never seen TRADING = missed)


def cost(dv: float) -> float:
    """backtest.slippage_model for one daily $ volume, as a fraction."""
    return float(np.clip(3 * np.sqrt(50e6 / max(dv, 1e4)), 1.5, 25.0) / 1e4)


def load(path: Path = LEDGER) -> dict:
    return json.loads(path.read_text()) if path.exists() else {"rule": "DSQ_post_announcement_short", "events": {}}


def record(info_path: Path = INFO, path: Path = LEDGER) -> list[str]:
    """Add newly scheduled delistings. Returns the symbols added."""
    if not info_path.exists():
        return []
    info = json.loads(info_path.read_text())
    seen_ms = int(os.path.getmtime(info_path) * 1000)
    led, new = load(path), []
    missed = led.setdefault("missed", {})
    n_missed = len(missed)
    for x in info.get("symbols", []):
        if x.get("contractType") != "PERPETUAL" or x.get("quoteAsset") != "USDT":
            continue
        dd = int(x.get("deliveryDate") or FAR)
        if dd >= FAR:
            continue
        key = f"{x['symbol']}:{dd}"
        if x.get("status") != "TRADING":
            # DSR b (insilico 11-29): a perp that settles after the ledger started but was never recorded while TRADING proves the
            # deliveryDate was not visible ahead (or the cache missed it): the ledger is blind to that event; logged, never traded
            if dd > led.get("start_ms", START_MS) and key not in led["events"] and key not in missed:
                missed[key] = {"symbol": x["symbol"], "S": str(pd.Timestamp(dd, unit="ms", tz="UTC")), "status": x.get("status"),
                               "noticed": str(pd.Timestamp(seen_ms, unit="ms", tz="UTC"))}
            continue
        if key not in led["events"]:
            ob = int(x.get("onboardDate") or 0)
            led["events"][key] = {"symbol": x["symbol"], "S_ms": dd, "S": str(pd.Timestamp(dd, unit="ms", tz="UTC")),
                                  "first_seen_ms": seen_ms, "first_seen": str(pd.Timestamp(seen_ms, unit="ms", tz="UTC")), "scored": False,
                                  # DSY 11-28: report young (listed < 200 d before S) vs seasoned separately; DQY 11-30: the look judges SEASONED traded events only (>= 30, DQP c)
                                  "onboard_ms": ob, "young": bool(ob and dd - ob < 200 * 24 * H)}
            new.append(x["symbol"])
    if new or len(missed) != n_missed:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(led, indent=1) + "\n")
    return new


LISTINGS = ROOT / "research" / "listing_ledger.json"


def record_listings(info_path: Path = INFO, path: Path = LISTINGS) -> list[str]:
    """LBH c (insilico 11-29): first sight of every NEW USDT perpetual in the cached exchangeInfo (no request), to measure how far ahead of its
    onboardDate a Binance listing is visible (lead_h = onboardDate - first_seen; resolution = the cache's daily refresh). The first call stores the
    symbols already listed as a baseline (never recorded); PENDING_TRADING symbols are recorded even then. Returns the symbols added."""
    if not info_path.exists():
        return []
    info = json.loads(info_path.read_text())
    seen_ms = int(os.path.getmtime(info_path) * 1000)
    perps = [x for x in info.get("symbols", []) if x.get("contractType") == "PERPETUAL" and x.get("quoteAsset") == "USDT"]
    led = json.loads(path.read_text()) if path.exists() else None
    if led is None:
        # a PENDING_TRADING perp whose onboardDate has passed is a stale/cancelled listing (GAIBUSDT, onboard 2025-11-20): baseline, not a lead
        upcoming = lambda x: x.get("status") == "PENDING_TRADING" and int(x.get("onboardDate") or 0) > seen_ms
        led = {"baseline_ms": seen_ms, "baseline": sorted(x["symbol"] for x in perps if not upcoming(x)), "listings": {}}
    known = set(led["baseline"]) | set(led["listings"])
    new = []
    for x in perps:
        if x["symbol"] in known:
            continue
        ob = int(x.get("onboardDate") or 0)
        led["listings"][x["symbol"]] = {"first_seen": str(pd.Timestamp(seen_ms, unit="ms", tz="UTC")), "first_seen_ms": seen_ms, "status": x.get("status"),
                                        "onboard": str(pd.Timestamp(ob, unit="ms", tz="UTC")) if ob else None,
                                        "lead_h": round((ob - seen_ms) / H, 1) if ob else None}
        new.append(x["symbol"])
    if new or not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(led, indent=1) + "\n")
    return new


def listings_table(path: Path = LISTINGS) -> str:
    if not path.exists():
        return "listing ledger: not started"
    L = list(json.loads(path.read_text())["listings"].values())
    lead = [x["lead_h"] for x in L if x["lead_h"] is not None]
    head = f"listing ledger: {len(L)} new perps seen"
    if lead:
        head += f"; lead to onboardDate median {np.median(lead):+.0f} h, seen ahead (lead > 0) {sum(v > 0 for v in lead)}/{len(lead)}"
    return head


def score_event(ev: dict, klines: list[list], funding: list[dict]) -> dict:
    """Frozen rule on one event. klines = fapi 1h rows [open_ms, o, h, l, c, v, close_ms, quote_vol, ...]; funding = [{fundingTime, fundingRate}]."""
    k = pd.DataFrame([(int(r[0]), float(r[4]), float(r[7])) for r in klines], columns=["open", "c", "qv"]).set_index("open")
    entry_open = -(-ev["first_seen_ms"] // H) * H            # first full hour after first_seen
    exit_open = ev["S_ms"] - 25 * H                           # the hour ending S-24h
    if entry_open not in k.index or exit_open not in k.index or exit_open <= entry_open:
        return {"status": "no_bars", "entry_open_ms": entry_open, "exit_open_ms": exit_open}
    a_ms, b_ms = entry_open + H, exit_open + H                # close times
    pa, pb = k.at[entry_open, "c"], k.at[exit_open, "c"]
    f = pd.Series({int(x["fundingTime"]): float(x["fundingRate"]) for x in funding}, dtype=float)
    fund = float(f[(f.index > a_ms) & (f.index <= b_ms)].sum())
    pre = float(f[(f.index > a_ms - 72 * H) & (f.index <= a_ms)].sum() / 3 * 1e4)
    dv = float(k.loc[(k.index >= entry_open - 167 * H) & (k.index <= entry_open), "qv"].sum() / 7)
    c = FEE + cost(dv)
    pnl = -(pb / pa - 1) + fund - 2 * c
    # DQB2 c 12-01 (report only, never the clause): taker buy/sell ratio over the 24 h ending at the entry close (bars opening entry-23h..entry), fapi row
    # [5] volume, [9] taker-buy base volume. Seen on both samples: ratio > TAKER_HOT (the study's top tercile) held all 3 squeezes, confirm mean -1.3 % vs +19.9 %.
    tk = [(float(r[5]), float(r[9])) for r in klines if len(r) > 9 and entry_open - 23 * H <= int(r[0]) <= entry_open]
    v, tb = sum(x[0] for x in tk), sum(x[1] for x in tk)
    taker = round(tb / (v - tb), 3) if tk and v - tb > 0 else None
    return {"taker24": taker, "taker_hot": (taker > TAKER_HOT) if taker is not None else None, "status": "scored", "entry": str(pd.Timestamp(a_ms, unit="ms", tz="UTC")), "exit": str(pd.Timestamp(b_ms, unit="ms", tz="UTC")),
            "ret": round(pb / pa - 1, 5), "funding": round(fund, 5), "pre_bp_day": round(pre, 2), "cost": round(c, 5),
            "traded": bool(BUCKET[0] <= pre < BUCKET[1]), "pnl": round(pnl, 5)}


MIN = 60_000


def score_event_step(ev: dict, klines_1m: list[list], klines_1h: list[list], funding: list[dict], hold_h: float = 6.0) -> dict:
    """DQV2 (insilico 12-01), REPORT ONLY (the frozen clause stays on score_event's hourly rule): the rule the books trade since DQT 12-01.
    Entry t = first_seen + 5 min floored to the minute (the hourly step that first sees the deliveryDate fills ~5 min after its exchangeInfo
    refresh; is3_dqsc's H1STEP fill), price = close of the 1-min bar ENDING at t (fapi 1m row with open t - 1 min).
    step_*: exit at the close of the hour ending S-24h (delist_short@bn); h6_*: exit at the 1-min close at t + hold_h (delist_short6@bn),
    only if t + hold_h <= S-24h (else 'short_window', as in DQSC). Bucket from funding in (t - 72 h, t] (the live rule's last bar closed
    at or before first sight); funding received in (t, exit]; cost = score_event's (trailing 7-d $ volume of the hourly bars before entry)."""
    m = {int(r[0]) + MIN: float(r[4]) for r in klines_1m}                       # close time -> close
    k = {int(r[0]): (float(r[4]), float(r[7])) for r in klines_1h}
    t = (ev["first_seen_ms"] + 5 * MIN) // MIN * MIN
    if t not in m:
        return {"step_status": "no_minutes"}
    pa = m[t]
    f = pd.Series({int(x["fundingTime"]): float(x["fundingRate"]) for x in funding}, dtype=float)
    fsum = lambda a, b: float(f[(f.index > a) & (f.index <= b)].sum()) if len(f) else 0.0
    pre = fsum(t - 72 * H, t) / 3 * 1e4
    h0 = t // H * H                                                               # the hour bar containing the fill
    dv = sum(v[1] for o, v in k.items() if h0 - 168 * H <= o < h0) / 7
    c = FEE + cost(dv)
    out = {"step_status": "scored", "step_entry": str(pd.Timestamp(t, unit="ms", tz="UTC")), "step_pre_bp_day": round(pre, 2),
           "step_traded": bool(BUCKET[0] <= pre < BUCKET[1]), "step_cost": round(c, 5)}
    exit_open = ev["S_ms"] - 25 * H
    if exit_open in k and exit_open + H > t:
        pb, fu = k[exit_open][0], fsum(t, exit_open + H)
        out |= {"step_ret": round(pb / pa - 1, 5), "step_funding": round(fu, 5), "step_pnl": round(-(pb / pa - 1) + fu - 2 * c, 5)}
    else:
        out["step_status"] = "no_exit_bar"
    t6 = t + int(hold_h * H)
    if t6 > ev["S_ms"] - 24 * H:
        out["h6_status"] = "short_window"
    elif t6 not in m:
        out["h6_status"] = "no_minutes"
    else:
        pb, fu = m[t6], fsum(t, t6)
        out |= {"h6_status": "scored", "h6_exit": str(pd.Timestamp(t6, unit="ms", tz="UTC")), "h6_ret": round(pb / pa - 1, 5),
                "h6_funding": round(fu, 5), "h6_pnl": round(-(pb / pa - 1) + fu - 2 * c, 5)}
    return out


FEE_HL = 4.5e-4
TAKER_HOT = 1.68   # DQB2 c: top tercile of taker buy/sell 24 h before the notice entry (91 events 2024-26, research/is3/dqb2_c.json), frozen 12-01


def hl_coin(symbol: str) -> str:
    """Binance USDT perp -> Hyperliquid coin name (1000PEPEUSDT -> kPEPE, the inverse of kripto.data's k-prefix rule)."""
    b = symbol.removesuffix("USDT")
    return "k" + b[4:] if b.startswith("1000") else b


def score_event_hl(ev: dict, candles: list[dict], funding: list[dict]) -> dict:
    """DQH (insilico 11-29), REPORT ONLY (the frozen clause is judged on Binance): the same entry/exit hours as score_event on HL 1h candles
    ({t: open ms, c, v} as /info candleSnapshot returns them) and HL hourly funding ({time, fundingRate}; a short receives +rate);
    cost 2 x (4.5 bp + slippage_model at HL trailing 7-d $ volume). Same 'traded' bucket as the Binance score (decided on Binance funding)."""
    if not candles:
        return {"hl_status": "no_hl"}
    k = pd.DataFrame([(int(x["t"]), float(x["c"]), float(x["v"]) * float(x["c"])) for x in candles], columns=["open", "c", "qv"]).set_index("open")
    entry_open = -(-ev["first_seen_ms"] // H) * H
    exit_open = ev["S_ms"] - 25 * H
    if entry_open not in k.index or exit_open not in k.index or exit_open <= entry_open:
        return {"hl_status": "no_bars"}
    a_ms, b_ms = entry_open + H, exit_open + H
    pa, pb = k.at[entry_open, "c"], k.at[exit_open, "c"]
    f = pd.Series({int(x["time"]): float(x["fundingRate"]) for x in funding}, dtype=float)
    fund = float(f[(f.index > a_ms) & (f.index <= b_ms)].sum()) if len(f) else 0.0
    dv = float(k.loc[(k.index >= entry_open - 167 * H) & (k.index <= entry_open), "qv"].sum() / 7)
    c = FEE_HL + cost(dv)
    return {"hl_status": "scored", "hl_ret": round(pb / pa - 1, 5), "hl_funding": round(fund, 5), "hl_cost": round(c, 5),
            "hl_pnl": round(-(pb / pa - 1) + fund - 2 * c, 5)}


def score(path: Path = LEDGER, now_ms: int | None = None, bn=None, hl=None) -> int:
    led = load(path)
    now_ms = now_ms or int(pd.Timestamp.now("UTC").timestamp() * 1000)
    todo = [e for e in led["events"].values() if not e.get("scored") and now_ms > e["S_ms"] - 24 * H + H]
    if not todo:
        return 0
    if bn is None:
        from kripto.bn import BN
        bn = BN(min_interval=1.5)
    for e in todo:
        start = -(-e["first_seen_ms"] // H) * H - 169 * H     # DQV2: one hour more, so the step-entry cost window (168 bars before the fill hour) is complete
        kl = bn.klines(e["symbol"], "1h", start, limit=1500)
        fr = bn.funding_rate(e["symbol"], start - 72 * H, e["S_ms"])
        e.update(score_event(e, kl, fr))
        e["scored"] = e["status"] == "scored"
        try:   # DQV2: step-entry and 6-h variants on 1-min klines (report only; never blocks the hourly score). 400 rows = t-1 min .. t+6 h 39 min
            t = (e["first_seen_ms"] + 5 * MIN) // MIN * MIN
            e.update(score_event_step(e, bn.klines(e["symbol"], "1m", t - MIN, limit=400), kl, fr))
        except Exception as ex:
            e["step_status"] = f"error: {ex!r}"[:120]
        try:   # DQH: the same event on HL prices when the coin trades there (report only; a failure never blocks the Binance score)
            if hl is None:
                from kripto.hl import HL
                hl = HL(min_interval=3.0)
            coin = hl_coin(e["symbol"])
            e.update(score_event_hl(e, hl.candles(coin, "1h", start, e["S_ms"]), hl.funding_history(coin, start, e["S_ms"])))
        except Exception as ex:
            e["hl_status"] = f"error: {ex!r}"[:120]
    path.write_text(json.dumps(led, indent=1) + "\n")
    return len(todo)


DB = ROOT / "state" / "paper.db"
BOOKS = ("shadow:delist_short@bn", "small:delist_short@bn", "shadow:delist_short6@bn", "small:delist_short6@bn")
MAX_LAG_MIN, MAX_HOLD6_H, MAX_GAP = 30, 8, 0.03   # DQRB 12-01, written before any live event: DQLAT fill ~10 min; DQXP tails after 8 h; gap = fill/latency fault
COVER_TOL_H = 0.5      # DLG 12-22: the gap is judged only when the book covered within 30 min of the rule's exit (S-24h / entry + 6 h); the books trade a
                       # 4-h grid until 2026-12-29, hourly steps since (event_step) (S-24h book covers at the last step before S-24h, ~-0.9 h; 6-h book at +8 h), so other gaps include 1-2 h of a delisting coin's drift: judged at 3x MAX_GAP (first 3 events: 2-5 pts)
STEP_LAG_H = 10 / 60   # 12-22: the hourly step fills at ~:09; a cover on the 8-h mark lands seconds past it (GUA 8.0003 h), not a tail


def book_vs_replica(db: Path = DB, path: Path = LEDGER, books=BOOKS) -> list[dict]:
    """DQRB (insilico 12-01): each scored ledger event as the delisting books really traded it, from their own fills, beside the ledger's replica
    (step_pnl for delist_short, h6_pnl for delist_short6). ret = (sum of -size*px over the coin's fills - fees + funding received) / short notional opened,
    window first_seen - 5 min .. cover (S-24h + 2 h, or first_seen + 12 h for the 6-h book); only judged when the position is flat at the window's end.
    faults: replica traded but the book did not; first fill > MAX_LAG_MIN after first_seen; 6-h cover > MAX_HOLD6_H after the first fill; |ret - replica| > MAX_GAP
    when the cover was within COVER_TOL_H of the rule's exit (DLG 12-22: otherwise the gap includes the 4-h grid's timing: gap_note, judged at 3 x MAX_GAP)."""
    import sqlite3
    if not db.exists():
        return []
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    created = dict(con.execute("select name, created from books").fetchall())
    iso = lambda ms: pd.Timestamp(ms, unit="ms", tz="UTC").strftime("%Y-%m-%dT%H:%M:%SZ")
    out = []
    for e in load(path)["events"].values():
        if e.get("step_status") not in ("scored", "no_exit_bar"):
            continue
        coin = e["symbol"].removesuffix("USDT")
        for b in books:
            if b not in created or pd.Timestamp(created[b]) > pd.Timestamp(e["first_seen_ms"], unit="ms", tz="UTC"):
                continue
            six = "delist_short6" in b
            rep = e.get("h6_pnl") if six else e.get("step_pnl")
            a = e["first_seen_ms"] - 5 * MIN
            z = (e["first_seen_ms"] + 12 * H) if six else (e["S_ms"] - 22 * H)
            fl = con.execute("select ts, size, px, fee from fills where book=? and coin=? and ts>=? and ts<=? order by ts", (b, coin, iso(a), iso(z))).fetchall()
            r = {"book": b, "symbol": e["symbol"], "replica": rep, "faults": []}
            if not fl:
                if rep is not None and (e.get("step_traded") if not six else e.get("h6_status") == "scored" and e.get("step_traded")):
                    r["faults"].append("replica traded, book has no fill")
                out.append(r | {"status": "no_fills"})
                continue
            ts = [pd.Timestamp(x[0]) for x in fl]
            pos = sum(x[1] for x in fl)
            fund = sum(x[0] for x in con.execute("select amount from funding where book=? and coin=? and ts>=? and ts<=?", (b, coin, iso(a), iso(z))).fetchall())
            notional = sum(-x[1] * x[2] for x in fl if x[1] < 0)
            lag = (ts[0] - pd.Timestamp(e["first_seen_ms"], unit="ms", tz="UTC")).total_seconds() / 60
            r |= {"entry_lag_min": round(lag, 1), "fills": len(fl)}
            if lag > MAX_LAG_MIN:
                r["faults"].append(f"entry {lag:.0f} min after first sight (> {MAX_LAG_MIN})")
            if abs(pos * fl[-1][2]) > 0.5:                     # still short (> $0.50): judged once covered
                out.append(r | {"status": "open"})
                continue
            hold = (ts[-1] - ts[0]).total_seconds() / 3600
            ret = (sum(-x[1] * x[2] for x in fl) - sum(x[3] for x in fl) + fund) / notional if notional > 0 else None
            r |= {"status": "closed", "hold_h": round(hold, 2), "ret": None if ret is None else round(ret, 5)}
            if six and hold > MAX_HOLD6_H + STEP_LAG_H:
                r["faults"].append(f"6-h cover {hold:.1f} h after entry (> {MAX_HOLD6_H})")
            # 12-22 review: the books re-weight a short back to target after the price falls (GUA: more shorted at -52 %), the replica
            # holds the first entry. Return on all notional opened is then not the replica's quantity: judge the first tranche (first
            # fill's price -> the final cover's price, both fills' fees) and report the blended number beside it.
            opens = [x for x in fl if x[1] < 0]
            r["topups"] = len(opens) - 1
            ret1 = ret
            if r["topups"] > 0 and fl[-1][1] > 0:
                q, p0, p1 = -opens[0][1], opens[0][2], fl[-1][2]
                ret1 = (q * (p0 - p1) - opens[0][3] - fl[-1][3] * q / fl[-1][1]) / (q * p0)
                r["ret_first"] = round(ret1, 5)
            rule_exit = (pd.Timestamp(e["h6_exit"]) if six and e.get("h6_exit") else
                         pd.Timestamp(e["first_seen_ms"] + 6 * H, unit="ms", tz="UTC") if six else pd.Timestamp(e["S_ms"] - 24 * H, unit="ms", tz="UTC"))
            r["cover_vs_rule_h"] = round((ts[-1] - rule_exit).total_seconds() / 3600, 2)
            if ret1 is not None and rep is not None:
                r["gap"] = round(ret1 - rep, 5)
                timing = abs(r["cover_vs_rule_h"]) > COVER_TOL_H
                if timing:
                    r["gap_note"] = f"timing: cover {r['cover_vs_rule_h']:+.1f} h off the rule's exit, judged at {3 * MAX_GAP:.0%}"
                if abs(r["gap"]) > (3 * MAX_GAP if timing else MAX_GAP):
                    r["faults"].append(f"book {ret1:+.1%} vs replica {rep:+.1%}")
            out.append(r)
    return out


def table(path: Path = LEDGER) -> str:
    ev = [e for e in load(path)["events"].values()]
    sc = [e for e in ev if e.get("status") == "scored"]
    tr = [e["pnl"] for e in sc if e["traded"]]
    head = f"delist ledger: {len(ev)} scheduled, {len(sc)} scored, {len(tr)} traded"
    miss = load(path).get("missed", {})
    if miss:   # DSR b: settlements the ledger never saw while TRADING (deliveryDate not visible ahead): the pipeline is blind to them
        head += f"; MISSED {len(miss)} (never seen TRADING with a deliveryDate: {', '.join(sorted(m['symbol'] for m in miss.values())[:5])})"
    hl = [e["hl_pnl"] for e in sc if e["traded"] and e.get("hl_status") == "scored"]
    if hl:   # DQH: report only, never the clause
        head += f"; HL (report only) n {len(hl)} median {np.median(hl) * 100:+.1f} %"
    hot = [e for e in sc if e["traded"] and e.get("taker_hot") is not None]
    if hot:   # DQB2 c: report only; forward test of 'taker buying into the notice = squeeze risk' (frozen TAKER_HOT, seen data -> not a rule)
        h1 = [e["pnl"] for e in hot if e["taker_hot"]]; h0 = [e["pnl"] for e in hot if not e["taker_hot"]]
        head += f"; taker-hot (report only) n {len(h1)} median {np.median(h1) * 100:+.1f} % vs rest n {len(h0)} " + (f"median {np.median(h0) * 100:+.1f} %" if h0 else "-") if h1 else ""
    for lab, pre in (("step S-24h", "step"), ("step 6h", "h6")):   # DQV2: the rules the books trade (report only; live fills vs these = fill/latency gap)
        x = [e[f"{pre}_pnl"] for e in sc if e.get("step_traded") and e.get(f"{pre}_pnl") is not None]
        if x:
            head += f"; {lab} (report only) n {len(x)} mean {np.mean(x) * 100:+.1f} % median {np.median(x) * 100:+.1f} %"
    if tr:
        head += f"; traded mean {np.mean(tr) * 100:+.1f} %, median {np.median(tr) * 100:+.1f} %, hit {np.mean(np.array(tr) > 0):.2f}"
        for lab, yg in (("young", True), ("seasoned", False)):
            x = [e["pnl"] for e in sc if e["traded"] and bool(e.get("young")) == yg]
            if x:
                head += f"; {lab} n {len(x)} median {np.median(x) * 100:+.1f} %"
    return head


if __name__ == "__main__":
    added = record()
    if "--score" in sys.argv:
        score()
    if "--books" in sys.argv:   # DQRB: each delisting book's own fills vs the ledger replica
        for r in book_vs_replica():
            print(r)
    if added:
        print("new scheduled delistings:", ", ".join(added))
    record_listings()
    print(table())
    print(listings_table())
    from scripts.hl_meta_changes import table as hl_meta_table   # HLM 11-30: HL delisting-precursor watch (flag changes, last 7 d)
    print(hl_meta_table())
