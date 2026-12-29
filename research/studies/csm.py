"""CSM (interactive PC 2026-12-29): one cross-sectional model from many weak daily signals. Not registered. Prereg = this docstring, committed before any run.

Why now: the project tested signals one by one and dropped each that was weak alone; combining them was never tried (grep 12-29: only a 22-feature ridge on
1-min climax events, T3). Large quant funds earn from many weak, partly independent forecasts. Who pays: slow or forced holders, funding payers, late
chasers; each signal a little. Honest prior: MOST of these signals were already looked at singly on 2020-26, and coins share one factor, so breadth is less
than it looks. The model itself never sees the future (expanding window), but the LIST of features is written by someone who has read the findings.

Data: bnall 1d (every Binance USDT perp incl. delisted, no stock perps). Universe per day: top 100 by 30-d mean $ volume, >= 60 daily bars.
Features (26), each turned into a cross-sectional rank in [-.5, .5] per day, missing = 0:
  ret 1 3 7 14 28 90 d; vol 14 60 d; max day 28 d; skew 28 d; distance to 28- and 90-d high; range 14 d; funding 1 3 14 d; funding 3 minus 14 d;
  taker imbalance 1 3 14 d; volume 1/30 d and 7/60 d; Amihud 30 d; $ volume 30 d; age; BTC beta 60 d.
Target: rank of the next 5 days' holder return (price minus funding paid), decided at close d, days d+1..d+5.
Models, refit on the 1st of each month on all days whose target had ended by then (first fit 2022-01-01, data from 2020-06):
  M1 ridge on the 26 ranks, penalty = 1 % of the mean diagonal.   M2 no covariance: each feature weighted by its past mean IC / sd of IC.
  M3 ridge on ranks + squares + rank x (volume rank, vol rank) interactions, same penalty.
Book: long the 15 best, short the 15 worst, 1/30 of equity each (gross 1, dollar neutral); a name is kept until it leaves the best / worst 35. Engine =
  kripto.backtest.run: 5 bp fee, volume-scaled slippage, real funding, the $1,000 no-trade band (.01).
Halves: 2022-23 | 2024-01..2026-12-28.
PASS (then: a registered walk-forward and a paper book) if net SR >= 1.0 in BOTH halves, >= .7 overall at 2x cost, >= .7 overall one day late, and the book without its
  best 10 days is still positive. Anything less is reported as it is. Three models = three tries: a single narrow pass is not believed.
Checks: features on a panel cut in half are identical (no look-ahead); M1 trained on day-shuffled targets must have IC ~ 0.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.csm -> research/is3/csm.json
"""
import json

import numpy as np
import pandas as pd

from kripto import backtest as bt
from kripto import data
from kripto.research import default_band

H, TOP, N, KEEP = 5, 100, 15, 35
FIRST = pd.Timestamp("2022-01-01", tz="UTC")
HALVES = {"2022-23": ("2022-01-01", "2023-12-31"), "2024-26": ("2024-01-01", "2026-12-28")}


