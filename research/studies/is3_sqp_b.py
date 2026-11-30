"""SQP b/c (insilico 2026-11-30): filter carry@bn's alt shorts by the retail account long/short ratio (Binance all_acct_ls at the decision day's last
5-min print). Mask a target short (W < 0, alt) when its retail ratio < THR (= 20th pct of held alt short coin-days in explore, from sqp_explore.parquet),
then RE-HEDGE the BTC leg to the pre-mask beta (CSQH). Placebo: 50 random masks of the same count of alt short cells with a ratio, same re-hedge.
Sample: explore 2021-23 only (held-out run separately after prereg). bnall 1d, 5 bp.
c: args <sample> <carry|carry_trend> <factor>: factor .5 = half-size instead of exclude.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_sqp_b [explore|heldout] [strat] [factor] -> research/is3/sqp_b_<sample>.json"""
import json
import sys

import numpy as np
import pandas as pd

from kripto import backtest as bt, data, strategies as ST
from kripto.research import default_band
from kripto.strategies import REGISTRY
from research.studies.is3_sqp import daily_metrics

SAMPLES = {"explore": ("2021-01-01", "2024-01-01"), "heldout": ("2024-01-01", "2026-11-01")}
NPLAC = 50


def rehedge(wm: pd.DataFrame, beta: pd.DataFrame) -> pd.DataFrame:
    rows = wm.notna().any(axis=1)
    b = (wm.fillna(0) * beta.reindex_like(wm).fillna(1.0)).sum(axis=1)
    out = wm.copy()
    out.loc[rows, "BTC"] = out.loc[rows, "BTC"].fillna(0) - b[rows]
    return out


def stats(r):
    w4 = ((1 + r).rolling(4).apply(np.prod, raw=True) - 1).min()
    return {"sr": round(float(r.mean() / r.std() * np.sqrt(365)), 3), "worst4d": round(float(w4), 4), "ann": round(float(r.mean() * 365), 4),
            "by_year": {int(y): round(float(v.mean() / v.std() * np.sqrt(365)), 2) for y, v in r.groupby(r.index.year)}}


def main(sample, strat="carry", factor=0.0):
    lo, hi = SAMPLES[sample]
    E = pd.read_parquet("data/is3/sqp_explore.parquet")
    thr = float(E[(E.coin != "BTC")].retail_ls.dropna().quantile(0.2))
    cfg = json.load(open("config/strategies.json"))
    p = data.load_panel("bnall", "1d")
    c = p["close"]
    W = REGISTRY[strat](p, **cfg[f"{strat}@bn"]["params"]).reindex(index=c.index, columns=c.columns)
    beta = ST.beta_to(p)
    rl = {}
    for coin in W.columns[(W < 0).any()]:
        if coin == "BTC":
            continue
        m = daily_metrics(coin)
        if m is not None:
            rl[coin] = m.all_acct_ls
    RL = pd.DataFrame(rl).reindex(index=c.index, columns=c.columns)
    cost = bt.slippage_model(p["volume"], 1)
    run = lambda w: bt.run(w, c, p["funding"], cost, band=default_band(), fee=0.0005).returns
    inS = (c.index >= lo) & (c.index < hi)
    alt = np.array([x != "BTC" for x in c.columns])
    cand = (W < 0).to_numpy() & RL.notna().to_numpy() & alt[None, :] & inS[:, None]
    mask = cand & (RL.to_numpy() < thr)
    W0 = W
    r0 = run(W0)
    rf = run(rehedge(W.mask(pd.DataFrame(mask, W.index, W.columns), W * factor), beta))
    sl = lambda r: r[(r.index >= lo) & (r.index < hi)]
    out = {"thr_retail_ls": round(thr, 4), "masked_cells": int(mask.sum()), "cand_cells": int(cand.sum()),
           "masked_share_of_short_gross": round(float(-W0.where(pd.DataFrame(mask, W.index, W.columns), 0.0).clip(upper=0).sum().sum()
                                                       / -W0.where(pd.DataFrame(cand, W.index, W.columns), 0.0).clip(upper=0).sum().sum()), 3),
           "plain": stats(sl(r0)), "filter": stats(sl(rf))}
    rng = np.random.default_rng(7)
    idx = np.argwhere(cand)
    srs, w4s = [], []
    for _ in range(NPLAC):
        pick = idx[rng.choice(len(idx), size=int(mask.sum()), replace=False)]
        mm = np.zeros(cand.shape, bool)
        mm[pick[:, 0], pick[:, 1]] = True
        st = stats(sl(run(rehedge(W.mask(pd.DataFrame(mm, W.index, W.columns), W * factor), beta))))
        srs.append(st["sr"])
        w4s.append(st["worst4d"])
    srs, w4s = np.array(srs), np.array(w4s)
    out["placebo"] = {"sr_median": round(float(np.median(srs)), 3), "p_sr_ge": round(float((srs >= out["filter"]["sr"]).mean()), 3),
                      "worst4d_median": round(float(np.median(w4s)), 4), "p_w4_ge": round(float((w4s >= out["filter"]["worst4d"]).mean()), 3)}
    print(json.dumps(out), flush=True)
    tag = "" if (strat, factor) == ("carry", 0.0) else f"_{strat}_f{factor:g}"
    json.dump(out, open(f"research/is3/sqp_b_{sample}{tag}.json", "w"), indent=1)


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0] if a else "explore", a[1] if len(a) > 1 else "carry", float(a[2]) if len(a) > 2 else 0.0)
