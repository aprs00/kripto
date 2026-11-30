"""DQE b2 (insilico 11-30): the DSQ edge by FIXED entry lead, no detector (the A proxy fires on 76 % of ordinary same-coin windows, dqe.json): short at the close of
S - L for L in 240..48 h, cover S-24h, frozen is3_dsq2 trade() (entry = t0 + 1h, so t0 = S - L - 1h), bucket [-10,5) at each entry. Seasoned events of dsq_b2 + dsq_confirm.
Placebo: the same fixed leads on the same coin's ordinary windows (S' = S - 30..180 d). Not registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dqe_b -> research/is3/dqe_b.json"""
import json
import numpy as np, pandas as pd

H = pd.Timedelta(hours=1)
src = open("research/studies/is3_dsq2.py").read()
ns = {"np": np, "pd": pd, "H": H, "FEE": 5e-4, "BUCKETS": [(-np.inf, -50, "<-50"), (-50, -10, "-50..-10"), (-10, 5, "-10..5"), (5, np.inf, ">5")]}
for name in ("cost", "bucket", "trade"):
    i = src.index(f"def {name}("); j = src.index("\n\n\n", i); exec(src[i:j], ns)
LEADS = [240, 192, 168, 144, 120, 96, 72, 48]
CUT = pd.Timestamp("2025-06-30 23:59", tz="UTC")
evs = []
for f in ("research/is3/dsq_b2.json", "research/is3/dsq_confirm.json"):
    evs += json.load(open(f))["events_all"]
rows, prow = [], []
rng = np.random.default_rng(31)
for e in evs:
    d = pd.read_parquet(f"data/bn/klines_1h_all/{e['sym']}.parquet", columns=["t", "c", "qv"]); d.index = pd.to_datetime(d.t, unit="ms", utc=True) + H
    g = pd.read_parquet(f"data/bn/funding_all/{e['sym']}.parquet"); fr = pd.Series(g.fundingRate.to_numpy(), pd.to_datetime(g.time, unit="ms", utc=True)).sort_index()
    S = pd.Timestamp(e["S"])
    for tgt, SS in [("event", S)] + [("placebo", S - pd.Timedelta(hours=int(rng.integers(30 * 24, 180 * 24)))) for _ in range(3)]:
        r = {"sym": e["sym"], "day": str(S.date()), "S": S, "kind": tgt}
        for L in LEADS:
            t = ns["trade"](d.c, d.qv, fr, SS - (L + 1) * H, SS)
            r[L] = t["pnl"] if (t and ns["bucket"](t["pre_bp"]) == "-10..5") else np.nan
        (rows if tgt == "event" else prow).append(r)
R, P = pd.DataFrame(rows), pd.DataFrame(prow)
def summ(x):
    x = x.dropna()
    return {"n": len(x), "mean%": round(float(x.mean() * 100), 2), "median%": round(float(x.median() * 100), 2), "hit": round(float((x > 0).mean()), 2)}
def cl_t(df, col):
    m = df[["day", col]].dropna().groupby("day")[col].mean()
    return round(float(m.mean() / (m.std() / np.sqrt(len(m)))), 2)
out = {"by_lead_h": {}}
for L in LEADS:
    out["by_lead_h"][L] = {"all": summ(R[L]) | {"t_day": cl_t(R, L)}, "explore": summ(R[R.S <= CUT][L]), "confirm": summ(R[R.S > CUT][L]), "placebo": summ(P[L]),
                           "event_minus_placebo_median_pp": round(float((R[L].median() - P[L].median()) * 100), 2)}
print(json.dumps(out, indent=1)); json.dump(out, open("research/is3/dqe_b.json", "w"), indent=1)
