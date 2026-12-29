"""PRO2 (interactive PC 2026-12-29): two improvements of ONE3's account. Not registered. Prereg = this docstring, committed before the run. conquer@bn's rules stay frozen; a winner is a new book.

S  SIZING. The event part (ladder40 + delist6) has the best quality (SR ~2.9, uncorrelated) and the smallest size, set for a 25 % kill; conquer runs a 50 % kill. Grid: engine vol V in
   {.25, .30, .40, .55} x ladder size M in {1, 2, 3} (.029 / .058 / .087 per order; the delisting short stays at its 4.7 % cap: one +532 % coin is already -25 %).
   Tail of a cell = engine loss on 2025-10-10 with every leg at its worst price of the day at once + the ladder's full-book stress (9 orders x M x .029 x 57.7 %).
   Allowed: tail > -75 %, and with daily means HALVED P(drawdown > 50 %) <= .05. CHOICE: the allowed cell with the largest halved median first year.
   It replaces nothing; it becomes the book 'conquer2' if its halved median >= conquer's (V .55, M 1) or within 3 points of it at half the P(drawdown > 50 %) or less.
P  POSITIONING DATA in the model. CSM's 26 ranks + 8 from data/bn/metrics_full (daily last value): top-trader account L/S, top-trader position L/S, all-account L/S, top minus all (log), 7-d change of
   the all-account L/S, open-interest value change 1 and 7 d, open interest / 30-d volume. Same ridge, same refits, same book. Used if the engine with the 34-signal leg beats the 26-signal engine by
   >= .10 SR in BOTH halves; one try.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.pro2 build | P | S -> research/is3/pro2_*.json
"""
import json
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from kripto import backtest as bt
from kripto import data, one
from kripto.research import effective_minima
from research.studies import csm as C
from research.studies import dac as D
from research.studies.one2 import combine, legs_live
from research.studies.one3 import boot
from research.studies.own1000 import A, B, ladders
from research.studies.own2 import panel

MET = data.DATA / "bn" / "metrics_full"
OUT = data.DATA / "is3" / "pro2_metrics.parquet"
COLS = ["oiv", "top_acct_ls", "top_pos_ls", "all_acct_ls"]


def day_last(f):
    d = pd.read_parquet(f, columns=["t"] + COLS)
    d = d[d.t.dt.hour >= 20]
    g = d.groupby(d.t.dt.floor("1D"))[COLS].last()
    return f.stem.removesuffix("USDT"), g.astype(np.float32)


def build():
    with ProcessPoolExecutor(3) as ex:
        x = {n: g for n, g in ex.map(day_last, sorted(MET.glob("*.parquet")), chunksize=8) if len(g)}
    pd.concat(x, axis=1).to_parquet(OUT)
    print(len(x), "coins", flush=True)


def world():
    p = panel()
    c, F = p["close"], p["funding"].fillna(0.0)
    hold = (c.pct_change(fill_method=None).fillna(0.0) - F).to_numpy()
    slip = bt.slippage_model(p["volume"], 1)
    mw = (effective_minima(c, "bnall") / 1000).fillna(0.0).to_numpy()

    def run(w):
        w = w.where((w.abs() >= mw) | (w == 0), 0.0)
        return bt.run(w.loc[A:B], c.loc[A:B], F.loc[A:B], slip.loc[A:B], band=.01, fee=5e-4)
    return p, c, hold, run


