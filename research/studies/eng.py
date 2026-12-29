"""ENG (interactive PC 2026-12-29): can the engine be made better by breadth or by more independent legs? Not registered. Prereg = this docstring, committed before the run.

Base = ONE3 form X at vol .30 (blend, flow, CSM on 100 coins). Why breadth: CSM earned nothing on 60 coins and .6 on 100; a market-neutral book's quality grows with the number of independent bets.
Why legs: averages of weakly correlated books beat their members (ONE).
 B150 / B200   universe 150 / 200 coins (openings and CSM ranks), CSM's 15-a-side and keep-35 scaled to 22 / 52 and 30 / 70.
 +CT           a fourth leg carry_trend (Binance config defaults);   +C   carry;   +CTC   both;   +TS   tsmom registry defaults.
Everything else unchanged (scaling, caps, minimum orders at $1,000, costs).
A variant is ADOPTED only if its SR beats the base by >= .10 in BOTH halves (2021-23, 2024-26) and its 2x-cost SR is not lower than the base's. Six tries: with noise of about .15 per half, one of six passes
by luck about 1 time in 4, so a pass is reported with that. If several pass, the one with the largest gain in its worse half; combinations are not tried.
Also printed for the base: real tail numbers per vol (from tail.json) and the bootstrap of the account under a 50 %, 33 % and 0 % cut of the mean, for the size decision.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.eng -> research/is3/eng.json"""
import json

import numpy as np
import pandas as pd

from kripto import backtest as bt, one
from kripto.research import effective_minima
from kripto.strategies import REGISTRY
from research.studies import csm as C
from research.studies import dac as D
from research.studies.one2 import combine
from research.studies.one3 import boot
from research.studies.own1000 import A, B, ladders
from research.studies.own2 import panel


def legs(p, top, n, keep):
    """one2.legs_live with the breadth of the CSM book as a parameter."""
    c, v = p["close"], p["volume"]
    F, _ = C.features(p)
    F["age"] = F["age"].clip(upper=200)
    uni = F["dvol"].where(c.notna() & (c.notna().cumsum() >= 60)).rank(axis=1, ascending=False) <= top
    vol = F["vol60"].to_numpy(float)
    X, U = C.ranks(F, uni), uni.to_numpy()
    del F
    hold = c.pct_change(fill_method=None) - p["funding"].fillna(0.0)
    fwd = hold.fillna(0.0)[::-1].rolling(C.H, min_periods=C.H).sum()[::-1].shift(-1).where(c.notna() & uni)
    Y = fwd.sub(fwd.mean(axis=1), axis=0).to_numpy(float) / np.where(vol > 0, vol, np.nan)
    pred, _ = C.predict(X, Y, U, c.index, "ridge")
    del X, Y
    n0, k0 = C.N, C.KEEP
    C.N, C.KEEP = n, keep
    try:
        S = np.zeros(pred.shape)
        Lo, Sh = set(), set()
        for t in range(len(pred)):
            g = np.flatnonzero(np.isfinite(pred[t]))
            if len(g) < 2 * keep:
                Lo, Sh = set(), set()
                continue
            o = g[np.argsort(pred[t][g])]
            Lo, Sh = Lo & set(o[-keep:]), Sh & set(o[:keep])
            for j in o[::-1]:
                if len(Lo) >= n:
                    break
                Lo.add(j)
            for j in o:
                if len(Sh) >= n:
                    break
                Sh.add(j)
            S[t, list(Lo)], S[t, list(Sh)] = 1, -1
    finally:
        C.N, C.KEEP = n0, k0
    iv = np.where(S != 0, 1 / np.where(vol > 0, vol, np.nan), 0.0)
    iv = np.where(np.isfinite(iv), iv, 0.0)
    W = np.zeros_like(iv)
    for sg in (1, -1):
        a = np.where(S == sg, iv, 0.0)
        W += sg * np.minimum(.5 * a / np.maximum(a.sum(1, keepdims=True), 1e-12), .047)
    out = {"csm": pd.DataFrame(W, c.index, c.columns)}
    for k, par in (("blend", {}), ("flow", one.FLOW)):
        out[k] = opened(REGISTRY[k](p, **par), p, top)
    return out


