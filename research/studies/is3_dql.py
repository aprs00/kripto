"""DQL (insilico 11-30): DSQ entry latency. 92 uncrowded events (explore + confirm), frozen is3_dsq2 trade() (copied), entry moved later, exit S-24h unchanged.
Delays +1 (base) / +6 / +12 / +24 / +25 h after the detected hour A, plus the live schedules: daily cache (refresh 01:17 UTC -> entry at the close of
the first full hour after it = next 02:00 UTC after A) and an hourly refresh (entry at A + 2 h). Not registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dql -> research/is3/dql.json"""
import json
import numpy as np, pandas as pd

H = pd.Timedelta(hours=1)
src = open("research/studies/is3_dsq2.py").read()
ns = {"np": np, "pd": pd, "H": H, "FEE": 5e-4}
for name in ("cost", "trade"):
    i = src.index(f"def {name}("); j = src.index("\n\n\n", i); exec(src[i:j], ns)

ev = []
for f in ("research/is3/dsq_b2.json", "research/is3/dsq_confirm.json"):
    ev += json.load(open(f))["uncrowded"]["events"]
rows = []
for e in ev:
    S = pd.Timestamp(e["S"]); A = S - pd.Timedelta(hours=e["lead_h"])
    d = pd.read_parquet(f"data/bn/klines_1h_all/{e['sym']}.parquet", columns=["t", "c", "qv"]); d.index = pd.to_datetime(d.t, unit="ms", utc=True) + H
    g = pd.read_parquet(f"data/bn/funding_all/{e['sym']}.parquet"); fr = pd.Series(g.fundingRate.to_numpy(), pd.to_datetime(g.time, unit="ms", utc=True)).sort_index()
    nxt = A.normalize() + pd.Timedelta(hours=2)
    if nxt <= A + H:
        nxt += pd.Timedelta(days=1)
    sched = {"+1h": A, "+6h": A + 5 * H, "+12h": A + 11 * H, "+24h": A + 23 * H, "+25h": A + 24 * H, "hourly_refresh": A + H, "daily_cache": nxt - H}
    r = {"sym": e["sym"], "day": str(S.date()), "daily_delay_h": (nxt - A) / H}
    for k, a in sched.items():
        t = ns["trade"](d.c, d.qv, fr, a, S)
        r[k] = t["pnl"] if t else np.nan
    rows.append(r)
R = pd.DataFrame(rows)
def cl_t(x):
    m = pd.DataFrame({"day": R.day, "x": x}).dropna().groupby("day").x.mean()
    return round(float(m.mean() / (m.std() / np.sqrt(len(m)))), 2)
out = {"n": len(R), "by_delay": {}, "daily_cache_delay_h": {"median": float(R.daily_delay_h.median()), "mean": round(float(R.daily_delay_h.mean()), 1)}}
for k in ("+1h", "+6h", "+12h", "+24h", "+25h", "hourly_refresh", "daily_cache"):
    x = R[k]; dlt = x - R["+1h"]
    out["by_delay"][k] = {"n": int(x.notna().sum()), "mean%": round(float(x.mean() * 100), 2), "median%": round(float(x.median() * 100), 2),
                          "diff_vs_+1h_mean_pp": round(float(dlt.mean() * 100), 2), "diff_median_pp": round(float(dlt.median() * 100), 2), "diff_t_day_clustered": cl_t(dlt)}
print(json.dumps(out, indent=1)); json.dump(out, open("research/is3/dql.json", "w"), indent=1)
