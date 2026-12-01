"""DQNM (insilico 12-01): delist_short step-entry P&L vs the move between the notice minute's OPEN and the step fill (DQSC/DQV2 convention: fill = first hh:05 >= notice + 5 min).
Outcomes = research/is3/dqv2.json (scripts.delist_ledger.score_event_step on the 77 exact notices: step_pnl to S-24h, h6_pnl 6-h exit, net of 2 x cost, funding in).
a (default): explore (S <= 2024-12-31) only + placebo (same coins, 30 random hours in [N-60 d, N-7 d] on 1h bars: pre = 1-h move, outcome = next-6-h short net). Prints NO confirm number.
b (--confirm): the rule frozen in research/is3/notes.md before this run, applied once to S > 2024-12-31. c: notice-minute volume ratio instead of the price move (--vol).
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dqnm [--confirm|--vol] -> research/is3/dqnm_<a|b|c>.json"""
import json, sys
import numpy as np, pandas as pd
from scipy.stats import spearmanr

M = pd.Timedelta(minutes=1); H = pd.Timedelta(hours=1); CUT = pd.Timestamp("2024-12-31 23:59", tz="UTC")
notice = {r["sym"]: r["notice"] for r in json.load(open("research/is3/dqn.json"))["rows"] if r["exact"]}
rows = []
for x in json.load(open("research/is3/dqv2.json"))["rows"]:
    s = x["step"]; N = pd.Timestamp(notice[x["sym"]], tz="UTC"); t = pd.Timestamp(x["fill"])
    m = pd.read_parquet(f"data/is3/dqm1/{x['sym']}.parquet"); m.index = pd.to_datetime(m.t, unit="ms", utc=True)   # minute OPEN
    o0 = float(m.o.loc[N.floor("min")]); pf = float(m.c.loc[t - M])
    before = m.v[m.index < N.floor("min") - 5 * M]
    base_v = float(before.median()) if len(before) >= 30 else float(m.v[m.index > N + 6 * H].median())
    rows.append({"sym": x["sym"], "S": pd.Timestamp(x["S"]), "N": N, "traded": bool(s.get("step_traded")), "pre": pf / o0 - 1,
                 "volx": float(m.v.loc[N.floor("min")]) / max(base_v, 1e-12), "h6": s.get("h6_pnl"), "full": s.get("step_pnl"), "cost": s.get("step_cost")})
D = pd.DataFrame(rows); D["explore"] = D.S <= CUT


def summ(v):
    v = pd.Series(v).dropna()
    return {"n": len(v), "mean%": round(v.mean() * 100, 2) if len(v) else None, "median%": round(v.median() * 100, 2) if len(v) else None,
            "worst%": round(v.min() * 100, 1) if len(v) else None, "hit": round(float((v > 0).mean()), 2) if len(v) else None}


def by_tercile(X, col, cuts):
    g = np.digitize(X[col], cuts)
    return {f"T{k + 1}": {"h6": summ(X.h6[g == k]), "full": summ(X.full[g == k]), f"{col}_range": [round(float(X[col][g == k].min()), 4), round(float(X[col][g == k].max()), 4)] if (g == k).any() else None}
            for k in range(3)}


mode = "c" if "--vol" in sys.argv else ("b" if "--confirm" in sys.argv else "a")
col = "volx" if mode == "c" else "pre"
E = D[D.explore]
cuts = list(np.quantile(E[col], [1 / 3, 2 / 3]))           # explore, all buckets (n 18)
out = {"mode": mode, "state": col, "cuts_explore_all_buckets": [round(c, 4) for c in cuts], "n_explore": len(E), "n_explore_traded": int(E.traded.sum())}
Et = E[E.traded]
out["explore_traded"] = by_tercile(Et, col, cuts)
for k in ("h6", "full"):
    v = Et[[col, k]].dropna()
    r, p = spearmanr(v[col], v[k]); out[f"explore_rank_corr_{k}"] = {"rho": round(float(r), 3), "p": round(float(p), 3), "n": len(v)}
out["explore_all_buckets"] = by_tercile(E, col, cuts)
if mode == "a":   # placebo on 1h bars, same coins, ordinary hours
    rng = np.random.default_rng(7); P = []
    for r in D.itertuples():
        h = pd.read_parquet(f"data/bn/klines_1h_all/{r.sym}.parquet", columns=["t", "c"]); c = pd.Series(h.c.to_numpy(), pd.to_datetime(h.t, unit="ms", utc=True) + H)
        cand = c.index[(c.index >= r.N - 60 * 24 * H) & (c.index <= r.N - 7 * 24 * H)]
        for t in rng.choice(cand, min(30, len(cand)), replace=False) if len(cand) else []:
            t = pd.Timestamp(t)
            if t - H in c.index and t + 6 * H in c.index:
                P.append({"pre": c[t] / c[t - H] - 1, "out": -(c[t + 6 * H] / c[t] - 1) - 2 * (r.cost or 0)})
    P = pd.DataFrame(P); pc = list(np.quantile(P.pre, [1 / 3, 2 / 3])); g = np.digitize(P.pre, pc)
    rr, pp = spearmanr(P.pre, P.out)
    out["placebo"] = {"n": len(P), "rank_corr": round(float(rr), 3), "p": round(float(pp), 4), **{f"T{k + 1}": summ(P.out[g == k]) for k in range(3)}}
if "--confirm" in sys.argv:   # DQNM b / c confirm: one look, two-sided Spearman (nothing chosen) + terciles at explore cuts + the unfiltered reference
    C = D[(~D.explore) & D.traded]
    out["confirm_traded"] = by_tercile(C, col, cuts)
    out["confirm_unfiltered"] = {"h6": summ(C.h6), "full": summ(C.full)}
    for k in ("h6", "full"):
        v = C[[col, k]].dropna(); r, p = spearmanr(v[col], v[k])
        out[f"confirm_rank_corr_{k}"] = {"rho": round(float(r), 3), "p": round(float(p), 3), "n": len(v)}
json.dump(out, open(f"research/is3/dqnm_{mode}.json", "w"), indent=1, default=str)
print(json.dumps(out, indent=1, default=str))
