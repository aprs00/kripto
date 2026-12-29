"""CSM2 (interactive PC 2026-12-29): second and last round of the combined-signal model. Not registered. Prereg = this docstring, committed before the run.

CSM round 1 (csm.json): rank IC .09 (t 10) but every model lost money (SR -.14 / -.54 / -.25), also before costs. Diagnosis: the largest weights are short
volatility, range and max-day (lottery coins). They fall in the MEDIAN and explode in the MEAN; a rank target cannot see that, and equal dollars put most risk
there. The shuffled-day null still had IC .06: most of the rank skill is this one standing tilt, not 26 signals.
Changes (standard practice, both decided by the diagnosis, no knob searched):
  target = next-5-day holder return, minus the day's mean, divided by the coin's 60-d vol (a MEAN in risk units, tails kept);
  positions = 15 long / 15 short sized by 1 / vol60 inside each side (each side .5 of equity, a name at most .047), so one wild coin cannot dominate.
  R1 ridge as round 1 M1.   R2 = R1 with each day's prediction made neutral to the ranks of vol60, beta60 and $ volume (regression residual).
Everything else (features, universe, monthly expanding refit, KEEP 35, costs, funding, halves) as in csm.py.
The 2022-26 results of round 1 have been seen, so the bar is higher: PASS = net SR >= 1.2 in BOTH halves, >= .8 at 2x cost and one day late, positive without the
10 best days. A pass earns a forward paper book only. A fail closes the daily combined model on these 26 features; no third round on this data.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.csm2 -> research/is3/csm2.json
"""
import json

import numpy as np
import pandas as pd

from kripto import backtest as bt
from kripto import data
from kripto.research import default_band
from research.studies import csm as C

CAP = .047


def main():
    p = {k: v.loc["2020-01-01":"2026-12-28"] for k, v in data.load_panel("bnall", "1d").items()}
    c = p["close"]
    F, uni = C.features(p)
    names, idx, cols = list(F), c.index, c.columns
    vol = F["vol60"].to_numpy(float)
    X, U = C.ranks(F, uni), uni.to_numpy()
    del F
    hold = c.pct_change(fill_method=None) - p["funding"].fillna(0.0)
    fwd = hold.fillna(0.0)[::-1].rolling(C.H, min_periods=C.H).sum()[::-1].shift(-1).where(c.notna() & uni)
    Yret = fwd.sub(fwd.mean(axis=1), axis=0).to_numpy(float)
    Y = Yret / np.where(vol > 0, vol, np.nan)
    pred, beta = C.predict(X, Y, U, idx, "ridge")
    neu = np.full_like(pred, np.nan)
    ix = [names.index(k) for k in ("vol60", "beta60", "dvol")]
    for t in range(idx.get_loc(C.FIRST), len(idx)):
        g = np.isfinite(pred[t])
        if g.sum() >= 30:
            Z = np.column_stack([np.ones(g.sum()), X[t][g][:, ix]]).astype(float)
            neu[t, g] = pred[t, g] - Z @ np.linalg.lstsq(Z, pred[t, g].astype(float), rcond=None)[0]
    slip = bt.slippage_model(p["volume"], 1)
    out = {"end": str(idx[-1].date())}
    for nm, q in (("R1_ridge", pred), ("R2_neutral", neu)):
        S = np.sign(C.book(q, idx, cols).to_numpy())
        iv = np.where(S != 0, 1 / np.where(vol > 0, vol, np.nan), 0.0)
        iv = np.where(np.isfinite(iv), iv, 0.0)
        W = np.zeros_like(iv)
        for sg in (1, -1):
            a = np.where(S == sg, iv, 0.0)
            W += sg * np.minimum(.5 * a / np.maximum(a.sum(1, keepdims=True), 1e-12), CAP)
        W = pd.DataFrame(W, idx, cols).loc["2022":]
        run = lambda w, m=1.0: bt.run(w, c.loc["2022":], p["funding"].loc["2022":], slip.loc["2022":], band=default_band(), fee=5e-4, cost_mult=m)
        base, x2, late, free = run(W), run(W, 2.0), run(W.shift(1)), run(W, 0.0)
        r = base.returns
        ic = pd.DataFrame(q, idx, cols).corrwith(pd.DataFrame(Yret, idx, cols), axis=1, method="spearman").loc["2022":]
        o = out[nm] = {"IC": round(float(ic.mean()), 4), "all": C.st(base), **{h: C.st(C.cut(base, a, b)) for h, (a, b) in C.HALVES.items()},
                       "by_year_SR": {int(y): C.sr(g) for y, g in r.groupby(r.index.year)}, "by_year%": {int(y): round(float((1 + g).prod() - 1) * 100, 1) for y, g in r.groupby(r.index.year)},
                       "before_costs_SR": C.sr(free.returns), "SR_2x_cost": C.sr(x2.returns), "SR_1_day_late": C.sr(late.returns),
                       "sum%_without_10_best_days": round(float(r.sort_values().iloc[:-10].sum()) * 100, 1),
                       "corr_BTC": round(float(r.corr(c["BTC"].pct_change(fill_method=None).reindex(r.index))), 2)}
        o["PASS"] = bool(all(o[h]["SR"] >= 1.2 for h in C.HALVES) and o["SR_2x_cost"] >= .8 and o["SR_1_day_late"] >= .8 and o["sum%_without_10_best_days"] > 0)
        o["daily"] = {"start": str(r.index[0].date()), "r": [round(float(x), 6) for x in r]}
        print(nm, json.dumps({k: v for k, v in o.items() if k != "daily"}), flush=True)
    out["weights_now"] = {names[i]: round(float(beta[i]), 3) for i in np.argsort(-np.abs(beta))[:12]}
    print(out["weights_now"])
    json.dump(out, open("research/is3/csm2.json", "w"), indent=1)


if __name__ == "__main__":
    main()
