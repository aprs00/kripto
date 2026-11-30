"""SQT c (EVAA replay): shadow:carry@bn's EVAA short on 2026-11-29 (fills: -27.3 held from the 11-28 04:10 rebalance to the 11-30 04:10 cover),
4h closes from data/bn/live_4h. Rule at 4h checks: at the first 4h close where the short's notional / book equity > K x its weight at the
last rebalance, buy back to that weight (+10 bp); P&L difference measured to the 11-30 04:10 fill (11.332). Equity at each check = live equity
row nearest that time minus nothing (the live ledger already includes the EVAA loss).
  PYTHONPATH=. .venv/bin/python -m research.studies.is3_sqt_evaa -> research/is3/sqt_c_evaa.json"""
import json

import pandas as pd

import sqlite3

QTY = 27.3
COVER_PX, COVER_TS = 11.332, pd.Timestamp("2026-11-30T04:10:31Z")


def main():
    d = pd.read_parquet("data/bn/live_4h/EVAA.parquet")
    d.index = pd.to_datetime(d.t, unit="ms", utc=True) + pd.Timedelta(hours=4)   # close time
    con = sqlite3.connect("file:state/paper.db?mode=ro", uri=True)
    eq = pd.read_sql("select ts, equity from equity where book='shadow:carry@bn' and ts >= '2026-11-28' and ts < '2026-11-30T05'", con)
    eq.index = pd.to_datetime(eq.ts)
    e = eq.equity
    t0 = pd.Timestamp("2026-11-28T04:10:20Z")
    px0 = float(d.c[d.index <= t0].iloc[-1])
    eq0 = float(e[e.index <= t0].iloc[-1])
    w0 = QTY * px0 / eq0
    out = {"w_at_rebalance": round(w0, 4), "px0": px0, "eq0": round(eq0, 1), "cover_px": COVER_PX}
    path = d.c[(d.index > t0) & (d.index <= COVER_TS)]
    rebal = [pd.Timestamp("2026-11-29T04:00:00Z")]   # the 11-29 04:10 rebalance resets the short to its target (live held 27.3: within band)
    for K in (1.5, 2.0, 3.0):
        pos, tw, prev, saved, trims = QTY, w0, px0, 0.0, []
        for ts, px in path.items():
            saved += (QTY - pos) * (px - prev)   # a smaller short loses less while price rises
            prev = float(px)
            eqh = float(e[e.index <= ts].iloc[-1])
            if ts in rebal:
                saved -= abs(QTY - pos) * px * 0.001
                pos, tw = QTY, QTY * px / eqh
                continue
            if pos * px / eqh > K * tw:
                keep = tw * eqh / px
                saved -= (pos - keep) * px * 0.001
                trims.append({"ts": str(ts), "px": float(px), "w_then": round(pos * px / eqh, 4), "cut_qty": round(pos - keep, 2)})
                pos = keep
        saved += (QTY - pos) * (COVER_PX - prev)
        out[f"K{K:g}"] = {"trims": trims, "saved_usd": round(saved, 1), "saved_pct_equity": round(saved / eq0 * 100, 2)}
    out["loss_hold_usd"] = round(QTY * (COVER_PX - px0), 1)
    print(json.dumps(out, indent=1))
    json.dump(out, open("research/is3/sqt_c_evaa.json", "w"), indent=1)


if __name__ == "__main__":
    main()
