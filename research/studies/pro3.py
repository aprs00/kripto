"""PRO3 (interactive PC 2026-12-29): attacks on conquer2 (engine vol .30 + 3x ladder40 + delist6). Not registered; written before the run, nothing is chosen from it.
 a every ladder order 50 bp / 100 bp worse;  b without the 50 best ladder fills;  c no ladder profit at all (its fills break even);  d engine a day late and at 2x cost;  e a, b (50 bp) and d together.
 HOLDS UP if a at 100 bp and b stay above +50 %/yr as tested, and e stays positive in at least 5 of 6 years.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.pro3 -> research/is3/pro3.json"""
import json

import numpy as np
import pandas as pd

from kripto import backtest as bt, one
from kripto.research import effective_minima
from research.studies import best1 as Z, dac as D
from research.studies.one2 import combine, legs_live
from research.studies.one3 import boot
from research.studies.own1000 import A, B, NEW, ladders
from research.studies.own2 import panel

p = panel()
c, F = p["close"], p["funding"].fillna(0.0)
hold = (c.pct_change(fill_method=None).fillna(0.0) - F).to_numpy()
slip = bt.slippage_model(p["volume"], 1)
mw = (effective_minima(c, "bnall") / 1000).fillna(0.0).to_numpy()
W = combine(legs_live(p, one.FLOW, 100), hold, .30)
W = W.where((W.abs() >= mw) | (W == 0), 0.0)
run = lambda w, m=1.0: bt.run(w.loc[A:B], c.loc[A:B], F.loc[A:B], slip.loc[A:B], band=.01, fee=5e-4, cost_mult=m).returns
idx = c.loc[A:B].index
k = Z.LF.kept_idx(Z.L2.universe()[2])
k = k[(k.time >= pd.Timestamp(A, tz="UTC")) & (k.time < pd.Timestamp(NEW, tz="UTC"))]
L = pd.DataFrame(json.load(open("research/is3/ladf.json"))["ladder40@bn"]["list"], columns=["t", "c", "net"])
tm = pd.concat([k.time, pd.to_datetime(L.t, utc=True)], ignore_index=True)
net = np.r_[(k.h60 - Z.RK.COST - k.slip).to_numpy(), L.net.to_numpy() / 100]


def lad(extra=0.0, drop=0, zero=False):
    x = net - extra - (net.mean() if zero else 0.0)
    m = np.ones(len(x), bool)
    m[np.argsort(-x)[:drop]] = False
    return pd.Series(x[m] * .029 * 3, tm[m].dt.floor("D")).groupby(level=0).sum().reindex(idx).fillna(0.0)


ev = ladders(idx)
dl, base = ev["delist6", 1], run(W)
assert abs(lad().sum() - 3 * ev["ladder40", 1].sum()) < .02, (lad().sum(), 3 * ev["ladder40", 1].sum())
bad = run(W.shift(1), 2.0)
C = {"as built": base + lad() + dl, "a ladder 50 bp worse": base + lad(.005) + dl, "a ladder 100 bp worse": base + lad(.01) + dl, "b without the 50 best ladder fills": base + lad(drop=50) + dl,
     "c ladder breaks even": base + lad(zero=True) + dl, "d engine a day late, 2x cost": bad + lad() + dl, "e all together": bad + lad(.005, 50) + dl}
out = {"ladder_fills": len(net), "ladder_mean_bp": round(net.mean() * 1e4)}
for n, r in C.items():
    out[n] = {**D.st(r), "years": {int(y): round(float((1 + g).prod() - 1) * 100) for y, g in r.groupby(r.index.year)}, "halved_median_year%": boot(r)["median_year%"]}
    print(f"{n:38s}", json.dumps(out[n]))
out["HOLDS_UP"] = bool(out["a ladder 100 bp worse"]["ann%"] > 50 and out["b without the 50 best ladder fills"]["ann%"] > 50 and sum(v > 0 for v in out["e all together"]["years"].values()) >= 5)
print("HOLDS_UP", out["HOLDS_UP"], out["ladder_fills"], out["ladder_mean_bp"])
json.dump(out, open("research/is3/pro3.json", "w"), indent=1)
