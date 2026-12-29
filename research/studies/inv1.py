"""INV1 (interactive PC 2026-12-29; owner: "you didn't manage to come up with any of your own?"): four own ideas, one form each. Not registered.
Prereg = this docstring, committed before the run. Common thread of what worked here (ladder, delisting short): somebody must trade at a bad price.

Data bnall 1d; universe each day = top 100 by 30-d $ volume, >= 60 bars old; decided and traded at the close, 5 bp fee, volume-scaled slippage, real funding, band .002;
no name above .047. All books hold BTC against their net exposure (beta 1). 2021-04-01 .. 2026-12-28.
 I1 BROKEN PUMP. A coin's best 7-day return within the last 10 days was >= +80 % and today is the first close <= 75 % of its 10-day high close: short .047 for 10 days, at most 10.
    Payer: late buyers of the pump, trapped. (spike_high_short sold INTO the spike and lost; this waits until it has cracked.)
 I2 PAYING FOR NOTHING. 3-d funding beyond +25 %/yr while the coin's 3-d return sits in the middle 40 % of the universe: short it; below -25 %/yr with the same quiet price: long it.
    Up to 15 a side by size of funding, 1/30 each, daily weights averaged over 5 days. Payer: leveraged holders who pay and are not being paid.
 I3 STRONG HANDS. Crash day = median universe return <= -8 %. Rank by return minus beta60 x BTC's return that day: long the best 15, short the worst 15, 1/30 each, 14 days.
    Payer: weak holders still to sell after the crash.
 I4 DUMPED, NOT DOUBTED. Same crash days, among coins with below-median return: long the 10 with the largest volume / 30-d mean volume, short the 10 with the smallest, 1/20 each,
    5 days. Payer: forced sellers (heavy volume) against holders who have not reacted yet.
VERDICT = OWN1000's exam (SR >= 1, <= 1 losing year, 2x-cost SR >= .7, positive without the 10 best days, 2026-11/12 positive) AND SR > .5 in both 2021-23 and 2024-26. I3 / I4 trade
rarely, so also shown: their mean result per crash day and the same books started on 200 random days (placebo). Four tries: one narrow pass is not believed without the placebo.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.inv1 -> research/is3/inv1.json
"""
import json

import numpy as np
import pandas as pd

from kripto import backtest as bt
from research.studies import dac as D
from research.studies.own1000 import A, B, exam
from research.studies.own2 import panel

CAP = .047


