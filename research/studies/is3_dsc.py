"""DSC a: what at ENTRY (A+1h) separates DSQ's squeeze losses from the normal bleed. Events = every DSQ event (explore + confirm + young, all funding buckets;
research/is3/{dsq_b2,dsq_confirm,dsy_a}.json events_all; all seen: descriptive). Features known at entry: run-up S-240h..A+1h, funding slope (3-d minus
7-d mean before entry, bp/d), spike size (A-hour $vol / 30-d median), OI change A+1h-24h..A+1h and all_acct_ls level/change (metrics_full, from 2024-11).
Terciles per feature: n, mean / median short P&L, P(pnl < -30 %). NOT registered. PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dsc"""
import json, os, sys
import numpy as np, pandas as pd

H = pd.Timedelta(hours=1)
ev = []
for f in ("dsq_b2", "dsq_confirm", "dsy_a"):
    for e in json.load(open(f"research/is3/{f}.json"))["events_all"]:
        ev.append({**e, "src": f})
rows = []
for e in ev:
    S = pd.Timestamp(e["S"]); A = S - pd.Timedelta(hours=e["lead_h"]); a = A + H
    d = pd.read_parquet(f"data/bn/klines_1h_all/{e['sym']}.parquet", columns=["t", "c", "qv"]); d.index = pd.to_datetime(d.t, unit="ms", utc=True) + H
    g = pd.read_parquet(f"data/bn/funding_all/{e['sym']}.parquet"); fr = pd.Series(g.fundingRate.to_numpy(), pd.to_datetime(g.time, unit="ms", utc=True)).sort_index()
    try:
        run_up = float(d.c.loc[a] / d.c[d.index <= S - 240 * H].iloc[-1] - 1)
    except (KeyError, IndexError):
        continue
    f3 = fr[(fr.index > a - 72 * H) & (fr.index <= a)].sum() / 3 * 1e4; f7 = fr[(fr.index > a - 168 * H) & (fr.index <= a)].sum() / 7 * 1e4
    base = d.qv[(d.index > S - 240 * H - 30 * 24 * H) & (d.index <= S - 240 * H)].median()
    spike = float(d.qv.loc[A] / base) if base > 0 and A in d.index else np.nan
    r = {"sym": e["sym"], "S": e["S"][:10], "src": e["src"], "pnl": e["pnl"], "pre_bp": e["pre_bp"], "run_up": run_up, "fund_slope": float(f3 - f7), "spike": spike,
         "oi_chg_24h": np.nan, "acct_ls": np.nan, "acct_ls_chg_24h": np.nan}
    mp = f"data/bn/metrics_full/{e['sym']}.parquet"
    if os.path.exists(mp):
        m = pd.read_parquet(mp).set_index("t").sort_index()
        m0, m1 = m[m.index <= a - 24 * H], m[m.index <= a]
        if len(m0) and len(m1) and a - m1.index[-1] < 2 * H and m0["oi"].iloc[-1] > 0:
            r["oi_chg_24h"] = float(m1["oi"].iloc[-1] / m0["oi"].iloc[-1] - 1)
            r["acct_ls"] = float(m1["all_acct_ls"].iloc[-1]); r["acct_ls_chg_24h"] = float(m1["all_acct_ls"].iloc[-1] / m0["all_acct_ls"].iloc[-1] - 1)
    rows.append(r)
R = pd.DataFrame(rows); R["is_tail"] = R.pnl < -0.30
out = {"n": len(R), "n_tail": int(R.is_tail.sum()), "tails": R[R.is_tail][["sym", "S", "pnl", "pre_bp", "run_up", "fund_slope", "spike", "oi_chg_24h", "acct_ls_chg_24h"]].round(3).to_dict("records"), "features": {}}
for ftr in ("pre_bp", "run_up", "fund_slope", "spike", "oi_chg_24h", "acct_ls", "acct_ls_chg_24h"):
    x = R.dropna(subset=[ftr])
    if len(x) < 15:
        continue
    q = pd.qcut(x[ftr], 3, labels=["low", "mid", "high"], duplicates="drop")
    out["features"][ftr] = {"n": len(x), "tails_with_feature": int(x.is_tail.sum()),
                            "terciles": {str(k): {"n": int(len(g)), "edge": [round(float(g[ftr].min()), 3), round(float(g[ftr].max()), 3)], "mean%": round(g.pnl.mean() * 100, 1),
                                                  "median%": round(g.pnl.median() * 100, 1), "p_tail": round(float(g.is_tail.mean()), 3), "tails": int(g.is_tail.sum())} for k, g in x.groupby(q, observed=True)},
                            "spearman_pnl": round(float(x[ftr].rank().corr(x.pnl.rank())), 3)}
print(json.dumps(out, indent=1))
json.dump(out, open(f"research/is3/{sys.argv[1] if len(sys.argv) > 1 else 'dsc_a'}.json", "w"), indent=1)   # DSO b: dso_b
