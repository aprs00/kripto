"""DQM1 a data (insilico 12-01): 1-min klines from data.binance.vision DAILY archives (public, futures/um/daily/klines) for each DQN event coin, the notice day and the
next day (UTC), sequential at <= 1 request/s. -> data/is3/dqm1/<SYM>.parquet (t, o, h, l, c, v, qv, tbv). PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dqm1_dl"""
import json, time, os
import pandas as pd
from kripto import data

OUT = "data/is3/dqm1"; os.makedirs(OUT, exist_ok=True)
BASE = "https://data.binance.vision/data/futures/um/daily/klines"
R = pd.DataFrame(json.load(open("research/is3/dqn.json"))["rows"])
got = miss = 0
for r in R.itertuples():
    p = f"{OUT}/{r.sym}.parquet"
    if os.path.exists(p):
        continue
    d0 = pd.Timestamp(r.notice).normalize(); parts = []
    for d in (d0, d0 + pd.Timedelta(days=1)):
        b = data._bn_get(f"{BASE}/{r.sym}/1m/{r.sym}-1m-{d:%Y-%m-%d}.zip"); time.sleep(1.0)
        if b:
            df = data._read_zip_csv(b).iloc[:, [0, 1, 2, 3, 4, 5, 7, 9]]; df.columns = ["t", "o", "h", "l", "c", "v", "qv", "tbv"]
            parts.append(df.apply(pd.to_numeric, errors="coerce").dropna())
    if parts:
        pd.concat(parts).drop_duplicates("t").sort_values("t").reset_index(drop=True).to_parquet(p); got += 1
    else:
        miss += 1
print("got", got, "missing", miss)