def P():
    p, c, hold, run = world()
    L = legs_live(p, one.FLOW, 100)
    M = pd.read_parquet(OUT)
    get = lambda k: M.xs(k, axis=1, level=1).reindex(index=c.index, columns=c.columns).where(lambda x: x > 0)
    FT, uni = one.features(p)
    vol = FT["vol60"].to_numpy(float)
    ta, tp, al, oi = (np.log(get(k)) for k in ("top_acct_ls", "top_pos_ls", "all_acct_ls", "oiv"))
    new = {"top_acct": ta, "top_pos": tp, "all_acct": al, "top_minus_all": tp - al, "all_chg7": al - al.shift(7), "oi_chg1": oi - oi.shift(1), "oi_chg7": oi - oi.shift(7), "oi_dvol": oi - np.log(FT["dvol"])}
    out = {"coverage": {k: round(float((x.notna() & uni).loc[A:B].sum().sum() / uni.loc[A:B].sum().sum()), 2) for k, x in new.items()}}
    h = pd.DataFrame(hold, c.index, c.columns)
    fwd = h[::-1].rolling(C.H, min_periods=C.H).sum()[::-1].shift(-1).where(c.notna() & uni)
    Y = fwd.sub(fwd.mean(axis=1), axis=0).to_numpy(float) / np.where(vol > 0, vol, np.nan)
    E = {}
    for n, FF in (("26 signals", FT), ("34 signals", FT | new)):
        pred, beta = C.predict(one.ranks(FF, uni), Y, uni.to_numpy(), c.index, "ridge")
        S = np.sign(C.book(pred, c.index, c.columns).to_numpy())
        iv = np.where(S != 0, 1 / np.where(vol > 0, vol, np.nan), 0.0)
        iv = np.where(np.isfinite(iv), iv, 0.0)
        W = np.zeros_like(iv)
        for sg in (1, -1):
            a = np.where(S == sg, iv, 0.0)
            W += sg * np.minimum(.5 * a / np.maximum(a.sum(1, keepdims=True), 1e-12), .047)
        leg = pd.DataFrame(W, c.index, c.columns)
        r, l = run(combine({**L, "csm": leg}, hold)).returns, run(combine({"csm": leg}, hold)).returns.loc["2022":]
        E[n] = out[n] = {"engine": {**D.st(r), **{k: D.sr(r.loc[a:b]) for k, (a, b) in D.HALVES.items()}}, "leg_alone_SR": D.sr(l), "leg_halves": {k: D.sr(l.loc[a:b]) for k, (a, b) in D.HALVES.items()},
                         "largest": {list(FF)[i]: round(float(beta[i]), 3) for i in np.argsort(-np.abs(beta))[:12]}}
        print(n, json.dumps(out[n]), flush=True)
    out["USE_34"] = bool(all(E["34 signals"]["engine"][k] >= E["26 signals"]["engine"][k] + .10 for k in D.HALVES))
    print("coverage", out["coverage"], "USE_34", out["USE_34"])
    json.dump(out, open("research/is3/pro2_P.json", "w"), indent=1)


def S():
    p, c, hold, run = world()
    L = legs_live(p, one.FLOW, 100)
    ev = ladders(c.loc[A:B].index)
    lad, dl = ev["ladder40", 1], ev["delist6", 1]
    day, out = pd.Timestamp("2025-10-10", tz="UTC"), {}
    for V in (.25, .30, .40, .55):
        b = run(combine(L, hold, V))
        h = b.weights.loc[day]
        k = h.index[h != 0]
        px0 = c.shift(1).loc[day, k]
        adv = np.where(h[k] > 0, p["low"].loc[day, k] / px0 - 1, p["high"].loc[day, k] / px0 - 1)
        loss = float(np.nansum(h[k] * adv))
        for M in (1, 2, 3):
            r = b.returns + M * lad + dl
            q = boot(r)
            tail = loss - 9 * M * .029 * .577
            out[f"V{int(V * 100)}_M{M}"] = o = {**D.st(r), "years": {int(y): round(float((1 + g).prod() - 1) * 100) for y, g in r.groupby(r.index.year)}, "halves": {x: D.sr(r.loc[a:z]) for x, (a, z) in D.HALVES.items()},
                "halved": q, "tail%": round(tail * 100), "since_2026-11-10%": round(float((1 + r.loc["2026-11-10":]).prod() - 1) * 100, 1), "allowed": bool(tail > -.75 and q["P_dd>50%"] <= .05)}
            print(f"V{int(V * 100)}_M{M}", json.dumps(o), flush=True)
    ok = {k: o for k, o in out.items() if o["allowed"]}
    best = max(ok, key=lambda k: ok[k]["halved"]["median_year%"]) if ok else None
    a, z = out["V55_M1"]["halved"], out[best]["halved"] if best else None
    out["CHOICE"] = best
    out["BUILD"] = bool(best and (z["median_year%"] >= a["median_year%"] or (z["median_year%"] >= a["median_year%"] - 3 and z["P_dd>50%"] <= a["P_dd>50%"] / 2)))
    print("CHOICE", best, "BUILD", out["BUILD"])
    json.dump(out, open("research/is3/pro2_S.json", "w"), indent=1)


if __name__ == "__main__":
    {"build": build, "P": P, "S": S}[sys.argv[1]]()
