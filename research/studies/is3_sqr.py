"""SQR (insilico 2026-11-30): frozen replication of SQP's half-size rule at lag 1 (retail all_acct_ls of the day BEFORE the decision day < 1.6253 ->
alt short x .5, re-hedged to the pre-mask beta) on main_bn mix, flow@bn, xsmom@bn (bnall 1d, 5 bp), both samples, 50 random equal-count masks.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_sqr -> research/is3/sqr.json"""
import json

import numpy as np
import pandas as pd

from kripto import backtest as bt, data, strategies as ST
from kripto.research import default_band
from kripto.strategies import REGISTRY
from research.studies.is3_sqp import daily_metrics
from research.studies.is3_sqp_b import SAMPLES, rehedge, stats

THR, FACTOR, LAG, NPLAC = 1.6253, 0.5, 1, 50


def main():
    cfg = json.load(open("config/strategies.json"))
    p = data.load_panel("bnall", "1d")
    c = p["close"]
    beta = ST.beta_to(p)
    cost = bt.slippage_model(p["volume"], 1)
    run = lambda w: bt.run(w, c, p["funding"], cost, band=default_band(), fee=0.0005).returns
    wf = REGISTRY["flow"](p, **cfg["flow@bn"]["params"]).reindex(index=c.index, columns=c.columns)
    wx = REGISTRY["xsmom"](p, **cfg["xsmom@bn"]["params"]).reindex(index=c.index, columns=c.columns)
    wb = REGISTRY["blend_nested"](p, top=3).reindex(index=c.index, columns=c.columns)
    scale = json.load(open("config/risk.json"))["main_scale"]["main_bn"]
    books = {"main_bn_mix": (wf.ffill().fillna(0.0) * cfg["flow@bn"]["alloc"] + wb.ffill().fillna(0.0) * cfg["blend_nested@bn"]["alloc"]) * scale,
             "flow@bn": wf, "xsmom@bn": wx}
    coins = sorted({k for W in books.values() for k in W.columns[(W < 0).any()] if k != "BTC"})
    RL = pd.DataFrame({k: m.all_acct_ls for k in coins for m in [daily_metrics(k)] if m is not None}).reindex(index=c.index, columns=c.columns).shift(LAG)
    alt = np.array([x != "BTC" for x in c.columns])
    rng = np.random.default_rng(11)
    out = {}
    for name, W in books.items():
        r0 = run(W)
        o = {}
        for s, (lo, hi) in SAMPLES.items():
            inS = (c.index >= lo) & (c.index < hi)
            cand = (W < 0).to_numpy() & RL.notna().to_numpy() & alt[None, :] & inS[:, None]
            mask = cand & (RL.to_numpy() < THR)
            sl = lambda r: r[(r.index >= lo) & (r.index < hi)]
            rf = run(rehedge(W.mask(pd.DataFrame(mask, W.index, W.columns), W * FACTOR), beta))
            e = {"masked": int(mask.sum()), "cand": int(cand.sum()), "plain": stats(sl(r0)), "rule": stats(sl(rf))}
            idx = np.argwhere(cand)
            srs = []
            for _ in range(NPLAC):
                pick = idx[rng.choice(len(idx), size=int(mask.sum()), replace=False)]
                mm = np.zeros(cand.shape, bool)
                mm[pick[:, 0], pick[:, 1]] = True
                srs.append(stats(sl(run(rehedge(W.mask(pd.DataFrame(mm, W.index, W.columns), W * FACTOR), beta))))["sr"])
            srs = np.array(srs)
            e["placebo_sr_median"] = round(float(np.median(srs)), 3)
            e["placebo_p"] = round(float((srs >= e["rule"]["sr"]).mean()), 3)
            e["ok"] = bool(e["rule"]["sr"] >= e["plain"]["sr"] and (e["rule"]["worst4d"] - e["plain"]["worst4d"]) * 100 >= -2)
            o[s] = e
            print(name, s, e["masked"], e["plain"]["sr"], "->", e["rule"]["sr"], e["plain"]["worst4d"], "->", e["rule"]["worst4d"], "plac", e["placebo_sr_median"], e["placebo_p"], e["rule"]["by_year"], flush=True)
        out[name] = o
    cells = [out[b][s] for b in out for s in SAMPLES]
    out["criterion"] = {"cells_ok": sum(x["ok"] for x in cells), "cells_placebo_le_.2": sum(x["placebo_p"] <= 0.2 for x in cells),
                        "pass": sum(x["ok"] for x in cells) >= 5 and sum(x["placebo_p"] <= 0.2 for x in cells) >= 4}
    print(out["criterion"])
    json.dump(out, open("research/is3/sqr.json", "w"), indent=1)


if __name__ == "__main__":
    main()
