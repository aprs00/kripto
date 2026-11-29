"""SMB d (insilico 11-29): the HL main book (blend listing_short+lowvol+tsmom, slow_lam .33) x main_scale(main), apply_risk, at $200 with the SMX rule ($10 HL minimum),
hl 1d full sample (seen): deployed share, names, BTC share of gross, SR by year at $200 vs $1,000. PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_smb_d -> research/is3/smb_d.json"""
import json
import numpy as np, pandas as pd
from kripto import data, backtest as bt, metrics as mx
from kripto.research import default_band, small_band, small_equity
from kripto.strategies import REGISTRY, bars_per_day, _ffill_targets

p = data.load_panel("hl", "1d"); c = p["close"]
slip = bt.slippage_model(p["volume"], bars_per_day(c.index))
risk = json.load(open("config/risk.json")); scale = float(risk.get("main_scale", {}).get("main", 1.0)); eq = small_equity()
w = _ffill_targets(REGISTRY["blend"](p, components={"listing_short": {}, "lowvol": {}, "tsmom": {}}, slow_lam=0.33)) * scale
lim = risk["max_asset_weight"]; w = w.clip(-lim, lim); g = w.abs().sum(axis=1); w = w.mul(np.minimum(1.0, risk["max_gross"] / g.replace(0, np.nan)).fillna(1.0), axis=0)
m = 10.0 / eq; a = w.abs()
ws = w.where(a >= m, np.sign(w) * np.where(a >= m / 2, m, 0.0))
rb = bt.run(w, c, p.get("funding"), slip, band=default_band()); rs = bt.run(ws, c, p.get("funding"), slip, band=small_band())
out = {"main_scale": scale}
for y in sorted(set(rb.returns.index.year)):
    s = str(y); hw = rs.weights.loc[s].abs(); hb = rb.weights.loc[s].abs()
    if rb.gross.loc[s].mean() == 0:
        continue
    out[y] = {"sr_1000": round(mx.sharpe(rb.returns.loc[s], 365), 2), "sr_200": round(mx.sharpe(rs.returns.loc[s], 365), 2),
              "deployed": round(float(rs.gross.loc[s].mean() / rb.gross.loc[s].mean()), 2), "names_200": round(float((hw > 1e-9).sum(axis=1).mean()), 1),
              "names_1000": round(float((hb > 1e-9).sum(axis=1).mean()), 1), "btc_share_200": round(float((hw["BTC"] / hw.sum(axis=1).replace(0, np.nan)).mean()), 2),
              "corr_daily": round(float(rs.returns.loc[s].corr(rb.returns.loc[s])), 2)}
    print(y, out[y])
out["full"] = {"sr_1000": round(mx.sharpe(rb.returns[rb.gross.cumsum() > 0], 365), 2), "sr_200": round(mx.sharpe(rs.returns[rb.gross.cumsum() > 0], 365), 2)}
print(out["full"])
json.dump(out, open("research/is3/smb_d.json", "w"), indent=1)
