"""SQP (insilico 2026-11-30): squeeze predictor for carry@bn's short legs from Binance positioning (data/bn/metrics_full, 5-min) + panel state.
Unit = held short coin-day t of shipped carry@bn (bnall 1d; held = bt weights row t < 0). State at the decision close (end of day t-1): 3-d OI change,
all_acct_ls (retail account long/short) level and 3-d change, top_pos_ls, funding day t-1, coin age (days), 7-d return, 30-d vol. Outcome on day t:
squeeze = high_t / close_{t-1} - 1 > 30 %  OR  close-to-close > 3 x 30-d vol; also the short's day P&L (-ret + funding). Form a: rate by feature quintile
(pooled cross-section within the sample), explore 2021-23 only (held-out not touched by this form).
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_sqp a -> research/is3/sqp_a.json"""
import json
import os
import sys

import numpy as np
import pandas as pd

from kripto import backtest as bt, data
from kripto.research import default_band
from kripto.strategies import REGISTRY

MF = "data/bn/metrics_full"
EXPLORE = ("2021-01-01", "2024-01-01")


def daily_metrics(coin: str):
    f = f"{MF}/{coin}USDT.parquet"
    if not os.path.exists(f):
        return None
    d = pd.read_parquet(f, columns=["t", "oi", "all_acct_ls", "top_pos_ls"])
    d = d.set_index(pd.to_datetime(d.t, utc=True)).drop(columns="t").sort_index()
    g = d.groupby(d.index.floor("D")).last()      # value at the day's last 5-min print = state at that day's close
    return g


def build(lo, hi):
    cfg = json.load(open("config/strategies.json"))
    p = data.load_panel("bnall", "1d")
    c, h = p["close"], p["high"]
    W = REGISTRY["carry"](p, **cfg["carry@bn"]["params"]).reindex(index=c.index, columns=c.columns)
    res = bt.run(W, c, p["funding"], bt.slippage_model(p["volume"], 1), band=default_band(), fee=0.0005)
    held = res.weights.reindex(columns=c.columns, fill_value=0.0).fillna(0.0)
    ret = c / c.shift(1) - 1
    vol = ret.rolling(30, min_periods=20).std()
    r7 = c / c.shift(7) - 1
    fund = p["funding"].reindex(index=c.index, columns=c.columns)
    first = c.apply(lambda s: s.first_valid_index())
    rows = []
    m = (c.index >= lo) & (c.index < hi)
    for coin in c.columns:
        hs = held[coin]
        ts = np.nonzero((hs.to_numpy() < 0) & m)[0]
        if not len(ts):
            continue
        mt = daily_metrics(coin)
        for t in ts:
            if t < 8:
                continue
            d, dp = c.index[t], c.index[t - 1]
            P0 = c.iat[t - 1, c.columns.get_loc(coin)]
            if not np.isfinite(P0):
                continue
            hi_ = h.iat[t, h.columns.get_loc(coin)]
            rr = ret.iat[t, ret.columns.get_loc(coin)]
            v = vol.iat[t - 1, vol.columns.get_loc(coin)]
            row = {"coin": coin, "day": d, "w": float(-hs.iat[t]), "ret": float(rr), "hi_move": float(hi_ / P0 - 1) if np.isfinite(hi_) else np.nan,
                   "vol30": float(v), "r7": float(r7.iat[t - 1, r7.columns.get_loc(coin)]), "fund1": float(fund.iat[t - 1, fund.columns.get_loc(coin)]),
                   "age": int((dp - first[coin]).days), "short_pnl": float(-rr + (fund.iat[t, fund.columns.get_loc(coin)] if np.isfinite(fund.iat[t, fund.columns.get_loc(coin)]) else 0.0))}
            if mt is not None and dp in mt.index:
                k = mt.index.get_loc(dp)
                cur = mt.iloc[k]
                prev = mt.iloc[k - 3] if k >= 3 else None
                row.update({"oi_chg3": float(cur.oi / prev.oi - 1) if prev is not None and prev.oi > 0 else np.nan,
                            "retail_ls": float(cur.all_acct_ls), "retail_ls_chg3": float(cur.all_acct_ls / prev.all_acct_ls - 1) if prev is not None and prev.all_acct_ls > 0 else np.nan,
                            "top_pos_ls": float(cur.top_pos_ls)})
            rows.append(row)
    E = pd.DataFrame(rows)
    E["sq"] = ((E.hi_move > 0.30) | (E.ret > 3 * E.vol30)).astype(float)
    return E


def main(form):
    if form == "a":
        E = build(*EXPLORE)
        E.to_parquet("data/is3/sqp_explore.parquet")
        out = {"n": int(len(E)), "base_rate": round(float(E.sq.mean()), 4), "n_squeeze": int(E.sq.sum()),
               "metrics_coverage": round(float(E.oi_chg3.notna().mean()), 3), "features": {}}
        for f in ("oi_chg3", "retail_ls", "retail_ls_chg3", "top_pos_ls", "fund1", "age", "r7", "vol30"):
            g = E.dropna(subset=[f])
            q = pd.qcut(g[f].rank(method="first"), 5, labels=False)
            t = g.groupby(q).agg(rate=("sq", "mean"), n=("sq", "size"), pnl_bp=("short_pnl", lambda x: x.mean() * 1e4),
                                 lo=(f, "min"), hi=(f, "max"))
            # day-clustered check of the top-minus-bottom difference: per month means
            top, bot = g[q == 4], g[q == 0]
            mtop = top.groupby(top.day.dt.to_period("M")).sq.mean()
            mbot = bot.groupby(bot.day.dt.to_period("M")).sq.mean()
            dd = (mtop - mbot).dropna()
            out["features"][f] = {"by_quintile": {int(k): {kk: (round(float(vv), 4) if isinstance(vv, float) else vv) for kk, vv in r.items()} for k, r in t.iterrows()},
                                  "q5_over_base": round(float(t.rate.iloc[-1] / E.sq.mean()), 2), "q1_over_base": round(float(t.rate.iloc[0] / E.sq.mean()), 2),
                                  "monotone": bool(t.rate.is_monotonic_increasing or t.rate.is_monotonic_decreasing),
                                  "top_minus_bottom_month_t": round(float(dd.mean() / (dd.std() / np.sqrt(len(dd)))), 2) if len(dd) > 5 else None}
            print(f, out["features"][f]["q1_over_base"], out["features"][f]["q5_over_base"], [round(x, 3) for x in t.rate], out["features"][f]["top_minus_bottom_month_t"], flush=True)
        json.dump(out, open("research/is3/sqp_a.json", "w"), indent=1, default=str)
        print(out["n"], out["base_rate"], out["n_squeeze"], out["metrics_coverage"])


if __name__ == "__main__":
    main(sys.argv[1])
