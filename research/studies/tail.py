"""TAIL (interactive PC 2026-12-29): what a crash really does to the engine, hour by hour, with real prices. Not registered; a measurement, nothing is chosen from its returns.
Until now the worst case was 'every leg at its own worst price of 2025-10-10 at the same moment' (-31 % at vol .30), which no hour contained by construction. Here each day's engine book (weights
at the 00:00 close) is marked at every hourly close with real 1-h prices, and at a harsher hourly bound: every long at that hour's low and every short at that hour's high at once.
Also: the same with ladder40's open orders of that hour at 1x, marked at their minute lows. 2021-04 .. 2026-10 (hourly data end 10-31).
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.tail -> research/is3/tail.json"""
import json

import numpy as np
import pandas as pd

from kripto import data, one
from kripto.research import effective_minima
from research.studies import best1 as Z
from research.studies.one2 import combine, legs_live
from research.studies.own2 import panel

SRC = data.DATA / "bn" / "klines_1h_all"
A, B = pd.Timestamp("2021-04-01", tz="UTC"), pd.Timestamp("2026-10-31", tz="UTC")


def main():
    p = panel()
    c = p["close"]
    hold = (c.pct_change(fill_method=None).fillna(0.0) - p["funding"].fillna(0.0)).to_numpy()
    mw = (effective_minima(c, "bnall") / 1000).fillna(0.0).to_numpy()
    L = legs_live(p, one.FLOW, 100)
    hrs = pd.date_range(A, B + pd.Timedelta(hours=23), freq="1h")
    Wd = combine(L, hold, .30)
    Wd = Wd.where((Wd.abs() >= mw) | (Wd == 0), 0.0)
    days = pd.date_range(A, B, freq="D")
    W = Wd.shift(1).reindex(days).fillna(0.0)                     # held during day d = decided at the close of d-1
    N, D_ = len(days), 24
    pnl, bound, miss = np.zeros((N, D_)), np.zeros((N, D_)), np.zeros(N)
    for n in W.columns[(W != 0).any()]:
        f, w = SRC / f"{n}USDT.parquet", W[n].to_numpy()
        if not f.exists():
            miss += np.abs(w)
            continue
        k = pd.read_parquet(f, columns=["t", "h", "l", "c"])
        k = k.set_index(pd.to_datetime(k.t.astype("int64"), unit="ms", utc=True)).sort_index()
        k = k[~k.index.duplicated()].reindex(hrs)
        cl = k.c.astype(float).ffill()
        base = cl.shift(1).to_numpy().reshape(N, D_)[:, :1]                                  # the close at 00:00
        C, H, Lo = cl.to_numpy().reshape(N, D_), k.h.astype(float).fillna(cl).to_numpy().reshape(N, D_), k.l.astype(float).fillna(cl).to_numpy().reshape(N, D_)
        with np.errstate(all="ignore"):
            pnl += np.nan_to_num(w[:, None] * (C / base - 1))
            bound += np.nan_to_num(np.where(w[:, None] > 0, w[:, None] * (Lo / base - 1), w[:, None] * (H / base - 1)))
    M = pd.DataFrame(pnl, days)
    lad = Z.LF.path(k := Z.LF.kept_idx(Z.L2.universe()[2]), Z.L2.universe()[0], pd.Series(.029, index=k.fid.to_numpy()))
    lh = lad.groupby(lad.index.floor("1h")).min().reindex(hrs).fillna(0.0).to_numpy().reshape(N, D_)
    out = {"weight_without_hourly_prices_max": round(float(miss.max()), 3)}
    show = lambda x, k=8: {str(days[i].date()): round(float(x[i]) * 100, 1) for i in np.argsort(x)[:k]}
    out["worst_hourly_close_engine_V30"] = show(pnl.min(1))
    out["worst_hour_bound_engine_V30"] = show(bound.min(1))
    out["worst_ladder40_1x"] = show(lh.min(1))
    out["worst_together_bound"] = show((bound + lh).min(1))
    d = days.get_loc(pd.Timestamp("2025-10-10", tz="UTC"))
    out["2025-10-10_by_hour"] = {h: [round(pnl[d, h] * 100, 1), round(bound[d, h] * 100, 1), round(lh[d, h] * 100, 1)] for h in range(18, 24)}
    out["engine_gross_that_day"], out["engine_net_that_day"] = round(float(W.iloc[d].abs().sum()), 2), round(float(W.iloc[d].sum()), 2)
    q = pnl.min(1)
    out["days_worse_than"] = {f"-{x}%": int((q < -x / 100).sum()) for x in (3, 5, 8, 12)}
    print(json.dumps(out, indent=1))
    json.dump(out, open("research/is3/tail.json", "w"), indent=1)


if __name__ == "__main__":
    main()
