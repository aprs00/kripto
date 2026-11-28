"""DSE a/b: DSQ book design facts from the stored events (uncrowded, explore+confirm+young). a: open-at-once by month 2025-26 at 10 %/event and how often
a 4-open cap binds; b: entry-hour $vol at A+1h vs $20 ($200 twin) / $200 ($2,000 shadow) / $100 ($1,000 main) positions. NOT registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dse -> research/is3/dse_ab.json"""
import json
import numpy as np, pandas as pd

H = pd.Timedelta(hours=1)
ev = []
for f in ("dsq_b2", "dsq_confirm", "dsy_a"):
    ev += [e for e in json.load(open(f"research/is3/{f}.json"))["events_all"] if -10 <= e["pre_bp"] < 5]
iv, vols = [], []
for e in ev:
    S = pd.Timestamp(e["S"]); A = S - pd.Timedelta(hours=e["lead_h"]); a, b = A + H, S - 24 * H
    iv.append((a, b))
    d = pd.read_parquet(f"data/bn/klines_1h_all/{e['sym']}.parquet", columns=["t", "qv"]); d.index = pd.to_datetime(d.t, unit="ms", utc=True) + H
    vols.append(float(d.qv.get(a, np.nan)))
hrs = pd.date_range(min(x[0] for x in iv), max(x[1] for x in iv), freq="1h")
openn = pd.Series(0, hrs)
for a, b in iv:
    openn.loc[a:b] += 1
o = openn.loc["2025":]
out = {"a": {"events": len(ev), "max_open": int(openn.max()), "share_hours_open_gt4_2025_26": round(float((o > 4).mean()), 4),
             "share_hours_any_open_2025_26": round(float((o > 0).mean()), 3),
             "monthly_max_open_2025_26": {str(k): int(v) for k, v in o.groupby(o.index.to_period("M")).max().items()},
             "events_by_month_2025_26": {str(k): int(v) for k, v in pd.Series([x[0] for x in iv if x[0].year >= 2025]).dt.to_period("M").value_counts().sort_index().items()}},
       "b": {}}
v = pd.Series(vols).dropna()
for lab, pos in (("$200 twin ($20)", 20), ("$1,000 main ($100)", 100), ("$2,000 shadow ($200)", 200)):
    out["b"][lab] = {"median_share_of_entry_hour_vol%": round(float((pos / v).median() * 100), 4), "max%": round(float((pos / v).max() * 100), 3)}
out["b"]["entry_hour_vol_median_usd"] = round(float(v.median()), 0); out["b"]["entry_hour_vol_p10_usd"] = round(float(v.quantile(.1)), 0)
print(json.dumps(out, indent=1))
json.dump(out, open("research/is3/dse_ab.json", "w"), indent=1)
