"""VOLX d (insilico 11-29): EXPLORE 2021-01..2023-12. Same mix/run as VOLX a (live rules) plus the band .005 run. Held positions' P&L per unit gross by |held weight| bucket and side;
and the .01-band minus .005-band daily difference attributed to positions held only in the .005 run, by their |w| bucket (target weight at the decision).
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_volx_d -> research/is3/volx_d.json"""
import json
import numpy as np, pandas as pd
from kripto import backtest as bt, data
from kripto.research import venue_fee
from kripto.strategies import REGISTRY, _ffill_targets

cfg = json.load(open("config/strategies.json"))
p = data.load_panel("bnall", "1d"); c = p["close"]; cols = c.columns
W = lambda fn, prm: _ffill_targets(REGISTRY[fn](p, **prm)).reindex(columns=cols).fillna(0.0)
w = (0.5 * W("flow", cfg["flow@bn"]["params"]) + 0.5 * W("blend", cfg["blend_nested@bn"]["params"])) * 1.156
fu = p["funding"].reindex(index=c.index, columns=cols)
slip = bt.slippage_model(p["volume"], 1)
R = {b: bt.run(w, c, fu, slip, band=b, fee=venue_fee("bnall")) for b in (0.01, 0.005)}
r = (c / c.shift(1) - 1).replace([np.inf, -np.inf], np.nan).fillna(0.0); Y = r - fu.fillna(0.0)
ix = c.index[(c.index >= "2021-01-01") & (c.index <= "2023-12-31")]
edges = [0, 0.005, 0.01, 0.02, 1e9]; labels = ["<.005", ".005-.01", ".01-.02", ">.02"]
out = {"sample": "explore 2021-01..2023-12"}
for b, res in R.items():
    H = res.weights.astype(float).loc[ix]; P = H * Y.loc[ix]; A = H.abs()
    o = {}
    for lo, hi, lab in zip(edges[:-1], edges[1:], labels):
        for sd, nm in ((1, "L"), (-1, "S"), (0, "all")):
            m = (A > max(lo, 1e-9)) & (A <= hi) & ((np.sign(H) == sd) if sd else True)
            g = float(A.where(m, 0).sum().sum())
            o[f"{lab}|{nm}"] = {"bp_per_unit_gross_day": round(float(P.where(m, 0).sum().sum() / g * 1e4), 1) if g > 0 else None, "gross_share": round(g / float(A.sum().sum()), 3)}
    out[f"band_{b}"] = o; print(b, json.dumps(o), flush=True)
d = (R[0.01].returns - R[0.005].returns).loc[ix]
out["diff_explore_ann%"] = round(float(d.mean() * 365 * 100), 2)
H1, H5 = R[0.01].weights.astype(float).loc[ix], R[0.005].weights.astype(float).loc[ix]
only5 = (H5.abs() > 1e-9) & (H1.abs() < 1e-9)
P5 = (H5 * Y.loc[ix]).where(only5, 0)
tw = w.shift(1).loc[ix].abs()     # target at the decision that produced the held position
out["only_in_005"] = {lab: round(float(P5.where((tw > lo) & (tw <= hi), 0).sum().sum() / (len(ix) / 365) * 100), 2) for lo, hi, lab in zip(edges[:-1], edges[1:], labels)}
out["only_in_005_total_ann%"] = round(float(P5.sum().sum() / (len(ix) / 365) * 100), 2)
print("diff", out["diff_explore_ann%"], "only-in-.005 P&L %/yr by target bucket", out["only_in_005"], out["only_in_005_total_ann%"])
json.dump(out, open("research/is3/volx_d.json", "w"), indent=1)
