"""INTRA (interactive PC 2026-12-29): a fourth, independent engine leg made only from what happens INSIDE the day. Not registered. Prereg = this docstring, committed before any number.
Never used here: every daily leg sees day totals. Mechanism: who trades when differs (Asia / Europe / US hours), steady buying and one jump have the same daily return but not the same buyers, closes
near the low after heavy volume mean unfinished selling. Outside hint: github SmartR168 (single intraday factors, SR .5-1.45 at 2 bp).
Data: 1-h bars of every coin ever in the top 100 (ends 2026-10-31), 100-coin daily universe as the engine. 16 features at each 00:00 close, from hours already closed:
  skew, kurtosis, downside share of variance (120 h); largest |hour| / sum |hours| (120 h); returns summed over Asia 00-07, Europe 08-12, US 13-20 UTC hours of the last 5 days; lag-1 autocorrelation (120 h);
  close location in the day's range (1 d, 3-d mean); close / volume-weighted price - 1 (24 h, 120 h); signed volume share (24 h, 120 h); 24-h / 168-h vol; US share of volume (5 d).
Model and book: exactly CSM R1's (ranks, ridge 1 %, target 5-day holder return in vol units, monthly expanding refit from 2020-06, first use 2022-01, 15 / 15, 1/vol, keep 35).
ADOPT as a fourth leg if the engine with it beats the three-leg engine by >= .10 SR in BOTH 2022-23 and 2024-26.10, its own SR is > 0 in both, and its correlation with every leg is < .5. One try.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.intra build | run -> research/is3/intra.json"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from kripto import backtest as bt, data, one
from kripto.research import effective_minima
from research.studies import csm as C
from research.studies import dac as D
from research.studies.one2 import combine, legs_live
from research.studies.own2 import panel

SRC, OUT = data.DATA / "bn" / "klines_1h_all", data.DATA / "is3" / "intra_features.parquet"
A, B = "2022-01-01", "2026-10-31"
HV = {"2022-23": (A, "2023-12-31"), "2024-26": ("2024-01-01", B)}


def coin(f):
    k = pd.read_parquet(f)
    k = k.set_index(pd.to_datetime(k["t"].astype("int64"), unit="ms", utc=True)).sort_index()
    k = k[~k.index.duplicated()]
    if len(k) < 24 * 30:
        return None
    k = k.reindex(pd.date_range(k.index[0].floor("1D"), k.index[-1], freq="1h"))
    c = k.c.astype(float).ffill()
    h, l, q = k.h.astype(float).fillna(c), k.l.astype(float).fillna(c), k.qv.astype(float).fillna(0.0)
    r = np.log(c).diff()
    R = lambda n: r.rolling(n, min_periods=int(n * .7))
    hr = r.index.hour
    ss = lambda m, n: r.where(m, 0.0).rolling(n, min_periods=int(n * .7)).sum()
    us = (hr >= 13) & (hr <= 20)
    vw = lambda n: c / ((c * q).rolling(n, min_periods=n // 2).sum() / q.rolling(n, min_periods=n // 2).sum().where(lambda x: x > 0)) - 1
    sv = lambda n: (np.sign(r) * q).rolling(n, min_periods=n // 2).sum() / q.rolling(n, min_periods=n // 2).sum().where(lambda x: x > 0)
    hi, lo = h.rolling(24, min_periods=20).max(), l.rolling(24, min_periods=20).min()
    loc = (c - lo) / (hi - lo).where(hi > lo)
    F = {"skew": R(120).skew(), "kurt": R(120).kurt(), "down": (r.clip(upper=0) ** 2).rolling(120, min_periods=80).sum() / (r ** 2).rolling(120, min_periods=80).sum().where(lambda x: x > 0),
         "jump": r.abs().rolling(120, min_periods=80).max() / r.abs().rolling(120, min_periods=80).sum().where(lambda x: x > 0),
         "asia": ss(hr <= 7, 120), "eu": ss((hr >= 8) & (hr <= 12), 120), "us": ss(us, 120), "ac1": r.rolling(120, min_periods=80).corr(r.shift(1)),
         "loc1": loc, "loc3": (loc + loc.shift(24) + loc.shift(48)) / 3, "vwap24": vw(24), "vwap120": vw(120), "sv24": sv(24), "sv120": sv(120), "volr": R(24).std() / R(168).std(),
         "us_vol": q.where(us, 0.0).rolling(120, min_periods=80).sum() / q.rolling(120, min_periods=80).sum().where(lambda x: x > 0)}
    d = pd.DataFrame(F)
    d = d[d.index.hour == 23]                                   # the 23:00 bar closes with the day
    d.index = d.index.floor("1D")
    return f.stem.removesuffix("USDT"), d.astype(np.float32)


def build():
    with ProcessPoolExecutor(3) as ex:
        x = {r[0]: r[1] for r in ex.map(coin, sorted(SRC.glob("*.parquet")), chunksize=8) if r}
    pd.concat(x, axis=1).to_parquet(OUT)
    print(len(x), "coins", flush=True)


def run():
    p = {k: v.loc[:B] for k, v in panel().items()}
    c, F = p["close"], p["funding"].fillna(0.0)
    hold = (c.pct_change(fill_method=None).fillna(0.0) - F).to_numpy()
    slip = bt.slippage_model(p["volume"], 1)
    mw = (effective_minima(c, "bnall") / 1000).fillna(0.0).to_numpy()

    def net(w, m=1.0):
        w = w.where((w.abs() >= mw) | (w == 0), 0.0)
        return bt.run(w.loc[A:B], c.loc[A:B], F.loc[A:B], slip.loc[A:B], band=.01, fee=5e-4, cost_mult=m)
    L = legs_live(p, one.FLOW, 100)
    FT, uni = one.features(p)
    vol = FT["vol60"].to_numpy(float)
    X = pd.read_parquet(OUT)
    names = list(dict.fromkeys(X.columns.get_level_values(1)))
    FF = {n: X.xs(n, axis=1, level=1).reindex(index=c.index, columns=c.columns) for n in names}
    cov = round(float((FF["skew"].notna() & uni).loc[A:B].sum().sum() / uni.loc[A:B].sum().sum()), 2)
    fwd = pd.DataFrame(hold, c.index, c.columns)[::-1].rolling(C.H, min_periods=C.H).sum()[::-1].shift(-1).where(c.notna() & uni)
    Y = fwd.sub(fwd.mean(axis=1), axis=0).to_numpy(float) / np.where(vol > 0, vol, np.nan)
    pred, beta = C.predict(one.ranks(FF, uni), Y, uni.to_numpy(), c.index, "ridge")
    S = np.sign(C.book(pred, c.index, c.columns).to_numpy())
    iv = np.where(S != 0, 1 / np.where(vol > 0, vol, np.nan), 0.0)
    iv = np.where(np.isfinite(iv), iv, 0.0)
    W = np.zeros_like(iv)
    for sg in (1, -1):
        a = np.where(S == sg, iv, 0.0)
        W += sg * np.minimum(.5 * a / np.maximum(a.sum(1, keepdims=True), 1e-12), .047)
    leg = pd.DataFrame(W, c.index, c.columns)
    hv = lambda r: {h: D.sr(r.loc[a:b]) for h, (a, b) in HV.items()}
    e0, e1 = net(combine(L, hold, .30)).returns, net(combine({**L, "intra": leg}, hold, .30)).returns
    x = net(combine({"intra": leg}, hold, .30))
    alone = {k: net(combine({k: w}, hold, .30)).returns for k, w in L.items()}
    out = {"coverage": cov, "leg": {**D.st(x.returns), **hv(x.returns), "SR_before_costs": D.sr(net(combine({"intra": leg}, hold, .30), 0.0).returns), "cost%/y": round(float(x.costs.mean() * 36500), 1),
           "by_year%": {int(y): round(float((1 + g).prod() - 1) * 100, 1) for y, g in x.returns.groupby(x.returns.index.year)}},
           "corr": {k: round(float(x.returns.corr(r)), 2) for k, r in alone.items()}, "engine": {**D.st(e0), **hv(e0)}, "engine_with_it": {**D.st(e1), **hv(e1)},
           "weights": {names[i]: round(float(beta[i]), 3) for i in np.argsort(-np.abs(beta))}}
    g = {h: round(out["engine_with_it"][h] - out["engine"][h], 2) for h in HV}
    out["gain"], out["ADOPT"] = g, bool(min(g.values()) >= .10 and min(out["leg"][h] for h in HV) > 0 and max(out["corr"].values()) < .5)
    print(json.dumps(out, indent=1))
    json.dump(out, open("research/is3/intra.json", "w"), indent=1)


if __name__ == "__main__":
    {"build": build, "run": run}[sys.argv[1]]()
