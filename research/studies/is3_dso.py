"""DSO a: fetch 5-min Binance metrics (data.binance.vision daily archives, kripto.data.bn_download_metrics) for the last 14 d before each DSQ event's
settlement. PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dso -> data/bn/metrics_full/<SYM>.parquet (+ coverage print)"""
import json
import pandas as pd
from kripto import data

ev = []
for f in ("dsq_b2", "dsq_confirm", "dsy_a"):
    ev += json.load(open(f"research/is3/{f}.json"))["events_all"]
targets = {}
for e in ev:
    S = pd.Timestamp(e["S"]).floor("D")
    targets.setdefault(e["sym"], [])
    targets[e["sym"]] += [(S - pd.Timedelta(days=k)).strftime("%Y-%m-%d") for k in range(0, 15)]
targets = {s: sorted(set(d), reverse=True) for s, d in targets.items()}
print(len(targets), "symbols,", sum(len(v) for v in targets.values()), "coin-days", flush=True)
n = data.bn_download_metrics(targets, max_files=5000, workers=4)
print("fetched", n)
