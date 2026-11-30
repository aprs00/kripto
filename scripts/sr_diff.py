"""Paired Sharpe difference of two walk-forward results (insilico WFP 2026-11-30). Decision rules like 'adopt if OOS SR >= baseline + .1'
compare two highly correlated series; this prints the difference, the daily correlation, a 20-day block-bootstrap interval and the chance
of clearing the threshold when the true difference is 0 (shift the bootstrap to mean 0).

    .venv/bin/python -m scripts.sr_diff research/results/<new>.json research/results/<baseline>.json [--thr 0.1]

Needs 'oos_daily' (results written from 2026-11-30 on). Common days only.
Mix rules (FLX2: 'main_bn mix = .5 x flow arm + .5 x blend_nested@bn from OOS daily returns'): --mix-new <c.json> / --mix-base <c.json>
replace that side by .5 x itself + .5 x c (daily return average on common days; each WF book is vol-targeted, so ~equal risk).
--btc <dataset> (insilico ADB 2026-11-30, after CSQH: a 'better' arm was mostly BTC beta): also print the beta of the daily difference
(new - base) to BTC's daily return on that dataset, the alpha (bp/d) and its t, and the SR difference after removing each side's own beta.
A difference that is > 30 % beta is not the improvement it claims to be."""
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


def beta_adjusted(a: pd.Series, b: pd.Series, btc: pd.Series) -> dict:
    """Beta of the daily difference a - b to btc (daily simple returns, common days), its alpha, and the SR difference of beta-removed series."""
    idx = a.index.intersection(b.index).intersection(btc.index)
    x, y, m = a.reindex(idx).to_numpy(), b.reindex(idx).to_numpy(), btc.reindex(idx).to_numpy()
    d = x - y
    beta = float(np.cov(d, m)[0, 1] / np.var(m, ddof=1))
    res = d - beta * m
    bx, by = (float(np.cov(v, m)[0, 1] / np.var(m, ddof=1)) for v in (x, y))
    return {"days": len(idx), "diff_beta": round(beta, 4), "diff_mean_bp": round(float(d.mean() * 1e4), 3),
            "beta_part_of_diff": round(float(beta * m.mean() / d.mean()), 3) if d.mean() != 0 else None,
            "alpha_bp": round(float(res.mean() * 1e4), 3), "alpha_t": round(float(res.mean() / (res.std() / np.sqrt(len(res)))), 2),
            "beta_new": round(bx, 3), "beta_base": round(by, 3), "sr_diff_ex_beta": round(sr(x - bx * m) - sr(y - by * m), 3)}


def btc_daily(dataset: str) -> pd.Series:
    from kripto import data
    c = data.load_panel(dataset, "1d")["close"]["BTC"]
    r = (c / c.shift(1) - 1).dropna()
    r.index = r.index.tz_localize(None) if r.index.tz is not None else r.index
    return r


if __name__ == "__main__":
    av = sys.argv[1:]
    opt = {k: av[av.index(k) + 1] for k in ("--thr", "--mix-new", "--mix-base", "--btc") if k in av}
    args = [a for i, a in enumerate(av) if not a.startswith("--") and (i == 0 or av[i - 1] not in opt)]
    a, b = series(args[0]), series(args[1])
    if "--mix-new" in opt:
        a = mix(a, series(opt["--mix-new"]))
    if "--mix-base" in opt:
        b = mix(b, series(opt["--mix-base"]))
    print(json.dumps(compare(a, b, float(opt.get("--thr", 0.1)))))
    if "--btc" in opt:
        print(json.dumps({"beta_adjusted": beta_adjusted(a, b, btc_daily(opt["--btc"]))}))
