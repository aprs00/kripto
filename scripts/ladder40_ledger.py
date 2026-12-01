"""Forward ledger of the top-40 capped ladder (insilico LT40F 2026-12-01; spec research/is3/lt40s_spec.json, evidence research/is3/lt40_*.json).

The frozen LT40S rule replayed on fresh public Binance 1-min klines, scored ONLY on bars after REGISTERED (no live fills involved: it starts
the forward record before the live shadow exists and later checks it). Weekly in the retro:
    nice -n 19 .venv/bin/python -m scripts.ladder40_ledger            # -> research/ladder40_forward.json, prints the summary
    nice -n 19 .venv/bin/python -m scripts.ladder40_ledger --check    # known answer: top-20 uncapped on 11-24..12-01 == ladder_replay's kept fills
Rule (frozen 2026-12-01, never edit; a change = a new ledger): quote = close two minutes back x (1 - 30 sigma), sigma = 1440-min std of 1-min log
returns (>= 720), fill if the minute's low <= quote x (1 - 30 bp), 60-min lock per coin, exit at the close of minute t+61, PERCENT_PRICE band,
5 slots, <= 5 NEW fills per minute in volume-rank order, 2.9 % per order, cost 7 bp + 0 slip (fills are judged on the bar, as is3_lrp).
Universe per UTC day: top 40 by 30-d mean daily volume in bnall through the latest row BEFORE that day (bnall is refreshed weekly: the
rank may be up to a week old, never from the future); coins must exist in live exchangeInfo now (delisted coins drop out: a small bias, noted).
Disaster clause (lt40p_b.json): mean net per fill < -77 bp at 40 fills or < -5 bp at 80 fills -> say so in the retro and drop LT40S.
"""
import json
import sys
import time

import numpy as np
import pandas as pd

from kripto import data
from kripto.bn import BN
from research.studies import is3_e2 as E
from research.studies import is3_e2risk as RK
from research.studies import is3_lrp as LR

REGISTERED = pd.Timestamp("2026-12-02", tz="UTC")
SIZE, CAP, TOPN = 0.029, 5, 40
OUTF = "research/ladder40_forward.json"


def day_universes(days, topn=TOPN) -> dict:
    v = data.load_panel("bnall", "1d")["volume"]
    v.index = pd.to_datetime(v.index, utc=True)
    info = json.load(open(data.DATA / "bn" / "live_exchange_info.json"))
    trading = {s["symbol"].removesuffix("USDT") for s in info["symbols"]
               if s.get("contractType") == "PERPETUAL" and s.get("quoteAsset") == "USDT" and s.get("status") == "TRADING"}
    out = {}
    for d in days:
        x = v[v.index < d].iloc[-30:]
        m = x.mean()[x.notna().sum() >= 20]
        out[d] = [c for c in m.sort_values(ascending=False).index if c in trading][:topn]
    return out


def events(start, end, topn=TOPN, cap=CAP):
    days = list(pd.date_range(start.floor("D"), end.floor("D"), tz="UTC"))
    U = day_universes(days, topn)
    coins = sorted({c for u in U.values() for c in u})
    end_ms = int(min(end.timestamp(), time.time()) // 60 * 60 * 1000)
    bn, bands = BN(min_interval=1.0), E.bands()
    ev = []
    for c in coins:
        x = LR.fetch(bn, c, end_ms)
        e = LR.replay(x, bands.get(c, 0.15))
        if len(e):
            ev.append(e.assign(coin=c))
    t = pd.concat(ev, ignore_index=True)
    t = t[(t.time >= start) & (t.time < end)]
    t["day"] = t.time.dt.floor("D")
    t["rank"] = [U[d].index(c) + 1 if c in U[d] else 999 for d, c in zip(t.day, t.coin)]
    t = t[t["rank"] <= topn].sort_values(["time", "rank"]).reset_index(drop=True)
    if cap:
        t = t.groupby("time", sort=True, group_keys=False).head(cap).reset_index(drop=True)
    t["slip"] = 0.0
    return RK.kept(t.assign(fid=range(len(t))))


def check():
    k = events(LR.LIVE0, pd.Timestamp("2026-12-01 23:00", tz="UTC"), topn=20, cap=None)
    ref = json.load(open("research/is3/lrp.json"))
    want = sorted((r["time"], r["coin"]) for r in ref["rows"] if r["where"] in ("both", "replay_only"))
    got = sorted((str(a), b) for a, b in zip(k.time, k.coin))
    print(json.dumps({"ok": got == want, "got": got, "want": want}))
    return got == want


def main():
    if "--check" in sys.argv:
        sys.exit(0 if check() else 1)
    now = pd.Timestamp.now(tz="UTC").floor("min")
    if now <= REGISTERED + pd.Timedelta("1D"):
        print("no forward bars yet"); return
    k = events(REGISTERED - pd.Timedelta("2D"), now - pd.Timedelta(minutes=62))   # 2 d of warm-up history for sigma; scored from REGISTERED
    k = k[k.time >= REGISTERED]
    net = (k.h60 - RK.COST) * 1e4
    n = len(k)
    out = {"registered": str(REGISTERED), "through": str(now), "fills": n, "fills_per_day": round(n / max((now - REGISTERED).days, 1), 2),
           "mean_net_bp": round(float(net.mean()), 1) if n else None, "median_net_bp": round(float(net.median()), 1) if n else None,
           "book_ret_pct": round(float((net / 1e4 * SIZE).sum() * 100), 2),
           "disaster": bool((n >= 40 and net.iloc[:40].mean() < -77) or (n >= 80 and net.iloc[:80].mean() < -5)),
           "fills_list": [[str(a), b, round(float(c), 1)] for a, b, c in zip(k.time, k.coin, net)]}
    json.dump(out, open(OUTF, "w"), indent=1)
    print(json.dumps({x: out[x] for x in out if x != "fills_list"}))


if __name__ == "__main__":
    main()
