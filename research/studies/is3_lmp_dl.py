"""LMP a data (insilico 12-01): 1-min klines (data.binance.vision DAILY archives, public) for Binance USDT perp launches 2023-01-01..2026-10-31 with >= $1M quote volume
in the first 7 days (klines_1d_all), launch day (+ next day if launched >= 18:00 UTC), and the same coins 30 d later (placebo day, one file), sequential <= 1 request/s.
-> data/is3/lmp/<SYM>.parquet (+ <SYM>_p.parquet placebo). PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_lmp_dl"""
import glob, os, time, json
import pandas as pd
from kripto import data

OUT = "data/is3/lmp"; os.makedirs(OUT, exist_ok=True)
BASE = "https://data.binance.vision/data/futures/um/daily/klines"
ev = []
for fp in sorted(glob.glob("data/bn/klines_1h_all/*.parquet")):
    sym = os.path.basename(fp)[:-8]
    if not sym.endswith("USDT"):
        continue
    d = pd.read_parquet(fp, columns=["t", "qv"]); d = d[d.qv > 0]
    if not len(d):
        continue
    L = pd.Timestamp(int(d.t.iloc[0]), unit="ms", tz="UTC")
    if not (pd.Timestamp("2023-01-01", tz="UTC") <= L <= pd.Timestamp("2026-10-31", tz="UTC")):
        continue
    wk = float(d.qv[(d.t >= d.t.iloc[0]) & (d.t < d.t.iloc[0] + 7 * 86400000)].sum())
    if wk < 1e6:
        continue
    ev.append({"sym": sym, "launch": str(L), "vol7d": wk})
json.dump(ev, open(f"{OUT}/events.json", "w"))
print("events", len(ev), flush=True)
def get(sym, days, path):
    parts = []
    for d in days:
        b = data._bn_get(f"{BASE}/{sym}/1m/{sym}-1m-{d:%Y-%m-%d}.zip"); time.sleep(1.0)
        if b:
            df = data._read_zip_csv(b).iloc[:, [0, 1, 2, 3, 4, 5, 7, 9]]; df.columns = ["t", "o", "h", "l", "c", "v", "qv", "tbv"]
            parts.append(df.apply(pd.to_numeric, errors="coerce").dropna())
    if parts:
        pd.concat(parts).drop_duplicates("t").sort_values("t").reset_index(drop=True).to_parquet(path)
    return bool(parts)
n = 0
for e in ev:
    L = pd.Timestamp(e["launch"]).normalize()
    if not os.path.exists(f"{OUT}/{e['sym']}.parquet"):
        days = (L, L + pd.Timedelta(days=1)) if pd.Timestamp(e["launch"]).hour >= 18 else (L,)   # 6-h horizon: next day only for late launches
        get(e["sym"], days, f"{OUT}/{e['sym']}.parquet")
    if not os.path.exists(f"{OUT}/{e['sym']}_p.parquet"):
        get(e["sym"], (L + pd.Timedelta(days=30),), f"{OUT}/{e['sym']}_p.parquet")
    n += 1
    if n % 25 == 0:
        print(n, flush=True)
print("done", n, flush=True)
