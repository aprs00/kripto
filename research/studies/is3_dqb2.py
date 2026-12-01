"""DQB2 (insilico 12-01): delist_short's trailing-3d funding filter at the PUBLIC notice (dqn.json rows: 91 events with real notice times, entry = first full hour + 1 h).
a: per-event P&L (is3_dsq2.trade, unit size) vs pre-entry funding (bp/day), buckets incl. dropped ones, explore S <= 2024-12-31 / confirm 2025+; tail share; book with each bucket set (is3_dql2 run).
b: placebo: matched non-delisting coins (Binance perps still TRADING at the end, 30-d $vol rank nearest the event coin's on the entry day, 3 per event) shorted over the same hours: P&L by their own funding bucket.
Not registered. PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dqb2 [a|b] -> research/is3/dqb2_<form>.json"""
import json, sys, glob, os
import numpy as np, pandas as pd
from research.studies import is3_dql2 as Q

H = pd.Timedelta(hours=1); CUT = Q.CUT
R = pd.DataFrame(json.load(open("research/is3/dqn.json"))["rows"]); R["S_ts"] = pd.to_datetime(R.S); R["smp"] = np.where(R.S_ts <= CUT, "explore", "confirm")
src = open("research/studies/is3_dsq2.py").read(); ns = {}
exec(src[:src.index("# a settlement")], ns)
legs = Q.bn_legs(); pre = {}
for r in R.itertuples():   # pre-entry funding (bp/d) = the trade()'s pre_bp at the notice entry
    pass


def summ(x):
    x = pd.Series(x).dropna()
    if not len(x):
        return {"n": 0}
    return {"n": len(x), "mean%": round(float(x.mean() * 100), 2), "median%": round(float(x.median() * 100), 2), "hit": round(float((x > 0).mean()), 2),
            "lt-30%": int((x < -.3).sum()), "t": round(float(x.mean() / (x.std() / np.sqrt(len(x)))), 2) if len(x) > 2 else None}


form = sys.argv[1] if len(sys.argv) > 1 else "a"
out = {}
if form == "a":
    # funding at entry for each leg: trailing 72 h sum / 3 (bp/day), same as trade()
    for l in legs:
        g = pd.read_parquet(f"data/bn/funding_all/{l['sym']}.parquet"); fr = pd.Series(g.fundingRate.to_numpy(), pd.to_datetime(g.time, unit="ms", utc=True)).sort_index()
        l["pre_bp"] = float(fr[(fr.index > l["a"] - 72 * H) & (fr.index <= l["a"])].sum() / 3 * 1e4)
    D = pd.DataFrame([{"sym": l["sym"], "smp": "explore" if l["S"] <= CUT else "confirm", "pre_bp": l["pre_bp"], "bucket": l["bucket"], "pnl": l["pnl_N"]} for l in legs])
    out["by_bucket"] = {s: {b: summ(g.pnl) for b, g in D[D.smp == s].groupby("bucket")} for s in ("explore", "confirm")}
    out["by_bucket_all"] = {b: summ(g.pnl) for b, g in D.groupby("bucket")}
    D["q"] = pd.qcut(D.pre_bp, 5)
    out["dose_quintiles_all"] = [{"pre_bp": str(k), **summ(g.pnl)} for k, g in D.groupby("q", observed=True)]
    out["dose_quintiles_confirm"] = [{"pre_bp": str(k), **summ(g.pnl)} for k, g in D[D.smp == "confirm"].groupby(pd.qcut(D[D.smp == "confirm"].pre_bp, 4), observed=True)]
    out["spearman_pre_bp_pnl"] = {s: round(float(D[D.smp == s][["pre_bp", "pnl"]].corr("spearman").iloc[0, 1]), 3) for s in ("explore", "confirm")}
    sets = {"uncrowded[-10,5)": {"-10..5"}, "all": {"-10..5", ">5", "-50..-10", "<-50"}, "no_neg_crowd[-10,inf)": {"-10..5", ">5"}, "drop_gt5[-inf,5)": {"-10..5", "-50..-10", "<-50"}}
    out["books"] = {k: {s: {x: v[x] for x in v if x != "by_year"} for s, v in Q.samples([l for l in legs if l["bucket"] in b]).items()} for k, b in sets.items()}
    out["events_per_year"] = {k: {int(y): int(sum(1 for l in legs if l["bucket"] in b and l["S"].year == y)) for y in (2024, 2025, 2026)} for k, b in sets.items()}
print(json.dumps(out, indent=1, default=str))
json.dump(out, open(f"research/is3/dqb2_{form}.json", "w"), indent=1, default=str)
