"""Paired Sharpe difference of two walk-forward results (insilico WFP 2026-11-30). Decision rules like 'adopt if OOS SR >= baseline + .1'
compare two highly correlated series; this prints the difference, the daily correlation, a 20-day block-bootstrap interval and the chance
of clearing the threshold when the true difference is 0 (shift the bootstrap to mean 0).

    .venv/bin/python -m scripts.sr_diff research/results/<new>.json research/results/<baseline>.json [--thr 0.1]

Needs 'oos_daily' (results written from 2026-11-30 on). Common days only.
Mix rules (FLX2: 'main_bn mix = .5 x flow arm + .5 x blend_nested@bn from OOS daily returns'): --mix-new <c.json> / --mix-base <c.json>
replace that side by .5 x itself + .5 x c (daily return average on common days; each WF book is vol-targeted, so ~equal risk)."""
import json
import sys

import numpy as np
import pandas as pd


def series(path: str) -> pd.Series:
    d = json.load(open(path))["oos_daily"]
    return pd.Series(d["r"], index=pd.date_range(d["start"], periods=len(d["r"]), freq="D"))


def mix(a: pd.Series, c: pd.Series) -> pd.Series:
    idx = a.index.intersection(c.index)
    return 0.5 * a.reindex(idx) + 0.5 * c.reindex(idx)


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
    yrs = {int(yr): [round(sr(x[m]), 2), round(sr(y[m]), 2)] for yr in sorted(set(idx.year)) for m in [np.asarray(idx.year == yr)] if m.sum() >= 60}
    return {"days": n, "sr_new": round(sr(x), 3), "sr_base": round(sr(y), 3), "diff": round(d, 3), "corr": round(float(np.corrcoef(x, y)[0, 1]), 3),
            "se": round(float(diffs.std()), 3), "ci90": [round(float(np.quantile(diffs, q)), 3) for q in (0.05, 0.95)],
            "p_clear_thr_if_equal": round(float((null >= thr).mean()), 3), "p_diff_le_0": round(float((diffs <= 0).mean()), 3),
            "by_year_new_base": yrs, "years_new_ge_base": f"{sum(v[0] >= v[1] for v in yrs.values())}/{len(yrs)}"}


if __name__ == "__main__":
    av = sys.argv[1:]
    opt = {k: av[av.index(k) + 1] for k in ("--thr", "--mix-new", "--mix-base") if k in av}
    args = [a for i, a in enumerate(av) if not a.startswith("--") and (i == 0 or av[i - 1] not in opt)]
    a, b = series(args[0]), series(args[1])
    if "--mix-new" in opt:
        a = mix(a, series(opt["--mix-new"]))
    if "--mix-base" in opt:
        b = mix(b, series(opt["--mix-base"]))
    print(json.dumps(compare(a, b, float(opt.get("--thr", 0.1)))))
