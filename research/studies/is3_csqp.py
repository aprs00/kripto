"""CSQP (insilico 2026-11-30): precheck for the CSQX walk-forwards (negative-funding short exit, strategies._short_exit_fund).
a: main_bn mix (flow@bn alloc + blend_nested top3 alloc, x main_scale) with the exit inside blend_nested's carry / carry_trend pool legs (REGISTRY patched,
   component cache cleared) vs the plain mix, bnall 1d, explore 2021-23 / held-out 2024-26-10, per year.
b: power of tomorrow's rule: scripts.sr_diff.compare(exit, plain) on full-sample daily returns of carry@bn and carry_trend@bn (shipped params), and on 2022+.
c: interaction on carry@bn: plain / exit / SQT K2 trim / exit + trim, both samples (is3_sqt.run_trim).
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_csqp a|b|c -> research/is3/csqp_<form>.json"""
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


def patch(on: bool):
    for k, f in ORIG.items():
        REGISTRY[k] = functools.wraps(f)(functools.partial(f, short_exit_fund=True)) if on else f
    ST._COMP_CACHE.clear()


def stats(r):
    out = {}
    for s, (lo, hi) in S.SAMPLES.items():
        x = r[(r.index >= lo) & (r.index < hi)]
        out[s] = S.book_stats(x)
    return out


def main(form):
    cfg = json.load(open("config/strategies.json"))
    p, c, fund = S.load()
    cost = bt.slippage_model(p["volume"], 1)
    run = lambda W: bt.run(W.reindex(index=c.index, columns=c.columns), c, p["funding"], cost, band=default_band(), fee=S.FEE)
    out = {}
    if form == "a":
        scale = json.load(open("config/risk.json"))["main_scale"]["main_bn"]
        wf = REGISTRY["flow"](p, **(cfg["flow@bn"].get("params") or {})).reindex(index=c.index, columns=c.columns).ffill().fillna(0.0)
        rs = {}
        for arm in ("plain", "exit"):
            patch(arm == "exit")
            wb = REGISTRY["blend_nested"](p, top=3).reindex(index=c.index, columns=c.columns).ffill().fillna(0.0)
            rs[arm] = run((wf * cfg["flow@bn"]["alloc"] + wb * cfg["blend_nested@bn"]["alloc"]) * scale).returns
            _, sel, log = ST.nested_selection(p, 3)
            out[arm] = {**stats(rs[arm]), "choices_last4": [(str(d), sorted(k for k, v in ch.items())) for d, ch in log[-4:]] if log and isinstance(log[-1][1], dict) else None}
        patch(False)
        out["diff_full"] = compare(rs["exit"], rs["plain"])
    elif form == "b":
        for name in ("carry@bn", "carry_trend@bn"):
            prm = cfg[name].get("params") or {}
            fn = ORIG[name.split("@")[0]]
            r0, r1 = run(fn(p, **prm)).returns, run(fn(p, **prm, short_exit_fund=True)).returns
            r0, r1 = r0[r0.index < "2026-11-01"], r1[r1.index < "2026-11-01"]
            out[name] = {"full_2021": compare(r1[r1.index >= "2021-01-01"], r0[r0.index >= "2021-01-01"]),
                         "from_2022": compare(r1[r1.index >= "2022-01-01"], r0[r0.index >= "2022-01-01"])}
    elif form == "c":
        prm = cfg["carry@bn"].get("params") or {}
        for arm, ex in (("plain", False), ("exit", True)):
            W = ORIG["carry"](p, **prm, short_exit_fund=ex).reindex(index=c.index, columns=c.columns)
            res = run(W)
            paths = S.paths_for(res, c)
            rt, log = S.run_trim(W, c, p["funding"], cost, default_band(), S.FEE, paths, 2.0)
            out[arm] = stats(res.returns)
            out[arm + "+trim"] = {**stats(rt), "trims": len(log)}
    print(json.dumps(out, default=str)[:4000], flush=True)
    json.dump(out, open(f"research/is3/csqp_{form}.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    main(sys.argv[1])
