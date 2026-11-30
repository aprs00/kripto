"""CSQ (insilico 2026-11-30): squeeze controls for carry@bn (shipped params), bnall 1d, descriptive (not registered).
a cap: strategies.alt_cap on the final weights, .02/.03/.05.
b funding-flip exit: zero a held SHORT on day t when funding(t) <= 0 (the day's funding is known at the close of t, the weights row t is decided then).
c pump filter: zero SHORT weights in coins whose trailing 7-d return at t is in the top decile of the top-30 universe at t.
Placebos for b/c: zero the same number of short coin-days, drawn at random among held short coin-days of the same sample half (50 draws).
Metrics per sample: SR, worst 4-d, CVaR 1 % (mean of the worst 1 % days), ann mean.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_csq -> research/is3/csq.json"""
import json

import numpy as np
import pandas as pd

from kripto import backtest as bt, data
from kripto.research import default_band
from kripto.strategies import REGISTRY, alt_cap, universe

SAMPLES = {"explore": ("2021-01-01", "2024-01-01"), "heldout": ("2024-01-01", "2026-11-29")}


def stats(r: pd.Series) -> dict:
    out = {}
    for s, (lo, hi) in SAMPLES.items():
        x = r[(r.index >= lo) & (r.index < hi)]
        q = x.quantile(0.01)
        out[s] = {"sr": round(float(x.mean() / x.std() * np.sqrt(365)), 3), "worst4d": round(float(((1 + x).rolling(4).apply(np.prod, raw=True) - 1).min()), 4),
                  "cvar1": round(float(x[x <= q].mean()), 4), "ann": round(float(x.mean() * 365), 4)}
    return out


def main():
    prm = json.load(open("config/strategies.json"))["carry@bn"].get("params") or {}
    p = data.load_panel("bnall", "1d")
    c, fund = p["close"], p["funding"]
    slip = bt.slippage_model(p["volume"], 1)
    run = lambda w: bt.run(w, c, fund, slip, band=default_band()).returns
    w0 = REGISTRY["carry"](p, **prm)
    out = {"params": prm, "plain": stats(run(w0))}
    out["a_cap"] = {str(k): stats(run(alt_cap(w0, k))) for k in (0.02, 0.03, 0.05)}
    out["a_cap_max_abs_w_q99"] = round(float(w0.drop(columns=["BTC"], errors="ignore").abs().stack().quantile(0.99)), 4)
    f = fund.reindex(index=w0.index, columns=w0.columns)
    short = w0 < 0
    mb = short & (f <= 0)
    r7 = c / c.shift(7) - 1
    uni = universe(p, 30).reindex(index=w0.index, columns=w0.columns).fillna(False)
    top = r7.where(uni).rank(axis=1, pct=True) > 0.9
    mc = short & top.reindex(index=w0.index, columns=w0.columns).fillna(False)
    rng = np.random.default_rng(0)
    for tag, m in (("b_fund_flip", mb), ("c_pump", mc)):
        wf = w0.mask(m, 0.0)
        o = {"zeroed_share_of_short_coin_days": round(float(m.sum().sum() / short.sum().sum()), 4), "stats": stats(run(wf)), "placebo": {}}
        for s, (lo, hi) in SAMPLES.items():
            rows = (w0.index >= lo) & (w0.index < hi)
            cand = np.argwhere(short.to_numpy() & rows[:, None])
            k = int((m.to_numpy() & rows[:, None]).sum())
            srs, w4 = [], []
            for _ in range(50):
                pick = cand[rng.choice(len(cand), size=min(k, len(cand)), replace=False)]
                mm = np.zeros(w0.shape, bool)
                mm[pick[:, 0], pick[:, 1]] = True
                st = stats(run(w0.mask(mm, 0.0)))[s]
                srs.append(st["sr"]); w4.append(st["worst4d"])
            o["placebo"][s] = {"k": k, "sr_median": round(float(np.median(srs)), 3), "p_sr_ge": round(float((np.array(srs) >= o["stats"][s]["sr"]).mean()), 2),
                               "worst4d_median": round(float(np.median(w4)), 4), "p_w4_ge": round(float((np.array(w4) >= o["stats"][s]["worst4d"]).mean()), 2)}
        out[tag] = o
        print(tag, json.dumps(o), flush=True)
    json.dump(out, open("research/is3/csq.json", "w"), indent=1)
    print(json.dumps({k: out[k] for k in ("plain", "a_cap", "a_cap_max_abs_w_q99")}, indent=1))


if __name__ == "__main__":
    main()
