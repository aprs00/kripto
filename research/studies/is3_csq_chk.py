"""CSQ check: how often alt_cap binds on carry@bn and where cap .05 differs from plain (held-out)."""
import json, numpy as np, pandas as pd
from kripto import backtest as bt, data
from kripto.research import default_band
from kripto.strategies import REGISTRY, alt_cap
prm = json.load(open("config/strategies.json"))["carry@bn"]["params"]
p = data.load_panel("bnall", "1d"); c, f = p["close"], p["funding"]; slip = bt.slippage_model(p["volume"], 1)
w0 = REGISTRY["carry"](p, **prm)
a = w0.drop(columns=["BTC"]).abs()
for cap in (0.02, 0.03, 0.05):
    b = (a > cap)
    for s, (lo, hi) in {"ex": ("2021", "2023"), "ho": ("2024", "2026")}.items():
        bb = b.loc[lo:hi]; print(cap, s, "binding coin-days", int(bb.sum().sum()), "days", int(bb.any(axis=1).sum()))
r0 = bt.run(w0, c, f, slip, band=default_band()).returns
r5 = bt.run(alt_cap(w0, 0.05), c, f, slip, band=default_band()).returns
d = (r5 - r0).loc["2024":]
print("ho diff sum", round(d.sum(), 4), "nonzero days", int((d.abs() > 1e-6).sum()))
print(d.abs().sort_values().tail(8))
print("BTC weight ho q:", w0["BTC"].loc["2024":].abs().quantile([.5, .99]).round(3).to_dict(), "gross ho median", w0.loc["2024":].abs().sum(axis=1).median().round(3))
# per-year SR: plain vs cap .02 vs funding-flip exit
r2 = bt.run(alt_cap(w0, 0.02), c, f, slip, band=default_band()).returns
fr = f.reindex(index=w0.index, columns=w0.columns)
rb = bt.run(w0.mask((w0 < 0) & (fr <= 0), 0.0), c, f, slip, band=default_band()).returns
sr = lambda x: round(float(x.mean() / x.std() * np.sqrt(365)), 2)
yrs = {}
for y in range(2021, 2027):
    m = r0.index.year == y
    yrs[y] = {"plain": sr(r0[m]), "cap02": sr(r2[m]), "fundflip": sr(rb[m])}
print(json.dumps(yrs))
json.dump(yrs, open("research/is3/csq_years.json", "w"), indent=1)
