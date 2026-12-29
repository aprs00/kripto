"""OWN1000 (interactive PC 2026-12-29; owner: "treat each strategy as it has its own 1000$ ... come up if it is profitable immediately"): one exam for everything.
Not registered (fixed live or published configs, nothing searched). Prereg = this docstring, committed before the run.

Every strategy alone on its own $1,000, 2021-04-01 (or its first data) .. 2026-12-28, after fees, slippage and funding:
 ladder, ladder40, delist6 and their one-account sums; pair (main@pair); every registered daily strategy as configured live (else defaults) on Binance (bnall) and the HL
 blends on hl; CSM R1; and from DAC: the published trend rule (T20, now with the no-trade band at .0025: DAC's .01 blocked positions of 1 % and left it at 5 % gross, my
 fault), T2, ALT, option selling (VRP, plus the same at zero spread and zero fee to see whether the loss is the costs or the idea).
 FS = upper bound of 'hold the coin, short its perp' on ANY Binance coin with high funding (enter 3-d funding > 40 %/yr, leave < 10 %, 5 places, half the money in spot,
 38 bp a round trip, price legs assumed to cancel, spot listing not checked): only tells whether the full test is worth building. Never gets a verdict better than CHECK.
EXAM (the same for all, set before the run):
 1 Sharpe >= 1.0;  2 at most one losing calendar year;  3 Sharpe >= .7 at doubled costs;  4 still positive without its 10 best days;
 5 positive in 2026-11-01..12-28, the window (nearly) no study here has used (ladder40, ladder and CSM were scored on it earlier today).
VERDICT: PROFITABLE = all five; MAYBE = fails exactly one; NO = the rest. A PROFITABLE is a backtest verdict: histories of the old strategies were seen when they were chosen,
and with ~25 rows one or two will pass by luck. Dollars = the average year on $1,000.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.own1000 -> research/is3/own1000.json
"""
import json

import numpy as np
import pandas as pd

from kripto import backtest as bt
from kripto import data
from kripto.research import live_clip
from kripto.strategies import REGISTRY
from research.studies import dac as D

A, B, NEW = "2021-04-01", "2026-12-28", "2026-11-01"
BN = ["flow", "carry", "carry_trend", "tsmom", "xsmom", "xsmom_k", "lowvol", "listing_short", "xsrev", "resrev", "funding_contra", "blend", "blend_nested", "spike_high_short"]


def exam(r, x2):
    r = r.dropna()
    y = {int(k): round(float((1 + g).prod() - 1) * 100, 1) for k, g in r.groupby(r.index.year)}
    u = r.loc[NEW:]
    s = D.st(r)
    o = {**s, "usd_per_year": round(s["ann%"] * 10), "by_year%": y, "SR_2x_cost": None if x2 is None else D.sr(x2.dropna()),
         "sum%_without_10_best_days": round(float(r.sort_values().iloc[:-10].sum()) * 100, 1), "new_2_months%": round(float((1 + u).prod() - 1) * 100, 2)}
    t = [o["SR"] >= 1, sum(v < 0 for v in y.values()) <= 1, x2 is None or o["SR_2x_cost"] >= .7, o["sum%_without_10_best_days"] > 0, o["new_2_months%"] > 0]
    o["failed"] = [i + 1 for i, k in enumerate(t) if not k]
    o["VERDICT"] = "PROFITABLE" if all(t) else "MAYBE" if len(o["failed"]) == 1 else "NO"
    return o


