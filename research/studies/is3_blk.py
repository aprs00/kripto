"""BLK (insilico 2026-11-30): beta-leak audit of the shipped books. Per book: realised beta of daily net returns to BTC (OLS) per sample, beta part of the
mean, SR of beta-removed returns; ex-ante beta of the final targets (W ffilled, x beta_to(60 d), NaN beta -> 1 as hedge_beta does) and of the held weights;
for capped books the same without the cap (cap is the last transform). bnall 1d 5 bp (explore 2021-23 / held-out 2024-26-10); hl 1d 4.5 bp by year.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_blk -> research/is3/blk_ab.json"""
import json

import numpy as np
import pandas as pd

from kripto import backtest as bt, data, strategies as ST
from kripto.research import default_band
from kripto.strategies import REGISTRY

BOOKS = {
    "bnall": [("flow@bn", "flow", {"lookback": 3, "cap": 0.05}), ("flow@bn_nocap", "flow", {"lookback": 3}),
              ("xsmom@bn", "xsmom", {"lookback": 28, "every_days": 1, "cap": 0.05}), ("xsmom@bn_nocap", "xsmom", {"lookback": 28, "every_days": 1}),
              ("carry@bn", "carry", {"lookback": 1, "every_days": 7}), ("carry_trend@bn", "carry_trend", {"lookback": 7, "every_days": 3}),
              ("blend@bn", "blend", {"components": {"carry_trend": {}, "carry": {}, "xsmom": {}}}), ("blend_nested_top3@bn", "blend_nested", {"top": 3})],
    "hl": [("blend_nested(HL main)", "blend", {"components": {"listing_short": {}, "lowvol": {}, "tsmom": {}}, "slow_lam": 0.33}),
           ("listing_short", "listing_short", {"skip_days": 1, "hold_days": 60, "min_dv": 1000000}), ("lowvol", "lowvol", {}),
           ("tsmom (directional)", "tsmom", {"lookbacks": [7, 14, 28, 56], "every_days": 1, "top_n": 12, "target_vol": 0.3})],
}
FEE = {"bnall": 0.0005, "hl": 0.00045}


def samples(ds, idx):
    if ds == "bnall":
        return {"explore": ("2021-01-01", "2024-01-01"), "heldout": ("2024-01-01", "2026-11-01")}
    return {str(y): (f"{y}-01-01", f"{y + 1}-01-01") for y in range(2023, 2027)}


def exante(w: pd.DataFrame, beta: pd.DataFrame) -> pd.Series:
    return (w.fillna(0.0) * beta.reindex_like(w).fillna(1.0)).sum(axis=1)


def main():
    out = {}
    for ds, books in BOOKS.items():
        p = data.load_panel(ds, "1d")
        c = p["close"]
        btc = (c["BTC"] / c["BTC"].shift(1) - 1).fillna(0.0)
        beta = ST.beta_to(p)
        cost = bt.slippage_model(p["volume"], 1)
        rets = {}
        for name, fn, prm in books:
            W = REGISTRY[fn](p, **prm).reindex(index=c.index, columns=c.columns)
            res = bt.run(W, c, p["funding"], cost, band=default_band(), fee=FEE[ds])
            r = res.returns
            rets[name] = r
            ea_t, ea_h = exante(W.ffill(), beta), exante(res.weights, beta)
            o = {}
            for s, (lo, hi) in samples(ds, c.index).items():
                m = (c.index >= lo) & (c.index < hi)
                x, b = r[m], btc[m]
                if x.std() == 0:
                    continue
                bb = float(np.cov(x, b)[0, 1] / b.var())
                xr = x - bb * b
                o[s] = {"sr": round(float(x.mean() / x.std() * np.sqrt(365)), 2), "beta": round(bb, 3),
                        "beta_part_of_mean": round(float(bb * b.mean() / x.mean()), 2) if x.mean() != 0 else None,
                        "sr_beta_removed": round(float(xr.mean() / xr.std() * np.sqrt(365)), 2),
                        "net_w": round(float(res.weights[m].sum(axis=1).mean()), 3),
                        "exante_beta_target_mean": round(float(ea_t[m].mean()), 3), "exante_beta_target_absmean": round(float(ea_t[m].abs().mean()), 3),
                        "exante_beta_held_mean": round(float(ea_h[m].mean()), 3)}
            out[f"{ds}:{name}"] = o
            print(ds, name, json.dumps(o), flush=True)
        if ds == "bnall":
            scale = json.load(open("config/risk.json"))["main_scale"]["main_bn"]
            # mix of the two legs' returns is not the mix book; rebuild the book from weights
            wf = REGISTRY["flow"](p, lookback=3, cap=0.05).reindex(index=c.index, columns=c.columns).ffill().fillna(0.0)
            wb = REGISTRY["blend_nested"](p, top=3).reindex(index=c.index, columns=c.columns).ffill().fillna(0.0)
            W = (wf * 0.5 + wb * 0.5) * scale
            res = bt.run(W, c, p["funding"], cost, band=default_band(), fee=FEE[ds])
            r, o = res.returns, {}
            for s, (lo, hi) in samples(ds, c.index).items():
                m = (c.index >= lo) & (c.index < hi)
                x, b = r[m], btc[m]
                bb = float(np.cov(x, b)[0, 1] / b.var())
                xr = x - bb * b
                o[s] = {"sr": round(float(x.mean() / x.std() * np.sqrt(365)), 2), "beta": round(bb, 3), "beta_part_of_mean": round(float(bb * b.mean() / x.mean()), 2),
                        "sr_beta_removed": round(float(xr.mean() / xr.std() * np.sqrt(365)), 2), "net_w": round(float(res.weights[m].sum(axis=1).mean()), 3),
                        "exante_beta_held_mean": round(float(exante(res.weights, beta)[m].mean()), 3)}
            out["bnall:main_bn_mix"] = o
            print("main_bn_mix", json.dumps(o), flush=True)
        del p
    json.dump(out, open("research/is3/blk_ab.json", "w"), indent=1)


if __name__ == "__main__":
    main()
