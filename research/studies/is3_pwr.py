"""PWR a/b (insilico 11-29): power of the live evidence per main book from its live-rule replica's 2025-26 daily net returns:
 main_bn = RQX config (flow .5 + blend_nested@bn .5, x1.156, band .01, fee 5 bp, bnall 1d); main = HLQ config (x.871, hl 1d); fspread_hold@pair (pair 1d, the pair book's leg at alloc .5).
a: mean, sd; days for 80 % power vs mean 0 (one-sided 5 %, iid normal: n = (2.487 sd/mean)^2; with 20-d blocks the effective n is smaller -> also the bootstrap version at 90/180/365 d);
   MDE (annualised mean) at 30/90/180 d. b: disaster bound: 2.5 % quantile of the d-day cumulative return (20-d block bootstrap of 2025-26) at 17/30/60/90 d; live main_bn -9.0 % at 17 d.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_pwr -> research/is3/pwr_ab.json"""
import json
import numpy as np, pandas as pd
from kripto import backtest as bt, data
from kripto.research import default_band, venue_fee
from kripto.strategies import REGISTRY, _ffill_targets

cfg = json.load(open("config/strategies.json")); rng = np.random.default_rng(41)


def rets(ds, entries, scale):
    p = data.load_panel(ds, "1d"); cols = p["close"].columns
    w = sum(a * _ffill_targets(REGISTRY[cfg[n].get("strategy", n.split("@")[0])](p, **cfg[n].get("params", {}))).reindex(columns=cols).fillna(0.0) for n, a in entries.items()) * scale
    r = bt.run(w, p["close"], p.get("funding"), bt.slippage_model(p["volume"], 1), band=default_band(), fee=venue_fee(ds)).returns
    return r.loc["2025-01-01":"2026-11-27"]


R = {"main_bn": rets("bnall", {"flow@bn": .5, "blend_nested@bn": .5}, 1.156), "main": rets("hl", {"blend_nested": 1.0}, 0.871),
     "fspread_hold@pair(x.5)": rets("pair", {"fspread_hold@pair": .5}, 1.0)}


def boot_paths(x, d, n=20000, L=20):
    T = len(x); k = int(np.ceil(d / L)); st = rng.integers(0, T - L + 1, (n, k))
    return np.log1p(x[(st[:, :, None] + np.arange(L)).reshape(n, -1)[:, :d]]).sum(axis=1)


out = {}
for b, r in R.items():
    x = r.to_numpy(); mu, sd = float(x.mean()), float(x.std())
    o = {"mean_bp_d": round(mu * 1e4, 2), "sd_bp_d": round(sd * 1e4, 1), "ann%": round(mu * 365 * 100, 1), "SR": round(mu / sd * np.sqrt(365), 2),
         "days_80pct_power_iid": int(np.ceil((2.487 * sd / mu) ** 2)) if mu > 0 else None,
         "MDE_ann%_iid": {d: round(2.487 * sd / np.sqrt(d) * 365 * 100, 1) for d in (30, 90, 180)}}
    pw = {}
    for d in (90, 180, 365):
        pth = boot_paths(x, d); pth0 = boot_paths(x - mu, d)
        crit = np.percentile(pth0, 95)                 # one-sided 5 % under mean 0 (same dependence)
        pw[d] = round(float((pth > crit).mean()), 2)
    o["power_vs_0_block"] = pw
    o["disaster_q025_cum%"] = {d: round(float(np.expm1(np.percentile(boot_paths(x, d), 2.5)) * 100), 1) for d in (17, 30, 60, 90)}
    out[b] = o; print(b, json.dumps(o), flush=True)
out["live_main_bn_17d%"] = -9.0
json.dump(out, open("research/is3/pwr_ab.json", "w"), indent=1)
