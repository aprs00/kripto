"""DKS (insilico 11-30): P(kill) of the DSQ event book at 7.5 %/event over 1 year. Per event (92 uncrowded, explore + confirm, DSZ leg model at f = 1):
total P&L and its worst intra-hold mark (MAE). 1-year paths: settlement days drawn with replacement (whole batches) at the 12-month rate (2.67 days/month,
Poisson count), events in a day applied together; path DD checks equity + f * sum(MAE of the day's events) before booking the day's totals (conservative:
the day's MAEs add as if simultaneous; other open events' marks ignored). Null: every event's P&L and MAE shifted so the median P&L = 0. Not registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dks -> research/is3/dks.json"""
import json, sys
import numpy as np, pandas as pd
sys.argv = [sys.argv[0]]
src = open("research/studies/is3_dsz.py").read()
ns = {}
exec(src[:src.index("ev = []")], ns)          # legs_of, leg_pnl, constants only
ev = []
for f in ("research/is3/dsq_b2.json", "research/is3/dsq_confirm.json"):
    ev += json.load(open(f))["uncrowded"]["events"]
L = ns["legs_of"](ev)
rows = []
for l in L:
    p = ns["leg_pnl"](l, 1.0).cumsum()
    rows.append({"day": str(l["S"].date()), "tot": float(p.iloc[-1]), "mae": float(min(p.min(), 0.0))})
R = pd.DataFrame(rows)
F, RATE, B = 0.075, 2.67 * 12, 20000
rng = np.random.default_rng(11)

def sim(R):
    days = [g for _, g in R.groupby("day")]
    tot = [g.tot.to_numpy() for g in days]; mae = [g.mae.to_numpy() for g in days]
    dd, ret = [], []
    for _ in range(B):
        eq, peak, mdd = 1.0, 1.0, 0.0
        for k in rng.integers(len(days), size=rng.poisson(RATE)):
            low = eq + F * mae[k].sum()
            mdd = min(mdd, low / peak - 1)
            eq += F * tot[k].sum(); peak = max(peak, eq); mdd = min(mdd, eq / peak - 1)
        dd.append(mdd); ret.append(eq - 1)
    dd, ret = np.array(dd), np.array(ret)
    return {"P_dd<=-25%": round(float((dd <= -.25).mean()), 4), "P_dd<=-15%": round(float((dd <= -.15).mean()), 4),
            "P_dd<=-10%": round(float((dd <= -.10).mean()), 4), "median_1y_ret%": round(float(np.median(ret) * 100), 1),
            "p5_1y_ret%": round(float(np.percentile(ret, 5) * 100), 1), "median_dd%": round(float(np.median(dd) * 100), 1)}

N = R.copy(); sh = N.tot.median(); N["tot"] -= sh; N["mae"] = np.minimum(N.mae - sh, 0)
out = {"n_events": len(R), "settle_days": int(R.day.nunique()), "f": F, "days_per_year": RATE,
       "event_mae_median%": round(float(R.mae.median() * 100), 1), "event_mae_min%": round(float(R.mae.min() * 100), 1),
       "seen_edge": sim(R), "zero_edge_null": sim(N)}
print(json.dumps(out, indent=1)); json.dump(out, open("research/is3/dks.json", "w"), indent=1)
