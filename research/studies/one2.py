"""ONE2 (interactive PC 2026-12-29): attacks on ONE and its live form. Not registered. Prereg = this docstring, committed before the run.

LIVE FORM (what kripto could trade tomorrow): as ONE's E3 + events, but (a) a coin can be OPENED only on a day it is among the 60 most traded (live's universe), CSM ranks the top 60;
 (b) CSM's coin age is capped at 200 days (live keeps 220 days of history); (c) no target below the coin's real minimum order at $1,000 is opened.
ATTACKS on the live form at V .55 (engine alone, events excluded, so they cannot hide a weak engine):
 1 look-ahead: target weights computed on data cut at 2024-06-30 equal the full-data weights up to that day;   2 one day late;   3 double costs;
 4 without the 10 coins that earned most;   5 each leg left out in turn;   6 names scrambled among coins of similar volume, 10 times;   7 no single-name cap (.35 only);
 8 vol windows 30/60 and 120/240 instead of 60/120 (robustness only, nothing is chosen from it).
SURVIVES if engine SR >= 1.3 in both halves, late >= 1.2, 2x cost >= 1.2, without the 10 best coins >= 1.0, every leave-one-out >= 1.1, real SR > the best scramble, look-ahead clean.
If it survives: build it as a paper account of $1,000 at the V ONE's rule chose. If not: say which attack broke it.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.one2 -> research/is3/one2.json
"""
import json

import numpy as np
import pandas as pd

from kripto import backtest as bt
from kripto.research import effective_minima, live_clip
from kripto.strategies import REGISTRY
from research.studies import csm as C
from research.studies import dac as D
from research.studies.own1000 import A, B, ladders
from research.studies.own2 import panel

V0 = .55


def legs_live(p, params, top=60):
    """Unscaled target weights of the three legs under live's universe; every step uses data through the decision close only."""
    c, v = p["close"], p["volume"]
    F, _ = C.features(p)
    F["age"] = F["age"].clip(upper=200)
    dv = F["dvol"].where(c.notna() & (c.notna().cumsum() >= 60))
    uni = dv.rank(axis=1, ascending=False) <= top
    vol = F["vol60"].to_numpy(float)
    X, U = C.ranks(F, uni), uni.to_numpy()
    del F
    hold = c.pct_change(fill_method=None) - p["funding"].fillna(0.0)
    fwd = hold.fillna(0.0)[::-1].rolling(C.H, min_periods=C.H).sum()[::-1].shift(-1).where(c.notna() & uni)
    fwd.iloc[-C.H:] = np.nan
    Y = fwd.sub(fwd.mean(axis=1), axis=0).to_numpy(float) / np.where(vol > 0, vol, np.nan)
    pred, _ = C.predict(X, Y, U, c.index, "ridge")
    S = np.sign(C.book(pred, c.index, c.columns).to_numpy())
    iv = np.where(S != 0, 1 / np.where(vol > 0, vol, np.nan), 0.0)
    iv = np.where(np.isfinite(iv), iv, 0.0)
    W = np.zeros_like(iv)
    for sg in (1, -1):
        a = np.where(S == sg, iv, 0.0)
        W += sg * np.minimum(.5 * a / np.maximum(a.sum(1, keepdims=True), 1e-12), .047)
    L = {"blend": REGISTRY["blend"](p), "flow": REGISTRY["flow"](p, **params), "csm": pd.DataFrame(W, c.index, c.columns)}
    ok = ((v.rank(axis=1, ascending=False) <= top).to_numpy()) | (c.columns == "BTC")[None, :]
    out = {}
    for k, w in L.items():
        w = np.nan_to_num(w.reindex(index=c.index, columns=c.columns).ffill().to_numpy())
        if k != "csm":
            on, o = np.zeros(w.shape[1], bool), np.zeros_like(w)
            for t in range(len(w)):
                on = (w[t] != 0) & (on | ok[t])
                o[t] = np.where(on, w[t], 0.0)
            w = o
        out[k] = pd.DataFrame(w, c.index, c.columns)
    return out


def combine(L, hold, V=V0, n1=120, n2=60, caps=True):
    """Equal-risk average of the legs that exist, then the account's vol target, then live's limits."""
    def scaled(w, target, n, lo, hi):
        s = pd.Series((w.shift(1).fillna(0.0).to_numpy() * hold).sum(1), w.index)
        sd = s.where(s != 0).rolling(n, min_periods=20).std() * 365 ** .5
        return w.mul((target / sd).clip(lo, hi).fillna(1.0), axis=0)
    S = {k: scaled(w, .25, n1, .3, 3.0) for k, w in L.items()}
    n = sum((w.abs().sum(axis=1) > 0).astype(float) for w in S.values()).clip(lower=1)
    w = scaled(sum(S.values()).div(n, axis=0), V, n2, .3, 4.0)
    if caps:
        return live_clip(w, "bnall")
    w = w.clip(-.35, .35)
    g = w.abs().sum(axis=1)
    return w.mul((3 / g).where(g > 3, 1.0), axis=0)


