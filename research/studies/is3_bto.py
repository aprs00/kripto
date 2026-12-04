"""BTO (insilico 12-04): main_bn turnover lever. main_bn replica = live_clip(( .5 flow@bn + .5 blend_nested@bn ) x main_scale) on bnall 1d,
taker 5 bp + slippage model, live band .01 (paper.no_trade_frac). Frozen grids (written before running, notes.md BTO):
  a: partial rebalance lam {1, .5, .33} on the whole book (bt.run partial; closes trade fully); and target smoothing of ONE leg only
     (EMA of that leg's target, lam {.5, .33}): flow only, blend only.
  b: no-trade band {.01, .02, .03} (1x/2x/3x live).
  c: rule: a setting is proposed for a research-session WF only if net SR beats live by >= .1 in BOTH samples AND fees fall >= 25 %;
     luck: paired 20-day block bootstrap of the SR difference (se, P(dSR <= 0)).
Outputs per sample (explore 2023-01..2024-12, confirm 2025-01..2026-11): SR, ann %, mdd %, fees %/yr, turnover x/yr, gross (before costs) %/yr.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_bto   -> research/is3/bto.json"""
import json

import numpy as np
import pandas as pd

from kripto import backtest as bt
from kripto import data
from kripto import metrics as mx
from kripto.research import live_clip
from research.studies import is3_stk as K

R = json.load(open("config/risk.json"))
SC = R["main_scale"]["main_bn"]
SMP = {"explore": ("2023-01-01", "2024-12-31"), "confirm": ("2025-01-01", "2026-11-30")}


def ema(w, lam):
    a = w.fillna(0.0).to_numpy()
    o = np.zeros_like(a)
    for t in range(len(a)):
        o[t] = a[t] if t == 0 else np.where(a[t] == 0, 0.0, o[t - 1] + lam * (a[t] - o[t - 1]))
    return pd.DataFrame(o, w.index, w.columns)


def stats(res, lo, hi):
    r = res.returns.loc[lo:hi]
    eq = (1 + r).cumprod()
    n = len(r) / 365
    return {"SR": round(mx.sharpe(r, 365), 3), "ann%": round(float(r.mean() * 365 * 100), 2),
            "mdd%": round(float((eq / eq.cummax() - 1).min() * 100), 1),
            "fees%yr": round(float(res.costs.loc[lo:hi].sum() / n * 100), 2),
            "turn_x_yr": round(float(res.turnover.loc[lo:hi].sum() / n), 1),
            "gross%yr": round(float((r + res.costs.loc[lo:hi]).mean() * 365 * 100), 2)}


def luck(x, base, B=2000, blk=20, seed=0):
    """Paired 20-day block bootstrap of SR(x) - SR(base): se, P(dSR <= 0), P(dSR >= .1). (First version centred the mean difference,
    which is not a zero-SR-difference null when x also changes the variance: gave P ~ .5-.7 for everything; replaced 12-04 before any verdict.)"""
    rng = np.random.default_rng(seed)
    b, y = base.to_numpy(), x.to_numpy()
    n = len(b)
    sr = lambda v: v.mean() / v.std() * np.sqrt(365)
    ds = []
    for _ in range(B):
        st_ = rng.integers(0, n - blk, n // blk + 1)
        ix = np.concatenate([np.arange(s, s + blk) for s in st_])[:n]
        ds.append(sr(y[ix]) - sr(b[ix]))
    ds = np.array(ds)
    return {"se": round(float(ds.std()), 3), "p_le0": round(float((ds <= 0).mean()), 3), "p_ge.1": round(float((ds >= .1).mean()), 3)}


def main():
    p = data.load_panel("bnall", "1d")
    wf = K.weights(p, {"flow@bn": 1.0})
    wb = K.weights(p, {"blend_nested@bn": 1.0})
    cost = bt.slippage_model(p["volume"], 1)
    run = lambda w, **k: bt.run(live_clip(w * SC, "bnall"), p["close"], p.get("funding"), cost, fee=0.0005, **{"band": .01, **k})
    cfg = {"live": lambda: run(.5 * wf + .5 * wb)}
    for lam in (.5, .33):
        cfg[f"partial{lam}"] = (lambda lam=lam: run(.5 * wf + .5 * wb, partial=lam))
        cfg[f"flow_ema{lam}"] = (lambda lam=lam: run(.5 * ema(wf, lam) + .5 * wb))
        cfg[f"blend_ema{lam}"] = (lambda lam=lam: run(.5 * wf + .5 * ema(wb, lam)))
    for bd in (.02, .03):
        cfg[f"band{bd}"] = (lambda bd=bd: run(.5 * wf + .5 * wb, band=bd))
    out, res = {}, {}
    for k, f in cfg.items():
        res[k] = f()
        res[k].returns.index = pd.to_datetime(res[k].returns.index, utc=True)
        for a in ("costs", "turnover"):
            getattr(res[k], a).index = res[k].returns.index
        out[k] = {s: stats(res[k], lo, hi) for s, (lo, hi) in SMP.items()}
        print(k, json.dumps(out[k]), flush=True)
    base = res["live"].returns
    rule = {}
    for k in cfg:
        if k == "live":
            continue
        row = {}
        for s, (lo, hi) in SMP.items():
            o, l = out[k][s], out["live"][s]
            row[s] = {"dSR": round(o["SR"] - l["SR"], 3), "fee_cut": round(1 - o["fees%yr"] / l["fees%yr"], 3),
                      "boot": luck(res[k].returns.loc[lo:hi], base.loc[lo:hi])}
        row["passes"] = all(row[s]["dSR"] >= .1 and row[s]["fee_cut"] >= .25 for s in SMP)
        rule[k] = row
        print("rule", k, json.dumps(row), flush=True)
    json.dump({"stats": out, "rule_c": rule, "main_scale": SC}, open("research/is3/bto.json", "w"), indent=1)


if __name__ == "__main__":
    main()
