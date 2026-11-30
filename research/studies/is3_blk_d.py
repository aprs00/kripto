"""BLK d (insilico 2026-11-30): extreme 60-d betas inside hedge_beta. Share of held alt coin-days with beta < 0 or > 4 and their share of |w x beta|;
then each shipped BN book with strategies.beta_to patched to clip betas to [0, 3] vs raw: realised beta to BTC, SR, worst 4-d per sample (bnall 1d, 5 bp).
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_blk_d -> research/is3/blk_d.json"""
import json

import numpy as np

from kripto import backtest as bt, data, strategies as ST
from kripto.research import default_band
from kripto.strategies import REGISTRY

BOOKS = [("flow@bn", "flow", {"lookback": 3, "cap": 0.05}), ("xsmom@bn", "xsmom", {"lookback": 28, "every_days": 1, "cap": 0.05}),
         ("carry@bn", "carry", {"lookback": 1, "every_days": 7}), ("carry_trend@bn", "carry_trend", {"lookback": 7, "every_days": 3})]
SAMPLES = {"explore": ("2021-01-01", "2024-01-01"), "heldout": ("2024-01-01", "2026-11-01")}
RAW = ST.beta_to


def main():
    p = data.load_panel("bnall", "1d")
    c = p["close"]
    btc = (c["BTC"] / c["BTC"].shift(1) - 1).fillna(0.0)
    cost = bt.slippage_model(p["volume"], 1)
    braw = RAW(p)
    out = {}
    for name, fn, prm in BOOKS:
        o = {}
        for arm in ("raw", "clip03"):
            ST.beta_to = RAW if arm == "raw" else (lambda panel, ref="BTC", days=60: RAW(panel, ref, days).clip(lower=0.0, upper=3.0))
            W = REGISTRY[fn](p, **prm).reindex(index=c.index, columns=c.columns)
            res = bt.run(W, c, p["funding"], cost, band=default_band(), fee=0.0005)
            ST.beta_to = RAW
            e = {}
            for s, (lo, hi) in SAMPLES.items():
                m = (c.index >= lo) & (c.index < hi)
                x, b = res.returns[m], btc[m]
                bb = float(np.cov(x, b)[0, 1] / b.var())
                w4 = ((1 + x).rolling(4).apply(np.prod, raw=True) - 1).min()
                e[s] = {"sr": round(float(x.mean() / x.std() * np.sqrt(365)), 3), "beta": round(bb, 3), "worst4d": round(float(w4), 4)}
                if arm == "raw":
                    h = res.weights[m].drop(columns="BTC")
                    bt_ = braw[m].reindex(columns=h.columns)
                    held = h.ne(0) & h.notna()
                    ext = held & ((bt_ < 0) | (bt_ > 4))
                    wx = (h * bt_.fillna(1.0)).abs()
                    e[s]["extreme_share_coin_days"] = round(float(ext.sum().sum() / held.sum().sum()), 4)
                    e[s]["extreme_share_abs_wbeta"] = round(float(wx[ext].sum().sum() / wx[held].sum().sum()), 4)
            o[arm] = e
        out[name] = o
        print(name, json.dumps(o), flush=True)
    json.dump(out, open("research/is3/blk_d.json", "w"), indent=1)


if __name__ == "__main__":
    main()
