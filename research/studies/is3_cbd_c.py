"""CBD c (insilico 2026-11-30): where does carry@bn's live 4-day loss (-13.2 %, peak-to-now -14.5 %) sit in the shipped config's bnall 1d backtest?
Shipped params from config/strategies.json (carry@bn). Descriptive replay (logged config; not registered). Rolling 4-day compounded returns,
worst windows (and the coin that drove each), and P(kill: -25 % from peak within 30 / 90 days | starting at -14.5 %) by 10-day block bootstrap
of the daily returns (full sample and 2025-26).
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_cbd_c -> research/is3/cbd_c.json"""
import json

import numpy as np
import pandas as pd

from kripto import backtest as bt, data
from kripto.research import default_band
from kripto.strategies import REGISTRY

prm = json.load(open("config/strategies.json"))["carry@bn"].get("params") or {}
p = data.load_panel("bnall", "1d")
c = p["close"]
res = bt.run(REGISTRY["carry"](p, **prm), c, p["funding"], bt.slippage_model(p["volume"], 1), band=default_band())
r = res.returns.dropna()
r = r[r.index >= r.ne(0).idxmax()]
w = res.weights.reindex(columns=c.columns, fill_value=0.0).fillna(0.0)
cr = (c / c.shift(1) - 1).replace([np.inf, -np.inf], np.nan).fillna(0.0)
contrib = (w.shift(1).fillna(0.0) * cr)            # approximate per-coin price P&L (weights held into the bar)
r4 = (1 + r).rolling(4).apply(np.prod, raw=True) - 1
LIVE4, LIVEDD = -0.132, -0.145


def kill_prob(x: pd.Series, start_dd: float, horizon: int, reps: int = 20000, block: int = 10, seed: int = 0) -> float:
    rng = np.random.default_rng(seed)
    a = x.to_numpy()
    n = len(a)
    hits = 0
    for _ in range(reps):
        st = rng.integers(0, n - block, int(np.ceil(horizon / block)))
        path = np.concatenate([a[s:s + block] for s in st])[:horizon]
        eq = (1 + start_dd) * np.cumprod(1 + path)
        peak = np.maximum.accumulate(np.concatenate([[1.0], eq]))[1:]
        hits += bool((eq / peak <= 0.75).any() or (eq <= 0.75).any())
    return hits / reps


worst = []
r4s = r4.dropna().sort_values()
used = []
for t, v in r4s.items():
    if any(abs((t - u).days) < 6 for u in used):
        continue
    used.append(t)
    win = contrib.loc[t - pd.Timedelta(days=3):t].sum()
    worst.append({"end": str(t.date()), "ret4": round(float(v), 4), "top_coin": str(win.idxmin()), "top_coin_pnl": round(float(win.min()), 4)})
    if len(worst) >= 12:
        break
yr = r.index.year
out = {"params": prm, "days": len(r), "ann_vol": round(float(r.std() * np.sqrt(365)), 3), "sr": round(float(r.mean() / r.std() * np.sqrt(365)), 2),
       "q_live4_full": round(float((r4.dropna() <= LIVE4).mean()), 4),
       "q_live4_2025_26": round(float((r4[r4.index >= "2025-01-01"].dropna() <= LIVE4).mean()), 4),
       "n_windows_le_live4_per_year": round(float((r4s <= LIVE4).sum() / (len(r) / 365)), 2),
       "worst_4d": worst,
       "p_kill_30d_full": kill_prob(r, LIVEDD, 30), "p_kill_90d_full": kill_prob(r, LIVEDD, 90),
       "p_kill_30d_2025_26": kill_prob(r[r.index >= "2025-01-01"], LIVEDD, 30), "p_kill_90d_2025_26": kill_prob(r[r.index >= "2025-01-01"], LIVEDD, 90),
       "sr_by_year": {int(y): round(float(g.mean() / g.std() * np.sqrt(365)), 2) for y, g in r.groupby(yr)}}
json.dump(out, open("research/is3/cbd_c.json", "w"), indent=1, default=str)
print(json.dumps(out, indent=1, default=str))
