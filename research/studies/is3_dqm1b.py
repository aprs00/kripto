"""DQM1 b (insilico 12-01): robustness of the frozen 6-h exit (DQX2) on hourly data, no choice made here: entry on time (close of the first full hour after the notice) and 1 h late;
by year, 2x costs, notice hour-of-day halves (00-11 / 12-23 UTC), X = 4/6/8 h beside 6, vs S-24h. Uncrowded (live rule) events. Not registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dqm1b -> research/is3/dqm1_b.json"""
import json, sys
import numpy as np, pandas as pd
sys.argv = ["x", "none"]
from research.studies import is3_dqx2 as X
from research.studies import is3_dql2 as Q

R = pd.DataFrame(json.load(open("research/is3/dqn.json"))["rows"]); nh = {r.sym: pd.Timestamp(r.notice).hour for r in R.itertuples()}
unc = X.unc


def ev(L, d, x, cm=1.0):
    o = {}
    for l in L:
        c = X.cut(l, d, x)
        if c is None:
            continue
        c = c | {"cost": c["cost"] * cm}
        o[l["sym"]] = (float(Q.ns["leg_pnl"](c, 1.0).sum()), str(c["b"].date()))
    return o


def summ(o):
    x = pd.Series({k: v[0] for k, v in o.items()}); day = pd.Series({k: v[1] for k, v in o.items()})
    m = x.groupby(day).mean()
    return {"n": len(x), "mean%": round(float(x.mean() * 100), 2), "median%": round(float(x.median() * 100), 2), "hit": round(float((x > 0).mean()), 2),
            "t_day": round(float(m.mean() / (m.std() / np.sqrt(len(m)))), 2) if len(m) > 2 else None, "worst%": round(float(x.min() * 100), 1)}


out = {}
for d in (0, 1):
    for x in (4, 6, 8, None):
        for cm in (1.0, 2.0):
            tag = f"delay{d}_exit{x or 'S-24h'}_cost{cm:g}x"
            o = ev(unc, d, x, cm)
            out[tag] = {"all": summ(o)}
            for y in (2024, 2025, 2026):
                out[tag][y] = summ({k: v for k, v in o.items() if any(l["sym"] == k and l["S"].year == y for l in unc)})
            out[tag]["notice_00-11"] = summ({k: v for k, v in o.items() if nh[k] < 12}); out[tag]["notice_12-23"] = summ({k: v for k, v in o.items() if nh[k] >= 12})
for k, v in out.items():
    print(k, {kk: (vv["mean%"], vv["median%"], vv["t_day"], vv["n"]) for kk, vv in v.items()})
json.dump(out, open("research/is3/dqm1_b.json", "w"), indent=1)
