"""INV2 (interactive PC 2026-12-29): FOLLOW THE DUMP, the reverse of INV1's I4, on instruments not used to find it. Not registered. Prereg = this docstring, before the run.

Found: I4 (after a crash day, among losers, long the heaviest volume surges, short the quietest) lost in every year 2021-26, SR -1.25 / -1.22 in the two halves, -1.06 before
costs, -1.16 % per event vs +.25 % on random days. Reading: volume in a crash marks sellers who know or must keep selling; quiet falls are plain beta and come back.
A sign flip after looking is worth nothing by itself, so it is judged on data I4 did not touch:
 R1 (the judge) coins ranked 101-250 by 30-d $ volume (I4 used 1-100), same crash days, same rule reversed: among below-median returns short the 10 largest
    volume / 30-d mean, long the 10 smallest, 5 days, BTC against the net, name cap .047.
 R2 (the judge) milder days, median universe return in (-8 %, -5 %], coins ranked 1-100: days I4 did not trade.
 M  the mirror of I4 itself, net of costs (seen, for the record), a day late, at 2x cost.
 Placebo for each: the same book started on 300 random other days.
REPLICATED if R1 AND R2 each have a mean per event > 0, day-clustered t >= 1.65 (one-sided 5 %) and above their placebo mean, and R1 is positive in both halves.
Then M may enter the combined account as a sleeve; if not, the idea is dropped (no other thresholds, hold times or name counts will be tried).
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.inv2 -> research/is3/inv2.json
"""
import json

import numpy as np
import pandas as pd

from kripto import backtest as bt
from research.studies import dac as D
from research.studies.own1000 import A, B, exam
from research.studies.own2 import panel

CAP, HOLD = .047, 5


def setup(p):
    c, v, F = p["close"], p["volume"], p["funding"].fillna(0.0)
    r = c.pct_change(fill_method=None)
    dv = v.rolling(30, min_periods=20).mean()
    old = c.notna() & (c.notna().cumsum() >= 60)
    rk = dv.where(old).rank(axis=1, ascending=False)
    rk["BTC"] = np.nan
    med = r.where(rk <= 100).median(axis=1)
    return c, v, F, r, dv, rk, med


def picks(r, v, dv, rk, lo, hi, n=10):
    """Per day: weights of the reversed rule on coins with lo < rank <= hi (each side 1/(2n))."""
    U = (rk > lo) & (rk <= hi)
    R, S = r.where(U).to_numpy(), (v / dv).where(U).to_numpy()

    def f(t):
        g = np.flatnonzero(np.isfinite(R[t]) & np.isfinite(S[t]) & (R[t] < np.nanmedian(R[t]))) if np.isfinite(R[t]).any() else []
        w = np.zeros(R.shape[1])
        if len(g) >= 2 * n:
            o = g[np.argsort(S[t][g])]
            w[o[-n:]], w[o[:n]] = -1 / (2 * n), 1 / (2 * n)
        return w
    return f


def carry(f, days, shape):
    out, last, cur = np.zeros(shape), -10 ** 6, None
    ds = set(days)
    for t in range(shape[0]):
        if t in ds:
            last, cur = t, f(t)
        if t - last < HOLD:
            out[t] = cur
    return out


def main():
    p = panel()
    c, v, F, r, dv, rk, med = setup(p)
    idx, cols, T = c.index, c.columns, len(c)
    btc = cols.get_loc("BTC")
    slip = bt.slippage_model(v, 1)
    inw = np.asarray((idx >= A) & (idx <= B))
    m = med.to_numpy()
    hard, mild = np.flatnonzero(inw & (m <= -.08)), np.flatnonzero(inw & (m > -.08) & (m <= -.05))
    tot = (1 + r.fillna(0) - F).to_numpy()
    fwd = np.full(tot.shape, np.nan)
    for t in range(T - HOLD):
        fwd[t] = tot[t + 1:t + 1 + HOLD].prod(0) - 1
    cst = slip.fillna(25e-4).to_numpy() + 5e-4
    rng = np.random.default_rng(11)
    other = np.setdiff1d(np.flatnonzero(inw)[:-HOLD - 1], np.r_[hard, mild])

    def per(f, days):
        x = []
        for t in days:
            if t < T - HOLD:
                w = np.clip(f(t), -CAP, CAP)
                w[btc] = -w.sum()
                x.append((idx[t], np.nansum(w * fwd[t]) - 2 * np.nansum(np.abs(w) * cst[t])))
        return pd.Series(dict(x))

    def tstat(s):                                             # events within HOLD days of each other share returns: cluster by 5-day blocks
        b = s.groupby((s.index - idx[0]).days // HOLD).mean()
        return float(b.mean() / b.std() * len(b) ** .5)
    out = {}
    for n, days, lo, hi in (("R1 coins 101-250, crash days", hard, 100, 250), ("R2 coins 1-100, milder days", mild, 0, 100), ("M coins 1-100, crash days (seen)", hard, 0, 100)):
        f = picks(r, v, dv, rk, lo, hi)
        s, z = per(f, days), per(f, rng.choice(other, 300, replace=False))
        W = np.clip(carry(f, days, c.shape), -CAP, CAP)
        W[:, btc] = -W.sum(1)
        W = pd.DataFrame(W, idx, cols)
        run = lambda w, k=1.0: bt.run(w.loc[A:B], c.loc[A:B], F.loc[A:B], slip.loc[A:B], band=.002, fee=5e-4, cost_mult=k)
        a, x2, l = run(W), run(W, 2.0), run(W.shift(1))
        o = exam(a.returns, x2.returns)
        o["halves_SR"] = {h: D.sr(a.returns.loc[x:y]) for h, (x, y) in D.HALVES.items()}
        o |= {"SR_late": D.sr(l.returns), "gross": round(float(a.gross.mean()), 2),
              "per_event%_net": {"n": len(s), "mean": round(s.mean() * 100, 2), "median": round(s.median() * 100, 2), "won": round(float((s > 0).mean()), 2), "t": round(tstat(s), 2),
                                 "by_half": {h: round(s.loc[x:y].mean() * 100, 2) for h, (x, y) in D.HALVES.items()}, "placebo_mean": round(z.mean() * 100, 2), "placebo_sd": round(z.std() * 100, 2)}}
        o["daily"] = {"start": str(a.returns.index[0].date()), "r": [round(float(x), 6) for x in a.returns]}
        out[n] = o
        print(n, json.dumps({k: q for k, q in o.items() if k != "daily"}))
    e = {k: o["per_event%_net"] for k, o in out.items()}
    good = lambda k: e[k]["mean"] > 0 and e[k]["t"] >= 1.65 and e[k]["mean"] > e[k]["placebo_mean"]
    a, b = list(e)[:2]
    out["REPLICATED"] = bool(good(a) and good(b) and min(e[a]["by_half"].values()) > 0)
    print("REPLICATED", out["REPLICATED"])
    json.dump(out, open("research/is3/inv2.json", "w"), indent=1)


if __name__ == "__main__":
    main()
