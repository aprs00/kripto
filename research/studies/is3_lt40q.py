"""LT40Q (insilico 12-27): prep of the top-40 capped ladder WF (is3_e2 top40 mode).
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_lt40q coverage   # minute coverage of every universe coin-day -> research/is3/lt40q_b.json"""
import json
import sys

import numpy as np
import pandas as pd

from research.studies import is3_ladtop as T

OUT = T.OUT


def minutes_per_day(coin):
    ts = []
    for d in T.DIRS:
        f = d / f"{coin}USDT.parquet"
        if f.exists():
            t = pd.read_parquet(f, columns=["t"])["t"].to_numpy(dtype="int64")
            ts.append(np.where(t < 1e14, t, t // 1000))
    if not ts:
        return pd.Series(dtype=float)
    m = np.unique(np.concatenate(ts) // 60000)
    return pd.Series(m).groupby(m // 1440).size().rename(index=lambda x: pd.Timestamp(x * 86400, unit="s", tz="UTC"))


def coverage():
    u = pd.concat([pd.read_parquet(OUT / "top_universe.parquet").assign(tier="1-20"),
                   pd.read_parquet(OUT / "top40_universe.parquet").assign(tier="21-40")])
    rows = []
    for coin, g in u.groupby("coin"):
        mp = minutes_per_day(coin)
        rows.append(g.assign(mins=g.day.map(mp).fillna(0).to_numpy()))
    x = pd.concat(rows)
    x["full"] = x.mins >= 1380
    x["year"] = x.day.dt.year
    out = {"coin_days": len(x), "full_share": round(float(x.full.mean()), 4),
           "by_year_tier": {f"{y} {t}": [int(len(g)), round(float(g.full.mean()), 4)] for (y, t), g in x.groupby(["year", "tier"])},
           "holes": x[~x.full].groupby("coin").size().sort_values(ascending=False).head(25).to_dict(),
           "holes_zero_minutes": int((x.mins == 0).sum())}
    print(json.dumps(out, indent=1))
    json.dump(out, open("research/is3/lt40q_b.json", "w"), indent=1)


if __name__ == "__main__":
    {"coverage": coverage}[sys.argv[1]](*sys.argv[2:])
