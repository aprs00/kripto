"""DPL a (insilico 2026-11-30): retail account long/short ratio (Binance all_acct_ls, lag 1 = 2 days before the held day, live-usable) vs next-day dumps of
alt LONG legs of flow@bn and carry@bn (bnall 1d, shipped params, bt held weights > 0), explore 2021-23. Dump = low_t / close_{t-1} - 1 < -30 % or
close-to-close < -3 x 30-d vol. Long P&L = ret - funding. Pooled and within-day quintiles, bottom-minus-top day-clustered t.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dpl -> research/is3/dpl_a.json"""
import json

import numpy as np
import pandas as pd

from kripto import backtest as bt, data
from kripto.research import default_band
from kripto.strategies import REGISTRY
from scripts.squeeze_ledger import retail_ratio

LO, HI = "2021-01-01", "2024-01-01"


def main():
    cfg = json.load(open("config/strategies.json"))
    p = data.load_panel("bnall", "1d")
    c, low = p["close"], p["low"]
    ret = c / c.shift(1) - 1
    vol = ret.rolling(30, min_periods=20).std()
    fund = p["funding"].reindex(index=c.index, columns=c.columns).fillna(0.0)
    out = {}
    for name in ("flow@bn", "carry@bn"):
        W = REGISTRY[name.split("@")[0]](p, **cfg[name]["params"]).reindex(index=c.index, columns=c.columns)
        held = bt.run(W, c, p["funding"], bt.slippage_model(p["volume"], 1), band=default_band(), fee=0.0005).weights.reindex(columns=c.columns, fill_value=0.0).fillna(0.0)
        rows = []
        m = (c.index >= LO) & (c.index < HI)
        for j, coin in enumerate(c.columns):
            if coin == "BTC":
                continue
            ts = np.nonzero((held[coin].to_numpy() > 0) & m)[0]
            for t in ts:
                if t < 2:
                    continue
                P0 = c.iat[t - 1, j]
                if not np.isfinite(P0) or not np.isfinite(ret.iat[t, j]):
                    continue
                rl = retail_ratio(coin, c.index[t], 2)
                if rl != rl:
                    continue
                lm = low.iat[t, j] / P0 - 1 if np.isfinite(low.iat[t, j]) else np.nan
                rows.append({"coin": coin, "day": c.index[t], "rl": rl, "dump": float((lm < -0.30) or (ret.iat[t, j] < -3 * vol.iat[t - 1, j])),
                             "pnl": float(ret.iat[t, j] - fund.iat[t, j])})
        E = pd.DataFrame(rows)
        E["q"] = pd.qcut(E.rl.rank(method="first"), 5, labels=False)
        E["qd"] = pd.cut(E.groupby("day").rl.rank(pct=True), [0, .2, .4, .6, .8, 1.0], labels=False, include_lowest=True)
        d = E.groupby(["day", "qd"]).dump.mean().unstack()
        x = (d[4] - d[0]).dropna()
        o = {"n": int(len(E)), "base_dump": round(float(E.dump.mean()), 4), "median_rl": round(float(E.rl.median()), 2),
             "pooled_dump": [round(float(v), 4) for v in E.groupby("q").dump.mean()], "pooled_pnl_bp": [round(float(v * 1e4), 1) for v in E.groupby("q").pnl.mean()],
             "within_dump": [round(float(v), 4) for v in E.groupby("qd").dump.mean()], "within_pnl_bp": [round(float(v * 1e4), 1) for v in E.groupby("qd").pnl.mean()],
             "within_top_minus_bottom_dump": round(float(x.mean()), 4), "within_t": round(float(x.mean() / (x.std() / np.sqrt(len(x)))), 2),
             "by_year_pooled_dump": {int(y): [round(float(v), 4) for v in g.groupby("q").dump.mean()] for y, g in E.groupby(E.day.dt.year)}}
        out[name] = o
        print(name, json.dumps(o), flush=True)
    json.dump(out, open("research/is3/dpl_a.json", "w"), indent=1)


if __name__ == "__main__":
    main()
