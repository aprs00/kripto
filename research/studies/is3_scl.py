"""SCL a/b (insilico 11-29): frozen main_bn mix (flow .5 + blend_nested@bn .5, bnall 1d, fee 5 bp) at book multipliers .8..1.5, band .01 (live) and .005 (control: there scale
should mostly scale returns). By window SR / ann / names. b: between x1.0 and x1.156 at band .01: coin-days held in one run and not the other, their P&L, top-5 coins of the SR change.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_scl -> research/is3/scl_ab.json"""
import json
import numpy as np, pandas as pd
from kripto import backtest as bt, data
from kripto.research import venue_fee
from kripto.strategies import REGISTRY, _ffill_targets

cfg = json.load(open("config/strategies.json"))
p = data.load_panel("bnall", "1d"); c = p["close"]; cols = c.columns
W = lambda fn, prm: _ffill_targets(REGISTRY[fn](p, **prm)).reindex(columns=cols).fillna(0.0)
w = 0.5 * W("flow", cfg["flow@bn"]["params"]) + 0.5 * W("blend", cfg["blend_nested@bn"]["params"])
fu = p["funding"].reindex(index=c.index, columns=cols); slip = bt.slippage_model(p["volume"], 1); fee = venue_fee("bnall")
out = {"grid": {}}; keep = {}
for band in (0.01, 0.005):
    for s in (0.8, 0.9, 1.0, 1.1, 1.156, 1.2, 1.3, 1.5):
        res = bt.run(w * s, c, fu, slip, band=band, fee=fee)
        o = {}
        for nm, lo in (("2021_26", "2021-01-01"), ("2025_26", "2025-01-01"), ("2026", "2026-01-01")):
            r = res.returns.loc[lo:"2026-11-27"]
            o[nm] = {"SR": round(float(r.mean() / r.std() * np.sqrt(365)), 2), "ann%": round(float(r.mean() * 365 * 100), 1),
                     "names": round(float((res.weights.loc[r.index].abs() > 1e-9).sum(axis=1).mean()), 1)}
        out["grid"][f"{band}|{s}"] = o
        if band == 0.01 and s in (1.0, 1.156):
            keep[s] = res
        print(band, s, json.dumps(o), flush=True)
for band in ("0.01", "0.005"):
    v = [out["grid"][f"{band}|{s}"]["2025_26"]["SR"] for s in (0.9, 1.0, 1.1, 1.156, 1.2, 1.3)]
    out[f"spread_SR_2025_26_scale_.9_1.3_band_{band}"] = round(max(v) - min(v), 2)
r = (c / c.shift(1) - 1).replace([np.inf, -np.inf], np.nan).fillna(0.0); Y = r - fu.fillna(0.0)
ix = c.index[(c.index >= "2025-01-01") & (c.index <= "2026-11-27")]
H1, H2 = keep[1.0].weights.astype(float).loc[ix], keep[1.156].weights.astype(float).loc[ix]
P1, P2 = (H1 * Y.loc[ix]), (H2 * Y.loc[ix])
sw = ((H1.abs() > 1e-9) != (H2.abs() > 1e-9))
d_coin = (P2 / 1.156 - P1).sum()          # per-coin P&L change after removing the pure size effect
out["b"] = {"switch_coin_days": int(sw.sum().sum()), "share_of_held": round(float(sw.sum().sum() / (H2.abs() > 1e-9).sum().sum()), 3),
            "pnl_change_ann%_size_adjusted": round(float(d_coin.sum() / (len(ix) / 365) * 100), 2),
            "top5_negative": {k: round(float(v * 100), 2) for k, v in d_coin.nsmallest(5).items()},
            "top5_positive": {k: round(float(v * 100), 2) for k, v in d_coin.nlargest(5).items()},
            "switched_days_pnl_ann%": round(float((P2 / 1.156 - P1).where(sw, 0).sum().sum() / (len(ix) / 365) * 100), 2)}
print({k: v for k, v in out.items() if k.startswith("spread")}, out["b"])
json.dump(out, open("research/is3/scl_ab.json", "w"), indent=1)