def opened(w, p, top):
    c = p["close"]
    ok = (p["volume"].rank(axis=1, ascending=False) <= top).to_numpy() | (c.columns == "BTC")[None, :]
    w = np.nan_to_num(w.reindex(index=c.index, columns=c.columns).ffill().to_numpy())
    on, o = np.zeros(w.shape[1], bool), np.zeros_like(w)
    for t in range(len(w)):
        on = (w[t] != 0) & (on | ok[t])
        o[t] = np.where(on, w[t], 0.0)
    return pd.DataFrame(o, c.index, c.columns)


def main():
    p = panel()
    c, F = p["close"], p["funding"].fillna(0.0)
    hold = (c.pct_change(fill_method=None).fillna(0.0) - F).to_numpy()
    slip = bt.slippage_model(p["volume"], 1)
    mw = (effective_minima(c, "bnall") / 1000).fillna(0.0).to_numpy()

    def run(w, m=1.0):
        w = w.where((w.abs() >= mw) | (w == 0), 0.0)
        return bt.run(w.loc[A:B], c.loc[A:B], F.loc[A:B], slip.loc[A:B], band=.01, fee=5e-4, cost_mult=m)
    out = {}

    def judge(n, L):
        w = combine(L, hold, .30)
        b = run(w)
        r = b.returns
        out[n] = o = {**D.st(r), **{h: D.sr(r.loc[a:z]) for h, (a, z) in D.HALVES.items()}, "SR_2x_cost": D.sr(run(w, 2.0).returns), "names": round(float((b.weights.abs() > 0).sum(axis=1).mean()), 1),
                      "cost%/y": round(float(b.costs.mean() * 36500), 1)}
        if n != "base":
            e = out["base"]
            o["gain"] = {h: round(o[h] - e[h], 2) for h in D.HALVES}
            o["ADOPT"] = bool(min(o["gain"].values()) >= .10 and o["SR_2x_cost"] >= e["SR_2x_cost"])
        print(n, json.dumps(o), flush=True)
        return r
    L = legs(p, 100, 15, 35)
    judge("base", L)
    ct, ca, ts = (opened(REGISTRY[k](p), p, 100) for k in ("carry_trend", "carry", "tsmom"))
    judge("+CT", {**L, "ct": ct})
    judge("+C", {**L, "ca": ca})
    judge("+CTC", {**L, "ct": ct, "ca": ca})
    judge("+TS", {**L, "ts": ts})
    legs_alone = {k: run(combine({k: w}, hold, .30)).returns for k, w in {**L, "carry_trend": ct, "carry": ca, "tsmom": ts}.items()}
    out["corr"] = pd.DataFrame(legs_alone).corr().round(2).to_dict()
    print(pd.DataFrame(out["corr"]).to_string())
    for n, top, k, kp in (("B150", 150, 22, 52), ("B200", 200, 30, 70)):
        judge(n, legs(p, top, k, kp))
    out["ADOPTED"] = max((n for n, o in out.items() if isinstance(o, dict) and o.get("ADOPT")), key=lambda n: min(out[n]["gain"].values()), default=None)
    print("ADOPTED", out["ADOPTED"])
    ev = ladders(c.loc[A:B].index)
    tail = json.load(open("research/is3/tail.json"))
    for V in (.30, .45, .60, .75):
        e = run(combine(L, hold, V)).returns
        for M in (0, .5, 1):
            r = e + M * ev["ladder40", 1] + ev["delist6", 1]
            o = {**D.st(r), **{f"cut_{int((1 - k) * 100)}%": {q: z for q, z in boot(r, k).items() if q != "good_year_1_in_10%"} for k in (.5, .67, 1.0)},
                 "engine_worst_hour_close%": round(-8.6 * V / .30, 1), "one_hour_bound%": round(-23.0 * V / .30 - M * 15.1, 1), "since_2026-11-10%": round(float((1 + r.loc["2026-11-10":]).prod() - 1) * 100, 1)}
            out[f"V{int(V * 100)}_M{M}"] = o
            print(f"V{int(V * 100)}_M{M}", json.dumps(o), flush=True)
    json.dump(out, open("research/is3/eng.json", "w"), indent=1)


if __name__ == "__main__":
    main()
