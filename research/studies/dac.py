"""DAC 'divide and conquer' (interactive PC 2026-12-29; owner: "TEST EVERYTHING ... divide and conquer strategy"): new sleeves with different payers, then one
rule-built portfolio with the survivors. Not registered. Prereg = this docstring, committed before any run.

Period 2021-04-01 .. 2026-12-28 (DVOL starts 2021-03). Halves: 2021-04..2023 | 2024..2026. Net of costs; perps pay or receive real funding; engine kripto.backtest.run
(5 bp fee, volume-scaled slippage, $1,000 no-trade band).
NEW SLEEVES (one form each, no grid):
 T20  published trend rule (Zarattini, Pagani, Barbon 2025, 'Catching Crypto Trends', as I recall it, from memory): long only; for each lookback 5 10 20 30 60 90 150 250 360 enter
      at a new n-day closing high, trailing stop = highest Donchian mid since entry; average of the nine; 25 % vol target per coin (90-d vol, cap 2x); equal split
      over the 20 most traded coins. Payer: trend persistence / late buyers. Published on data to early 2025, so 2025-04 onward is after publication.
 T2   the same rule on BTC and ETH only, half each.
 ALT  short the 40 coins ranked 21-60 by 30-d volume (>= 60 bars old), 1/40 of .5 each, long BTC .5; weekly (Monday). Payer: holders diluted by new supply.
 ALTF ALT only while the equal-weight index of those coins / BTC is below its 90-d mean, else flat.
 VRP  capped-loss option selling on BTC and ETH: every Friday sell a 14-day strangle 1 sd out, buy the wings 2 sd out (sd from Deribit's DVOL). Sold at DVOL x .95, bought at
      x 1.15 (spread and skew against us), fee .03 % of notional a leg (max 12.5 % of the premium). Each condor risks 5 % of equity at most; held to expiry; marked daily at
      DVOL. MODEL PRICES, not trades: Deribit's old option trades could not be fetched. Payer: buyers of crash and rally insurance.
KNOWN SLEEVES (as they are): LD = ladder (LFL sizes) + 6-h delisting short (BEST1; 2026-11/12 ladder fills from LADF, delistings of those months left out);
 PAIR = main@pair; CSM = R1 of csm2 (failed its own mark: reported, NOT eligible).
A new sleeve is ELIGIBLE if net SR >= .7 overall, > 0 in both halves, > .4 at 2x cost (VRP: at .90 / 1.25) and positive without its 10 best days.
PORTFOLIO P1 = LD + PAIR + all eligible sleeves: each scaled to equal risk by its own trailing 180-d vol (known the day before, scale .1 .. 1 for LD / PAIR / VRP, .1 .. 2 for the rest),
 budget 8 % vol per sleeve, no fitted weights. PORTFOLIO P0 = LD + PAIR only, same rule.
P1 PASSES if SR >= 1.5 in both halves, ann% >= P0's + 3, max drawdown <= 15 %. Then: write a build card; the forward record decides. Five new forms = five tries.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.dac [fetch] -> research/is3/dac.json
"""
import contextlib
import io
import json
import sys
import time

import numpy as np
import pandas as pd
import requests
from scipy.stats import norm

from kripto import backtest as bt
from kripto import data
from kripto.research import default_band

A, B = "2021-04-01", "2026-12-28"
HALVES = {"2021-23": (A, "2023-12-31"), "2024-26": ("2024-01-01", B)}
OPT = data.DATA / "deribit"


def fetch():
    """DVOL daily candles, public and unauthenticated; ~6 requests in all, 2 s apart."""
    OPT.mkdir(parents=True, exist_ok=True)
    for cur in ("BTC", "ETH"):
        end, rows = int(time.time() * 1000), []
        while end:
            r = requests.get("https://www.deribit.com/api/v2/public/get_volatility_index_data", timeout=30,
                             params={"currency": cur, "start_timestamp": 1614556800000, "end_timestamp": end, "resolution": "1D"}).json()["result"]
            rows += r["data"]
            end = r.get("continuation")
            time.sleep(2)
        d = pd.DataFrame(rows, columns=["t", "o", "h", "l", "c"]).drop_duplicates("t").sort_values("t")
        d.to_parquet(OPT / f"dvol_{cur}.parquet")
        print(cur, len(d), pd.to_datetime(d.t.min(), unit="ms"), pd.to_datetime(d.t.max(), unit="ms"))


