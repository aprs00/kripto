"""SQB a/b/c (insilico 2026-11-30): main_bn mix (.5 flow + .5 blend_nested top3, x main_scale) with SQP's lag-1 half-size rule (retail all_acct_ls 2 days before the
held day < 1.6253 -> alt short x .5, re-hedged to the pre-mask beta) applied ONLY inside blend_nested's carry and carry_trend legs (patched REGISTRY,
component cache cleared). bnall 1d, 5 bp, both samples, vs the plain mix.
b: placebo = the same count of random half-sized short cells in those legs (re-hedged), 20 draws (each draw rebuilds blend_nested: ~1 min).
c: the SQT K=2 trim (is3_sqt.run_trim) on top of the plain and the rule mix W.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_sqb [a|bc] -> research/is3/sqb_a.json / sqb_bc.json"""
import functools
import json
import sys

import numpy as np

import pandas as pd

from kripto import backtest as bt, data, strategies as ST
from kripto.research import default_band
from kripto.strategies import REGISTRY
from research.studies.is3_sqp import daily_metrics
from research.studies.is3_sqp_b import SAMPLES, rehedge, stats
from scripts.sr_diff import beta_adjusted

THR, FACTOR = 1.6253, 0.5
ORIG = {k: REGISTRY[k] for k in ("carry", "carry_trend")}


def main(form="a"):
    cfg = json.load(open("config/strategies.json"))
    p = data.load_panel("bnall", "1d")
    c = p["close"]
    beta = ST.beta_to(p)
    coins = [k for k in c.columns if k != "BTC"]
    RL = pd.DataFrame({k: m.all_acct_ls for k in coins for m in [daily_metrics(k)] if m is not None}).reindex(index=c.index, columns=c.columns).shift(1)
    # RL row d = ratio of day d-1; the target decided at the close of d is held on d+1, so day d-1 = 2 days before the held day (SQP lag 1)

    rng = np.random.default_rng(5)
    state = {"rand": False}

    def rule(f):
        @functools.wraps(f)
        def g(panel, **kw):
            w = f(panel, **kw)
            R = RL.reindex_like(w)
            m = (w < 0) & (R < THR) & R.notna()
            m["BTC"] = False
            if state["rand"]:                     # placebo: same count of random alt short cells with a ratio
                cand = np.argwhere(((w < 0) & R.notna()).to_numpy() & np.array([x != "BTC" for x in w.columns])[None, :])
                pick = cand[rng.choice(len(cand), size=int(m.to_numpy().sum()), replace=False)]
                mm = np.zeros(w.shape, bool)
                mm[pick[:, 0], pick[:, 1]] = True
                m = pd.DataFrame(mm, w.index, w.columns)
            return rehedge(w.mask(m, w * FACTOR), beta)
        return g

    cost = bt.slippage_model(p["volume"], 1)
    run = lambda W: bt.run(W, c, p["funding"], cost, band=default_band(), fee=0.0005).returns
    scale = json.load(open("config/risk.json"))["main_scale"]["main_bn"]
    wf = REGISTRY["flow"](p, **cfg["flow@bn"]["params"]).reindex(index=c.index, columns=c.columns).ffill().fillna(0.0)
    def mixW(arm):
        for k, f in ORIG.items():
            REGISTRY[k] = rule(f) if arm != "plain" else f
        state["rand"] = arm == "placebo"
        ST._COMP_CACHE.clear()
        wb = REGISTRY["blend_nested"](p, top=3).reindex(index=c.index, columns=c.columns).ffill().fillna(0.0)
        for k, f in ORIG.items():
            REGISTRY[k] = f
        return (wf * cfg["flow@bn"]["alloc"] + wb * cfg["blend_nested@bn"]["alloc"]) * scale
    if form == "bc":
        from research.studies import is3_sqt as SQ
        fund = p["funding"].reindex(index=c.index, columns=c.columns).fillna(0.0)
        out = {"placebo": {s: [] for s in SAMPLES}, "trim": {}}
        Wr, Wp = mixW("rule"), mixW("plain")
        for arm, W in (("plain", Wp), ("rule", Wr)):
            res = bt.run(W, c, p["funding"], cost, band=default_band(), fee=0.0005)
            rt, log = SQ.run_trim(W, c, p["funding"], cost, default_band(), 0.0005, SQ.paths_for(res, c), 2.0)
            out["trim"][arm] = {s: {"no_trim": stats(res.returns[(res.returns.index >= lo) & (res.returns.index < hi)]),
                                    "trim": stats(rt[(rt.index >= lo) & (rt.index < hi)])} for s, (lo, hi) in SAMPLES.items()}
        for _ in range(20):
            r = run(mixW("placebo"))
            for s, (lo, hi) in SAMPLES.items():
                out["placebo"][s].append(stats(r[(r.index >= lo) & (r.index < hi)])["sr"])
        out["placebo_summary"] = {s: {"median": round(float(np.median(v)), 3), "p_ge_rule": None} for s, v in out["placebo"].items()}
        a = json.load(open("research/is3/sqb_a.json"))
        for s in SAMPLES:
            out["placebo_summary"][s]["p_ge_rule"] = round(float((np.array(out["placebo"][s]) >= a[s]["rule"]["sr"]).mean()), 3)
        print(json.dumps({"placebo_summary": out["placebo_summary"], "trim": {k: {s: (v[s]["no_trim"]["sr"], v[s]["trim"]["sr"], v[s]["no_trim"]["worst4d"], v[s]["trim"]["worst4d"]) for s in SAMPLES} for k, v in out["trim"].items()}}))
        json.dump(out, open("research/is3/sqb_bc.json", "w"), indent=1)
        return
    rs = {arm: run(mixW(arm)) for arm in ("plain", "rule")}
    btc = (c["BTC"] / c["BTC"].shift(1) - 1).dropna()
    btc.index = btc.index.tz_localize(None)
    out = {}
    for s, (lo, hi) in SAMPLES.items():
        sl = lambda r: r[(r.index >= lo) & (r.index < hi)]
        a, b = sl(rs["rule"]), sl(rs["plain"])
        a2, b2 = a.copy(), b.copy()
        a2.index, b2.index = a.index.tz_localize(None), b.index.tz_localize(None)
        out[s] = {"plain": stats(b), "rule": stats(a), "beta_adj": beta_adjusted(a2, b2, btc)}
        print(s, json.dumps(out[s]), flush=True)
    json.dump(out, open("research/is3/sqb_a.json", "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "a")
