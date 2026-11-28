"""CTP: power of a forward judge on carry_trend's funding income (CTF). bnall 1d, new engine (settle_delisted). a: daily funding P&L per unit gross
2024-26: mean, sd, AC1, rolling 30/60/90-d window means vs 0.5x the full mean (false-fail rate) + 10-d block bootstrap; b: same-days live-proxy
(rebalance one day late) minus backtest: HAC MDE at 30/60/90 d. Not registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_ctp -> research/is3/ctp_ab.json"""
import json
import numpy as np, pandas as pd
from kripto import backtest as bt, data
from kripto.strategies import REGISTRY


def hac_var(x, L=10):
    x = x - x.mean(); v = float((x * x).mean())
    for l in range(1, L + 1):
        v += 2 * (1 - l / (L + 1)) * float((x[l:].to_numpy() * x[:-l].to_numpy()).mean())
    return v


p = data.load_panel("bnall", "1d"); c = p["close"]
slip = bt.slippage_model(p["volume"], 1)
w = REGISTRY["carry_trend"](p)
runs = {"bt": bt.run(w, c, p["funding"], slip, band=0.01, fee=5e-4), "late1": bt.run(w.shift(1), c, p["funding"], slip, band=0.01, fee=5e-4)}
fpu = {k: (r.funding / r.gross.replace(0, np.nan)).loc["2024":].dropna() for k, r in runs.items()}
f = fpu["bt"]; m = float(f.mean())
out = {"a": {"days": len(f), "mean_bp": round(m * 1e4, 2), "median_bp": round(float(f.median() * 1e4), 2), "sd_bp": round(float(f.std() * 1e4), 1),
             "ac1": round(float(f.autocorr(1)), 3), "by_year_mean_bp": {int(y): round(float(g.mean() * 1e4), 2) for y, g in f.groupby(f.index.year)}}}
rng = np.random.default_rng(7); x = f.to_numpy()
for n in (30, 60, 90):
    roll = f.rolling(n).mean().dropna()
    bs = []
    for _ in range(4000):
        st = rng.integers(0, len(x) - 10, size=int(np.ceil(n / 10)))
        bs.append(np.concatenate([x[s:s + 10] for s in st])[:n].mean())
    bs = np.array(bs)
    out["a"][f"{n}d"] = {"rolling_share_below_half": round(float((roll < 0.5 * m).mean()), 3), "rolling_p10_bp": round(float(roll.quantile(.1) * 1e4), 2),
                         "boot_share_below_half": round(float((bs < 0.5 * m).mean()), 3), "boot_share_below_zero": round(float((bs < 0).mean()), 3)}
d = (fpu["late1"] - fpu["bt"]).dropna(); lrv = hac_var(d)
out["b"] = {"corr_late_vs_bt": round(float(fpu["late1"].corr(fpu["bt"])), 3), "mean_diff_bp": round(float(d.mean() * 1e4), 2), "sd_diff_bp": round(float(d.std() * 1e4), 1),
            "mde_bp": {n: round(2 * np.sqrt(lrv / n) * 1e4, 2) for n in (30, 60, 90)},
            "mde_over_half_mean": {n: round(2 * np.sqrt(lrv / n) / (0.5 * m), 2) for n in (30, 60, 90)}}
print(json.dumps(out, indent=1))
json.dump(out, open("research/is3/ctp_ab.json", "w"), indent=1)
