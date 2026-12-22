"""W2R (insilico 12-22): the W2 pre-registered re-check. research/studies/w2_hl_flow.py load() and IC definitions UNCHANGED (log returns, rank IC across coins,
decision hours spaced H apart from the series start); only decision hours after 2026-11-25 count (prereg: pass = IC > .02 with t > 2). Cells (L=4, H=24) and (L=72, H=24).
b: resid IC (flow net of the same-window return, as w2), coin-shuffle placebo within each decision hour (300 reps), and simple-return IC.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_w2r -> research/is3/w2r.json"""
import json
import numpy as np, pandas as pd
from research.studies.w2_hl_flow import load

POST = pd.Timestamp("2026-11-26", tz="UTC")
buy, sell, c = load()
lc = np.log(c)
rng = np.random.default_rng(7)
out = {"data": f"{c.index.min()}..{c.index.max()}", "coins": int(c.shape[1])}
for L, H in ((4, 24), (72, 24)):
    b, s = buy.rolling(L).sum(), sell.rolling(L).sum()
    imb = ((b - s) / (b + s)).where((b + s) > 0)
    past = lc - lc.shift(L)
    fwd = lc.shift(-H) - lc
    fwd_s = c.shift(-H) / c - 1
    rows, plac = [], []
    for t in c.index[L::H]:
        if t < POST:
            continue
        x, y, pr, ys = imb.loc[t], fwd.loc[t], past.loc[t], fwd_s.loc[t]
        ok = x.notna() & y.notna() & pr.notna()
        if ok.sum() < 20:
            continue
        xo, yo = x[ok], y[ok]
        ic = xo.rank().corr(yo.rank())
        xr, pr_ = xo - xo.mean(), pr[ok] - pr[ok].mean()
        beta = (xr * pr_).sum() / (pr_ * pr_).sum() if (pr_ * pr_).sum() > 0 else 0.0
        icr = (xr - beta * pr_).rank().corr(yo.rank())
        q = pd.qcut(xo.rank(method="first"), 5, labels=False)
        rows.append((t, ic, icr, float(ys[ok][q == 4].mean() - ys[ok][q == 0].mean()), pr[ok].rank().corr(yo.rank()), xo.rank().corr(ys[ok].rank()), int(ok.sum())))
        xv, yr = xo.rank().to_numpy(), yo.rank().to_numpy()
        plac.append([np.corrcoef(rng.permutation(xv), yr)[0, 1] for _ in range(300)])
    r = pd.DataFrame(rows, columns=["t", "ic", "icr", "q51_simple", "past_ic", "ic_simple", "n_coins"]).set_index("t")
    P = np.array(plac).mean(axis=0)   # placebo distribution of the mean IC
    tt = lambda z: float(z.mean() / z.std() * np.sqrt(len(z))) if z.std() > 0 else float("nan")
    half = r.index[len(r) // 2]
    cell = {"n_decisions": len(r), "coins_med": int(r.n_coins.median()), "ic": round(float(r.ic.mean()), 4), "t": round(tt(r.ic), 2),
            "ic_1st": round(float(r.ic[r.index < half].mean()), 4), "ic_2nd": round(float(r.ic[r.index >= half].mean()), 4),
            "resid_ic": round(float(r.icr.mean()), 4), "resid_t": round(tt(r.icr), 2), "past_ret_ic": round(float(r.past_ic.mean()), 4),
            "ic_simple": round(float(r.ic_simple.mean()), 4), "q5_q1_simple_bp": round(float(r.q51_simple.mean() * 1e4), 1),
            "placebo_mean_ic_q05_q95": [round(float(np.quantile(P, .05)), 4), round(float(np.quantile(P, .95)), 4)],
            "placebo_p": round(float((P >= r.ic.mean()).mean()), 3),
            "mde80_ic": round(float(2.8 * r.ic.std() / np.sqrt(len(r))), 4),
            "prereg_pass": bool(r.ic.mean() > .02 and tt(r.ic) > 2)}
    out[f"L{L}_H{H}"] = cell
    print(f"L{L} H{H}", json.dumps(cell), flush=True)
json.dump(out, open("research/is3/w2r.json", "w"), indent=1)
