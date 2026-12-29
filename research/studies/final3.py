"""FINAL3 (interactive PC 2026-12-29). FINAL2 said 'no second repair'. This is one, stated openly: FINAL2 repaired the wrong side. LIGHT on 2025-12-31 was a SHORT (the coin rose about 257 %), not a
large long, so the 10 % long cap could not touch it. Not registered. Prereg = this docstring, committed before the run.
REPAIR from arithmetic, no search: a short in a coin (not BTC / ETH) <= .12 / 5.32 = 2.25 % of the account, so that a repeat of the worst one-day rise ever seen on Binance perps (+532 %, LE4) costs at
most 12 %; the 10 % long cap stays (a coin going to zero costs at most 10 %). The delisting short gets the same cap (its result scaled by 2.25 / 4.7).
MARKS: exactly FINAL2's (single coin-day > -6 %, 20 worst coin-days < 15 % of the history's profit, the two concentration cuts >= +40 %/yr, every year positive, late + 2x cost >= +60 %/yr,
SR >= 2.11). This is the last repair whatever the result.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.final3 -> research/is3/final3.json"""
import json

import numpy as np
import pandas as pd

from kripto import backtest as bt, one
from kripto.research import effective_minima
from research.studies import dac as D
from research.studies.one2 import combine, legs_live
from research.studies.own1000 import A, B, ladders
from research.studies.own2 import panel

p = panel()
c, F = p["close"], p["funding"].fillna(0.0)
hold = (c.pct_change(fill_method=None).fillna(0.0) - F).to_numpy()
slip = bt.slippage_model(p["volume"], 1)
mw = (effective_minima(c, "bnall") / 1000).fillna(0.0).to_numpy()
W = combine(legs_live(p, one.FLOW, 100), hold, .45)
alts = [k for k in W.columns if k not in ("BTC", "ETH")]
W[alts] = W[alts].clip(-.0225, .10)
W = W.where((W.abs() >= mw) | (W == 0), 0.0)
run = lambda w, m=1.0: bt.run(w.loc[A:B], c.loc[A:B], F.loc[A:B], slip.loc[A:B], band=.01, fee=5e-4, cost_mult=m)
ev = ladders(c.loc[A:B].index)
s = ev["ladder40", 1] + ev["delist6", 1] * .0225 / .047
s2 = ev["ladder40", 2] + ev["delist6", 2] * .0225 / .047
b = run(W)
r = b.returns + s
ann = lambda x: D.st(x)["ann%"]
cd = b.weights * pd.DataFrame(hold, c.index, c.columns).loc[A:B]                      # coin-day contributions of the engine
v = cd.to_numpy().ravel()
o = np.argsort(v)
at = lambda i: [str(cd.index[i // cd.shape[1]].date()), cd.columns[i % cd.shape[1]], round(float(v[i]) * 100, 1)]
con = cd.sum().sort_values(ascending=False)
w10 = W.copy(); w10[[k for k in con.index if k != "BTC"][:10]] = 0.0
e = (1 + r).cumprod()
rng = np.random.default_rng(21)


def boot(cut, kill, n=10000, bl=20):
    x = r.to_numpy() - r.mean() * (1 - cut)
    st = rng.integers(0, len(x) - bl, (n, 365 // bl + 1))
    y = np.concatenate([x[st[:, i:i + 1] + np.arange(bl)] for i in range(st.shape[1])], 1)[:, :365]
    E = np.cumprod(np.maximum(1 + y, 1e-9), 1)
    dd = E / np.maximum.accumulate(np.maximum(E, 1.0), 1) - 1
    hit = (dd <= -kill).any(1)
    first = np.where(hit, (dd <= -kill).argmax(1), 364)
    q = E[np.arange(n), first] - 1                                                 # stopped for good at the kill level
    return {"median_year%": round(float(np.median(q)) * 100), "P>=100%": round(float((q >= 1).mean()), 2), "P>=50%": round(float((q >= .5).mean()), 2), "P_loss": round(float((q < 0).mean()), 2),
            "P_stopped": round(float(hit.mean()), 2), "worst_1_in_20%": round(float(np.quantile(q, .05)) * 100)}


out = {"tested": {**D.st(r), "by_year%": {int(y): round(float((1 + g).prod() - 1) * 100) for y, g in r.groupby(r.index.year)}, "halves": {h: D.sr(r.loc[a:z]) for h, (a, z) in D.HALVES.items()}},
       "worst_12_months%": round(float((1 + r).rolling(365).apply(np.prod, raw=True).min() - 1) * 100, 1), "months_up": round(float(((1 + r).groupby([r.index.year, r.index.month]).prod() > 1).mean()), 2),
       "coins_held": round(float((b.weights.abs() > 0).sum(axis=1).mean()), 1), "coins_traded_per_year": round(float((b.weights.diff().abs() > .003).sum().sum() / len(r) * 365)),
       "biggest_position%": round(float(b.weights.drop(columns=["BTC", "ETH"]).abs().max().max()) * 100, 1), "worst_coin_days%": [at(i) for i in o[:6]], "best_coin_days%": [at(i) for i in o[::-1][:4]],
       "sum_20_worst_coin_days%": round(float(v[o[:20]].sum()) * 100, 1), "average_year_sum%": round(float(r.mean() * 36500), 1),
       "without_20_best_days_ann%": ann(r.drop(r.sort_values().index[-20:])), "without_10_best_coins_ann%": ann(run(w10).returns + s), "late_and_2x_cost_ann%": ann(run(W.shift(1), 2.0).returns + s2),
       "no_ladder_profit_ann%": ann(b.returns + ev["delist6", 1] * .0225 / .047), "worst_days%": {str(k.date()): round(float(x) * 100, 1) for k, x in r.sort_values().iloc[:5].items()},
       "since_2026-11-10%": round(float((1 + r.loc["2026-11-10":]).prod() - 1) * 100, 1), "stop_at_-40%": {f"cut_{q}%": boot(1 - q / 100, .40) for q in (50, 33, 0)}, "stop_at_-50%": {f"cut_{q}%": boot(1 - q / 100, .50) for q in (50, 33)}}
fail = [k for k, bad in {"coin-day": v.min() <= -.06, "20 worst": -v[o[:20]].sum() >= .15 * r.sum(), "SR": out["tested"]["SR"] < 2.11, "20 best days": out["without_20_best_days_ann%"] < 40, "10 best coins": out["without_10_best_coins_ann%"] < 40,
                         "years": min(out["tested"]["by_year%"].values()) <= 0, "late + costs": out["late_and_2x_cost_ann%"] < 60}.items() if bad]
out["with_the_live_order"] = "caps are applied after the vol scaling, as kripto.paper does"
out["gross"], out["net"] = round(float(b.weights.abs().sum(axis=1).mean()), 2), round(float(b.weights.sum(axis=1).mean()), 2)
out["daily"] = {"start": str(r.index[0].date()), "r": [round(float(x), 6) for x in r]}
out["FAILED"], out["BUILD"] = fail, not fail
for k, x in out.items():
    if k != "daily":
        print(k, json.dumps(x, default=float))
json.dump(out, open("research/is3/final3.json", "w"), indent=1, default=float)
