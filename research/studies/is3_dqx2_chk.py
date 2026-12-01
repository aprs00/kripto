"""DQX2 b check (insilico 12-01): per-event paired P&L change from entering 1/2/4 h late (exit S-24h or entry+6h), and the books at a 1-h delay. -> research/is3/dqx2_b2.json"""
import json, numpy as np, pandas as pd, sys
sys.argv = ["x", "none"]
from research.studies import is3_dqx2 as X
from research.studies import is3_dql2 as Q
out = {}
for smp, L in (("explore", [l for l in X.unc if l["S"] <= Q.CUT]), ("confirm", [l for l in X.unc if l["S"] > Q.CUT])):
    base = {l["sym"]: float(Q.ns["leg_pnl"](X.cut(l, 0, None), 1.0).sum()) for l in L}
    for d in (1, 2, 4):
        for x in (None, 6):
            v = {l["sym"]: float(Q.ns["leg_pnl"](c, 1.0).sum()) for l in L if (c := X.cut(l, d, x)) is not None}
            b0 = {l["sym"]: float(Q.ns["leg_pnl"](c, 1.0).sum()) for l in L if (c := X.cut(l, 0, x)) is not None}
            k = [s for s in v if s in b0]; diff = np.array([v[s] - b0[s] for s in k])
            out[f"{smp}_delay{d}_exit{x or 'S-24h'}"] = {"n": len(k), "diff_mean_pp": round(float(diff.mean() * 100), 2), "diff_median_pp": round(float(np.median(diff) * 100), 2),
                                                        "t": round(float(diff.mean() / (diff.std(ddof=1) / np.sqrt(len(k)))), 2), "share_worse": round(float((diff < 0).mean()), 2)}
    for d in (1,):
        for x in (None, 6):
            LL = [c for c in (X.cut(l, d, x) for l in L) if c is not None]; dd, t = Q.run(LL)
            out[f"book_{smp}_delay1_exit{x or 'S-24h'}"] = {k2: v2 for k2, v2 in Q.stats(dd, t).items() if k2 != "by_year"}
for k, v in out.items(): print(k, v)
json.dump(out, open("research/is3/dqx2_b2.json", "w"), indent=1)
