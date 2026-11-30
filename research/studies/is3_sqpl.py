"""SQPL (insilico 2026-11-30): decay of the retail long/short ratio's squeeze information with lag. carry@bn alt short coin-days (is3_sqp.build), the
ratio taken 0..3 days before the decision close; squeeze rate and short P&L by pooled quintile and within-day quintile; bottom-minus-top day-clustered t.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_sqpl -> research/is3/sqpl.json"""
import json

import numpy as np
import pandas as pd

from research.studies.is3_sqp import build, daily_metrics

SAMPLES = {"explore": ("2021-01-01", "2024-01-01"), "heldout": ("2024-01-01", "2026-11-01")}


def main():
    out = {}
    for s, (lo, hi) in SAMPLES.items():
        E = build(lo, hi)
        E = E[E.coin != "BTC"].copy()
        E["sq"] = ((E.hi_move > 0.30) | (E.ret > 3 * E.vol30)).astype(float)
        cache = {}
        o = {"n": int(len(E)), "base": round(float(E.sq.mean()), 4)}
        for lag in range(4):
            vals = []
            for coin, day in zip(E.coin, E.day):
                if coin not in cache:
                    m = daily_metrics(coin)
                    cache[coin] = None if m is None else m.all_acct_ls
                ser = cache[coin]
                dp = day - pd.Timedelta(days=1 + lag)
                vals.append(float(ser.get(dp, np.nan)) if ser is not None else np.nan)
            E[f"rl{lag}"] = vals
            g = E.dropna(subset=[f"rl{lag}"]).copy()
            g["q"] = pd.qcut(g[f"rl{lag}"].rank(method="first"), 5, labels=False)
            g["qd"] = pd.cut(g.groupby("day")[f"rl{lag}"].rank(pct=True), [0, .2, .4, .6, .8, 1.0], labels=False, include_lowest=True)
            e = {"pooled_sq": [round(float(v), 4) for v in g.groupby("q").sq.mean()],
                 "pooled_pnl_bp": [round(float(v * 1e4), 1) for v in g.groupby("q").short_pnl.mean()],
                 "within_sq": [round(float(v), 4) for v in g.groupby("qd").sq.mean()],
                 "within_pnl_bp": [round(float(v * 1e4), 1) for v in g.groupby("qd").short_pnl.mean()]}
            d = g.groupby(["day", "qd"]).sq.mean().unstack()
            x = (d[0] - d[4]).dropna()
            e["within_bottom_minus_top_sq"] = round(float(x.mean()), 4)
            e["within_t"] = round(float(x.mean() / (x.std() / np.sqrt(len(x)))), 2)
            e["pooled_gap_sq"] = round(e["pooled_sq"][0] - e["pooled_sq"][-1], 4)
            o[f"lag{lag}"] = e
            print(s, lag, json.dumps(e), flush=True)
        out[s] = o
    json.dump(out, open("research/is3/sqpl.json", "w"), indent=1)


if __name__ == "__main__":
    main()
