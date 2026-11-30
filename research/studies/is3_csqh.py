"""CSQH (insilico 2026-11-30): negative-funding short exit re-hedged after the mask. Arms on carry@bn / carry_trend@bn shipped params (bnall 1d, 5 bp):
plain; exit = strategies._short_exit_fund (CSQX as shipped); rehedge = exit, then strategies.hedge_beta re-applied to the masked weights (BTC absorbs the
beta the mask removed; the BTC leg itself is never masked in this arm: alts masked first, BTC re-set); also exit_alts = mask alts only, BTC hedge kept as is.
a: per book; b: main_bn mix with the arm inside blend_nested's carry / carry_trend legs.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_csqh a|b -> research/is3/csqh_<form>.json"""
import functools
import json
import sys

import numpy as np

from kripto import backtest as bt, strategies as ST
from kripto.research import default_band
from kripto.strategies import REGISTRY
from research.studies import is3_sqt as S
from scripts.sr_diff import compare

ORIG = {k: REGISTRY[k] for k in ("carry", "carry_trend")}


def arm_fn(f, arm, p):
    def g(panel, **kw):
        w = f(panel, **kw)
        if arm == "plain":
            return w
        bpd = ST.bars_per_day(panel["close"].index)
        fd = panel["funding"].rolling(bpd, min_periods=1).sum().reindex_like(w)
        m = (w < 0) & (fd <= 0)
        if arm == "exit":
            return w.mask(m, 0.0)
        m["BTC"] = False
        wm = w.mask(m, 0.0)
        if arm == "exit_alts":
            return wm
        beta = ST.beta_to(panel).reindex_like(wm)
        rows = wm.notna().any(axis=1)
        b = (wm.fillna(0) * beta.fillna(1.0)).sum(axis=1)   # residual beta after the mask (BTC's own beta included)
        out = wm.copy()
        out.loc[rows, "BTC"] = out.loc[rows, "BTC"].fillna(0) - b[rows]
        return out
    return functools.wraps(f)(g)


def main(form):
    cfg = json.load(open("config/strategies.json"))
    p, c, fund = S.load()
    cost = bt.slippage_model(p["volume"], 1)
    btc = (c["BTC"] / c["BTC"].shift(1) - 1).fillna(0.0)
    run = lambda W: bt.run(W.reindex(index=c.index, columns=c.columns), c, p["funding"], cost, band=default_band(), fee=S.FEE)
    arms = ("plain", "exit", "exit_alts", "rehedge")
    out = {}
    books = {}
    if form == "a":
        for name in ("carry@bn", "carry_trend@bn"):
            fn = ORIG[name.split("@")[0]]
            books[name] = {a: run(arm_fn(fn, a, p)(p, **cfg[name]["params"])) for a in arms}
    else:
        scale = json.load(open("config/risk.json"))["main_scale"]["main_bn"]
        wf = REGISTRY["flow"](p, **(cfg["flow@bn"].get("params") or {})).reindex(index=c.index, columns=c.columns).ffill().fillna(0.0)
        books["main_bn_mix"] = {}
        for a in ("plain", "rehedge"):
            for k, f in ORIG.items():
                REGISTRY[k] = arm_fn(f, a, p)
            ST._COMP_CACHE.clear()
            wb = REGISTRY["blend_nested"](p, top=3).reindex(index=c.index, columns=c.columns).ffill().fillna(0.0)
            books["main_bn_mix"][a] = run((wf * cfg["flow@bn"]["alloc"] + wb * cfg["blend_nested@bn"]["alloc"]) * scale)
        for k, f in ORIG.items():
            REGISTRY[k] = f
    for name, rs in books.items():
        o = {}
        r0 = rs["plain"].returns
        for a, res in rs.items():
            r = res.returns
            e = {}
            for s, (lo, hi) in S.SAMPLES.items():
                m = (c.index >= lo) & (c.index < hi)
                x = r[m]
                w4 = ((1 + x).rolling(4).apply(np.prod, raw=True) - 1)
                d, b = (r - r0)[m], btc[m]
                beta = float(np.cov(d, b)[0, 1] / b.var()) if a != "plain" else 0.0
                resid = d - beta * b
                e[s] = {**S.book_stats(x), "worst4d_date": str(w4.idxmin().date()), "net_w": round(float(res.weights[m].sum(axis=1).mean()), 3)}
                if a != "plain":
                    e[s].update({"diff_bp_d": round(float(d.mean() * 1e4), 2), "diff_beta": round(beta, 4),
                                 "alpha_t": round(float(resid.mean() / (resid.std() / np.sqrt(len(resid)))), 2),
                                 "diff_btc_down5_bp": round(float(d[b < -0.05].mean() * 1e4), 1)})
            if a != "plain":
                e["vs_plain"] = compare(r[r.index < "2026-11-01"], r0[r0.index < "2026-11-01"])
            o[a] = e
        out[name] = o
        print(name, json.dumps(o, default=str)[:3000], flush=True)
    json.dump(out, open(f"research/is3/csqh_{form}.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    main(sys.argv[1])