def sr(r):
    return round(float(r.mean() / r.std() * 365 ** .5), 2) if r.std() > 0 else 0.0


def st(r):
    e = (1 + r).cumprod()
    return {"SR": sr(r), "ann%": round((e.iloc[-1] ** (365 / len(r)) - 1) * 100, 1), "vol%": round(float(r.std() * 365 ** .5 * 100), 1),
            "mdd%": round(float((e / e.cummax().clip(lower=1) - 1).min()) * 100, 1), "worst_day%": round(float(r.min()) * 100, 1)}


def full(r):
    return {"all": st(r), **{h: st(r.loc[a:b]) for h, (a, b) in HALVES.items()}, "by_year%": {int(y): round(float((1 + g).prod() - 1) * 100, 1) for y, g in r.groupby(r.index.year)},
            "sum%_without_10_best_days": round(float(r.sort_values().iloc[:-10].sum()) * 100, 1)}


def donchian(c, lbs=(5, 10, 20, 30, 60, 90, 150, 250, 360)):
    """Average over lookbacks of the long/flat state per coin, decided at each close."""
    px = c.to_numpy(float)
    out = np.zeros(px.shape)
    for n in lbs:
        hi, lo = c.rolling(n, min_periods=n).max().to_numpy(), c.rolling(n, min_periods=n).min().to_numpy()
        mid = (hi + lo) / 2
        on, stop = np.zeros(px.shape[1], bool), np.full(px.shape[1], -np.inf)
        for t in range(len(px)):
            p, ok = px[t], np.isfinite(px[t]) & np.isfinite(hi[t])
            stop = np.where(on & ok, np.maximum(stop, mid[t]), stop)
            on = on & ok & ~(p < stop)
            new = ~on & ok & (p >= hi[t])
            stop = np.where(new, mid[t], stop)
            on = on | new
            out[t] += on
    return pd.DataFrame(out / len(lbs), c.index, c.columns)


def bs(S, K, T, v, call):
    if T <= 0:
        return max(S - K, 0.0) if call else max(K - S, 0.0)
    d1 = (np.log(S / K) + .5 * v * v * T) / (v * T ** .5)
    d2 = d1 - v * T ** .5
    return float(S * norm.cdf(d1) - K * norm.cdf(d2)) if call else float(K * norm.cdf(-d2) - S * norm.cdf(-d1))


def vrp(S, V, idx, sell=.95, buy=1.15, days=14, risk=.05):
    """Daily P&L (fraction of equity) of rolling Friday condors. S, V (vol, decimal) = daily closes."""
    pnl, trades = pd.Series(0.0, idx), []
    for i, d in enumerate(idx):
        if d.dayofweek != 4 or i + days >= len(idx) or not (np.isfinite(V[i]) and np.isfinite(S[i])):
            continue
        T, s0, v0 = days / 365, S[i], V[i]
        w = v0 * T ** .5
        legs = [(s0 * np.exp(w), True, -1), (s0 * np.exp(2 * w), True, 1), (s0 * np.exp(-w), False, -1), (s0 * np.exp(-2 * w), False, 1)]
        cash = 0.0
        for K, call, q in legs:
            p = bs(s0, K, T, v0 * (buy if q > 0 else sell), call)
            cash -= q * p + min(3e-4 * s0, .125 * p)
        loss = max(legs[1][0] - legs[0][0], legs[2][0] - legs[3][0]) - cash
        n = risk / loss
        prev = 0.0
        for j in range(0, days + 1):
            k = i + j
            v = V[k] if np.isfinite(V[k]) else v0
            val = cash + sum(q * bs(S[k], K, (days - j) / 365, v, call) for K, call, q in legs)
            if j == days:
                val -= sum(1.5e-4 * S[k] for K, call, q in legs if bs(S[k], K, 0, v, call) > 0)
            pnl.iloc[k] += n * (val - prev)
            prev = val
        trades.append(n * prev)
    return pnl, np.array(trades)


