"""CSQP d diagnosis (insilico 2026-11-30): is the negative-funding exit's gain long beta? The exit masks shorts AFTER the BTC beta hedge, so the
book is net long on masked days. Per sample: mean net weight (sum of held weights) plain vs exit, beta of the daily difference (exit - plain) to
BTC's daily return, its alpha t, and the difference SR after removing that beta (carry@bn, carry_trend@bn shipped, bnall 1d, 5 bp).
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_csqp_beta -> research/is3/csqp_beta.json"""
import json

import numpy as np

from kripto import backtest as bt
from kripto.research import default_band
from kripto.strategies import REGISTRY
from research.studies import is3_sqt as S


def main():
    cfg = json.load(open("config/strategies.json"))
    p, c, fund = S.load()
    cost = bt.slippage_model(p["volume"], 1)
    btc = (c["BTC"] / c["BTC"].shift(1) - 1).fillna(0.0)
    out = {}
    for name in ("carry@bn", "carry_trend@bn"):
        fn, prm = REGISTRY[name.split("@")[0]], cfg[name]["params"]
        res = {ex: bt.run(fn(p, **prm, short_exit_fund=ex), c, p["funding"], cost, band=default_band(), fee=S.FEE) for ex in (False, True)}
        o = {}
        for s, (lo, hi) in S.SAMPLES.items():
            m = (c.index >= lo) & (c.index < hi)
            d = (res[True].returns - res[False].returns)[m]
            b = btc[m]
            beta = float(np.cov(d, b)[0, 1] / b.var())
            resid = d - beta * b
            se = resid.std() / np.sqrt(len(resid))
            o[s] = {"net_w_plain": round(float(res[False].weights[m].sum(axis=1).mean()), 3), "net_w_exit": round(float(res[True].weights[m].sum(axis=1).mean()), 3),
                    "diff_mean_bp_d": round(float(d.mean() * 1e4), 2), "diff_beta_btc": round(beta, 4),
                    "beta_part_bp_d": round(float(beta * b.mean() * 1e4), 2), "alpha_bp_d": round(float(resid.mean() * 1e4), 2), "alpha_t": round(float(resid.mean() / se), 2),
                    "diff_on_btc_down5_days_bp": round(float(d[b < -0.05].mean() * 1e4), 1), "n_btc_down5": int((b < -0.05).sum())}
        out[name] = o
        print(name, json.dumps(o), flush=True)
    json.dump(out, open("research/is3/csqp_beta.json", "w"), indent=1)


if __name__ == "__main__":
    main()