def ladders(idx):
    """(ladder, ladder40, delist6) daily returns at 1x and 2x cost, through 2026-12-28 (November and December from LADF's fill lists)."""
    from research.studies import best1 as Z
    _, t20, tall = Z.L2.universe()
    new = json.load(open("research/is3/ladf.json"))
    out = {}
    for n, t, nm in (("ladder", t20, "ladder@bn"), ("ladder40", tall, "ladder40@bn")):
        k = Z.LF.kept_idx(t)
        k = k[k.time < pd.Timestamp(NEW, tz="UTC")]
        size = lambda i: Z.SCHED[np.minimum(i, 8)] if n == "ladder" else np.full(len(i), .029)
        L = pd.DataFrame(new[nm]["list"], columns=["t", "c", "net"])
        lt = pd.to_datetime(L.t, utc=True)
        li = np.array([int((lt[:i] > lt[i] - pd.Timedelta(minutes=60)).sum()) for i in range(len(lt))])
        for m in (1, 2):
            c = m * (Z.RK.COST + k.slip)
            a = pd.Series((k.h60 - c).to_numpy() * size(k.idx.to_numpy() - 1), index=k.time.dt.floor("D")).groupby(level=0).sum()
            b = pd.Series((L.net.to_numpy() / 100 - (m - 1) * 8.5e-4) * size(li), index=lt.dt.floor("D")).groupby(level=0).sum()
            out[n, m] = a.add(b, fill_value=0.0).reindex(idx).fillna(0.0)
    for m in (1, 2):
        s = pd.Series(0.0, idx)
        for l in Z.C.unc6:
            p = Z.Q.ns["leg_pnl"](l | {"cost": l["cost"] * m}, min(Z.CAP, Z.C.f6 / 2 if l["young"] else Z.C.f6))
            s = s.add(p.groupby((p.index - pd.Timedelta(hours=1)).floor("D")).sum().reindex(idx).fillna(0.0))
        out["delist6", m] = s
    # the December events at the forward ledger's own scored 6-h result (net of its costs and funding), 4.7 % each
    for e in json.load(open("research/delist_ledger.json"))["events"].values():
        if e.get("step_traded") and e.get("h6_status") == "scored":
            d = pd.Timestamp(e["step_entry"]).floor("D")
            for m in (1, 2):
                out["delist6", m].loc[d] += Z.CAP * (e["h6_pnl"] - (m - 1) * 2 * e["step_cost"])
    return out


