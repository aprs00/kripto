"""MTL2: the hourly ladder (mtl.py) as an account. Not registered. EXPLORE part reads 2021-23 only and chooses ONE rule; the rule and its marks are then frozen in RULE below, committed, and
CONFIRM reads 2024-01 .. 2026-10 once.

Account: at each hour the fills of that hour are taken in volume-rank order, at most `cap` new ones, only while fewer than `slots` are open at the hour's start; one per coin per 24 h; size s of equity
each; sold at the close H hours after the fill hour; costs as mtl.py. Stress = most open positions allowed (slots - 1 + cap) x the worst mean mark-low of the open set. s is set so that stress = 25 %
of equity (own $1,000, comparable with the minute ladder's 16.6 %).
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.mtl2 paths | explore | confirm
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from kripto import data
from research.studies import mtl as M

PF = data.DATA / "is3" / "mtl_paths.npz"
RULE = None           # filled in after EXPLORE, before CONFIRM: {"k":, "H":, "slots":, "cap":, "size":}
PH = 25


def _p(a):
    f, g = a
    k = pd.read_parquet(f)
    k = k.set_index(pd.to_datetime(k["t"].astype("int64"), unit="ms", utc=True)).sort_index()
    k = k[~k.index.duplicated()]
    k = k.reindex(pd.date_range(k.index[0], k.index[-1], freq="1h"))
    c = k.c.astype(float).ffill().to_numpy()
    lo = np.where(np.isfinite(k.l.astype(float)), k.l.astype(float), c)
    T, out = len(c), []
    for i, t in zip(g.index, k.index.get_indexer(g.time)):
        b = c[t] / (1 + g.h0[i])                                       # the bid
        j = np.minimum(np.arange(t, t + PH), T - 1)
        out.append((i, lo[j] / b - 1, c[j] / b - 1))
    return out


def paths():
    d = pd.read_parquet(M.OUT)
    d = d[d.k.isin((8, 10, 14))]
    jobs = [(M.SRC / f"{n}USDT.parquet", g) for n, g in d.groupby("coin")]
    with ProcessPoolExecutor(3) as ex:
        r = [x for y in ex.map(_p, jobs, chunksize=8) for x in y]
    i = np.array([x[0] for x in r])
    np.savez(PF, i=i, lo=np.array([x[1] for x in r], np.float32), cl=np.array([x[2] for x in r], np.float32))
    print(len(i), "paths", flush=True)


def account(d, z, H, slots, cap):
    """Kept fills, daily P&L per unit of size, worst mean mark-low of the open set, most open."""
    d = d.sort_values(["time", "rank"])
    kept, opened = [], []
    for t, g in d.groupby("time", sort=True):
        opened = [x for x in opened if x > t]
        if len(opened) >= slots:
            continue
        g = g.head(cap)
        kept += list(g.index)
        opened += [t + pd.Timedelta(hours=H + 1)] * len(g)
    k = d.loc[kept]
    net = k[f"h{H}"] - 7e-4 - k.slip
    daily = net.groupby((k.time + pd.Timedelta(hours=H)).dt.floor("1D")).sum()
    pos = pd.Series(np.arange(len(z["i"])), z["i"])
    L = z["lo"][pos.reindex(k.index).to_numpy()][:, :H + 1]
    tt = np.array([k.time.dt.tz_localize(None).to_numpy() + np.timedelta64(h, "h") for h in range(H + 1)]).T
    m = pd.DataFrame({"t": tt.ravel(), "lo": L.ravel()}).groupby("t").lo
    return k, net, daily, float(m.mean()[m.size() >= 3].min()) if (m.size() >= 3).any() else float(L.min()), int(m.size().max()), m.sum()


def line(d, z, H, slots, cap, a, b, size=None):
    k, net, daily, W, nmax, marks = account(d, z, H, slots, cap)
    idx = pd.date_range(a, b, tz="UTC")
    s = size or .25 / ((slots - 1 + cap) * abs(W))
    r = daily.reindex(idx).fillna(0.0) * s
    e = (1 + r).cumprod()
    return r, {"size%": round(s * 100, 2), "trades": len(k), "per_year": round(len(k) / len(idx) * 365), "won": round(float((net > 0).mean()), 2), "mean_bp": round(net.mean() * 1e4), "median_bp": round(net.median() * 1e4),
               "SR": round(float(r.mean() / r.std() * 365 ** .5), 2), "ann%": round((e.iloc[-1] ** (365 / len(r)) - 1) * 100, 1), "mdd%": round(float((e / e.cummax() - 1).min()) * 100, 1),
               "worst_open_mean%": round(W * 100, 1), "most_open": nmax, "worst_hour_mark%": round(float(marks.min()) * s * 100, 1), "days_with_trades": int(k.time.dt.floor("1D").nunique()),
               "top3_day_share": round(float(daily.sort_values().iloc[-3:].sum() / daily.sum()), 2) if daily.sum() > 0 else None,
               "years%": {int(y): round(float((1 + g).prod() - 1) * 100, 1) for y, g in r.groupby(r.index.year)}}


def explore():
    d = pd.read_parquet(M.OUT)
    d = d[(d.time >= "2021-01-01") & (d.time < "2023-12-30")]
    z = dict(np.load(PF))
    from research.studies.own1000 import ladders
    lad = ladders(pd.date_range("2021-01-01", "2026-12-28", tz="UTC"))["ladder40", 1].loc[:"2023-12-31"]
    out = {}
    for k in (8, 10, 14):
        for H in (1, 4, 12, 24):
            for slots, cap in ((5, 5), (10, 10), (20, 10)):
                r, o = line(d[d.k == k], z, H, slots, cap, "2021-01-01", "2023-12-31")
                o["corr_minute_ladder"] = round(float(r.corr(lad)), 2)
                out[f"k{k}_H{H}_s{slots}c{cap}"] = o
                print(f"k{k}_H{H}_s{slots}c{cap}", json.dumps(o), flush=True)
    json.dump(out, open("research/is3/mtl2_explore.json", "w"), indent=1)


if __name__ == "__main__":
    {"paths": paths, "explore": explore}[sys.argv[1]]()
