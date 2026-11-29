"""LDD a (insilico 11-29): chance of main_bn's live 17-day path (-9.3 %, 11-12..11-28) under the backtest. Frozen mixes on bnall 1d (scripts.main_scale.mix_returns construction):
 NOW = flow@bn .5 + blend_nested@bn .5 (since 11-26); OLD = flow@bn, xsmom@bn, blend@bn 1/3 each (11-12..11-25; blend@bn = blend default components, xsmom@bn live params).
Scales: x main_scale 1.156 (live) and x 1.156*1.2 (RLG's live heat). Samples: 2021-26 and 2025-26. P(17-d compounded <= -9.3 %): (i) empirical overlapping windows, (ii) 5-d block bootstrap (20k).
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_ldd -> research/is3/ldd_a.json"""
import json
import numpy as np, pandas as pd
from kripto import backtest as bt, data
from kripto.research import bars_per_day, default_band
from kripto.strategies import REGISTRY, _ffill_targets

cfg = json.load(open("config/strategies.json"))
p = data.load_panel("bnall", "1d"); cols = p["close"].columns
W = lambda fn, prm: _ffill_targets(REGISTRY[fn](p, **prm)).reindex(columns=cols).fillna(0.0)
flow = W("flow", cfg["flow@bn"]["params"]); bln = W("blend", cfg["blend_nested@bn"]["params"])
xs_p = cfg.get("xsmom@bn", {}).get("params", {})
xs = W("xsmom", xs_p); bl_old = W("blend", {})
slip = bt.slippage_model(p["volume"], 1)
mixes = {"NOW": 0.5 * flow + 0.5 * bln, "OLD": (flow + xs + bl_old) / 3}
LIVE, N = -0.093, 17
rng = np.random.default_rng(17)
out = {"xsmom@bn_params": xs_p, "live": LIVE, "days": N}
for mname, w in mixes.items():
    r0 = bt.run(w, p["close"], p.get("funding"), slip, band=default_band()).returns
    for sname, lo in (("2021_26", "2021-01-01"), ("2025_26", "2025-01-01")):
        r = r0.loc[lo:"2026-11-20"]
        for k in (1.156, 1.156 * 1.2):
            x = (r * k).to_numpy()
            cum = pd.Series(np.log1p(x)).rolling(N).sum().dropna()
            emp = float((np.expm1(cum) <= LIVE).mean())
            T = len(x); nb = int(np.ceil(N / 5))
            st = rng.integers(0, T - 5, (20000, nb))
            paths = np.log1p(x[(st[:, :, None] + np.arange(5)).reshape(20000, -1)[:, :N]]).sum(axis=1)
            boot = float((np.expm1(paths) <= LIVE).mean())
            key = f"{mname}_{sname}_x{k:.3f}"
            out[key] = {"vol": round(float(x.std() * np.sqrt(365)), 3), "mean_17d_pct": round(float(np.expm1(cum).mean() * 100), 2),
                        "p_emp": round(emp, 3), "p_boot": round(boot, 3), "q05_17d_pct": round(float(np.expm1(np.percentile(paths, 5)) * 100), 2)}
            print(key, out[key], flush=True)
json.dump(out, open("research/is3/ldd_a.json", "w"), indent=1)
