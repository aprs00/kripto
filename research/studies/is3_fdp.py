"""FDP (insilico 11-29): assumption row 20 precheck. Same drift definition as research/studies/fill_delay.py (mid at the fill vs the decision 4h bar close, signed
so + = cost, fills <= 60 min after a 4h close, shadow books excl. pairs), split before / after 2026-11-25 (refresh_funding moved after the HL trades) per venue;
run = one 4h bar per venue (clustered). MDE80 of the before/after difference from the run sd. Descriptive.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_fdp -> research/is3/fdp_abc.json"""
import json, sqlite3
import numpy as np, pandas as pd
from kripto import paper as P
from research.studies.fill_delay import closes

CUT = pd.Timestamp("2026-11-25 12:00", tz="UTC")
c = sqlite3.connect(f"file:{P.DB}?mode=ro", uri=True)
f = pd.read_sql("select * from fills where book like 'shadow:%' and book not like '%@pair' and reason like 'bar %'", c)
f["ts"] = pd.to_datetime(f["ts"], utc=True, format="ISO8601")
f["venue"] = np.where(f["book"].str.endswith("@bn"), "bn", "hl")
f["bar"] = f["ts"].dt.floor("4h")
f["delay_min"] = (f["ts"] - f["bar"]).dt.total_seconds() / 60
f = f[f["delay_min"] <= 60]
cache, ref = {}, []
for v, k, b in zip(f.venue, f.coin, f.bar):
    if (v, k) not in cache:
        cache[v, k] = closes(v, k)
    sr = cache[v, k]
    ref.append(sr.get(b, np.nan) if sr is not None else np.nan)
f["ref"] = ref
f = f.dropna(subset=["ref"])
f["drift"] = np.sign(f["size"]) * (f["mid"] / f["ref"] - 1) * 1e4
f["ntl"] = (f["size"] * f["px"]).abs()
out = {}
for v, g in f.groupby("venue"):
    u = g.groupby(["bar", "coin", g["size"] > 0]).agg(drift=("drift", "first"), ntl=("ntl", "sum"), delay=("delay_min", "median")).reset_index()
    rr = u.groupby("bar").apply(lambda x: pd.Series({"d": np.average(x["drift"], weights=x["ntl"]), "delay": x["delay"].median()}), include_groups=False)
    res = {}
    for lab, r in (("before", rr[rr.index < CUT]), ("after", rr[rr.index >= CUT])):
        res[lab] = {"runs": int(len(r)), "run_mean_bp": round(float(r.d.mean()), 1) if len(r) else None, "run_median_bp": round(float(r.d.median()), 1) if len(r) else None,
                    "run_sd_bp": round(float(r.d.std()), 1) if len(r) > 1 else None, "t": round(float(r.d.mean() / r.d.std() * np.sqrt(len(r))), 2) if len(r) > 2 else None,
                    "median_delay_min": round(float(r.delay.median()), 1) if len(r) else None}
    sd = float(rr.d.std()); nb, na = res["before"]["runs"], res["after"]["runs"]
    runs_per_day = na / max((rr.index.max() - CUT) / pd.Timedelta(days=1), 1)
    mde = 2.8 * sd * np.sqrt(1 / max(nb, 1) + 1 / max(na, 1))
    need = {}
    for m in (5, 10):   # after-runs so that 2.8 sd sqrt(1/nb + 1/na) <= m (MDE80 of a difference of means)
        rhs = (m / (2.8 * sd)) ** 2 - 1 / max(nb, 1)
        need[str(m)] = int(np.ceil(1 / rhs)) if rhs > 0 else None
    res.update({"run_sd_all_bp": round(sd, 1), "mde80_now_bp": round(mde, 1), "after_runs_per_day": round(runs_per_day, 2),
                "after_runs_needed_for_mde": need})
    out[v] = res
    print(v, json.dumps(res))
json.dump(out, open("research/is3/fdp_abc.json", "w"), indent=1, default=str)
