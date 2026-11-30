"""Paired Sharpe difference of two walk-forward results (insilico WFP 2026-11-30). Decision rules like 'adopt if OOS SR >= baseline + .1'
compare two highly correlated series; this prints the difference, the daily correlation, a 20-day block-bootstrap interval and the chance
of clearing the threshold when the true difference is 0 (shift the bootstrap to mean 0).

    .venv/bin/python -m scripts.sr_diff research/results/<new>.json research/results/<baseline>.json [--thr 0.1]

Needs 'oos_daily' (results written from 2026-11-30 on). Common days only."""
import json
import sys

import numpy as np
import pandas as pd


def series(path: str) -> pd.Series:
    d = json.load(open(path))["oos_daily"]
    return pd.Series(d["r"], index=pd.date_range(d["start"], periods=len(d["r"]), freq="D"))


def sr(x: np.ndarray) -> float:
    return float(x.mean() / x.std() * np.sqrt(365)) if x.std() > 0 else 0.0


def compare(a: pd.Series, b: pd.Series, thr: float = 0.1, reps: int = 4000, block: int = 20, seed: int = 0) -> dict:
    idx = a.index.intersection(b.index)
    x, y = a.reindex(idx).to_numpy(), b.reindex(idx).to_numpy()
    n = len(idx)
    rng = np.random.default_rng(seed)
    nb = int(np.ceil(n / block))
    diffs = np.empty(reps)
    for k in range(reps):
        st = rng.integers(0, n - block + 1, nb)
        ii = (st[:, None] + np.arange(block)).ravel()[:n]
        diffs[k] = sr(x[ii]) - sr(y[ii])
    d = sr(x) - sr(y)
    null = diffs - diffs.mean()
    return {"days": n, "sr_new": round(sr(x), 3), "sr_base": round(sr(y), 3), "diff": round(d, 3), "corr": round(float(np.corrcoef(x, y)[0, 1]), 3),
            "se": round(float(diffs.std()), 3), "ci90": [round(float(np.quantile(diffs, q)), 3) for q in (0.05, 0.95)],
            "p_clear_thr_if_equal": round(float((null >= thr).mean()), 3), "p_diff_le_0": round(float((diffs <= 0).mean()), 3)}


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    thr = float(sys.argv[sys.argv.index("--thr") + 1]) if "--thr" in sys.argv else 0.1
    print(json.dumps(compare(series(args[0]), series(args[1]), thr)))
