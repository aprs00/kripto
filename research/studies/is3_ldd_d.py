"""LDD d (insilico 11-29): research's no-trade band on Binance data. research.default_band() = MIN_ORDER(HL $10)/start_equity = .01 for every dataset; live Binance skips a trade only
when |d| x price < $5 (min_notional, .005 at $1,000; BTC $50 / ETH $20 per symbol, ignored here = same as research). Frozen main_bn mix (flow .5 + blend_nested .5) and each leg on bnall 1d
at band .01 vs .005: SR, vol, held gross, names held, turnover, costs; 2021-26 and 2025-26. Not registered (descriptive: same configs, execution parameter).
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_ldd_d -> research/is3/ldd_d.json"""
import json
import numpy as np, pandas as pd
from kripto import backtest as bt, data
from kripto.strategies import REGISTRY, _ffill_targets

cfg = json.load(open("config/strategies.json"))
p = data.load_panel("bnall", "1d"); cols = p["close"].columns
W = lambda fn, prm: _ffill_targets(REGISTRY[fn](p, **prm)).reindex(columns=cols).fillna(0.0)
flow, bln = W("flow", cfg["flow@bn"]["params"]), W("blend", cfg["blend_nested@bn"]["params"])
slip = bt.slippage_model(p["volume"], 1)
books = {"mix": 0.5 * flow + 0.5 * bln, "flow@bn": flow, "blend_nested@bn": bln}
out = {}
for bname, w in books.items():
    for band in (0.01, 0.005):
        res = bt.run(w, p["close"], p.get("funding"), slip, band=band)
        names = (res.weights.abs() > 1e-9).sum(axis=1); tnames = (w.abs() > 1e-9).sum(axis=1)
        for sname, lo in (("2021_26", "2021-01-01"), ("2025_26", "2025-01-01")):
            ix = res.returns.loc[lo:"2026-11-27"].index
            r = res.returns.loc[ix]; yrs = len(r) / 365
            out[f"{bname}|{band}|{sname}"] = {"SR": round(float(r.mean() / r.std() * np.sqrt(365)), 2), "ann%": round(float(r.mean() * 365 * 100), 1),
                "vol": round(float(r.std() * np.sqrt(365)), 3), "held_gross": round(float(res.gross.loc[ix].mean()), 3), "target_gross": round(float(w.loc[ix].abs().sum(axis=1).mean()), 3),
                "names_held": round(float(names.loc[ix].mean()), 1), "names_target": round(float(tnames.loc[ix].mean()), 1),
                "turnover_yr": round(float(res.turnover.loc[ix].sum() / yrs), 1), "cost%_yr": round(float(res.costs.loc[ix].sum() / yrs * 100), 2)}
            print(bname, band, sname, out[f"{bname}|{band}|{sname}"], flush=True)
json.dump(out, open("research/is3/ldd_d.json", "w"), indent=1)
