"""DSQ d (insilico 2026-11-28): forward ledger of scheduled Binance perp delistings, frozen rule DSQ_post_announcement_short (research/is3/prereg.json).

record(): reads the cached exchangeInfo (data/bn/live_exchange_info.json, refreshed by the trader once a day; NO request here). Every TRADING USDT perpetual
  whose deliveryDate is set (< year 2100) is added with first_seen = the cache's fetch time (file mtime: the schedule was public then) and S = deliveryDate.
  The hourly Binance step calls it after its trades (never breaks trading).
score(): for records whose S-24h has passed: one 1h-klines and one fundingRate request (public, whitelisted in kripto/bn.py). Frozen rule: short at the close
  of the first full hour after first_seen, cover at the close of the hour ending S-24h; trade only if the trailing-3-d mean funding at entry is in
  [-10, +5) bp/day; P&L = -ret + funding received - 2 x (5 bp fee + backtest.slippage_model's cost at the trailing 7-d $ volume). Untraded records keep their
  numbers too (the other buckets are the comparison). Ledger: research/delist_ledger.json (committed; the retro runs --score and quotes it).
usage: python -m scripts.delist_ledger [--score]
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
                                  # DSY 11-28: report young (listed < 200 d before S) vs seasoned separately at the 20-event look
                                  "onboard_ms": ob, "young": bool(ob and dd - ob < 200 * 24 * H)}
            new.append(x["symbol"])
    if new or len(missed) != n_missed:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(led, indent=1) + "\n")
    return new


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
    return {"status": "scored", "entry": str(pd.Timestamp(a_ms, unit="ms", tz="UTC")), "exit": str(pd.Timestamp(b_ms, unit="ms", tz="UTC")),
            "ret": round(pb / pa - 1, 5), "funding": round(fund, 5), "pre_bp_day": round(pre, 2), "cost": round(c, 5),
            "traded": bool(BUCKET[0] <= pre < BUCKET[1]), "pnl": round(pnl, 5)}


def score(path: Path = LEDGER, now_ms: int | None = None, bn=None) -> int:
    led = load(path)
    now_ms = now_ms or int(pd.Timestamp.now("UTC").timestamp() * 1000)
    todo = [e for e in led["events"].values() if not e.get("scored") and now_ms > e["S_ms"] - 24 * H + H]
    if not todo:
        return 0
    if bn is None:
        from kripto.bn import BN
        bn = BN(min_interval=1.5)
    for e in todo:
        start = -(-e["first_seen_ms"] // H) * H - 168 * H
        kl = bn.klines(e["symbol"], "1h", start, limit=1500)
        fr = bn.funding_rate(e["symbol"], start - 72 * H, e["S_ms"])
        e.update(score_event(e, kl, fr))
        e["scored"] = e["status"] == "scored"
    path.write_text(json.dumps(led, indent=1) + "\n")
    return len(todo)


def table(path: Path = LEDGER) -> str:
    ev = [e for e in load(path)["events"].values()]
    sc = [e for e in ev if e.get("status") == "scored"]
    tr = [e["pnl"] for e in sc if e["traded"]]
    head = f"delist ledger: {len(ev)} scheduled, {len(sc)} scored, {len(tr)} traded"
    miss = load(path).get("missed", {})
    if miss:   # DSR b: settlements the ledger never saw while TRADING (deliveryDate not visible ahead): the pipeline is blind to them
        head += f"; MISSED {len(miss)} (never seen TRADING with a deliveryDate: {', '.join(sorted(m['symbol'] for m in miss.values())[:5])})"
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
    if added:
        print("new scheduled delistings:", ", ".join(added))
    print(table())
