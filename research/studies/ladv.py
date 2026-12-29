"""LADV (interactive PC 2026-12-29, owner: "can we have multiple variations of ladder for better researching"): variations of the Binance ladder.
Descriptive, NOT registered. Prereg = this docstring, committed before the first run.

Source re-read today (InSilico Telegram, his words): tg:226-230 "bid at high ... take average candle size and set limit ask", i.e. a resting target
instead of a clock; tg:234 "u can do 2-3 rotations", i.e. several at once; tg:167 "do a round quickly unless its impressive liq cascade".
Known: T4 (leave when the bounce stalls) loses to the timer, LMX (maker exit AT the timer) no gain, E2a: all 18 cells positive and the grid average
(2.19) beats any refit's pick (1.94). Untried until now: spreading ONE account over the variations, and a resting take-profit.

Data: is3_e2 fills (top-20, band-filtered), minute mark lows from lt40e_paths (k 20/30/40, 0..241 min); late k30 fills + e2_paths closes for the take-profit.
Rule everywhere: top-20, <= 5 new fills a minute in volume-rank order, < 5 open per sleeve, flat .033 of equity per entry (total over the sleeves).
HONESTY: every cell's history 2021-2026 has been seen (E2a). Nothing here is out-of-sample; a pass earns a live paper book, never main-book money.

A  table of the 9 single variations k 20/30/40 x hold 15/60/240 (no choice is made from it).
F1 staged exits: one k30 entry, a third sold after 15, 60 and 240 min.      F2 staged entries: a third each at k 20, 30, 40, all held 60 min.
F3 all nine at 1/9 (needs ~$1,400 for the $5 minimum: reported only).
F4 take-profit on the late k30 fills: resting ask at entry x (1 + f x depth), f .25 / .5 / 1; filled when a 1-min CLOSE is > 3 bp above it
   (maker 2 bp, no slip), else the timer at 61 min.
PASS vs the base cell (k30 h60, same data, same total size) if in BOTH 2021-24 and 2025-26: SR >= base + .1 and ann% >= .9 x base,
and the worst minute mark of the whole period is not deeper than the base's.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.ladv -> research/is3/ladv.json
"""
import json

import numpy as np
import pandas as pd

from research.studies import is3_e2 as E
from research.studies import is3_e2risk as RK

SMP = {"2021-24": ("2021-01-01", "2024-12-31"), "2025-26": ("2025-01-01", "2026-10-31")}
IDX = pd.date_range("2021-01-01", "2026-10-31", tz="UTC")
KS, HS, SIZE = (20, 30, 40), (15, 60, 240), .033


def keep(t, hold):
    x = t.sort_values(["time", "rank", "coin"]).groupby("time", sort=True, group_keys=False).head(5)
    return RK.kept(x, slots=5, hold=hold)


def daily(time, ret):
    return pd.Series(np.asarray(ret), index=pd.DatetimeIndex(time).floor("D")).groupby(level=0).sum().reindex(IDX).fillna(0.0)


def st(d):
    e = (1 + d).cumprod()
    return {"ann%": round((e.iloc[-1] ** (365 / len(d)) - 1) * 100, 1), "SR": round(float(d.mean() / d.std() * 365 ** .5), 2),
            "mdd%": round(float((e / e.cummax() - 1).min()) * 100, 1)}


def row(d, worst, n):
    return {**{s: st(d.loc[a:b]) for s, (a, b) in SMP.items()}, "by_year%": {int(y): round(float((1 + g).prod() - 1) * 100, 1) for y, g in d.groupby(d.index.year)},
            "worst_open_minute%": round(worst * 100, 1), "fills": int(n)}


def verdict(r, b, wtol=1e-9):
    return bool(all(r[s]["SR"] >= b[s]["SR"] + .1 and r[s]["ann%"] >= .9 * b[s]["ann%"] for s in SMP)
                and r["worst_open_minute%"] >= b["worst_open_minute%"] - wtol)


