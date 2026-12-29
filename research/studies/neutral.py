"""NEUTRAL (interactive PC 2026-12-29). Not registered. Prereg = this docstring, committed before the run.
Flaw found by FINAL3: the per-coin limits cut the engine's targets AFTER they were built, and nothing restores the balance. With shorts capped at 2.25 % the book ran +.52 net long and lost 23 % in 2022.
The live caps (short 4.7 %, long 25 %) cut too, the more the larger the vol target.
FIX: whatever net exposure the caps add or remove is put back in BTC: w_BTC -= (net after caps - net before caps); BTC may then reach +-1.0 (it is the hedge, the most liquid market). Gross limit 3 after it.
MEASURE at vol .30 / .45 with (L) today's live caps and (T) tight caps: coin shorts <= 2.25 %, coin longs <= 10 %; each without and with the fix.
 F1 (live accounts) the fix is ADOPTED for the engine if with live caps it lifts the SR in both halves at vol .45 and does not lower it by more than .02 in any half at .30.
 F2 (new account) T + fix at vol .45 + ladder40 x1 + delisting short at 2.25 % must pass ALL of FINAL2's marks: every single coin-day > -6 %, 20 worst coin-days < 15 % of the history's profit, without the
    20 best days >= +40 %/yr, without the 10 best coins >= +40 %/yr, every year positive, late + 2x cost >= +60 %/yr, SR >= 2.11. If it fails, vol .45 with tight caps is closed for good.
BTC rows are left out of the coin-day marks and shown apart (a hedge gains where its coins lose).
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.neutral -> research/is3/neutral.json"""
import json

import numpy as np
import pandas as pd

from kripto import backtest as bt, one
from kripto.research import effective_minima
from research.studies import dac as D
from research.studies.one2 import legs_live
from research.studies.one3 import boot
from research.studies.own1000 import A, B, ladders
from research.studies.own2 import panel

p = panel()
c, F = p["close"], p["funding"].fillna(0.0)
hold = (c.pct_change(fill_method=None).fillna(0.0) - F).to_numpy()
slip = bt.slippage_model(p["volume"], 1)
mw = (effective_minima(c, "bnall") / 1000).fillna(0.0).to_numpy()
L = legs_live(p, one.FLOW, 100)
idx = c.loc[A:B].index
ev = ladders(idx)
big = [k for k in ("BTC", "ETH") if k in c.columns]
alts = [k for k in c.columns if k not in big]


def book(V, short, long, fix):
    raw = one.combine(L, hold, V)                                     # before any limit
    w = raw.copy()
    w[alts] = w[alts].clip(-short, long)
    w[big] = w[big].clip(-.35, .35)
    if fix:
        w["BTC"] = (w["BTC"] - (w.sum(axis=1) - raw.sum(axis=1))).clip(-1.0, 1.0)
    g = w.abs().sum(axis=1)
    w = w.mul((3 / g).where(g > 3, 1.0), axis=0)
    return w.where((w.abs() >= mw) | (w == 0), 0.0)


run = lambda w, m=1.0: bt.run(w.loc[A:B], c.loc[A:B], F.loc[A:B], slip.loc[A:B], band=.01, fee=5e-4, cost_mult=m)
hv = lambda r: {h: D.sr(r.loc[a:z]) for h, (a, z) in D.HALVES.items()}
btc = c["BTC"].pct_change(fill_method=None).reindex(idx)
out, E = {}, {}
for V in (.30, .45):
    for nm, s, l in (("L", .047, .252), ("T", .0225, .10)):
        for fix in (False, True):
            w = book(V, s, l, fix)
            b = run(w)
            E[V, nm, fix] = (w, b)
            r = b.returns
            k = f"V{int(V * 100)}_{nm}{'_fix' if fix else ''}"
            out[k] = {**D.st(r), **hv(r), "net": round(float(b.weights.sum(axis=1).mean()), 2), "net_max": round(float(b.weights.sum(axis=1).abs().max()), 2), "corr_BTC": round(float(r.corr(btc)), 2),
                      "gross": round(float(b.gross.mean()), 2), "2022%": round(float((1 + r.loc["2022"]).prod() - 1) * 100, 1)}
            print(k, json.dumps(out[k]), flush=True)
h = list(D.HALVES)
out["F1_ADOPT"] = bool(all(out["V45_L_fix"][x] > out["V45_L"][x] for x in h) and all(out["V30_L_fix"][x] >= out["V30_L"][x] - .02 for x in h))
w, b = E[.45, "T", True]
q = .0225 / .047
s, s2 = ev["ladder40", 1] + q * ev["delist6", 1], ev["ladder40", 2] + q * ev["delist6", 2]
r = b.returns + s
cd = (b.weights * pd.DataFrame(hold, c.index, c.columns).loc[A:B])
con = cd.sum().sort_values(ascending=False)
w10 = w.copy(); w10[[k for k in con.index if k != "BTC"][:10]] = 0.0
x = cd.drop(columns=["BTC"])
v = x.to_numpy().ravel()
o = np.argsort(v)
at = lambda i: [str(x.index[i // x.shape[1]].date()), x.columns[i % x.shape[1]], round(float(v[i]) * 100, 1)]
ann = lambda z: D.st(z)["ann%"]
yr = {int(y): round(float((1 + g).prod() - 1) * 100) for y, g in r.groupby(r.index.year)}
n = out["F2"] = {**D.st(r), **hv(r), "by_year%": yr, "worst_coin_days%": [at(i) for i in o[:6]], "best_coin_days%": [at(i) for i in o[::-1][:3]], "worst_BTC_day%": round(float(cd["BTC"].min()) * 100, 1),
     "20_worst_share_of_profit": round(float(-v[o[:20]].sum() / r.sum()), 3), "without_20_best_days": ann(r.drop(r.sort_values().index[-20:])), "without_10_best_coins": ann(run(w10).returns + s),
     "late_2x_cost": ann(run(w.shift(1), 2.0).returns + s2), "no_ladder": ann(b.returns), "since_2026-11-10%": round(float((1 + r.loc["2026-11-10":]).prod() - 1) * 100, 1),
     "worst_12_months%": round(float((1 + r).rolling(365).apply(np.prod, raw=True).min() - 1) * 100, 1), "halved": boot(r), "cut_a_third": boot(r, .67), "as_tested": boot(r, 1.0)}
n["FAILED"] = [k for k, bad in {"coin-day": v.min() <= -.06, "20 worst": n["20_worst_share_of_profit"] >= .15, "20 best days": n["without_20_best_days"] < 40, "10 best coins": n["without_10_best_coins"] < 40,
                                "years": min(yr.values()) <= 0, "late + costs": n["late_2x_cost"] < 60, "SR": n["SR"] < 2.11}.items() if bad]
for k, z in n.items():
    print(" ", k, json.dumps(z, default=float))
print("F1_ADOPT", out["F1_ADOPT"], "F2_BUILD", not n["FAILED"])
n["daily"] = {"start": str(r.index[0].date()), "r": [round(float(z), 6) for z in r]}
json.dump(out, open("research/is3/neutral.json", "w"), indent=1, default=float)
