"""PEER catch-up (interactive PC 2026-12-29). Not registered. Plan, committed before the first number.
Mechanism: attention and arbitrage capital move through a group of related coins one after the other (known in stocks as peer / economic-link momentum; in crypto: cross-coin
predictability, Guo et al.). If a coin's closest relatives have just moved and it has not, it should follow.
Data bnall 1d, top 100, >= 60 bars. Residual = return - beta60 x BTC. Relatives of a coin on day d = the 10 coins with the highest correlation of residual returns over the last 60 days.
 S1 catch-up = mean residual return of the relatives over the last n days - the coin's own;   S2 spillover = the relatives' mean alone.
EXPLORE 2021-04 .. 2023-12: n 1 / 3 / 5, forward 1 / 3 / 5 days: daily rank IC, t on non-overlapping days, and the 15 / 15 book (1/vol, keep 35, average over h days) net of costs.
Then ONE cell may be frozen (marks written here before CONFIRM): 2024-26 SR >= .8, positive in each year, 2x-cost SR >= .5, correlation with each engine leg < .5, and the engine with it better by .10 SR
in 2024-26. If no explore cell has net SR >= 1 with |t| of the IC >= 3, the idea ends without touching 2024-26.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.peer -> research/is3/peer.json"""
import json

import numpy as np
import pandas as pd

from kripto import backtest as bt, one
from kripto.research import live_clip
from research.studies import dac as D
from research.studies.own2 import panel
from research.studies.pro1 import side_book

A, B = "2021-04-01", "2023-12-31"


def signals(p):
    c = p["close"]
    FT, uni = one.features(p)
    r = c.pct_change(fill_method=None)
    e = (r - FT["beta60"].shift(1).mul(r["BTC"], axis=0)).to_numpy(float)
    U, T = uni.to_numpy(), len(c)
    S = {(k, n): np.full(c.shape, np.nan) for k in ("S1", "S2") for n in (1, 3, 5)}
    for t in range(60, T):
        g = np.flatnonzero(U[t])
        M = e[t - 59:t + 1][:, g]
        ok = np.isfinite(M).sum(0) >= 55
        g, M = g[ok], np.nan_to_num(M[:, ok])
        if len(g) < 40:
            continue
        R = np.corrcoef(M.T)
        np.fill_diagonal(R, -9)
        top = np.argsort(-R, 1)[:, :10]
        for n in (1, 3, 5):
            own = M[-n:].sum(0)
            rel = own[top].mean(1)
            S["S1", n][t, g], S["S2", n][t, g] = rel - own, rel
    return S, uni, FT


def main():
    p = {k: v.loc[:B] for k, v in panel().items()}                       # nothing after 2023 is loaded into the study
    c, F = p["close"], p["funding"].fillna(0.0)
    S, uni, FT = signals(p)
    slip = bt.slippage_model(p["volume"], 1)
    hold = c.pct_change(fill_method=None).fillna(0.0) - F
    out = {}
    for (k, n), s in S.items():
        s = pd.DataFrame(s, c.index, c.columns)
        for h in (1, 3, 5):
            f = hold[::-1].rolling(h, min_periods=h).sum()[::-1].shift(-1).where(s.notna())
            ic = s.corrwith(f, axis=1, method="spearman").loc[A:B].dropna().iloc[::h]
            W = pd.DataFrame(side_book(s.to_numpy(), s.notna().to_numpy(), FT["vol60"].to_numpy(float)), c.index, c.columns).rolling(h, min_periods=1).mean()
            go = lambda m: bt.run(live_clip(W, "bnall").loc[A:B], c.loc[A:B], F.loc[A:B], slip.loc[A:B], band=.002, fee=5e-4, cost_mult=m).returns
            a = go(1.0)
            out[f"{k}_n{n}_h{h}"] = o = {"IC": round(float(ic.mean()), 4), "t": round(float(ic.mean() / ic.std() * len(ic) ** .5), 1), "SR_net": D.sr(a), "SR_before_costs": D.sr(go(0.0)), "ann%": D.st(a)["ann%"]}
            print(f"{k}_n{n}_h{h}", json.dumps(o), flush=True)
    out["GO_ON"] = [q for q, o in out.items() if o["SR_net"] >= 1 and abs(o["t"]) >= 3]
    print("GO_ON", out["GO_ON"])
    json.dump(out, open("research/is3/peer.json", "w"), indent=1)


if __name__ == "__main__":
    main()
