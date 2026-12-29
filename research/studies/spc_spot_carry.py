"""SPC (interactive PC 2026-12-29): spot-perp carry on Binance: hold the coin, short its perp, collect funding. Descriptive, NOT registered.

Why: assumptions row 8 lists spot legs as untested; the owner asked for untried strategies today. Who pays: leveraged longs, through funding.
How it can fail: funding is low most of the time, two legs cost ~2x a perp trade, capital is split between a spot wallet and a futures wallet.
Data: data/bn/spot_1h (30 coins = top quote volume 2021-23, chosen with hindsight on volume, 2021-01..2025-12; no 2026 spot), bnall 1d perps + funding.

Rules written BEFORE any run:
  account: half the equity in spot, half as futures margin -> total notional .5 of equity (perp leg 1x, liquidation only near +100 %).
  day return per unit notional = spot return - perp return + funding of the day; position decided at close d, held over d+1.
  cost per unit notional per side = spot taker 10 bp + perp taker 5 bp + 2 x 2 bp slippage = 19 bp (38 bp a round trip).
  F1 BTC + ETH, always on, equal split.
  F2 up to 5 coins: enter when trailing 14-d mean funding > 15 %/yr (highest first), leave when < 5 %/yr; 1/5 of the notional each.
  F3 as F2 on BTC, ETH, BNB, SOL, XRP only.
  Samples: explore 2021-2023, confirm 2024-2025. PASS = return on the whole account > 4 %/yr (what idle dollars earn) in BOTH samples,
  and confirm still > 4 % at 2x cost and at one day late. No other form is run today; 2026 = funding-only read-out, reported, not judged.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.spc_spot_carry -> research/is3/spc.json
"""
import json

import numpy as np
import pandas as pd

from kripto import data

SMP = {"explore": ("2021-01-15", "2023-12-31"), "confirm": ("2024-01-01", "2025-12-31")}
COST, NOTIONAL, ENTER, LEAVE, SLOTS = 19e-4, .5, .15, .05, 5
MAJORS = ["BTC", "ETH", "BNB", "SOL", "XRP"]


def spot_close():
    out = {}
    for f in sorted((data.DATA / "bn/spot_1h").glob("*USDT.parquet")):
        d = pd.read_parquet(f, columns=["t", "c"])
        s = pd.Series(d.c.to_numpy(), index=pd.to_datetime(d.t, unit="ms", utc=True))
        last = s[s.index.hour == 23]                       # the 23:00 bar closes with the perp's daily bar
        out[f.stem[:-4]] = last.set_axis(last.index.floor("D"))
    return pd.DataFrame(out)


def select(f14, ok):
    """Hysteresis with SLOTS places; +1 = held after this close. f14 annualised."""
    held, rows = [], []
    F, O = f14.to_numpy(), ok.to_numpy()
    for i in range(len(F)):
        held = [j for j in held if O[i, j] and F[i, j] >= LEAVE]
        for j in np.argsort(-np.nan_to_num(F[i], nan=-9)):
            if len(held) >= SLOTS or not F[i, j] > ENTER:
                break
            if O[i, j] and j not in held:
                held.append(j)
        r = np.zeros(F.shape[1]); r[held] = 1 / SLOTS
        rows.append(r)
    return pd.DataFrame(rows, index=f14.index, columns=f14.columns)


def stats(r):
    e = (1 + r).cumprod()
    return {"ann%": round((e.iloc[-1] ** (365 / len(r)) - 1) * 100, 2), "SR": round(float(r.mean() / r.std() * 365 ** .5), 2) if r.std() > 0 else None,
            "mdd%": round(float((e / e.cummax().clip(lower=1) - 1).min()) * 100, 2), "worst_day%": round(float(r.min()) * 100, 2)}


def book(w, unit, cost=1.0, late=0):
    p = w.shift(1 + late).fillna(0.0) * NOTIONAL
    return (p * unit.fillna(0.0)).sum(axis=1) - cost * COST * p.diff().abs().sum(axis=1).fillna(0.0)


def main():
    S = spot_close()
    P = data.load_panel("bnall", "1d")
    cols = [c for c in S if c in P["close"]]
    X, F = P["close"][cols], P["funding"][cols]
    del P
    X, F26 = X.loc["2021":"2025"], F.loc["2026"]
    F, S = F.loc["2021":"2025"], S[cols].reindex(X.index)
    rs, rp = S.pct_change(fill_method=None), X.pct_change(fill_method=None)
    chk = {"BTC_corr": round(float(rs.BTC.corr(rp.BTC)), 5), "median_abs_basis_bp": round(float((X / S - 1).abs().stack().median() * 1e4), 1),
           "coins_basis_gt_1pct_days": {c: int(n) for c, n in ((X / S - 1).abs() > .01).sum().items() if n > 5}}
    assert chk["BTC_corr"] > .99 and chk["median_abs_basis_bp"] < 30, chk
    unit = rs - rp + F.fillna(0.0)
    ok = S.notna() & X.notna()
    f14 = F.rolling(14, min_periods=14).mean() * 365
    W = {"F1_btc_eth": pd.DataFrame({c: (.5 if c in ("BTC", "ETH") else 0.0) for c in cols}, index=X.index),
         "F2_top5": select(f14, ok), "F3_majors": select(f14[MAJORS], ok[MAJORS]).reindex(columns=cols, fill_value=0.0)}
    out = {"check": chk, "coins": len(cols)}
    for n, w in W.items():
        o = out[n] = {}
        for s, (a, b) in SMP.items():
            o[s] = stats(book(w, unit).loc[a:b])
            o[s]["2x_cost_ann%"] = stats(book(w, unit, 2).loc[a:b])["ann%"]
            o[s]["late_ann%"] = stats(book(w, unit, 1, 1).loc[a:b])["ann%"]
            pos = w.shift(1).fillna(0.0).loc[a:b] * NOTIONAL
            o[s]["funding_ann%"] = round(float((pos * F).loc[a:b].sum(axis=1).mean() * 36500), 2)
            o[s]["deployed"] = round(float(pos.sum(axis=1).mean() / NOTIONAL), 2)
        r = book(w, unit)
        o["by_year%"] = {int(y): round(float((1 + g).prod() - 1) * 100, 2) for y, g in r.groupby(r.index.year)}
        o["PASS"] = bool(all(o[s]["ann%"] > 4 for s in SMP) and o["confirm"]["2x_cost_ann%"] > 4 and o["confirm"]["late_ann%"] > 4)
    g14 = pd.concat([F.tail(14), F26]).rolling(14).mean() * 365
    w26 = select(g14.loc["2026"], F26.notna())
    out["2026_funding_only_ann%_of_account"] = {"F1": round(float(F26[["BTC", "ETH"]].mean(axis=1).mean() * 36500 * NOTIONAL), 2),
                                                "F2": round(float((w26.shift(1) * F26).sum(axis=1).mean() * 36500 * NOTIONAL), 2)}
    print(json.dumps(out, indent=1))
    json.dump(out, open("research/is3/spc.json", "w"), indent=1)


if __name__ == "__main__":
    main()
