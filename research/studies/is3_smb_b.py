"""SMB b (insilico 11-29): the frozen main_bn mix (.5 blend(carry_trend, carry, xsmom) + .5 flow(3, cap .05)), bnall 1d, at $200 under three replicas:
 R0 = BNY d (min_notional only, no main_scale); R1 = x main_scale 1.16 + paper.apply_risk; R2 = R1 + effective minimum max(min_notional, step x price) per symbol per day
 (paper.effective_min, what live rounds to). Deployed share (mean gross $200 / $1,000 same scale), BTC share of $200 gross, names, SR full / 2023-24 / 2025-26. Seen data, descriptive.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_smb_b -> research/is3/smb_b.json"""
import json
import numpy as np, pandas as pd
from kripto import data, backtest as bt, metrics as mx, paper as P
from kripto.research import default_band, small_band, small_equity, small_minima
from kripto.strategies import REGISTRY, bars_per_day, _ffill_targets
from kripto.venue_bn import symbol_filters

p = data.load_panel("bnall", "1d"); c = p["close"]
slip = bt.slippage_model(p["volume"], bars_per_day(c.index))
risk = json.load(open("config/risk.json")); scale = float(risk.get("main_scale", {}).get("main_bn", 1.0))
w0 = 0.5 * _ffill_targets(REGISTRY["blend"](p, components={"carry_trend": {}, "carry": {}, "xsmom": {}})) + 0.5 * _ffill_targets(REGISTRY["flow"](p, lookback=3, cap=0.05))
eq = small_equity()
filt = symbol_filters(None, max_age_h=1e9)
mn = pd.Series({k: float(filt.get(k, {}).get("min_notional", 5.0)) for k in c.columns})
st = pd.Series({k: float(filt.get(k, {}).get("step", 0.0)) for k in c.columns})
PX = c.ffill().to_numpy(); MN = np.broadcast_to(mn.to_numpy(), PX.shape); ST = np.broadcast_to(st.to_numpy(), PX.shape)
with np.errstate(divide="ignore", invalid="ignore"):
    N = np.maximum(1, np.ceil(MN / (PX * ST) - 1e-9))
eff = pd.DataFrame(np.where((ST > 0) & np.isfinite(PX) & (PX > 0), N * ST * PX, MN), c.index, c.columns)


def rnd(w, mins):   # SMX rule, mins = $ per cell
    a = w.abs() * eq
    return w.where(a >= mins, np.sign(w) * np.where(a >= mins / 2, mins / eq, 0.0))


def risked(w):
    lim = risk["max_asset_weight"]; w = w.clip(-lim, lim); g = w.abs().sum(axis=1)
    return w.mul(np.minimum(1.0, risk["max_gross"] / g.replace(0, np.nan)).fillna(1.0), axis=0)


w1 = risked(w0 * scale)
V = {"R0": (w0, rnd(w0, pd.DataFrame(np.broadcast_to(small_minima(c.columns, "bnall").to_numpy(), c.shape), c.index, c.columns))),
     "R1": (w1, rnd(w1, pd.DataFrame(np.broadcast_to(small_minima(c.columns, "bnall").to_numpy(), c.shape), c.index, c.columns))),
     "R2": (w1, rnd(w1, eff))}
out = {"main_scale": scale, "eff_min_BTC_last": round(float(eff["BTC"].iloc[-1]), 1)}
for k, (wb, ws) in V.items():
    rb = bt.run(wb, c, p.get("funding"), slip, band=default_band()); rs = bt.run(ws, c, p.get("funding"), slip, band=small_band())
    o = {}
    for per, a, b in (("full", None, None), ("2023-24", "2023-01-01", "2024-12-31"), ("2025-26", "2025-01-01", None)):
        gb, gs = rb.gross.loc[a:b], rs.gross.loc[a:b]
        hw = rs.weights.loc[a:b].abs()
        o[per] = {"sr_1000": round(mx.sharpe(rb.returns.loc[a:b], 365), 2), "sr_200": round(mx.sharpe(rs.returns.loc[a:b], 365), 2),
                  "deployed": round(float(gs.mean() / gb.mean()), 2), "btc_share_200": round(float((hw["BTC"] / hw.sum(axis=1).replace(0, np.nan)).mean()), 2),
                  "days_btc_gt_50%": round(float(((hw["BTC"] / hw.sum(axis=1).replace(0, np.nan)) > 0.5).mean()), 2),
                  "names_200": round(float((hw > 1e-9).sum(axis=1).mean()), 1), "names_1000": round(float((rb.weights.loc[a:b].abs() > 1e-9).sum(axis=1).mean()), 1),
                  "ann%_200": round(float(rs.returns.loc[a:b].mean() * 365 * 100), 1), "ann%_1000": round(float(rb.returns.loc[a:b].mean() * 365 * 100), 1)}
    out[k] = o; print(k, o, flush=True)
json.dump(out, open("research/is3/smb_b.json", "w"), indent=1)
