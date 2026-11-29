"""CRY a (insilico 11-29): carry on bnall 1d decomposed by half-year 2023-26: long/short leg x price/funding, costs, top-5 coins' share of the half's net,
and the funding level of the top losers. Two configs: the blend's component (defaults: lookback 7, every 1 = what main_bn holds) and the WF's usual fold choice
(lookback 1, every 3; 22 of 38 folds, the book BNY a found collapsed). Descriptive, not registered (no new config: both are logged configs).
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_cry -> research/is3/cry_a.json"""
import json
import numpy as np, pandas as pd
from kripto import backtest as bt, data
from kripto.strategies import REGISTRY
from kripto.research import default_band

p = data.load_panel("bnall", "1d")
c = p["close"]; cols = c.columns
slip = bt.slippage_model(p["volume"], 1)
ret = (c / c.shift(1) - 1).replace([np.inf, -np.inf], np.nan).fillna(0.0)
fund = p["funding"].reindex(index=c.index, columns=cols).fillna(0.0)
f7 = p["funding"].rolling(7, min_periods=1).mean()
CFG = {"default_lb7_ed1": {}, "wf_lb1_ed3": {"lookback": 1, "every_days": 3}}
out = {}
for tag, prm in CFG.items():
    w = REGISTRY["carry"](p, **prm)
    res = bt.run(w, c, p["funding"], slip, band=default_band())
    wl = res.weights.reindex(columns=cols, fill_value=0.0).fillna(0.0)
    # weights held over bar t earn ret[t] (bt convention: weights row t = position after rebalance at close t-1?) -> check identity below
    price = wl * ret; fpl = -(wl * fund)
    tot = (price + fpl).sum(axis=1) - res.costs
    out[tag] = {"identity_corr": round(float(tot.loc["2023":].corr(res.returns.loc["2023":])), 4),
                "identity_maxabs_bp": round(float((tot - res.returns).loc["2023":].abs().max() * 1e4), 2), "halves": {}}
    halfkey = lambda ix: [f"{t.year}H{1 if t.month <= 6 else 2}" for t in ix]
    R = res.returns.loc["2023-01-01":"2026-11-21"]
    for h, g in R.groupby(halfkey(R.index)):
        ix = g.index; L, S = wl.loc[ix] > 0, wl.loc[ix] < 0
        pc = (price + fpl).loc[ix].sum()
        net = float(g.sum())
        worst = pc.sort_values().head(5)
        d = {"SR": round(float(g.mean() / g.std() * np.sqrt(365)), 2), "net%": round(net * 100, 1), "gross": round(float(wl.loc[ix].abs().sum(axis=1).mean()), 2),
             "long_price%": round(float(price.loc[ix].where(L, 0).sum().sum() * 100), 1), "long_fund%": round(float(fpl.loc[ix].where(L, 0).sum().sum() * 100), 1),
             "short_price%": round(float(price.loc[ix].where(S, 0).sum().sum() * 100), 1), "short_fund%": round(float(fpl.loc[ix].where(S, 0).sum().sum() * 100), 1),
             "cost%": round(float(res.costs.loc[ix].sum() * 100), 1),
             "worst5": [{"coin": k, "pnl%": round(float(v * 100), 2), "side": "L" if wl.loc[ix, k].mean() > 0 else "S",
                         "mean_f7_bp_d_when_held": round(float(f7.loc[ix, k][wl.loc[ix, k] != 0].mean() * 1e4), 1)} for k, v in worst.items()],
             "worst5_sum%": round(float(worst.sum() * 100), 1)}
        out[tag]["halves"][h] = d
        print(tag, h, {k: v for k, v in d.items() if k != "worst5"}, flush=True)
    for h in ("2025H1", "2025H2", "2026H1", "2026H2"):
        print("  ", h, out[tag]["halves"][h]["worst5"])
    print(tag, "identity", out[tag]["identity_corr"], out[tag]["identity_maxabs_bp"])
json.dump(out, open("research/is3/cry_a.json", "w"), indent=1)