def known(idx):
    with contextlib.redirect_stdout(io.StringIO()):
        from research.studies import best1 as Z
    k = Z.LF.kept_idx(Z.L2.universe()[1])
    lad = pd.Series((k.h60 - (Z.RK.COST + k.slip)).to_numpy() * Z.SCHED[k.idx.to_numpy() - 1], index=k.time.dt.floor("D")).groupby(level=0).sum()
    lad = lad[lad.index < "2026-11-01"]
    L = pd.DataFrame(json.load(open("research/is3/ladf.json"))["ladder@bn"]["list"], columns=["t", "c", "net"])
    t = pd.to_datetime(L.t, utc=True)
    n = [int(((t[:i] > t[i] - pd.Timedelta(minutes=60))).sum()) for i in range(len(t))]
    lad = lad.add(pd.Series(L.net.to_numpy() / 100 * Z.SCHED[np.minimum(n, 8)], index=t.dt.floor("D")).groupby(level=0).sum(), fill_value=0.0)
    dl = pd.Series(0.0, idx)
    for l in Z.C.unc6:
        p = Z.Q.ns["leg_pnl"](l, min(Z.CAP, Z.C.f6 / 2 if l["young"] else Z.C.f6))
        dl = dl.add(p.groupby((p.index - pd.Timedelta(hours=1)).floor("D")).sum().reindex(idx).fillna(0.0))
    from research.studies import pld
    R, _ = pld.pair_legs()
    c = json.load(open("research/is3/csm2.json"))["R1_ridge"]["daily"]
    csm = pd.Series(c["r"], pd.date_range(c["start"], periods=len(c["r"]), tz="UTC"))
    return {"LD": lad.reindex(idx).fillna(0.0) + dl, "PAIR": (R.hl + R.bn).reindex(idx), "CSM": csm.reindex(idx)}