def main():
    bd = E.bands()
    L = pd.read_parquet(RK.OUT / "lt40e_paths.parquet")
    D, M, N = {}, {}, {}
    for k in KS:
        t = E.fills(k, "top40")                                    # same frame and fid as lt40e_paths (build_paths)
        t = t[t.depth <= t.coin.map(bd).fillna(.15)].reset_index(drop=True).reset_index(names="fid")
        t = t[t["rank"] <= 20]
        P = L[(L.k == k) & L.fid.isin(t.fid)]
        for h in HS:
            f = keep(t, h)
            D[k, h] = daily(f.time, f[f"h{h}"] - RK.COST - f.slip)          # per unit of size
            q = P[(P.m <= h) & P.fid.isin(f.fid)]
            M[k, h] = q.groupby("time").lo.sum().astype("float64")
            N[k, h] = len(f)
    del L

    def book(cells):
        w = SIZE / len(cells)
        marks = pd.concat([M[c] for c in cells]).groupby(level=0).sum()
        return row(sum(D[c] for c in cells) * w, float(marks.min()) * w, sum(N[c] for c in cells))

    out = {"A": {f"k{k}_h{h}": book([(k, h)]) for k in KS for h in HS}}
    base = out["A"]["k30_h60"]
    F = {"F1_staged_exits": [(30, h) for h in HS], "F2_staged_entries": [(k, 60) for k in KS], "F3_all_nine": [(k, h) for k in KS for h in HS]}
    for n, c in F.items():
        out[n] = book(c)
        out[n]["PASS"] = verdict(out[n], base)
    C = np.corrcoef(np.array([D[c].to_numpy() for c in D]))
    out["mean_corr_of_the_nine"] = round(float(C[np.triu_indices(9, 1)].mean()), 2)

    # F4: late k30 fills, closes from e2_paths
    t = RK.fills().reset_index(names="fid")
    P = pd.read_parquet(RK.OUT / "e2_paths.parquet")
    f = keep(t[t.fid.isin(P.fid.unique())], 60)
    cl = P[P.fid.isin(f.fid)].pivot(index="fid", columns="m", values="cl").reindex(f.fid)
    lo = P[P.fid.isin(f.fid)].pivot(index="fid", columns="m", values="lo").reindex(f.fid)
    timer = (f.h60 - RK.COST - f.slip).to_numpy()
    assert float(np.nanmax(np.abs(cl[61].to_numpy() - f.h60.to_numpy()))) < 1e-9
    tm = f.time.dt.tz_localize(None).to_numpy()

    def marks(until):                                               # until = last open minute of each fill
        m = np.arange(61)
        op = m[None, :] <= np.asarray(until)[:, None]
        T = tm[:, None] + m[None, :] * np.timedelta64(1, "m")
        return float(pd.Series(lo.to_numpy()[:, :61][op]).groupby(T[op]).sum().min()) * SIZE

    out["F4_base_late"] = b4 = row(daily(f.time, timer) * SIZE, marks(np.full(len(f), 60)), len(f))
    for x in (.25, .5, 1.0):
        ask = x * f.depth.to_numpy()
        hit = cl.to_numpy()[:, 1:61] > ((1 + ask) * 1.0003 - 1)[:, None]
        any_, at = hit.any(1), hit.argmax(1) + 1
        r = np.where(any_, ask - 4e-4, timer)
        n = f"F4_take_profit_{x}"
        out[n] = row(daily(f.time, r) * SIZE, marks(np.where(any_, at, 60)), len(f))
        out[n].update({"hit_share": round(float(any_.mean()), 2), "PASS": verdict(out[n], b4)})
    for n, r in {**{f"A {a}": b for a, b in out["A"].items()}, **{k: v for k, v in out.items() if k[0] == "F"}}.items():
        print(f"{n:24s}", " | ".join(f"{s} {r[s]['ann%']:5.1f}%/y SR {r[s]['SR']:5.2f} dd {r[s]['mdd%']:5.1f}" for s in SMP), f"| worst min {r['worst_open_minute%']:6.1f} | n {r['fills']:4d} |",
              r["by_year%"], "PASS" if r.get("PASS") else "", r.get("hit_share", ""))
    print("mean corr of the nine", out["mean_corr_of_the_nine"])
    json.dump(out, open("research/is3/ladv.json", "w"), indent=1)


if __name__ == "__main__":
    main()