def main():
    p = panel()
    c, F = p["close"], p["funding"].fillna(0.0)
    slip = bt.slippage_model(p["volume"], 1)
    params = json.load(open("config/strategies.json"))["flow@bn"].get("params", {})
    H = lambda q: (q["close"].pct_change(fill_method=None).fillna(0.0) - q["funding"].fillna(0.0)).to_numpy()
    hold = H(p)
    L = legs_live(p, params)
    mw = effective_minima(c, "bnall") / 1000

    def run(w, m=1.0, mins=True):
        if mins:
            x = mw.reindex(index=w.index, columns=w.columns).fillna(0.0).to_numpy()
            w = w.where((w.abs() >= x) | (w == 0), 0.0)
        return bt.run(w.loc[A:B], c.loc[A:B], F.loc[A:B], slip.loc[A:B], band=.01, fee=5e-4, cost_mult=m)
    W = combine(L, hold)
    b = run(W)
    r = b.returns
    hv = lambda x: {h: D.sr(x.loc[a:z]) for h, (a, z) in D.HALVES.items()}
    out = {"engine_live_form": {**D.st(r), "halves": hv(r), "by_year%": {int(y): round(float((1 + g).prod() - 1) * 100, 1) for y, g in r.groupby(r.index.year)},
                                "gross": round(float(b.gross.mean()), 2), "names": round(float((b.weights.abs() > 0).sum(axis=1).mean()), 1), "cost%/y": round(float(b.costs.mean() * 36500), 1),
                                "funding%/y": round(float(b.funding.mean() * 36500), 1), "corr_BTC": round(float(r.corr(c["BTC"].pct_change(fill_method=None).reindex(r.index))), 2)}}
    print(json.dumps(out), flush=True)
    q = {k: x.loc[:"2024-06-30"] for k, x in p.items()}
    Wc = combine(legs_live(q, params), H(q))
    d = (Wc - W.reindex(index=Wc.index, columns=Wc.columns)).abs().loc["2021-04-01":]
    out["1_lookahead_max_weight_difference"] = float(d.max().max())
    out["2_late"], out["3_2x_cost"] = D.sr(run(W.shift(1)).returns), D.sr(run(W, 2.0).returns)
    con = (b.weights * pd.DataFrame(hold, c.index, c.columns).loc[A:B]).sum().sort_values(ascending=False)
    top = [k for k in con.index if k != "BTC"][:10]
    w = W.copy(); w[top] = 0.0
    out["4_without_10_best"] = {"coins": {k: round(float(con[k]) * 100) for k in top}, "SR": D.sr(run(w).returns), "ann%": D.st(run(w).returns)["ann%"]}
    out["5_leave_one_out"] = {k: D.sr(run(combine({a: x for a, x in L.items() if a != k}, hold)).returns) for k in L}
    out["legs_alone"] = {k: D.sr(run(combine({k: L[k]}, hold)).returns) for k in L}
    print({k: v for k, v in out.items() if k != "engine_live_form"}, flush=True)
    rng = np.random.default_rng(2)
    rk = p["volume"].rolling(30, min_periods=5).mean().rank(axis=1, ascending=False).to_numpy()
    ok, w0, btc, sc = c.notna().to_numpy(), W.to_numpy(), c.columns.get_loc("BTC"), []
    for _ in range(10):
        x = np.zeros_like(w0)
        for t in range(0, len(w0), 14):
            u = np.flatnonzero(ok[t] & np.isfinite(rk[t])); u = u[u != btc]; o = u[np.argsort(rk[t][u])]
            m = np.arange(w0.shape[1])
            for g in np.array_split(o, max(1, len(o) // 25)):
                m[g] = rng.permutation(g)
            x[t:t + 14][:, m] = w0[t:t + 14]
        x[:, btc] = w0[:, btc]
        sc.append(D.sr(run(pd.DataFrame(x, c.index, c.columns), mins=False).returns))
    out["6_scrambled"] = {"mean": round(float(np.mean(sc)), 2), "best": max(sc)}
    out["7_no_name_cap"] = D.st(run(combine(L, hold, caps=False)).returns)
    out["8_windows"] = {"60/30": D.sr(run(combine(L, hold, n1=60, n2=30)).returns), "240/120": D.sr(run(combine(L, hold, n1=240, n2=120)).returns)}
    e = out["engine_live_form"]
    out["broken_by"] = [k for k, bad in {"halves": min(e["halves"].values()) < 1.3, "1 look-ahead": out["1_lookahead_max_weight_difference"] > 1e-6, "2 late": out["2_late"] < 1.2,
                        "3 costs": out["3_2x_cost"] < 1.2, "4 best coins": out["4_without_10_best"]["SR"] < 1.0, "5 leave one out": min(out["5_leave_one_out"].values()) < 1.1,
                        "6 scramble": max(sc) >= e["SR"]}.items() if bad]
    ev = ladders(r.index)
    s = ev["ladder40", 1] + ev["delist6", 1]
    for V in (.25, .40, .55):
        x = run(combine(L, hold, V)).returns + s
        out[f"account_V{int(V * 100)}"] = {**D.st(x), "by_year%": {int(y): round(float((1 + g).prod() - 1) * 100, 1) for y, g in x.groupby(x.index.year)}, "since_2026-11-10%": round(float((1 + x.loc["2026-11-10":]).prod() - 1) * 100, 1)}
        out[f"account_V{int(V * 100)}"]["daily"] = {"start": str(x.index[0].date()), "r": [round(float(z), 6) for z in x]}
    print(json.dumps({k: ({a: z for a, z in v.items() if a != "daily"} if isinstance(v, dict) else v) for k, v in out.items() if k[0] in "678ab"}))
    json.dump(out, open("research/is3/one2.json", "w"), indent=1)


if __name__ == "__main__":
    main()
