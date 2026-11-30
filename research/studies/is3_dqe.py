"""DQE (insilico 11-30): DSQ with the EARLIEST notice proxy. E = first hour > 5x base $vol in [S-480h, S-24h] (base = median of the 30 d before S-480h) vs the study's
A (window [S-240h, S-24h], base before S-240h). Frozen is3_dsq2 trade() from E+1h and from A+1h to S-24h; bucket at each entry; same-coin placebo trigger rate for both
windows (S' = S - 30..180 d, 6 tries). Events: every seasoned coin of dsq_b2 + dsq_confirm (all buckets) + young (dsy_a). Not registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dqe -> research/is3/dqe.json"""
import json
import numpy as np, pandas as pd

H = pd.Timedelta(hours=1)
src = open("research/studies/is3_dsq2.py").read()
ns = {"np": np, "pd": pd, "H": H, "FEE": 5e-4}
for name in ("cost", "bucket", "detect", "trade"):
    i = src.index(f"def {name}("); j = src.index("\n\n\n", i); exec(src[i:j], ns)
ns["BUCKETS"] = [(-np.inf, -50, "<-50"), (-50, -10, "-50..-10"), (-10, 5, "-10..5"), (5, np.inf, ">5")]
exec(src[src.index("def bucket("):src.index("\n\n\n", src.index("def bucket("))], ns)


def detect_long(qv, S):
    base = qv[(qv.index > S - 480 * H - 30 * 24 * H) & (qv.index <= S - 480 * H)]
    if len(base) < 24 * 20 or base.median() <= 0:
        return None
    w = qv[(qv.index > S - 480 * H) & (qv.index <= S - 24 * H)]
    hit = w[w > 5 * base.median()]
    return hit.index[0] if len(hit) else None


evs = []
for f, pop in (("research/is3/dsq_b2.json", "seasoned"), ("research/is3/dsq_confirm.json", "seasoned"), ("research/is3/dsy_a.json", "young")):
    evs += [e | {"pop": pop} for e in json.load(open(f))["events_all"]]
rows, plc = [], {"A": [0, 0], "E": [0, 0]}
rng = np.random.default_rng(29)
for e in evs:
    d = pd.read_parquet(f"data/bn/klines_1h_all/{e['sym']}.parquet", columns=["t", "c", "qv"]); d.index = pd.to_datetime(d.t, unit="ms", utc=True) + H
    g = pd.read_parquet(f"data/bn/funding_all/{e['sym']}.parquet"); fr = pd.Series(g.fundingRate.to_numpy(), pd.to_datetime(g.time, unit="ms", utc=True)).sort_index()
    S = pd.Timestamp(e["S"]); A = S - pd.Timedelta(hours=e["lead_h"]); E = detect_long(d.qv, S)
    r = {"sym": e["sym"], "pop": e["pop"], "day": str(S.date()), "S": S, "A_lead_h": e["lead_h"], "E_lead_h": (S - E) / H if E is not None else np.nan}
    for lab, t0 in (("A", A), ("E", E)):
        t = ns["trade"](d.c, d.qv, fr, t0, S) if t0 is not None else None
        r[f"{lab}_pnl"] = t["pnl"] if t else np.nan
        r[f"{lab}_bucket"] = ns["bucket"](t["pre_bp"]) if t else None
    rows.append(r)
    for _ in range(6):                          # placebo trigger rate: does each detector fire on an ordinary window of the same coin?
        S2 = S - pd.Timedelta(hours=int(rng.integers(30 * 24, 180 * 24)))
        for lab, fn in (("A", ns["detect"]), ("E", detect_long)):
            plc[lab][1] += 1; plc[lab][0] += fn(d.qv, S2) is not None
R = pd.DataFrame(rows)
s = R[R["pop"] == "seasoned"]
early = s[s.E_lead_h > s.A_lead_h + 1]
def summ(x):
    x = x.dropna()
    return {"n": len(x), "mean%": round(float(x.mean() * 100), 2), "median%": round(float(x.median() * 100), 2), "hit": round(float((x > 0).mean()), 2),
            "share_lt_-30%": round(float((x < -.3).mean()), 3)} if len(x) else {"n": 0}
def cl_t(day, x):
    m = pd.DataFrame({"day": day, "x": x}).dropna().groupby("day").x.mean()
    return round(float(m.mean() / (m.std() / np.sqrt(len(m)))), 2) if len(m) > 2 else None
uA = s[s.A_bucket == "-10..5"]; uE = s[s.E_bucket == "-10..5"]
both = s[(s.A_bucket == "-10..5") & (s.E_bucket == "-10..5")]
out = {"seasoned_events": len(s), "E_detected": int(s.E_lead_h.notna().sum()), "E_earlier_than_A_share": round(float((s.E_lead_h > s.A_lead_h + 1).mean()), 2),
       "E_lead_h_quantiles": [round(float(s.E_lead_h.quantile(q))) for q in (.1, .25, .5, .75, .9)],
       "E_minus_A_h_median_when_earlier": round(float((early.E_lead_h - early.A_lead_h).median()), 1) if len(early) else None,
       "placebo_trigger_rate": {k: round(v[0] / v[1], 3) for k, v in plc.items()},
       "uncrowded_at_own_entry": {"A": summ(uA.A_pnl), "E": summ(uE.E_pnl)},
       "both_uncrowded_matched": {"n": len(both), "A": summ(both.A_pnl), "E": summ(both.E_pnl), "diff_mean_pp": round(float((both.E_pnl - both.A_pnl).mean() * 100), 2),
                                  "diff_median_pp": round(float((both.E_pnl - both.A_pnl).median() * 100), 2), "diff_t_day": cl_t(both.day, both.E_pnl - both.A_pnl)},
       "bucket_moves_A_to_E": pd.crosstab(s.A_bucket, s.E_bucket).to_dict(),
       "young_uncrowded": {"A": summ(R[(R["pop"] == "young") & (R.A_bucket == "-10..5")].A_pnl), "E": summ(R[(R["pop"] == "young") & (R.E_bucket == "-10..5")].E_pnl)}}
for smp, m in (("explore", uE.S <= pd.Timestamp("2025-06-30 23:59", tz="UTC")), ("confirm", uE.S > pd.Timestamp("2025-06-30 23:59", tz="UTC"))):
    out[f"E_uncrowded_{smp}"] = summ(uE[m].E_pnl)
# power of the look clause (>= 30 seasoned: mean AND median > 5 %, day-t > 2) if live draws from the E distribution (events resampled, one per day as a crude cluster)
x = uE.E_pnl.dropna().to_numpy(); rng = np.random.default_rng(7); ok = 0
for _ in range(5000):
    b = rng.choice(x, 30); ok += (b.mean() > .05) and (np.median(b) > .05) and (b.mean() / (b.std(ddof=1) / np.sqrt(30)) > 2)
out["look_power_at_30_from_E"] = round(ok / 5000, 3)
print(json.dumps(out, indent=1, default=str)); json.dump(out, open("research/is3/dqe.json", "w"), indent=1, default=str)
