"""LDD e (insilico 11-29): dose/stability of the no-trade band on the frozen main_bn mix (bnall 1d): by year SR/ann at band .0025/.005/.01/.02; difference series .01 - .005: by year,
top-5 days' share; what the .01 band keeps out: target coin-days with 0 < |w| < .01 that are held at .005 but not at .01 -> their 60-d vol and next-day |return| vs held coin-days.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_ldd_e -> research/is3/ldd_e.json"""
import json
import numpy as np, pandas as pd
from kripto import backtest as bt, data
from kripto.strategies import REGISTRY, _ffill_targets

cfg = json.load(open("config/strategies.json"))
p = data.load_panel("bnall", "1d"); c = p["close"]; cols = c.columns
W = lambda fn, prm: _ffill_targets(REGISTRY[fn](p, **prm)).reindex(columns=cols).fillna(0.0)
w = 0.5 * W("flow", cfg["flow@bn"]["params"]) + 0.5 * W("blend", cfg["blend_nested@bn"]["params"])
slip = bt.slippage_model(p["volume"], 1)
R, H = {}, {}
for band in (0.0025, 0.005, 0.01, 0.02):
    res = bt.run(w, c, p.get("funding"), slip, band=band)
    R[band] = res.returns.loc["2021-01-01":"2026-11-27"]; H[band] = res.weights
out = {"by_year": {}}
for y in range(2021, 2027):
    o = {}
    for b, r in R.items():
        ry = r[r.index.year == y]
        o[str(b)] = {"SR": round(float(ry.mean() / ry.std() * np.sqrt(365)), 2), "ann%": round(float(ry.mean() * 365 * 100), 1)}
    out["by_year"][y] = o; print(y, o, flush=True)
d = R[0.01] - R[0.005]
out["diff_01_005"] = {"ann%": round(float(d.mean() * 365 * 100), 2), "t": round(float(d.mean() / d.std() * np.sqrt(len(d))), 2),
                      "by_year_ann%": {int(y): round(float(g.mean() * 365 * 100), 2) for y, g in d.groupby(d.index.year)},
                      "top5_days_share": round(float(d.nlargest(5).sum() / d.sum()), 2), "top5_days": {str(k.date()): round(float(v) * 100, 2) for k, v in d.nlargest(5).items()},
                      "worst5_days": {str(k.date()): round(float(v) * 100, 2) for k, v in d.nsmallest(5).items()}}
print("diff", out["diff_01_005"])
r1 = c.pct_change(fill_method=None)
vol60 = r1.rolling(60, min_periods=20).std() * np.sqrt(365)
ix = R[0.01].index
h5, h1 = H[0.005].loc[ix], H[0.01].loc[ix]
kept_out = (h5.abs() > 1e-9) & (h1.abs() < 1e-9)
both = (h5.abs() > 1e-9) & (h1.abs() > 1e-9)
nxt = r1.shift(-1).loc[ix].abs()
f = lambda m, x: float(x.loc[ix].where(m).stack().median())
out["kept_out"] = {"coin_days": int(kept_out.sum().sum()), "share_of_held_005": round(float(kept_out.sum().sum() / (h5.abs() > 1e-9).sum().sum()), 3),
                   "vol60_median": round(f(kept_out, vol60), 2), "vol60_median_held_both": round(f(both, vol60), 2),
                   "next_abs_ret_mean_bp": round(float(nxt.where(kept_out).stack().mean() * 1e4), 0), "next_abs_ret_mean_bp_both": round(float(nxt.where(both).stack().mean() * 1e4), 0),
                   "pnl_of_kept_out_positions_ann%": round(float((h5.where(kept_out, 0) * r1.shift(-1).loc[ix].fillna(0)).sum(axis=1).mean() * 365 * 100), 2)}
print("kept out", out["kept_out"])
json.dump(out, open("research/is3/ldd_e.json", "w"), indent=1)
