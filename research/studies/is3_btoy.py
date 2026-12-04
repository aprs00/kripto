"""BTOY (insilico 12-04): frozen replication of is3_bto's grid on unseen 2021-22 + reconciliation with PRB/PRL + per-year decomposition.
  a: same configs as is3_bto, sample 2021-01-01..2022-12-31 (and each year); rule: flow_ema0.5 dSR >= 0 on 2021-22 else drop BTO-WF.
  b: flow@bn STANDALONE (x1, live_clip, band .01): lam 1 vs partial-on-held .5/.33 vs EMA-of-target .5/.33, per year 2021-26.
  c: main_bn flow_ema0.5 vs live per year: dSR, fee saved %/yr, gross change %/yr.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_btoy   -> research/is3/btoy.json"""
import json

import pandas as pd

from kripto import backtest as bt
from kripto import data
from kripto.research import live_clip
from research.studies import is3_stk as K
from research.studies.is3_bto import SC, ema, luck, stats

YRS = {str(y): (f"{y}-01-01", f"{y}-12-31") for y in range(2021, 2027)}
A = {"2021-22": ("2021-01-01", "2022-12-31"), "2021": YRS["2021"], "2022": YRS["2022"]}


def fix(r):
    r.returns.index = pd.to_datetime(r.returns.index, utc=True)
    r.costs.index = r.turnover.index = r.returns.index
    return r


def main():
    p = data.load_panel("bnall", "1d")
    wf = K.weights(p, {"flow@bn": 1.0})
    wb = K.weights(p, {"blend_nested@bn": 1.0})
    cost = bt.slippage_model(p["volume"], 1)
    run = lambda w, sc=SC, **k: fix(bt.run(live_clip(w * sc, "bnall"), p["close"], p.get("funding"), cost, fee=0.0005, **{"band": .01, **k}))
    print("first bar", p["close"].index[0], flush=True)
    cfg = {"live": lambda: run(.5 * wf + .5 * wb)}
    for lam in (.5, .33):
        cfg[f"partial{lam}"] = (lambda lam=lam: run(.5 * wf + .5 * wb, partial=lam))
        cfg[f"flow_ema{lam}"] = (lambda lam=lam: run(.5 * ema(wf, lam) + .5 * wb))
        cfg[f"blend_ema{lam}"] = (lambda lam=lam: run(.5 * wf + .5 * ema(wb, lam)))
    for bd in (.02, .03):
        cfg[f"band{bd}"] = (lambda bd=bd: run(.5 * wf + .5 * wb, band=bd))
    res = {k: f() for k, f in cfg.items()}
    out = {"a": {}, "b": {}, "c": {}}
    base = res["live"].returns
    for k in cfg:
        out["a"][k] = {s: stats(res[k], lo, hi) for s, (lo, hi) in A.items()}
        if k != "live":
            lo, hi = A["2021-22"]
            out["a"][k]["dSR_2021-22"] = round(out["a"][k]["2021-22"]["SR"] - out["a"]["live"]["2021-22"]["SR"], 3)
            out["a"][k]["boot_2021-22"] = luck(res[k].returns.loc[lo:hi], base.loc[lo:hi])
        print("a", k, json.dumps(out["a"][k]), flush=True)
    out["a"]["rule_pass"] = out["a"]["flow_ema0.5"]["dSR_2021-22"] >= 0
    for y, (lo, hi) in YRS.items():
        o, l = stats(res["flow_ema0.5"], lo, hi), stats(res["live"], lo, hi)
        out["c"][y] = {"dSR": round(o["SR"] - l["SR"], 3), "fee_saved%yr": round(l["fees%yr"] - o["fees%yr"], 2),
                       "gross_change%yr": round(o["gross%yr"] - l["gross%yr"], 2), "live_SR": l["SR"]}
        print("c", y, json.dumps(out["c"][y]), flush=True)
    del res
    fb = {"lam1": lambda: run(wf, 1.0)}
    for lam in (.5, .33):
        fb[f"partial{lam}"] = (lambda lam=lam: run(wf, 1.0, partial=lam))
        fb[f"ema{lam}"] = (lambda lam=lam: run(ema(wf, lam), 1.0))
    for k, f in fb.items():
        r = f()
        out["b"][k] = {y: {kk: stats(r, lo, hi)[kk] for kk in ("SR", "fees%yr", "gross%yr")} for y, (lo, hi) in {**YRS, "all": ("2021-01-01", "2026-11-30")}.items()}
        print("b", k, json.dumps(out["b"][k]), flush=True)
    json.dump(out, open("research/is3/btoy.json", "w"), indent=1)


if __name__ == "__main__":
    main()
