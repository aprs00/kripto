"""DQSC (insilico 12-01): delist_short spec card at STEP entry (fill = first trader step that sees the deliveryDate, DQLAT H1STEP: first hh:05 >= notice, + 5 min).
77 exact notices (dqn.json, 1-min archives data/is3/dqm1). a: frozen S-24h spec (7.5 % seasoned / 3.75 % young, bucket [-10,5), max 8) and the 6-h variant at its rule size
(f = min(.10 / worst 6-h event, .10 / worst batch, 3 / max open) at these fills, young at half) replayed; explore S <= 2024-12-31 / confirm; costs x1 / x2. b: groups. c: forward clause power.
Not registered. PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dqsc -> research/is3/dqsc.json"""
import json, os
import numpy as np, pandas as pd
from research.studies import is3_dql2 as Q

M = pd.Timedelta(minutes=1); H = pd.Timedelta(hours=1)
R = pd.DataFrame(json.load(open("research/is3/dqn.json"))["rows"]); R = R[R.exact]
legs = {l["sym"]: l for l in Q.bn_legs()}
ev = []
for r in R.itertuples():
    if r.sym not in legs or not os.path.exists(f"data/is3/dqm1/{r.sym}.parquet"):
        continue
    l = legs[r.sym]; N = pd.Timestamp(r.notice, tz="UTC")
    fs = N.floor("h") + 5 * M; fs = fs if fs >= N else fs + H; t = (fs + 5 * M).floor("min")
    m = pd.read_parquet(f"data/is3/dqm1/{r.sym}.parquet"); px = pd.Series(m.c.to_numpy(), pd.to_datetime(m.t, unit="ms", utc=True) + M)
    g = pd.read_parquet(f"data/bn/funding_all/{r.sym}.parquet"); fr = pd.Series(g.fundingRate.to_numpy(), pd.to_datetime(g.time, unit="ms", utc=True)).sort_index()
    pre = float(fr[(fr.index > t - 72 * H) & (fr.index <= t)].sum() / 3 * 1e4)
    if t not in px.index or t >= l["b"]:
        continue
    pe = float(px.loc[t]); h = Q.px1h(r.sym).c; a = t.ceil("h")
    base = l | {"a": a, "fr": fr[(fr.index > a) & (fr.index <= l["b"])], "young": r.pop == "young", "bucket_step": Q.ns["bucket"](pre) if "bucket" in Q.ns else None, "pre_bp": pre,
                "fill": t, "batch": r.notice, "S": l["S"]}
    full = base | {"px": pd.concat([pd.Series({a: pe}), h.loc[a:l["b"]].iloc[1:]])}
    t6 = t + 6 * H; e6 = None
    if t6 in px.index and t6 <= l["b"]:
        b6 = t6.ceil("h"); seg = px.loc[t:t6]
        hp = pd.Series({a: pe}); mid = h.loc[a:b6].iloc[1:-1] if b6 > a else pd.Series(dtype=float)
        e6 = base | {"b": b6, "px": pd.concat([hp, mid, pd.Series({b6: float(px.loc[t6])})]), "fr": fr[(fr.index > a) & (fr.index <= b6)]}
    ev.append({"full": full, "e6": e6})
B = lambda x: "-10..5" if -10 <= x < 5 else ("<-10" if x < -10 else ">5")
for e in ev:
    e["full"]["bucket"] = B(e["full"]["pre_bp"])
    if e["e6"]:
        e["e6"]["bucket"] = e["full"]["bucket"]
uncF = [e["full"] for e in ev if e["full"]["bucket"] == "-10..5"]
unc6 = [e["e6"] for e in ev if e["e6"] is not None and e["e6"]["bucket"] == "-10..5"]
out = {"events": len(ev), "uncrowded_full": len(uncF), "uncrowded_6h": len(unc6), "bucket_at_step_vs_hour_close_changed": None}