def features(p):
    c, v, f, tb = p["close"], p["volume"], p["funding"].fillna(0.0), p["taker_buy"]
    r = c.pct_change(fill_method=None)
    F = {f"ret{n}": c / c.shift(n) - 1 for n in (1, 3, 7, 14, 28, 90)}
    F |= {f"vol{n}": r.rolling(n, min_periods=n // 2).std() for n in (14, 60)}
    F["max28"], F["skew28"] = r.rolling(28, min_periods=14).max(), r.rolling(28, min_periods=14).skew()
    F |= {f"dist{n}": c / p["high"].rolling(n, min_periods=n // 2).max() - 1 for n in (28, 90)}
    F["range14"] = ((p["high"] - p["low"]) / c).rolling(14, min_periods=7).mean()
    F |= {f"fund{n}": f.rolling(n, min_periods=1).mean().where(c.notna()) for n in (1, 3, 14)}
    F["fund_chg"] = F["fund3"] - F["fund14"]
    im = (2 * tb / v.where(v > 0) - 1)
    F |= {f"flow{n}": im.rolling(n, min_periods=max(1, n // 2)).mean() for n in (1, 3, 14)}
    m = lambda n: v.rolling(n, min_periods=n // 2 or 1).mean()
    F["vsurge1"], F["vsurge7"] = v / m(30), m(7) / m(60)
    F["amihud"] = (r.abs() / v.where(v > 0)).rolling(30, min_periods=15).mean()
    F["dvol"] = m(30)
    F["age"] = c.notna().cumsum().where(c.notna())
    b = r["BTC"]
    F["beta60"] = r.rolling(60, min_periods=30).cov(b).div(b.rolling(60, min_periods=30).var(), axis=0)
    uni = (F["dvol"].where(c.notna() & (F["age"] >= 60)).rank(axis=1, ascending=False) <= TOP)
    return F, uni


def ranks(F, uni):
    """(days, coins, features) float32 in [-.5, .5]; missing or outside the universe = 0."""
    n = uni.sum(axis=1).clip(lower=2)
    return np.stack([(((x.where(uni).rank(axis=1) - 1).div(n - 1, axis=0)) - .5).fillna(0.0).to_numpy(np.float32) for x in F.values()], axis=2)


def expand(X, names):
    v, s = X[..., names.index("dvol")][..., None], X[..., names.index("vol60")][..., None]
    return np.concatenate([X, X * X - 1 / 12, X * v * 2, X * s * 2], axis=2)


def predict(X, Y, U, idx, kind):
    """Monthly expanding refits; pred[d] uses only days whose target ended before the refit day."""
    T, _, K = X.shape
    pred = np.full(U.shape, np.nan, np.float32)
    ok = U & np.isfinite(Y)
    XX, XY, ICs = np.zeros((T, K, K)), np.zeros((T, K)), np.full((T, K), np.nan)
    for t in range(T):
        m = ok[t]
        if m.sum() < 30:
            continue
        x, y = X[t, m].astype(float), Y[t, m].astype(float)
        XX[t], XY[t] = x.T @ x, x.T @ y
        d = np.sqrt((x ** 2).sum(0) * (y ** 2).sum())
        ICs[t] = np.where(d > 0, XY[t] / np.where(d > 0, d, 1), np.nan)
    CX, CY = XX.cumsum(0), XY.cumsum(0)
    start = idx.get_loc(pd.Timestamp("2020-06-01", tz="UTC"))
    beta = None
    for t in range(idx.get_loc(FIRST), T):
        if beta is None or idx[t].day == 1:
            last = t - H - 1                                          # target of day `last` ended at close t - 1
            if kind == "ic":
                h = ICs[start:last + 1]
                beta = np.nan_to_num(np.nanmean(h, 0) / np.nanstd(h, 0))
            else:
                A, b = CX[last] - CX[start - 1], CY[last] - CY[start - 1]
                beta = np.linalg.solve(A + np.eye(K) * .01 * np.trace(A) / K, b)
        pred[t] = np.where(U[t], X[t] @ beta, np.nan)
    return pred, beta


def book(pred, idx, cols):
    W = np.zeros(pred.shape)
    L, S = set(), set()
    for t in range(len(idx)):
        q = pred[t]
        g = np.flatnonzero(np.isfinite(q))
        if len(g) < 2 * KEEP:
            L, S = set(), set()
            continue
        o = g[np.argsort(q[g])]
        L, S = L & set(o[-KEEP:]), S & set(o[:KEEP])
        for j in o[::-1]:
            if len(L) >= N:
                break
            L.add(j)
        for j in o:
            if len(S) >= N:
                break
            S.add(j)
        W[t, list(L)], W[t, list(S)] = 1 / (2 * N), -1 / (2 * N)
    return pd.DataFrame(W, idx, cols)


def sr(r):
    return round(float(r.mean() / r.std() * 365 ** .5), 2) if r.std() > 0 else None


def st(res):
    r = res.returns
    e = (1 + r).cumprod()
    return {"SR": sr(r), "ann%": round((e.iloc[-1] ** (365 / len(r)) - 1) * 100, 1), "mdd%": round(float((e / e.cummax() - 1).min()) * 100, 1),
            "cost%/y": round(float(res.costs.mean() * 36500), 1), "funding%/y": round(float(res.funding.mean() * 36500), 1), "turnover/y": round(float(res.turnover.mean() * 365), 0)}


def cut(res, a, b):
    return bt.BTResult(**{k: getattr(res, k).loc[a:b] for k in ("returns", "gross", "turnover", "costs", "funding", "weights")})


def main():
    p = data.load_panel("bnall", "1d")
    p = {k: v.loc["2020-01-01":"2026-12-28"] for k, v in p.items()}
    c = p["close"]
    F, uni = features(p)
    names, idx, cols = list(F), c.index, c.columns
    half = {k: v.iloc[:1500] for k, v in p.items()}
    F2, u2 = features(half)
    assert u2.equals(uni.iloc[:1500]) and all(np.allclose(F2[k].to_numpy(float), F[k].iloc[:1500].to_numpy(float), equal_nan=True) for k in F), "look-ahead in a feature"
    del F2, u2, half
    X, U = ranks(F, uni), uni.to_numpy()
    del F
    hold = c.pct_change(fill_method=None) - p["funding"].fillna(0.0)
    fwd = hold.fillna(0.0)[::-1].rolling(H, min_periods=H).sum()[::-1].shift(-1).where(c.notna())          # days d+1 .. d+5; a coin that stops trading keeps 0
    fr = fwd.where(uni)
    Y = (fr.rank(axis=1).sub((fr.notna().sum(axis=1) + 1) / 2, axis=0).div(fr.notna().sum(axis=1).clip(lower=2) - 1, axis=0)).to_numpy(np.float32)
    slip = bt.slippage_model(p["volume"], 1)
    out = {"features": names, "days": len(idx), "end": str(idx[-1].date()), "mean_universe": round(float(uni.loc["2022":].sum(axis=1).mean()), 1)}

    def ic(pred):
        a = pd.DataFrame(pred, idx, cols)
        s = a.corrwith(pd.DataFrame(Y, idx, cols), axis=1, method="spearman").loc["2022":]
        return s

    rng = np.random.default_rng(3)
    perm = np.arange(len(idx)); a0 = idx.get_loc(pd.Timestamp("2020-06-01", tz="UTC")); perm[a0:] = rng.permutation(perm[a0:])
    Ys = Y[perm]; Ys = np.where(np.isfinite(Ys) & U, Ys, np.nan)
    out["null_IC_shuffled_days"] = round(float(ic(predict(X, Ys, U, idx, "ridge")[0]).mean()), 4)

    for nm, kind in (("M1_ridge", "ridge"), ("M2_ic_weighted", "ic"), ("M3_ridge_nonlinear", "ridge")):
        XX = expand(X, names) if nm.startswith("M3") else X
        pred, beta = predict(XX, Y, U, idx, kind)
        s = ic(pred)
        W = book(pred, idx, cols)
        W = W.loc["2022":]
        run = lambda w, m=1.0: bt.run(w, c.loc["2022":], p["funding"].loc["2022":], slip.loc["2022":], band=default_band(), fee=5e-4, cost_mult=m)
        base, x2, late, free = run(W), run(W, 2.0), run(W.shift(1)), run(W, 0.0)
        r = base.returns
        o = out[nm] = {"IC": round(float(s.mean()), 4), "IC_t_nonoverlap": round(float(s.iloc[::H].mean() / s.iloc[::H].std() * len(s.iloc[::H]) ** .5), 1),
                       "all": st(base), **{h: st(cut(base, a, b)) for h, (a, b) in HALVES.items()},
                       "by_year_SR": {int(y): sr(g) for y, g in r.groupby(r.index.year)}, "by_year%": {int(y): round(float((1 + g).prod() - 1) * 100, 1) for y, g in r.groupby(r.index.year)},
                       "before_costs_SR": sr(free.returns), "SR_2x_cost": sr(x2.returns), "SR_1_day_late": sr(late.returns),
                       "sum%_without_10_best_days": round(float(r.sort_values().iloc[:-10].sum()) * 100, 1),
                       "corr_BTC": round(float(r.corr(c["BTC"].pct_change(fill_method=None).reindex(r.index))), 2)}
        if not nm.startswith("M3"):
            o["weights_now"] = {names[i]: round(float(beta[i]), 3) for i in np.argsort(-np.abs(beta))[:10]}
        o["PASS"] = bool(all(o[h]["SR"] >= 1.0 for h in HALVES) and o["SR_2x_cost"] >= .7 and o["SR_1_day_late"] >= .7 and o["sum%_without_10_best_days"] > 0)
        o["daily"] = {"start": str(r.index[0].date()), "r": [round(float(x), 6) for x in r]}
        print(nm, json.dumps({k: v for k, v in o.items() if k != "daily"}), flush=True)
        del XX, pred
    print({k: v for k, v in out.items() if not k.startswith("M")})
    json.dump(out, open("research/is3/csm.json", "w"), indent=1)


if __name__ == "__main__":
    main()
