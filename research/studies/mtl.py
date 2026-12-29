"""MTL multi-timescale ladder (interactive PC 2026-12-29; owner: 100 % a year, new strategy in depth). Not registered. This docstring = plan, committed before the first number.

Mechanism: the minute ladder (T1/ladder40) is paid by forced sellers hitting an empty book inside one minute. Margin calls and stop cascades also run over HOURS, and single coins are
dumped while the market is calm. If resting bids far below the last HOURLY close are also paid, and partly on other days than the minute ladder, the account gets a second event stream.
Prior evidence against: T1g (any coin at the minute scale refuted), LTNB (beyond rank 40 crash fills are knives), INV1 I4 / INV2 (heavy crash volume keeps falling).
Rule family: at each hourly close c[t], bid = c[t] x (1 - k x s), s = sd of the last 168 hourly log returns (>= 100); filled if the NEXT hour's low <= bid x (1 - 30 bp); one position per coin per
 24 h; sold at the close H hours after the fill hour. Coin-hours with rank 1-100 by 30-d $ volume (through the previous day), >= 30 days old. Cost: maker 2 bp in, taker 5 bp + slippage model out.
 Dead coins are in the data; a coin that stops trading is sold at its last price.
EXPLORE 2021-01 .. 2023-12 ONLY: k 4 / 6 / 8 / 10 / 14 x H 1 / 4 / 12 / 24 / 48, by rank 1-20 / 21-40 / 41-100 and by breadth (number of the 100 coins filled in the same hour at that k: alone 1,
 few 2-5, many > 5); share of fills that are also minute-ladder fills; worst path loss inside 24 h. Statistics by day clusters.
Then write at most TWO frozen rules here (section CONFIRM) with their pass marks, commit, and run 2024-01 .. 2026-10 once.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.mtl build | explore | confirm
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from kripto import data

SRC = data.DATA / "bn" / "klines_1h_all"
OUT = data.DATA / "is3" / "mtl_fills.parquet"
KS, HS = (4, 6, 8, 10, 14), (1, 4, 12, 24, 48)


def coin(a):
    f, rk = a
    k = pd.read_parquet(f)
    t = pd.to_datetime(k["t"].astype("int64"), unit="ms", utc=True)
    k = k.set_index(t).sort_index()
    k = k[~k.index.duplicated()]
    if len(k) < 24 * 32:
        return None
    k = k.reindex(pd.date_range(k.index[0], k.index[-1], freq="1h"))
    c = k.c.astype(float).ffill().to_numpy()
    lo = k.l.astype(float).to_numpy()
    lo = np.where(np.isfinite(lo), lo, c)
    qv = k.qv.astype(float).fillna(0.0).to_numpy()
    s = pd.Series(np.diff(np.log(c), prepend=np.nan)).rolling(168, min_periods=100).std().to_numpy()
    dv = pd.Series(qv).rolling(168, min_periods=24).mean().to_numpy() * 24
    slip = np.clip(3 * np.sqrt(50e6 / np.clip(dv, 1e4, None)), 1.5, 25) / 1e4
    day = k.index.floor("1D")
    r = rk.reindex(day).to_numpy(float)
    T, rows = len(c), []
    cum = np.arange(T)
    for kk in KS:
        bid = np.r_[np.nan, (c * (1 - kk * s))[:-1]]                    # quoted at the close of t-1, valid during hour t
        hit = np.flatnonzero((lo <= bid * (1 - 30e-4)) & (bid > 0) & np.isfinite(r) & (r <= 100) & (cum >= 24 * 30))
        last = -10 ** 6
        for t_ in hit:
            if t_ - last < 24:
                continue
            last = t_
            b = bid[t_]
            x = {"coin": f.stem.removesuffix("USDT"), "time": k.index[t_], "k": kk, "rank": r[t_], "depth": kk * s[t_ - 1], "slip": slip[t_ - 1],
                 "vsurge": qv[t_] / max(dv[t_ - 1] / 24, 1.0), "mae24": lo[t_:min(T, t_ + 25)].min() / b - 1, "ret7": c[t_ - 1] / c[max(0, t_ - 169)] - 1}
            for H in HS:
                x[f"h{H}"] = c[min(T - 1, t_ + H)] / b - 1
            x["h0"] = c[t_] / b - 1
            rows.append(x)
    return pd.DataFrame(rows) if rows else None


def build():
    v = data.load_panel("bnall", "1d")["volume"]
    rk = v.rolling(30, min_periods=20).mean().shift(1).rank(axis=1, ascending=False)
    fs = sorted(SRC.glob("*.parquet"))
    jobs = [(f, rk[f.stem.removesuffix("USDT")]) for f in fs if f.stem.removesuffix("USDT") in rk]
    with ProcessPoolExecutor(3) as ex:
        d = pd.concat([x for x in ex.map(coin, jobs, chunksize=8) if x is not None], ignore_index=True)
    d["breadth"] = d.groupby(["k", "time"]).coin.transform("size")
    d.to_parquet(OUT)
    print(len(d), "fills", d.time.min(), d.time.max(), flush=True)


def stat(x, h):
    n = x[f"h{h}"] - 7e-4 - x.slip
    g = n.groupby(x.time.dt.floor("1D")).mean()
    return {"n": len(n), "days": len(g), "mean": round(n.mean() * 1e4), "med": round(n.median() * 1e4), "won": round(float((n > 0).mean()), 2), "t": round(float(g.mean() / g.std() * len(g) ** .5), 1) if len(g) > 5 else None}


def explore():
    d = pd.read_parquet(OUT)
    d = d[(d.time >= "2021-01-01") & (d.time < "2024-01-01")]              # nothing after 2023 is read
    out = {}
    show = lambda n, x: (out.__setitem__(n, {h: stat(x, h) for h in HS}), print(f"{n:32s}", " | ".join(f"H{h}: {v['mean']:5d} med {v['med']:5d} t {v['t']} w {v['won']}" for h, v in out[n].items()), f"| n {len(x)} days {x.time.dt.floor('1D').nunique()} mae24 {x.mae24.mean():.3f} worst {x.mae24.min():.2f}"))
    for k in KS:
        x = d[d.k == k]
        show(f"k{k} all", x)
        for a, b in ((0, 20), (20, 40), (40, 100)):
            show(f"k{k} rank {a + 1}-{b}", x[(x["rank"] > a) & (x["rank"] <= b)])
        for n, m in (("alone", x.breadth == 1), ("few 2-5", x.breadth.between(2, 5)), ("many >5", x.breadth > 5)):
            show(f"k{k} {n}", x[m])
        for y in (2021, 2022, 2023):
            show(f"k{k} {y}", x[x.time.dt.year == y])
    # overlap with the minute ladder's fills
    from research.studies import best1 as Z
    m = Z.L2.universe()[2]
    key = set(zip(m.coin, m.time.dt.floor("1h")))
    for k in KS:
        x = d[d.k == k]
        o = np.array([(a, b) in key for a, b in zip(x.coin, x.time)])
        print(f"k{k}: also a minute-ladder fill {o.mean():.2f}")
        show(f"k{k} NOT a minute-ladder fill", x[~o])
    json.dump(out, open("research/is3/mtl_explore.json", "w"), indent=1)


if __name__ == "__main__":
    {"build": build, "explore": explore}[sys.argv[1]]()
