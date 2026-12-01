"""DQM1 c (insilico 12-01): size for a 6-h delist_short hold by the rule written in notes.md before the run: f = min(.10 / worst single-event 6-h loss,
.10 / worst same-notice-batch summed 6-h loss) over all 66 uncrowded events, then gross <= 3 (f x max events open at once <= 3). On-time and 1-h-late entry.
Book stats per sample at f (is3_dql2.run, equity-relative). Not registered. PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dqm1c -> research/is3/dqm1_c.json"""
import json, sys
import numpy as np, pandas as pd
sys.argv = ["x", "none"]
from research.studies import is3_dqx2 as X
from research.studies import is3_dql2 as Q

R = pd.DataFrame(json.load(open("research/is3/dqn.json"))["rows"]); batch = {r.sym: r.notice for r in R.itertuples()}
out = {}
for d in (0, 1):
    L = [c | {"sym": l["sym"]} for l in X.unc if (c := X.cut(l, d, 6)) is not None]
    pnl = pd.Series({l["sym"]: float(Q.ns["leg_pnl"](l, 1.0).sum()) for l in L})
    worst_ev = float(pnl.min()); bsum = pnl.groupby(pnl.index.map(batch)).sum(); worst_b = float(bsum.min())
    hours = pd.date_range(min(l["a"] for l in L), max(l["b"] for l in L), freq="1h")
    openn = sum(((hours >= l["a"]) & (hours < l["b"])).astype(int) for l in L); maxopen = int(openn.max())
    f = min(.10 / -worst_ev, .10 / -worst_b if worst_b < 0 else np.inf, 3.0 / maxopen)
    res = {"worst_event%": round(worst_ev * 100, 1), "worst_batch_sum%": round(worst_b * 100, 1), "max_open": maxopen, "f": round(f, 3),
           "binding": ["event", "batch", "gross"][int(np.argmin([.10 / -worst_ev, .10 / -worst_b if worst_b < 0 else np.inf, 3.0 / maxopen]))]}
    for nm, LL in (("explore", [l for l in L if l["S"] <= Q.CUT]), ("confirm", [l for l in L if l["S"] > Q.CUT]), ("all", L)):
        LL = [l | {"f": f} for l in LL]
        dd, t = Q.run(LL, maxn=99)
        res[nm] = {k: v for k, v in Q.stats(dd, t).items() if k != "by_year"} | {"by_year": {y: v["ret%"] for y, v in Q.stats(dd, t)["by_year"].items()}}
    res["twin_200_usd_per_event"] = round(200 * f, 1)
    out[f"delay{d}"] = res
# reference: the frozen S-24h spec at 7.5 % (DQL2 baseline)
dd, t = Q.run(X.unc); out["ref_S-24h_7.5pct_all"] = {k: v for k, v in Q.stats(dd, t).items() if k != "by_year"}
print(json.dumps(out, indent=1, default=str)); json.dump(out, open("research/is3/dqm1_c.json", "w"), indent=1, default=str)
