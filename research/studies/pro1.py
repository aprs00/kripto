"""PRO1 (interactive PC 2026-12-29; owner: "researching professional strategies"): four published / professional forms, one specification each, judged alone and as a fourth engine leg.
Not registered. Prereg = this docstring, committed before the run. Data: bn100 1h (every coin ever in the top 100, ends 2026-10-31) and bnall 1d; costs 5 bp + volume-scaled slippage, funding.

 SKEW  'intraday return skewness' (github SmartR168: SR 1.45 at 2 bp, 24-h hold, formula withheld). Mine: skewness of the last 120 hourly returns; short the 15 most positive, long the 15 most
       negative of the top 100, 1/vol sizes, weights averaged over 5 days (turnover is why the original cannot survive our costs).
 ADT   'AdaptiveTrend' (arXiv 2602.11708, SR 2.41 claimed 2022-24). 6-h bars; each month, per coin, the best of 36 settings on the PRECEDING month's net Sharpe: lookback 4 / 12 / 28 / 60 bars,
       entry 2 / 5 / 10 %, stop 2 / 2.5 / 3.5 ATR(14) trailing; a coin trades next month only if that Sharpe >= 1.3 (long side, 15 most traded) or >= 1.7 (short side, ranks 86-100: volume stands
       in for market cap, their number of shorts is not published); 70 % of equity over the longs, 30 % over the shorts, equal weights.
 EQ7   plain average of seven textbook ranks (the idea of github hamkhadafi: SR 1.42, sealed year 1.08; its seven are not named, these are mine): + 28-d momentum skipping a day, + nearness to the
       90-d high, - 30-d funding, - 60-d vol, - 28-d max day, + 14-d taker flow, - 3-d return. 15 / 15, 1/vol sizes, keep-35 hysteresis as CSM.
 PCA   residual reversal (Avellaneda-Lee): top 60, 5 principal components of 60 daily returns; short the 10 highest, long the 10 lowest 5-day residual sums in residual-vol units; 3-day average.
JUDGE (2021-04-01 .. 2026-10-31): alone SR >= .8, > 0 in both halves, SR >= .5 at 2x cost, correlation with each engine leg < .5; AND the equal-risk average of the engine's three legs plus it
 beats the three legs alone by >= .10 SR in BOTH halves (each leg scaled to 25 % by its own trailing 120-d vol). Only then may it enter a NEW book beside conquer@bn (whose rules are frozen).
 Four tries on much-seen data.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.pro1 build | run -> research/is3/pro1.json
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from kripto import backtest as bt
from kripto import data, one
from kripto.research import live_clip
from research.studies import dac as D
from research.studies.own2 import panel

A, B = "2021-04-01", "2026-10-31"
HV = {"2021-23": (A, "2023-12-31"), "2024-26": ("2024-01-01", B)}
OUT = data.DATA / "is3" / "pro1"
SRC = data.DATA / "bn" / "klines_1h_all"
GRID = [(L, th, a) for L in (4, 12, 28, 60) for th in (.02, .05, .10) for a in (2.0, 2.5, 3.5)]


def one_coin(f):
    """Hourly file -> (daily skew of the last 120 hourly returns, 6-h net returns of the 36 trend settings: long and short separately)."""
    k = pd.read_parquet(f)
    t = pd.to_datetime(k["t"].astype("int64"), unit="ms", utc=True)
    k = k.set_index(t).sort_index()
    k = k[~k.index.duplicated()].loc["2020-10-01":B]
    if len(k) < 24 * 40:
        return None
    x = np.log(k.c.astype(float)).diff()
    skew = x.rolling(120, min_periods=80).skew()
    skew = skew[skew.index.hour == 23]
    skew.index = skew.index.floor("1D")
    g = k.resample("6h")
    c, h, l = g.c.last().ffill().to_numpy(float), g.h.max().to_numpy(float), g.l.min().to_numpy(float)
    q = g.qv.sum().to_numpy(float)
    ix = g.c.last().index
    h, l = np.where(np.isfinite(h), h, c), np.where(np.isfinite(l), l, c)
    T, G = len(c), len(GRID)
    pc = np.r_[c[0], c[:-1]]
    atr = pd.Series(np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))).rolling(14, min_periods=14).mean().to_numpy()
    dv = pd.Series(q).rolling(28, min_periods=8).mean().to_numpy() * 4
    cost = 5e-4 + np.clip(3 * np.sqrt(50e6 / np.clip(np.nan_to_num(dv, nan=1e4), 1e4, None)), 1.5, 25) / 1e4
    Ls, th, al = np.array([x[0] for x in GRID]), np.array([x[1] for x in GRID]), np.array([x[2] for x in GRID])
    ret = np.r_[0, c[1:] / c[:-1] - 1]
    out = {}
    for side in (1, -1):
        pos, stop, R, Q = np.zeros(G), np.zeros(G), np.zeros((T, G), np.float32), np.zeros((T, G), np.int8)
        for t_ in range(61, T):
            R[t_] = pos * side * ret[t_]                                   # held through bar t_
            if not np.isfinite(atr[t_]):
                continue
            mom = c[t_] / c[t_ - Ls] - 1
            old = pos.copy()
            stop = np.where(pos > 0, np.maximum(stop, side * c[t_] - al * atr[t_]), stop)
            pos = np.where((pos > 0) & (side * c[t_] < stop), 0.0, pos)
            new = (old == 0) & (side * mom > th)
            stop = np.where(new, side * c[t_] - al * atr[t_], stop)
            pos = np.where(new, 1.0, pos)
            R[t_] -= np.abs(pos - old) * cost[t_]
            Q[t_] = pos
        out[side] = (R, Q)
    return f.stem.removesuffix("USDT"), skew.astype(np.float32), ix, out


def build():
    OUT.mkdir(parents=True, exist_ok=True)
    fs = sorted(SRC.glob("*.parquet"))
    sk, cols = {}, []
    with ProcessPoolExecutor(3) as ex:
        for r in ex.map(one_coin, fs, chunksize=4):
            if r is None:
                continue
            n, s, ix, o = r
            sk[n] = s
            np.savez_compressed(OUT / f"{n}.npz", t=ix.as_unit("ms").asi8, rl=o[1][0], ql=o[1][1], rs=o[-1][0], qs=o[-1][1])
            cols.append(n)
    pd.DataFrame(sk).to_parquet(OUT / "skew.parquet")
    print(len(cols), "coins built", flush=True)


def adt(p):
    """Daily net returns of ADT (funding charged on the daily net position sign)."""
    c, v, F = p["close"], p["volume"], p["funding"].fillna(0.0)
    rk = v.rolling(30, min_periods=20).mean().where(c.notna()).rank(axis=1, ascending=False)
    idx = c.loc[A:B].index
    tot, used = pd.Series(0.0, idx), []
    Z = {}
    months = pd.date_range("2021-04-01", B, freq="MS", tz="UTC")

    def get(n):
        if n not in Z:
            f = OUT / f"{n}.npz"
            z = np.load(f) if f.exists() else None
            Z[n] = None if z is None else (pd.to_datetime(z["t"], unit="ms", utc=True), {k: z[k] for k in ("rl", "ql", "rs", "qs")})
        return Z[n]
    for m in months:
        r0 = rk.loc[:m - pd.Timedelta(days=1)].iloc[-1]
        a, b = m - pd.DateOffset(months=1), m + pd.DateOffset(months=1)
        for side, lo, hi, gam, w in (("l", 0, 15, 1.3, .7), ("s", 85, 100, 1.7, .3)):
            pick = []
            for n in r0.index[(r0 > lo) & (r0 <= hi)]:
                z = get(n)
                if z is None:
                    continue
                t, x = z
                i, j, k = t.searchsorted(a), t.searchsorted(m), t.searchsorted(b)
                R = x["r" + side][i:j].astype(float)
                if len(R) < 100:
                    continue
                sd = R.std(0)
                s = np.where(sd > 0, R.mean(0) / np.where(sd > 0, sd, 1) * (4 * 365) ** .5, -9)
                g = int(s.argmax())
                if s[g] >= gam:
                    pick.append((n, t[j:k], x["r" + side][j:k, g].astype(float), x["q" + side][j:k, g].astype(float)))
            for n, t, r, q in pick:
                d = pd.Series(r, t).groupby(t.floor("1D")).sum()
                hold = pd.Series(q, t).groupby(t.floor("1D")).mean()
                fu = (F[n].reindex(d.index).fillna(0.0) * hold) if n in F else 0.0
                tot = tot.add((d - (1 if side == "l" else -1) * fu) * w / len(pick), fill_value=0.0)
            used.append(len(pick))
    return tot.reindex(idx).fillna(0.0), round(float(np.mean(used)), 1)


def side_book(score, uni, vol, n=15, keep=35, cap=.047):
    """n long (highest score) / n short with hysteresis, 1/vol sizes, each side .5."""
    q = np.where(uni, score, np.nan)
    S, L, Q = np.zeros(q.shape), set(), set()
    for t in range(len(q)):
        g = np.flatnonzero(np.isfinite(q[t]))
        if len(g) < 2 * keep and len(g) < 4 * n:
            L, Q = set(), set()
            continue
        k = min(keep, len(g) // 2)
        o = g[np.argsort(q[t][g])]
        L, Q = L & set(o[-k:]), Q & set(o[:k])
        for j in o[::-1]:
            if len(L) >= n:
                break
            L.add(j)
        for j in o:
            if len(Q) >= n:
                break
            Q.add(j)
        S[t, list(L)], S[t, list(Q)] = 1, -1
    iv = np.where(S != 0, 1 / np.where(vol > 0, vol, np.nan), 0.0)
    iv = np.where(np.isfinite(iv), iv, 0.0)
    W = np.zeros_like(iv)
    for sg in (1, -1):
        a = np.where(S == sg, iv, 0.0)
        W += sg * np.minimum(.5 * a / np.maximum(a.sum(1, keepdims=True), 1e-12), cap)
    return W


def run():
    p = {k: v.loc[:B] for k, v in panel().items()}
    c, F, v = p["close"], p["funding"].fillna(0.0), p["volume"]
    idx, cols = c.index, c.columns
    slip = bt.slippage_model(v, 1)
    r = c.pct_change(fill_method=None)
    FT, uni = one.features(p)
    vol, U = FT["vol60"].to_numpy(float), uni.to_numpy()
    W = {}
    sk = pd.read_parquet(OUT / "skew.parquet").reindex(index=idx, columns=cols)
    W["SKEW"] = pd.DataFrame(side_book(-sk.to_numpy(float), U & sk.notna().to_numpy(), vol), idx, cols).rolling(5, min_periods=1).mean()
    rank = lambda x: x.where(uni).rank(axis=1, pct=True) - .5
    mom = c.shift(1) / c.shift(28) - 1
    score = rank(mom) + rank(FT["dist90"]) - rank(F.rolling(30, min_periods=10).mean().where(c.notna())) - rank(FT["vol60"]) - rank(FT["max28"]) + rank(FT["flow14"]) - rank(FT["ret3"])
    W["EQ7"] = pd.DataFrame(side_book(score.to_numpy(float), U, vol), idx, cols)
    rk = FT["dvol"].where(uni).rank(axis=1, ascending=False).to_numpy()
    X, S = r.to_numpy(float), np.full(c.shape, np.nan)
    for t in range(idx.get_loc(pd.Timestamp("2021-02-01", tz="UTC")), len(idx)):
        g = np.flatnonzero(rk[t] <= 60)
        M = X[t - 59:t + 1][:, g]
        g, M = g[np.isfinite(M).all(0)], M[:, np.isfinite(M).all(0)]
        if len(g) < 30:
            continue
        sd = M.std(0)
        Y = (M - M.mean(0)) / sd
        u, s, vt = np.linalg.svd(Y, full_matrices=False)
        E = Y - (u[:, :5] * s[:5]) @ vt[:5]
        S[t, g] = -E[-5:].sum(0) / (E.std(0) * 5 ** .5)
    W["PCA"] = pd.DataFrame(side_book(S, np.isfinite(S), vol, n=10, keep=12), idx, cols).rolling(3, min_periods=1).mean()

    def net(w, m=1.0):
        return bt.run(live_clip(w, "bnall").loc[A:B], c.loc[A:B], F.loc[A:B], slip.loc[A:B], band=.002, fee=5e-4, cost_mult=m)
    par = one.FLOW
    from research.studies.one2 import legs_live
    legs = {k: net(w).returns for k, w in legs_live(p, par, 100).items()}
    R, out = {}, {}
    for n, w in W.items():
        a = net(w)
        R[n] = a.returns
        out[n] = {**D.st(a.returns), "cost%/y": round(float(a.costs.mean() * 36500), 1), "funding%/y": round(float(a.funding.mean() * 36500), 1), "SR_2x_cost": D.sr(net(w, 2.0).returns),
                  "SR_before_costs": D.sr(net(w, 0.0).returns)}
    R["ADT"], k = adt(p)
    out["ADT"] = {**D.st(R["ADT"]), "coins_per_side": k, "SR_2x_cost": None, "claimed_2022-24": D.sr(R["ADT"].loc["2022":"2024"])}

    def scale(s):
        sd = s.where(s != 0).rolling(120, min_periods=20).std().shift(1) * 365 ** .5
        return s * (.25 / sd).clip(.3, 3.0).fillna(1.0)

    def avg(names):
        x = pd.DataFrame({n: scale((legs | R)[n]) for n in names})
        live = pd.DataFrame({n: ((legs | R)[n] != 0).cummax() for n in names})
        return x.where(live).mean(axis=1).fillna(0.0)
    base = avg(list(legs))
    half = lambda s: {h: D.sr(s.loc[a:b]) for h, (a, b) in HV.items()}
    out["engine_three_legs"] = {"SR": D.sr(base), **half(base), "legs": {k: D.sr(s) for k, s in legs.items()}}
    print("engine", json.dumps(out["engine_three_legs"]))
    for n in ("SKEW", "ADT", "EQ7", "PCA"):
        o, s = out[n], R[n]
        e = avg(list(legs) + [n])
        o |= {"halves": half(s), "by_year%": {int(y): round(float((1 + g).prod() - 1) * 100, 1) for y, g in s.groupby(s.index.year)}, "corr": {k: round(float(s.corr(x)), 2) for k, x in legs.items()},
              "engine_with_it": {"SR": D.sr(e), **half(e)}}
        o["ALONE"] = bool(o["SR"] >= .8 and min(o["halves"].values()) > 0 and (o["SR_2x_cost"] is None or o["SR_2x_cost"] >= .5) and max(o["corr"].values()) < .5)
        o["HELPS"] = bool(all(o["engine_with_it"][h] >= out["engine_three_legs"][h] + .10 for h in HV))
        o["daily"] = {"start": str(s.index[0].date()), "r": [round(float(x), 6) for x in s]}
        print(n, json.dumps({k: x for k, x in o.items() if k != "daily"}), flush=True)
    json.dump(out, open("research/is3/pro1.json", "w"), indent=1)


if __name__ == "__main__":
    {"build": build, "run": run}[sys.argv[1]]()
