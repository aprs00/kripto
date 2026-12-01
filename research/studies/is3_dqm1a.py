"""DQM1 a (insilico 12-01): delist_short in minutes after the PUBLIC notice (exact-time notices only), 1-min klines (data/is3/dqm1, from is3_dqm1_dl).
p0 = close of the minute bar that contains the notice (open <= notice < open + 1 min). Short path -(p/p0 - 1) at -60..+360 min. Entries at notice + 5/15/30/60 min and at the
first-full-hour close (DQX2 'on time'), all exiting at the SAME clock time (first-full-hour close + 6 h): P&L = entry-vs-exit price only, minus 2 x (5 bp + slippage_model) (x2 beside);
funding ignored (<= 1 print, ~0). Uncrowded (live rule) and all buckets. Not registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dqm1a -> research/is3/dqm1_a.json"""
import json, os
import numpy as np, pandas as pd
from research.studies import is3_dql2 as Q

M = pd.Timedelta(minutes=1); H = pd.Timedelta(hours=1)
R = pd.DataFrame(json.load(open("research/is3/dqn.json"))["rows"]); R = R[R.exact]
cost = {l["sym"]: l["cost"] for l in Q.bn_legs()}
rows, paths = [], {}
for r in R.itertuples():
    p = f"data/is3/dqm1/{r.sym}.parquet"
    if not os.path.exists(p) or r.sym not in cost:
        continue
    d = pd.read_parquet(p); px = pd.Series(d.c.to_numpy(), pd.to_datetime(d.t, unit="ms", utc=True))   # index = minute OPEN
    N = pd.Timestamp(r.notice, tz="UTC")
    if N.floor("min") not in px.index:
        continue
    p0 = float(px.loc[N.floor("min")])
    rel = ((px.index - N.floor("min")) / M).astype(int); s = pd.Series(-(px.to_numpy() / p0 - 1), rel)
    paths[r.sym] = s
    hour_close = N.ceil("h") + H                     # DQX2 on-time entry = close of the first full hour after the notice (bar opening hour_close - 1 min)
    exit_t = hour_close + 6 * H
    def at(t):   # close price at time t = close of the minute bar opening t - 1 min
        k = t - M
        return float(px.loc[k]) if k in px.index else np.nan
    pe = at(exit_t); c = cost[r.sym]
    row = {"sym": r.sym, "notice": r.notice, "bucket": r.bucket_N, "year": r.year, "min_to_hour_close": int((hour_close - N) / M)}
    for k in (5, 15, 30, 60):
        row[f"n+{k}"] = -(pe / at(N + k * M) - 1)
    row["hourclose"] = -(pe / at(hour_close) - 1)
    for kk in [x for x in row if x.startswith("n+") or x == "hourclose"]:
        row[kk + "_net"] = row[kk] - 2 * c; row[kk + "_net2x"] = row[kk] - 4 * c
    rows.append(row)
D = pd.DataFrame(rows)
def summ(x):
    x = x.dropna()
    return {"n": len(x), "mean%": round(float(x.mean() * 100), 2), "median%": round(float(x.median() * 100), 2), "hit": round(float((x > 0).mean()), 2),
            "t": round(float(x.mean() / (x.std() / np.sqrt(len(x)))), 2) if len(x) > 2 else None}
out = {"events_exact_with_minutes": len(D), "min_to_hour_close_median": float(D.min_to_hour_close.median())}
for nm, X in (("uncrowded", D[D.bucket == "-10..5"]), ("all", D)):
    out[nm] = {k: summ(X[k]) for k in D.columns if k.endswith("_net") or k.endswith("_net2x")}
    out[nm]["paired_n+5_minus_hourclose_pp"] = summ(X["n+5_net"] - X["hourclose_net"])
    out[nm]["paired_n+60_minus_hourclose_pp"] = summ(X["n+60_net"] - X["hourclose_net"])
P = pd.DataFrame(paths)
P = P[(P.index >= -60) & (P.index <= 480)]
unc = [s for s in P.columns if s in set(D[D.bucket == "-10..5"].sym)]
out["path_minutes_uncrowded"] = {int(m): {"mean%": round(float(P.loc[m, unc].mean() * 100), 2), "median%": round(float(P.loc[m, unc].median() * 100), 2), "n": int(P.loc[m, unc].notna().sum())}
                                 for m in (-60, -30, -10, -1, 0, 1, 2, 5, 10, 15, 30, 60, 90, 120, 180, 240, 300, 360, 420, 480) if m in P.index}
print(json.dumps(out, indent=1)); json.dump(out | {"rows": D.round(5).to_dict("records")}, open("research/is3/dqm1_a.json", "w"), indent=1)