def main():
    p = panel()
    c, v, F = p["close"], p["volume"], p["funding"].fillna(0.0)
    idx, cols = c.index, c.columns
    r = c.pct_change(fill_method=None)
    dv = v.rolling(30, min_periods=20).mean()
    U = (dv.where(c.notna() & (c.notna().cumsum() >= 60)).rank(axis=1, ascending=False) <= 100)
    U["BTC"] = False
    u, btc = U.to_numpy(), cols.get_loc("BTC")
    slip = bt.slippage_model(v, 1)
    T, K = c.shape

    def hedge(w):
        w = np.clip(np.nan_to_num(w), -CAP, CAP)
        w[:, btc] = 0
        w[:, btc] = -w.sum(1)
        return pd.DataFrame(w, idx, cols)

    def run(w, m=1.0):
        return bt.run(w.loc[A:B], c.loc[A:B], F.loc[A:B], slip.loc[A:B], band=.002, fee=5e-4, cost_mult=m)

    # I1
    r7 = c / c.shift(7) - 1
    hi = c.rolling(10, min_periods=5).max()
    broke = (c <= .75 * hi)
    sig = (r7.rolling(10, min_periods=1).max() >= .8) & broke & ~broke.shift(1, fill_value=False)
    s = sig.to_numpy() & u
    w1, open_ = np.zeros((T, K)), {}
    for t in range(T):
        open_ = {j: e for j, e in open_.items() if e > t}
        for j in np.flatnonzero(s[t]):
            if len(open_) < 10 and j not in open_:
                open_[j] = t + 10
        w1[t, list(open_)] = -CAP
    # I2
    f3 = (F.rolling(3, min_periods=3).mean() * 365).where(U)
    q3 = (c / c.shift(3) - 1).where(U).rank(axis=1, pct=True)
    calm = (q3 > .3) & (q3 < .7)
    pay_l, pay_s = f3.where(calm & (f3 > .25)), f3.where(calm & (f3 < -.25))
    d2 = -((pay_l.rank(axis=1, ascending=False) <= 15) * 1.0) + (pay_s.rank(axis=1, ascending=True) <= 15) * 1.0
    w2 = (d2 / 30).rolling(5, min_periods=1).mean().to_numpy()
    # I3, I4
    ru = r.where(U)
    med = ru.median(axis=1)
    crash = np.flatnonzero((med <= -.08).to_numpy() & (idx >= A) & (idx <= B))
    beta = r.rolling(60, min_periods=30).cov(r["BTC"]).div(r["BTC"].rolling(60, min_periods=30).var(), axis=0)
    resid = (ru - beta.mul(r["BTC"], axis=0)).to_numpy()
    surge, R = (v / dv).where(U).to_numpy(), ru.to_numpy()

    def ev(days, kind):
        w = np.zeros((T, K))
        for t in days:
            if kind == 3:
                g = np.flatnonzero(np.isfinite(resid[t])); o = g[np.argsort(resid[t][g])]; n = 15
            else:
                g = np.flatnonzero(np.isfinite(R[t]) & np.isfinite(surge[t]) & (R[t] < np.nanmedian(R[t]))); o = g[np.argsort(surge[t][g])]; n = 10
            if len(o) >= 2 * n:
                w[t, o[-n:]], w[t, o[:n]] = 1 / (2 * n), -1 / (2 * n)
        return w
    # a new crash replaces the old picks
    def carry(w, days, n):
        out, last = np.zeros_like(w), -10 ** 6
        for t in range(T):
            last = t if t in days else last
            if 0 <= t - last < n:
                out[t] = w[last]
        return out
    cs = set(crash.tolist())
    W = {"I1 broken pump": w1, "I2 paying for nothing": w2, "I3 strong hands": carry(ev(crash, 3), cs, 14), "I4 dumped, not doubted": carry(ev(crash, 4), cs, 5)}
    out = {"crash_days": [str(idx[t].date()) for t in crash], "I1_events": int(sum((w1[t] != 0).sum() > (w1[t - 1] != 0).sum() for t in range(1, T)))}
    fwd = {n: ((1 + r.fillna(0) - F).rolling(n).apply(np.prod, raw=True).shift(-n) - 1).to_numpy() for n in (14, 5)}
    rng = np.random.default_rng(5)
    a0, b0 = idx.get_loc(pd.Timestamp(A, tz="UTC")), T - 15
    for n, w in W.items():
        wd = hedge(w.copy())
        a, b, l = run(wd), run(wd, 2.0), run(wd.shift(1))
        o = exam(a.returns, b.returns)
        o["halves_SR"] = {h: D.sr(a.returns.loc[x:y]) for h, (x, y) in D.HALVES.items()}
        o |= {"SR_late": D.sr(l.returns), "gross": round(float(a.gross.mean()), 2), "cost%/y": round(float(a.costs.mean() * 36500), 1), "funding%/y": round(float(a.funding.mean() * 36500), 1),
              "before_costs_SR": D.sr(run(wd, 0.0).returns)}
        if min(o["halves_SR"].values()) <= .5:
            o["failed"].append(6); o["VERDICT"] = "NO" if len(o["failed"]) > 1 else "MAYBE"
        if n[1] in "34":
            k, h = int(n[1]), (14 if n[1] == "3" else 5)
            per = lambda ds: np.array([np.nansum(ev([t], k)[t] * fwd[h][t]) for t in ds if t < T - h])
            x, z = per(crash), per(rng.integers(a0, b0, 200))
            o["per_event%"] = {"n": len(x), "mean": round(x.mean() * 100, 2), "median": round(float(np.median(x)) * 100, 2), "won": round(float((x > 0).mean()), 2),
                               "random_days_mean": round(z.mean() * 100, 2), "random_days_sd": round(z.std() * 100, 2)}
        out[n] = o
        print(n, json.dumps(o))
    print(out["crash_days"], out["I1_events"])
    json.dump(out, open("research/is3/inv1.json", "w"), indent=1)


if __name__ == "__main__":
    main()
