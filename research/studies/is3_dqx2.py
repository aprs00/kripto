"""DQX2 (insilico 12-01): delist_short hold path at the PUBLIC notice (is3_dql2 legs, uncrowded bucket = the live rule, 66 events; all 91 beside).
a: cumulative short P&L (simple, unit size, funding in, entry cost only) by hours since entry and by share of the hold, explore S <= 2024-12-31 / confirm 2025+; tail events' worst point on the same clock.
b: exit at entry + X h (X frozen on explore: first hour where explore's median cum P&L >= 80 % of its value at S-24h, capped at the hold) vs S-24h: book SR/DD/worst on confirm, one look.
Not registered. PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dqx2 [a|b] -> research/is3/dqx2_<form>.json"""
import json, sys
import numpy as np, pandas as pd
from research.studies import is3_dql2 as Q

H = pd.Timedelta(hours=1)
legs = Q.bn_legs(); unc = [l for l in legs if l["bucket"] == "-10..5"]


def path(l):
    """cumulative short P&L per unit at each hour since entry (no exit cost), funding received."""
    px = l["px"]; r = -(px / px.iloc[0] - 1)
    f = l["fr"].groupby(l["fr"].index.ceil("h")).sum().reindex(px.index, fill_value=0.0).cumsum()   # small error ignored: short notional drifts with price
    return (r + f - l["cost"]).set_axis(((px.index - l["a"]) / H).astype(int))


form = sys.argv[1] if len(sys.argv) > 1 else "a"
out = {"n_unc": len(unc)}
P = {l["sym"]: path(l) for l in legs}
if form == "a":
    for name, L in (("explore", [l for l in unc if l["S"] <= Q.CUT]), ("confirm", [l for l in unc if l["S"] > Q.CUT])):
        hrs = [6, 12, 24, 36, 48, 72, 96, 120]
        rows = {}
        for h in hrs:
            x = [P[l["sym"]].get(h, np.nan) if P[l["sym"]].index[-1] >= h else np.nan for l in L]
            fin = [P[l["sym"]].iloc[-1] for l in L if P[l["sym"]].index[-1] >= h]
            x = np.array(x, float); ok = ~np.isnan(x)
            rows[h] = {"n_alive": int(ok.sum()), "mean%": round(float(np.nanmean(x) * 100), 2) if ok.any() else None, "median%": round(float(np.nanmedian(x) * 100), 2) if ok.any() else None,
                       "final_same_events_median%": round(float(np.median(fin) * 100), 2) if fin else None}
        shares = np.linspace(0, 1, 11)
        sh = {}
        for s in shares:
            x = [P[l["sym"]].iloc[int(round(s * (len(P[l["sym"]]) - 1)))] for l in L]
            sh[round(float(s), 1)] = {"mean%": round(float(np.mean(x) * 100), 2), "median%": round(float(np.median(x) * 100), 2)}
        out[name] = {"n": len(L), "hold_h_median": float(np.median([len(P[l["sym"]]) - 1 for l in L])), "by_hour": rows, "by_share": sh}
    out["tails"] = [{"sym": l["sym"], "S": str(l["S"]), "bucket": l["bucket"], "hold_h": len(P[l["sym"]]) - 1, "final%": round(float(P[l["sym"]].iloc[-1] * 100), 1),
                     "worst%": round(float(P[l["sym"]].min() * 100), 1), "worst_at_h": int(P[l["sym"]].idxmin()), "worst_at_share": round(float(P[l["sym"]].idxmin() / max(len(P[l["sym"]]) - 1, 1)), 2),
                     "first_below_-20%_h": int(P[l["sym"]][P[l["sym"]] < -.2].index[0]) if (P[l["sym"]] < -.2).any() else None}
                    for l in legs if P[l["sym"]].min() < -.3 or P[l["sym"]].iloc[-1] < -.3]
print(json.dumps(out, indent=1, default=str)); json.dump(out, open(f"research/is3/dqx2_{form}.json", "w"), indent=1, default=str)


def cut(l, delay_h, X):
    """leg entered delay_h hours late, covered at entry + X h (or S-24h if earlier); None if < 1 h left."""
    a = l["a"] + delay_h * H
    b = min(l["b"], a + X * H) if X else l["b"]
    if a not in l["px"].index or b <= a:
        return None
    return l | {"a": a, "b": b, "px": l["px"].loc[a:b], "fr": l["fr"][(l["fr"].index > a) & (l["fr"].index <= b)]}


if form == "b":
    ex = [l for l in unc if l["S"] <= Q.CUT]
    M = pd.concat([P[l["sym"]] for l in ex], axis=1).median(axis=1)   # median over events alive at each hour
    fin = float(np.median([P[l["sym"]].iloc[-1] for l in ex]))
    X = int(M.index[(M >= .8 * fin).to_numpy()][0])
    out.update({"explore_final_median%": round(fin * 100, 2), "X_h": X, "explore_median_path_first12%": [round(float(v) * 100, 2) for v in M.iloc[:13]]})
    conf = [l for l in unc if l["S"] > Q.CUT]
    for d in (0, 2, 4):
        for tag, x in (("S-24h", None), (f"entry+{X}h", X)):
            for nm, L in (("explore", ex), ("confirm", conf)):
                LL = [c for c in (cut(l, d, x) for l in L) if c is not None]
                dd, t = Q.run(LL)
                out[f"delay{d}_{tag}_{nm}"] = {k: v for k, v in Q.stats(dd, t).items() if k != "by_year"}
    print(json.dumps(out, indent=1, default=str)); json.dump(out, open("research/is3/dqx2_b.json", "w"), indent=1, default=str)
