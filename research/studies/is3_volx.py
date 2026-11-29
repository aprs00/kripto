"""VOLX a (insilico 11-29): EXPLORE 2021-01..2023-12 only. Frozen main_bn mix (live rules: x1.156, band .01, fee 5 bp) on bnall 1d: positions held during bar t, P&L = held x (return + funding
received) of bar t; state = vol60 (60-d sd of daily returns, annualised) known at t-1, ranked into deciles among the names held that day. P&L per unit gross by decile and side; placebo = vol60
shuffled among held names per day (20 draws, mean and the 90 % band of the top-decile cell).
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_volx -> research/is3/volx_a.json"""
import json
import numpy as np, pandas as pd
from kripto import backtest as bt, data
from kripto.research import default_band, venue_fee
from kripto.strategies import REGISTRY, _ffill_targets

cfg = json.load(open("config/strategies.json"))
p = data.load_panel("bnall", "1d"); c = p["close"]; cols = c.columns
W = lambda fn, prm: _ffill_targets(REGISTRY[fn](p, **prm)).reindex(columns=cols).fillna(0.0)
w = (0.5 * W("flow", cfg["flow@bn"]["params"]) + 0.5 * W("blend", cfg["blend_nested@bn"]["params"])) * 1.156
fu = p["funding"].reindex(index=c.index, columns=cols)
res = bt.run(w, c, fu, bt.slippage_model(p["volume"], 1), band=default_band(), fee=venue_fee("bnall"))
H = res.weights.astype(float)
r = (c / c.shift(1) - 1).replace([np.inf, -np.inf], np.nan).fillna(0.0)
Y = r - fu.fillna(0.0)                                   # return + funding received per unit long
vol = r.rolling(60, min_periods=30).std().shift(1) * np.sqrt(365)
ix = c.index[(c.index >= "2021-01-01") & (c.index <= "2023-12-31")]
Hx, Yx_, Vx = H.loc[ix], Y.loc[ix], vol.loc[ix]
held = (Hx.abs() > 1e-9) & Vx.notna()
rk = Vx.where(held).rank(axis=1, pct=True)
dec = np.ceil(rk * 10).clip(1, 10)
P = Hx * Yx_


def table(D):
    o = {}
    for d in range(1, 11):
        for sd, nm in ((1, "L"), (-1, "S")):
            m = (D == d) & (np.sign(Hx) == sd)
            g = float(Hx.abs().where(m, 0).sum().sum())
            o[f"{d}{nm}"] = round(float(P.where(m, 0).sum().sum() / g * 1e4), 1) if g > 0 else None
        m = D == d
        o[f"{d}all"] = round(float(P.where(m, 0).sum().sum() / Hx.abs().where(m, 0).sum().sum() * 1e4), 1)
    return o


real = table(dec)
rng = np.random.default_rng(5); pl = []
for k in range(20):
    V = Vx.where(held).to_numpy().copy()
    for i in range(len(V)):
        j = np.flatnonzero(np.isfinite(V[i])); V[i, j] = V[i, rng.permutation(j)]
    D = np.ceil(pd.DataFrame(V, ix, cols).rank(axis=1, pct=True) * 10).clip(1, 10)
    pl.append(table(D))
PL = pd.DataFrame(pl)
out = {"sample": "explore 2021-01..2023-12", "bp_per_unit_gross_day": real,
       "placebo_mean": PL.mean().round(1).to_dict(), "placebo_q05_q95_top": {k: [round(float(PL[k].quantile(.05)), 1), round(float(PL[k].quantile(.95)), 1)] for k in ("10all", "10L", "10S", "9all")},
       "median_vol_by_decile": {d: round(float(Vx.where(dec == d).stack().dropna().median()), 2) for d in range(1, 11)},
       "gross_share_by_decile": {d: round(float(Hx.abs().where(dec == d, 0).sum().sum() / Hx.abs().where(held, 0).sum().sum()), 3) for d in range(1, 11)}}
print(json.dumps(out, indent=0))
json.dump(out, open("research/is3/volx_a.json", "w"), indent=1)
