"""ONE3 (interactive PC 2026-12-29): the two repairs of ONE2's failure under the same attacks and the same marks. Not registered. Prereg = this docstring, before the run.

ONE2: with live's 60-coin universe the CSM leg earns nothing (SR 0; 1.1 on 100 coins), the engine is SR 1.69 (halves 2.17 / 1.21), and three marks failed.
 X  three legs, universe 100 (live must fetch 100 coins instead of 60);     Y  two legs (blend, flow), universe 60 as live is today.
Marks (as ONE2): both halves >= 1.3, late >= 1.2, 2x cost >= 1.2, without the 10 best coins >= 1.0, every leave-one-out >= 1.1 (Y: judged on its two legs alone >= .9, since leaving one
 out leaves one), best of 10 scrambles below the real SR.
CHOICE: the form with fewer broken marks; on a tie the larger SR in its WORSE half. The account = that engine + ladder40 + delist6 at V .25 / .40 / .55, with halved-mean bootstrap as in ONE.
 V for the paper account: ONE's rule again (smallest V whose halved-mean median first year is >= +50 %), at most .55.
Honest count: this is the third look at the same history today; the forward paper record is the only clean judge.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.one3 X|Y -> research/is3/one3_*.json
"""
import json
import sys

import numpy as np
import pandas as pd

from kripto import backtest as bt
from kripto.research import effective_minima
from research.studies import dac as D
from research.studies.one2 import combine, legs_live
from research.studies.own1000 import A, B, ladders
from research.studies.own2 import panel


def boot(r, cut=.5, n=5000, bl=20):
    rng = np.random.default_rng(21)
    x = r.to_numpy() - r.mean() * (1 - cut)
    s = rng.integers(0, len(x) - bl, (n, 365 // bl + 1))
    y = np.concatenate([x[s[:, i:i + 1] + np.arange(bl)] for i in range(s.shape[1])], 1)[:, :365]
    e = np.cumprod(np.maximum(1 + y, 1e-9), 1)
    dd = (e / np.maximum.accumulate(np.maximum(e, 1.0), 1)).min(1) - 1
    q = e[:, -1] - 1
    return {"median_year%": round(float(np.median(q)) * 100), "P_year>=50%": round(float((q >= .5).mean()), 2), "P_year<0": round(float((q < 0).mean()), 2), "P_dd>50%": round(float((dd < -.5).mean()), 2),
            "median_dd%": round(float(np.median(dd)) * 100), "bad_year_1_in_10%": round(float(np.quantile(q, .1)) * 100), "good_year_1_in_10%": round(float(np.quantile(q, .9)) * 100)}


def main(form):
    p = panel()
    c, F = p["close"], p["funding"].fillna(0.0)
    slip = bt.slippage_model(p["volume"], 1)
    params = json.load(open("config/strategies.json"))["flow@bn"].get("params", {})
    hold = (c.pct_change(fill_method=None).fillna(0.0) - F).to_numpy()
    L = legs_live(p, params, 100 if form == "X" else 60)
    if form == "Y":
        L.pop("csm")
    mw = (effective_minima(c, "bnall") / 1000).fillna(0.0)

    def run(w, m=1.0, mins=True):
        if mins:
            w = w.where((w.abs() >= mw.to_numpy()) | (w == 0), 0.0)
        return bt.run(w.loc[A:B], c.loc[A:B], F.loc[A:B], slip.loc[A:B], band=.01, fee=5e-4, cost_mult=m)
    W = combine(L, hold)
    b = run(W)
    r = b.returns
    yr = lambda x: {int(y): round(float((1 + g).prod() - 1) * 100, 1) for y, g in x.groupby(x.index.year)}
    con = (b.weights * pd.DataFrame(hold, c.index, c.columns).loc[A:B]).sum().sort_values(ascending=False)
    w10 = W.copy(); w10[[k for k in con.index if k != "BTC"][:10]] = 0.0
    out = {"engine": {**D.st(r), "halves": {h: D.sr(r.loc[a:z]) for h, (a, z) in D.HALVES.items()}, "by_year%": yr(r), "gross": round(float(b.gross.mean()), 2),
                      "names": round(float((b.weights.abs() > 0).sum(axis=1).mean()), 1), "cost%/y": round(float(b.costs.mean() * 36500), 1)},
           "late": D.sr(run(W.shift(1)).returns), "2x_cost": D.sr(run(W, 2.0).returns), "without_10_best": D.sr(run(w10).returns),
           "leave_one_out": {k: D.sr(run(combine({a: x for a, x in L.items() if a != k}, hold)).returns) for k in L}, "legs_alone": {k: D.sr(run(combine({k: L[k]}, hold)).returns) for k in L}}
    print(form, json.dumps(out), flush=True)
    rng = np.random.default_rng(2)
    rk = p["volume"].rolling(30, min_periods=5).mean().rank(axis=1, ascending=False).to_numpy()
    ok, w0, btc, sc = c.notna().to_numpy(), W.to_numpy(), c.columns.get_loc("BTC"), []
    for _ in range(10):
        x = np.zeros_like(w0)
        for t in range(0, len(w0), 14):
            u = np.flatnonzero(ok[t] & np.isfinite(rk[t])); u = u[u != btc]; o = u[np.argsort(rk[t][u])]
            m = np.arange(w0.shape[1])
            for g in np.array_split(o, max(1, len(o) // 25)):
                m[g] = rng.permutation(g)
            x[t:t + 14][:, m] = w0[t:t + 14]
        x[:, btc] = w0[:, btc]
        sc.append(D.sr(run(pd.DataFrame(x, c.index, c.columns), mins=False).returns))
    out["scrambled"] = {"mean": round(float(np.mean(sc)), 2), "best": max(sc)}
    lo = min(out["leave_one_out"].values()) >= 1.1 if form == "X" else min(out["legs_alone"].values()) >= .9
    out["broken_by"] = [k for k, bad in {"halves": min(out["engine"]["halves"].values()) < 1.3, "late": out["late"] < 1.2, "2x cost": out["2x_cost"] < 1.2, "10 best coins": out["without_10_best"] < 1.0,
                                         "legs": not lo, "scramble": max(sc) >= out["engine"]["SR"]}.items() if bad]
    ev = ladders(r.index)
    s = ev["ladder40", 1] + ev["delist6", 1]
    for V in (.25, .40, .55):
        bb = run(combine(L, hold, V))
        x = bb.returns + s
        o = out[f"account_V{int(V * 100)}"] = {**D.st(x), "halves": {h: D.sr(x.loc[a:z]) for h, (a, z) in D.HALVES.items()}, "by_year%": yr(x), "gross": round(float(bb.gross.mean()), 2),
                                               "last_12_months%": round(float((1 + x.iloc[-365:]).prod() - 1) * 100, 1), "worst_12_months%": round(float((1 + x).rolling(365).apply(np.prod, raw=True).min() - 1) * 100, 1),
                                               "since_2026-11-10%": round(float((1 + x.loc["2026-11-10":]).prod() - 1) * 100, 1), "halved": boot(x), "as_tested": boot(x, 1.0)}
        print(f"V{int(V * 100)}", json.dumps(o), flush=True)
        o["daily"] = {"start": str(x.index[0].date()), "r": [round(float(z), 6) for z in x]}
    print("scrambled", out["scrambled"], "BROKEN BY", out["broken_by"])
    json.dump(out, open(f"research/is3/one3_{form}.json", "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1])
