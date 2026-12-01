"""DQXP (insilico 12-01): robustness of delist_short6's frozen 6-h exit at STEP entry (fill per DQV2/DQSC). Short from the fill to fill + X h, X in 1..12, net of
2 x step_cost (x2 beside), funding in (fill, fill + X]; uncrowded (step bucket) events only; explore S <= 2024-12-31 / confirm. No X is chosen here (X stays 6).
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dqxp -> research/is3/dqxp.json"""
import json
import numpy as np, pandas as pd

M = pd.Timedelta(minutes=1); H = pd.Timedelta(hours=1); CUT = pd.Timestamp("2024-12-31 23:59", tz="UTC")
XS = [1, 2, 3, 4, 5, 6, 7, 8, 10, 12]
young = {r["sym"]: r["pop"] == "young" for r in json.load(open("research/is3/dqn.json"))["rows"]}
rows = []
for x in json.load(open("research/is3/dqv2.json"))["rows"]:
    s = x["step"]
    if not s.get("step_traded"):
        continue
    t = pd.Timestamp(x["fill"]); S = pd.Timestamp(x["S"])
    m = pd.read_parquet(f"data/is3/dqm1/{x['sym']}.parquet"); px = pd.Series(m.c.to_numpy(), pd.to_datetime(m.t, unit="ms", utc=True) + M)
    g = pd.read_parquet(f"data/bn/funding_all/{x['sym']}.parquet"); fr = pd.Series(g.fundingRate.to_numpy(), pd.to_datetime(g.time, unit="ms", utc=True)).sort_index()
    r = {"sym": x["sym"], "S": S, "year": S.year, "young": young[x["sym"]], "cost": s["step_cost"]}
    for X in XS:
        te = t + X * H
        if te in px.index and te <= S - 24 * H:
            r[X] = -(px[te] / px[t] - 1) + float(fr[(fr.index > t) & (fr.index <= te)].sum()) - 2 * s["step_cost"]
    rows.append(r)
D = pd.DataFrame(rows); D["sample"] = np.where(D.S <= CUT, "explore", "confirm")
yrs = (D.S.max() - D.S.min()).days / 365.25


def summ(v, per_year):
    v = v.dropna()
    return {"n": len(v), "mean%": round(v.mean() * 100, 2), "median%": round(v.median() * 100, 2), "worst%": round(v.min() * 100, 1),
            "event_SR": round(float(v.mean() / v.std() * np.sqrt(per_year)), 2) if len(v) > 2 else None}


out = {"n_traded": len(D), "X_h": XS}
for smp in ("explore", "confirm", "all"):
    X = D if smp == "all" else D[D["sample"] == smp]
    py = len(X) / max((X.S.max() - X.S.min()).days / 365.25, .5)
    out[smp] = {f"x1_{k}h": summ(X[k], py) for k in XS} | {f"x2_{k}h": summ(X[k] - 2 * X.cost, py) for k in XS}
    same = X.dropna(subset=XS[:8])            # events with every X <= 8 h: the curve on ONE event set
    out[smp]["same_events_n"] = len(same)
    out[smp]["same_events_mean%"] = {k: round(same[k].mean() * 100, 2) for k in XS[:8]}
    m6 = same[6].mean()
    out[smp]["plateau_4_8_within_25pct_of_6"] = bool(all(abs(same[k].mean() - m6) <= .25 * abs(m6) for k in (4, 5, 7, 8)))
out["by_year_mean%"] = {int(y): {k: round(g[k].mean() * 100, 2) for k in (4, 6, 8)} | {"n": int(g[6].notna().sum())} for y, g in D.groupby("year")}
out["young_vs_seasoned_mean%"] = {("young" if yg else "seasoned"): {k: round(g[k].mean() * 100, 2) for k in (4, 6, 8)} | {"n": int(g[6].notna().sum())} for yg, g in D.groupby("young")}
json.dump(out, open("research/is3/dqxp.json", "w"), indent=1, default=str)
for smp in ("explore", "confirm", "all"):
    print(smp, out[smp]["same_events_n"], out[smp]["same_events_mean%"], "plateau", out[smp]["plateau_4_8_within_25pct_of_6"])
    print("  ", {k: (out[smp][f"x1_{k}h"]["n"], out[smp][f"x1_{k}h"]["mean%"], out[smp][f"x1_{k}h"]["median%"], out[smp][f"x1_{k}h"]["event_SR"]) for k in XS})
    print("  x2", {k: out[smp][f"x2_{k}h"]["mean%"] for k in XS})
print(out["by_year_mean%"]); print(out["young_vs_seasoned_mean%"])
