"""SQB a (insilico 2026-11-30): main_bn mix (.5 flow + .5 blend_nested top3, x main_scale) with SQP's lag-1 half-size rule (retail all_acct_ls 2 days before the
held day < 1.6253 -> alt short x .5, re-hedged to the pre-mask beta) applied ONLY inside blend_nested's carry and carry_trend legs (patched REGISTRY,
component cache cleared). bnall 1d, 5 bp, both samples, vs the plain mix.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_sqb -> research/is3/sqb_a.json"""
import functools
import json

import pandas as pd

from kripto import backtest as bt, data, strategies as ST
from kripto.research import default_band
from kripto.strategies import REGISTRY
from research.studies.is3_sqp import daily_metrics
from research.studies.is3_sqp_b import SAMPLES, rehedge, stats
from scripts.sr_diff import beta_adjusted

THR, FACTOR = 1.6253, 0.5
ORIG = {k: REGISTRY[k] for k in ("carry", "carry_trend")}


def main():
    cfg = json.load(open("config/strategies.json"))
    p = data.load_panel("bnall", "1d")
    c = p["close"]
    beta = ST.beta_to(p)
    coins = [k for k in c.columns if k != "BTC"]
    RL = pd.DataFrame({k: m.all_acct_ls for k in coins for m in [daily_metrics(k)] if m is not None}).reindex(index=c.index, columns=c.columns).shift(1)
    # RL row d = ratio of day d-1; the target decided at the close of d is held on d+1, so day d-1 = 2 days before the held day (SQP lag 1)

    def rule(f):
        @functools.wraps(f)
        def g(panel, **kw):
            w = f(panel, **kw)
            R = RL.reindex_like(w)
            m = (w < 0) & (R < THR) & R.notna()
            m["BTC"] = False
            return rehedge(w.mask(m, w * FACTOR), beta)
        return g

    cost = bt.slippage_model(p["volume"], 1)
    run = lambda W: bt.run(W, c, p["funding"], cost, band=default_band(), fee=0.0005).returns
    scale = json.load(open("config/risk.json"))["main_scale"]["main_bn"]
    wf = REGISTRY["flow"](p, **cfg["flow@bn"]["params"]).reindex(index=c.index, columns=c.columns).ffill().fillna(0.0)
    rs = {}
    for arm in ("plain", "rule"):
        for k, f in ORIG.items():
            REGISTRY[k] = rule(f) if arm == "rule" else f
        ST._COMP_CACHE.clear()
        wb = REGISTRY["blend_nested"](p, top=3).reindex(index=c.index, columns=c.columns).ffill().fillna(0.0)
        rs[arm] = run((wf * cfg["flow@bn"]["alloc"] + wb * cfg["blend_nested@bn"]["alloc"]) * scale)
    for k, f in ORIG.items():
        REGISTRY[k] = f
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
    main()