def main():
    p = {k: v.loc["2020-01-01":B] for k, v in data.load_panel("bnall", "1d").items()}
    c, v = p["close"], p["volume"]
    idx = c.loc[A:B].index
    slip = bt.slippage_model(v, 1)
    cfg = json.load(open("config/strategies.json"))
    out, R = {}, {}

    def add(n, r, x2, **kw):
        out[n] = {**exam(r, x2), **kw}
        R[n] = r

    L = ladders(idx)
    add("ladder", L["ladder", 1], L["ladder", 2])
    add("ladder40", L["ladder40", 1], L["ladder40", 2])
    add("delist6 (from 2024)", L["delist6", 1].loc["2024-01-01":], L["delist6", 2].loc["2024-01-01":])
    add("ladder + delist6", L["ladder", 1] + L["delist6", 1], L["ladder", 2] + L["delist6", 2])
    add("ladder40 + delist6", L["ladder40", 1] + L["delist6", 1], L["ladder40", 2] + L["delist6", 2])

    def bn(w, band, m):
        return bt.run(w.loc[A:B], c.loc[A:B], p["funding"].loc[A:B], slip.loc[A:B], band=band, fee=5e-4, cost_mult=m).returns
    for s in BN:
        par = next((x.get("params", {}) for n, x in cfg.items() if n == f"{s}@bn"), {})
        try:
            w = live_clip(REGISTRY[s](p, **par), "bnall")
            add(f"{s} (Binance)", bn(w, .01, 1), bn(w, .01, 2))
        except Exception as e:
            out[f"{s} (Binance)"] = {"error": repr(e)[:120], "VERDICT": "ERROR"}
    h = data.load_panel("hl", "1d")
    hs = bt.slippage_model(h["volume"], 1)
    for n in ("blend", "blend_nested"):
        w = live_clip(REGISTRY["blend"](h, **cfg[n].get("params", {})), "hl")
        a, b = (bt.run(w, h["close"], h["funding"], hs, band=.01, cost_mult=m) for m in (1, 2))
        go = a.gross[a.gross > 0].index[0].strftime("%Y-%m-%d")
        add(f"{n} (Hyperliquid)", a.returns.loc[go:B], b.returns.loc[go:B])

    # DAC sleeves
    rr = c.pct_change(fill_method=None)
    rk = v.rolling(30, min_periods=20).mean().where(c.notna()).rank(axis=1, ascending=False)
    lev = (.25 / (rr.rolling(90, min_periods=30).std() * 365 ** .5)).clip(upper=2.0)
    don = D.donchian(c) * lev
    w20, w2 = don.where(rk <= 20, 0.0).fillna(0.0) / 20, don[["BTC", "ETH"]].reindex(columns=c.columns).fillna(0.0) / 2
    add("published trend rule, 20 coins", bn(w20, .0025, 1), bn(w20, .0025, 2))
    add("published trend rule, BTC + ETH", bn(w2, .005, 1), bn(w2, .005, 2))
    dac = json.load(open("research/is3/dac.json"))["daily"]
    get = lambda n: pd.Series(dac[n], pd.date_range(dac["start"], periods=len(dac[n]), tz="UTC"))
    add("short altcoins, long BTC", get("ALT"), None)
    add("pair (funding gap, two exchanges, from 2023-07)", get("PAIR").loc["2023-07-01":], None)
    add("CSM 26-signal model (from 2022)", get("CSM").loc["2022-01-01":], None)
    for nm, k in (("sell options, capped loss", (.95, 1.15)), ("sell options at zero spread", (1.0, 1.0))):
        t = pd.Series(0.0, idx)
        for cur in ("BTC", "ETH"):
            d = pd.read_parquet(D.OPT / f"dvol_{cur}.parquet")
            iv = (d.set_index(pd.to_datetime(d.t, unit="ms", utc=True)).c / 100).reindex(idx).to_numpy()
            t = t + D.vrp(c[cur].reindex(idx).to_numpy(float), iv, idx, *k)[0]
        add(nm, t, None)

    # FS upper bound
    f3 = p["funding"].rolling(3, min_periods=3).mean() * 365
    F, held, pnl = p["funding"].to_numpy(), [], []
    q, ok = f3.to_numpy(), (c.notna() & (v.rolling(30, min_periods=20).mean() > 5e6)).to_numpy()
    for t in range(len(c)):
        pnl.append(sum(.1 * np.nan_to_num(F[t, j]) for j in held))
        keep = [j for j in held if ok[t, j] and q[t, j] >= .10]
        for j in np.argsort(-np.nan_to_num(q[t], nan=-9)):
            if len(keep) >= 5 or not q[t, j] > .40:
                break
            if ok[t, j] and j not in keep:
                keep.append(j)
        pnl[-1] -= .1 * 19e-4 * len(set(keep) ^ set(held))
        held = keep
    add("FS spot + short perp, any coin (UPPER BOUND)", pd.Series(pnl, c.index).loc[A:B], None)
    k = "FS spot + short perp, any coin (UPPER BOUND)"
    out[k]["VERDICT"] = "CHECK" if out[k]["VERDICT"] != "NO" else "NO"

    print(f"{'strategy on its own $1,000':50s} verdict     $/yr    SR  2xSR   dd%  last2m%  years")
    for n, o in sorted(out.items(), key=lambda x: ({"PROFITABLE": 0, "MAYBE": 1, "CHECK": 2, "NO": 3, "ERROR": 4}[x[1]["VERDICT"]], -x[1].get("SR", 0))):
        if "error" in o:
            print(f"{n:50s} ERROR {o['error']}")
        else:
            print(f"{n:50s} {o['VERDICT']:10s} {o['usd_per_year']:5d} {o['SR']:5.2f} {str(o['SR_2x_cost']):>5s} {o['mdd%']:5.1f} {o['new_2_months%']:7.2f}  {o['by_year%']} failed {o['failed']}")
    json.dump(out, open("research/is3/own1000.json", "w"), indent=1)


if __name__ == "__main__":
    main()
