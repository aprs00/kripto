"""SQP confirm checks (insilico 2026-11-30): (1) look-ahead: the same frozen half-size rule with the retail ratio lagged one more day (state of day t-2
for the target decided at the close of t-1); (2) beta of the daily difference filter - plain (scripts.sr_diff.beta_adjusted), both samples;
(3) which coins carry the held-out gain (top-10 by the masked half's P&L avoided).
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_sqp_chk -> research/is3/sqp_chk.json"""
import json

import numpy as np
import pandas as pd

from kripto import backtest as bt, data, strategies as ST
from kripto.research import default_band
from kripto.strategies import REGISTRY
from research.studies.is3_sqp import daily_metrics
from research.studies.is3_sqp_b import SAMPLES, rehedge, stats
from scripts.sr_diff import beta_adjusted

THR = 1.6253


def main():
    cfg = json.load(open("config/strategies.json"))
    p = data.load_panel("bnall", "1d")
    c = p["close"]
    W = REGISTRY["carry"](p, **cfg["carry@bn"]["params"]).reindex(index=c.index, columns=c.columns)
    beta = ST.beta_to(p)
    RL = pd.DataFrame({k: m.all_acct_ls for k in W.columns[(W < 0).any()] if k != "BTC" for m in [daily_metrics(k)] if m is not None}).reindex(index=c.index, columns=c.columns)
    cost = bt.slippage_model(p["volume"], 1)
    run = lambda w: bt.run(w, c, p["funding"], cost, band=default_band(), fee=0.0005)
    btc = (c["BTC"] / c["BTC"].shift(1) - 1).dropna()
    btc.index = btc.index.tz_localize(None)
    plain = run(W)
    out = {}
    for lag in (0, 1):
        R = RL.shift(lag)
        mask = (W < 0) & (R < THR) & R.notna()
        mask["BTC"] = False
        res = run(rehedge(W.mask(mask, W * 0.5), beta))
        o = {}
        for s, (lo, hi) in SAMPLES.items():
            sl = lambda r: r[(r.index >= lo) & (r.index < hi)]
            a, b = sl(res.returns), sl(plain.returns)
            a.index, b.index = a.index.tz_localize(None), b.index.tz_localize(None)
            o[s] = {"plain": stats(b)["sr"], "filter": stats(a), "beta_adj": beta_adjusted(a, b, btc)}
        out[f"lag{lag}"] = o
        if lag == 0:
            lo, hi = SAMPLES["heldout"]
            m = (c.index >= lo) & (c.index < hi)
            ret = (c / c.shift(1) - 1).fillna(0.0)
            dh = (res.weights - plain.weights).fillna(0.0)          # held difference (positive = less short)
            pnl = (dh * ret)[m].sum()
            out["heldout_top_coins_pnl_pct"] = {k: round(float(v) * 100, 2) for k, v in pnl.drop("BTC").sort_values(ascending=False).head(10).items()}
            out["heldout_bottom_coins_pnl_pct"] = {k: round(float(v) * 100, 2) for k, v in pnl.drop("BTC").sort_values().head(5).items()}
            out["heldout_btc_leg_pnl_pct"] = round(float(pnl["BTC"]) * 100, 2)
        print(lag, json.dumps(o)[:1500], flush=True)
    print(json.dumps({k: v for k, v in out.items() if k.startswith("heldout")}))
    json.dump(out, open("research/is3/sqp_chk.json", "w"), indent=1)


if __name__ == "__main__":
    main()