def main():
    p = {k: v.loc["2020-01-01":B] for k, v in data.load_panel("bnall", "1d").items()}
    c, v = p["close"], p["volume"]
    r = c.pct_change(fill_method=None)
    idx = c.loc[A:B].index
    dv = v.rolling(30, min_periods=20).mean().where(c.notna())
    rk = dv.rank(axis=1, ascending=False)
    vol90 = r.rolling(90, min_periods=30).std() * 365 ** .5
    lev = (.25 / vol90).clip(upper=2.0)
    don = donchian(c)
    W = {"T20": (don * lev).where(rk <= 20, 0.0).fillna(0.0) / 20,
         "T2": (don * lev)[["BTC", "ETH"]].reindex(columns=c.columns).fillna(0.0) / 2}
    age = c.notna().cumsum()
    m = (rk > 20) & (rk <= 60) & (age >= 60) & c.notna()
    monday = pd.Series(c.index.dayofweek == 0, c.index)
    alt = -.5 * m.astype(float).div(m.sum(axis=1).clip(lower=1), axis=0)
    alt["BTC"] = .5
    basket = (r * m.shift(1)).sum(axis=1) / m.shift(1).sum(axis=1).clip(lower=1)
    ratio = (1 + basket.fillna(0)).cumprod() / (1 + r["BTC"].fillna(0)).cumprod()
    down = ratio < ratio.rolling(90, min_periods=60).mean()
    W["ALT"] = alt.where(monday, np.nan)
    f = alt.mul(down.astype(float), axis=0)
    W["ALTF"] = f.where(monday, np.nan)
    slip = bt.slippage_model(v, 1)
    out, R = {}, {}
    for n, w in W.items():
        run = lambda x, mlt=1.0: bt.run(x.loc[A:B], c.loc[A:B], p["funding"].loc[A:B], slip.loc[A:B], band=default_band() if n != "ALT" and n != "ALTF" else .002, fee=5e-4, cost_mult=mlt)
        a, x2, late = run(w), run(w, 2.0), run(w.shift(1))
        R[n] = a.returns
        out[n] = {**full(a.returns), "SR_2x_cost": sr(x2.returns), "SR_late": sr(late.returns), "cost%/y": round(float(a.costs.mean() * 36500), 1),
                  "funding%/y": round(float(a.funding.mean() * 36500), 1), "gross": round(float(a.gross.mean()), 2)}
    out["T20"]["after_publication_2025-04"], out["T2"]["after_publication_2025-04"] = (st(R[n].loc["2025-04-01":]) for n in ("T20", "T2"))
    out["BTC_buy_and_hold"] = full(r["BTC"].loc[A:B])
    V = {cur: pd.read_parquet(OPT / f"dvol_{cur}.parquet") for cur in ("BTC", "ETH")}
    leg, tr, hard = {}, {}, {}
    for cur, d in V.items():
        iv = (d.set_index(pd.to_datetime(d.t, unit="ms", utc=True)).c / 100).reindex(idx).to_numpy()
        s = c[cur].reindex(idx).to_numpy(float)
        leg[cur], tr[cur] = vrp(s, iv, idx)
        hard[cur], _ = vrp(s, iv, idx, .90, 1.25)
    R["VRP"] = leg["BTC"] + leg["ETH"]
    x = np.concatenate(list(tr.values()))
    out["VRP"] = {**full(R["VRP"]), "SR_2x_cost": sr(hard["BTC"] + hard["ETH"]), "condors": len(x), "won": round(float((x > 0).mean()), 2), "worst_condor%": round(float(x.min()) * 100, 1),
                  "BTC_SR": sr(leg["BTC"]), "ETH_SR": sr(leg["ETH"])}
    K = known(idx)
    for n, s in K.items():
        R[n] = s
        out[n] = full(s.dropna())
    new = ["T20", "T2", "ALT", "ALTF", "VRP"]
    for n in new:
        o = out[n]
        o["ELIGIBLE"] = bool(o["all"]["SR"] >= .7 and all(o[h]["SR"] > 0 for h in HALVES) and o["SR_2x_cost"] > .4 and o["sum%_without_10_best_days"] > 0)

    def port(names):
        tot = pd.Series(0.0, idx)
        for n in names:
            s = R[n]
            sd = s.rolling(180, min_periods=60).std().shift(1) * 365 ** .5
            k = (.08 / sd).clip(.1, 1.0 if n in ("LD", "PAIR", "VRP") else 2.0).fillna(.5)
            tot = tot + (k * s).fillna(0.0)
        return tot
    P0, el = port(["LD", "PAIR"]), [n for n in new if out[n]["ELIGIBLE"]]
    P1 = port(["LD", "PAIR"] + el)
    out["P0"], out["P1"] = full(P0), {**full(P1), "sleeves": ["LD", "PAIR"] + el}
    out["P1"]["PASS"] = bool(el and all(out["P1"][h]["SR"] >= 1.5 for h in HALVES) and out["P1"]["all"]["ann%"] >= out["P0"]["all"]["ann%"] + 3 and out["P1"]["all"]["mdd%"] >= -15)
    out["corr"] = pd.DataFrame(R).corr().round(2).to_dict()
    for n in new + list(K) + ["BTC_buy_and_hold", "P0", "P1"]:
        print(n, json.dumps(out[n]))
    print(pd.DataFrame(out["corr"]).to_string())
    out["daily"] = {"start": str(idx[0].date()), **{n: [round(float(x), 6) for x in s.reindex(idx).fillna(0.0)] for n, s in {**R, "P1": P1}.items()}}
    json.dump(out, open("research/is3/dac.json", "w"), indent=1)


if __name__ == "__main__":
    fetch() if "fetch" in sys.argv else main()