def book(L, size_fn, cm=1.0):
    LL = [l | {"f": size_fn(l), "cost": l["cost"] * cm} for l in L]
    o = {}
    for nm, X in (("explore", [l for l in LL if l["S"] <= Q.CUT]), ("confirm", [l for l in LL if l["S"] > Q.CUT]), ("all", LL)):
        dd, t = Q.run(X, maxn=8)
        s = Q.stats(dd, t); o[nm] = {k: v for k, v in s.items() if k != "by_year"} | {"by_year%": {y: v["ret%"] for y, v in s["by_year"].items()}}
    return o


std = lambda l: .0375 if l["young"] else .075
out["a_S-24h_frozen"] = {"x1": book(uncF, std), "x2_costs": book(uncF, std, 2.0)}
p6 = pd.Series({l["sym"]: float(Q.ns["leg_pnl"](l, 1.0).sum()) for l in unc6})
bs = p6.groupby(p6.index.map({l["sym"]: l["batch"] for l in unc6})).sum()
hours = pd.date_range(min(l["a"] for l in unc6), max(l["b"] for l in unc6), freq="1h")
mo = int(sum(((hours >= l["a"]) & (hours < l["b"])).astype(int) for l in unc6).max())
f6 = min(.10 / -p6.min(), .10 / -bs.min() if bs.min() < 0 else np.inf, 3 / mo, .5)
out["a_6h_rule_size"] = {"worst_event%": round(float(p6.min() * 100), 1), "worst_batch%": round(float(bs.min() * 100), 1), "max_open": mo, "f": round(f6, 3)}
out["a_6h"] = {"x1": book(unc6, lambda l: f6 / 2 if l["young"] else f6), "x2_costs": book(unc6, lambda l: f6 / 2 if l["young"] else f6, 2.0)}
out["a_twin_200_usd"] = {"S-24h": [200 * .075, 200 * .0375], "6h": [round(200 * f6, 1), round(200 * f6 / 2, 1)], "min_usd": 5}
# b: groups at step entry (unit size, S-24h and 6h)
allF = pd.DataFrame([{"sym": e["full"]["sym"], "young": e["full"]["young"], "bucket": e["full"]["bucket"], "S": e["full"]["S"],
                      "full": float(Q.ns["leg_pnl"](e["full"], 1.0).sum()), "h6": float(Q.ns["leg_pnl"](e["e6"], 1.0).sum()) if e["e6"] else np.nan} for e in ev])
g = lambda x: {"n": int(x.notna().sum()), "mean%": round(float(x.mean() * 100), 2), "median%": round(float(x.median() * 100), 2), "worst%": round(float(x.min() * 100), 1)}
out["b"] = {f"{k}={v}": {"S-24h": g(X.full), "6h": g(X.h6)} for k in ("young", "bucket") for v, X in allF.groupby(k)}
# c: forward clause power. events/month, bootstrap from the uncrowded seasoned step-entry P&L
us = allF[(allF.bucket == "-10..5") & (~allF.young)]
months = (pd.Timestamp("2026-10-31", tz="UTC") - pd.Timestamp("2025-01-01", tz="UTC")).days / 30.4
out["c_events_per_month_2025_26_uncrowded"] = round(float(((allF.bucket == "-10..5") & (allF.S > pd.Timestamp("2025-01-01", tz="UTC"))).sum() / months), 2)
rng = np.random.default_rng(11); cl = {}
for col in ("full", "h6"):
    x = us[col].dropna().to_numpy()
    for X in (0.03, 0.05):
        for n in (20, 30):
            def pas(s):
                return (s.mean(1) > X) & (np.median(s, 1) > X) & (s.mean(1) / (s.std(1, ddof=1) / np.sqrt(n)) > 2)
            s = rng.choice(x, (20000, n)); s0 = rng.choice(x - x.mean() + .01, (20000, n))
            cl[f"{col}_X{X}_n{n}"] = {"power": round(float(pas(s).mean()), 3), "false_pass_at_+1%": round(float(pas(s0).mean()), 3)}
out["c_clause_power"] = cl
print(json.dumps(out, indent=1, default=str)); json.dump(out, open("research/is3/dqsc.json", "w"), indent=1, default=str)
