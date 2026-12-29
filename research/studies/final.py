"""FINAL (interactive PC 2026-12-29): engine3 at vol .45 + ladder40 x1 + delist6, the cell of ENG's size table that keeps the owner's new rule ("i do not want to risk losing everything on few trades"):
one-hour bound (every leg at that hour's worst price together with a full ladder book) >= -50 %. Not registered; this script only measures how concentrated its risk and profit are, on real data.
MARKS, written before the run: no single coin ever cost more than 10 % of the account in a day; the 20 worst coin-days together cost less than 60 % of ONE average year's profit; without the 20 best days
still >= +40 %/yr; without the 10 best coins still >= +40 %/yr; every year positive; a day late and at 2x costs together still >= +60 %/yr. All must hold, else it is not built.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.final -> research/is3/final.json"""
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
W = W.where((W.abs() >= mw) | (W == 0), 0.0)
run = lambda w, m=1.0: bt.run(w.loc[A:B], c.loc[A:B], F.loc[A:B], slip.loc[A:B], band=.01, fee=5e-4, cost_mult=m)
ev = ladders(c.loc[A:B].index)
s = ev["ladder40", 1] + ev["delist6", 1]
s2 = ev["ladder40", 2] + ev["delist6", 2]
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
       "no_ladder_profit_ann%": ann(b.returns + ev["delist6", 1]), "worst_days%": {str(k.date()): round(float(x) * 100, 1) for k, x in r.sort_values().iloc[:5].items()},
       "since_2026-11-10%": round(float((1 + r.loc["2026-11-10":]).prod() - 1) * 100, 1), "stop_at_-40%": {f"cut_{q}%": boot(1 - q / 100, .40) for q in (50, 33, 0)}, "stop_at_-50%": {f"cut_{q}%": boot(1 - q / 100, .50) for q in (50, 33)}}
fail = [k for k, bad in {"coin-day": v.min() <= -.10, "20 worst": -v[o[:20]].sum() >= .6 * r.mean() * 365, "20 best days": out["without_20_best_days_ann%"] < 40, "10 best coins": out["without_10_best_coins_ann%"] < 40,
                         "years": min(out["tested"]["by_year%"].values()) <= 0, "late + costs": out["late_and_2x_cost_ann%"] < 60}.items() if bad]
out["FAILED"], out["BUILD"] = fail, not fail
print(json.dumps(out, indent=1, default=float))
json.dump(out, open("research/is3/final.json", "w"), indent=1, default=float)
