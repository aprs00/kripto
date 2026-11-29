"""XSW a/b (insilico 11-29): xsmom / xsmom_k on HL 1d, every_days 3 (as evaluated) vs 7 (weekly tranches) vs 14, and weekly + partial_path lam .33. Descriptive, NOT registered.
Full sample (the panel research uses). Price-only = net - funding + costs. Bar (XSD, written before): keep >= .8 of price P&L and cut cost >= 50 %.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_xsw -> research/is3/xsw_ab.json"""
import json
import numpy as np, pandas as pd
from kripto import data, backtest as bt, metrics as mx
from kripto.strategies import REGISTRY, bars_per_day, partial_path, vol_target

p = data.load_panel("hl", "1d")
c = p["close"]
slip = bt.slippage_model(p["volume"], bars_per_day(c.index))


def stats(w):
    res = bt.run(w, c, p.get("funding"), slip)
    live = res.gross.cumsum() > 0
    r = res.returns[live]; f = res.funding.reindex(r.index); k = res.costs.reindex(r.index)
    po = r - f + k
    yrs = len(r) / 365.0
    return {"sr": round(mx.sharpe(r, 365), 2), "price_only_sr": round(mx.sharpe(po, 365), 2),
            "ann_net%": round(float(r.sum() / yrs * 100), 1), "price_pnl%_yr": round(float(po.sum() / yrs * 100), 1),
            "cost%_yr": round(float(k.sum() / yrs * 100), 1), "funding%_yr": round(float(f.sum() / yrs * 100), 1),
            "turnover_yr": round(float(res.turnover[live].sum() / yrs), 1), "avg_gross": round(float(res.gross[live].mean()), 2),
            "by_year": {int(y): {"net%": round(float(x.sum() * 100), 1), "price%": round(float(po[x.index].sum() * 100), 1),
                                 "cost%": round(float(k[x.index].sum() * 100), 1)} for y, x in r.groupby(r.index.year)},
            "start": str(r.index[0].date()), "end": str(r.index[-1].date())}


out = {}
for name in ("xsmom", "xsmom_k"):
    o = {}
    for ed in (3, 7, 14):
        o[f"ed{ed}"] = stats(REGISTRY[name](p, every_days=ed))
    w7 = REGISTRY[name](p, every_days=7)
    o["ed7_lam.33"] = stats(vol_target(partial_path(w7, 0.33, 1), p, 0.25))
    o["ed7_lam.33_novt"] = stats(partial_path(w7, 0.33, 1))
    base = o["ed3"]
    for key, v in o.items():
        v["keep_price"] = round(v["price_pnl%_yr"] / base["price_pnl%_yr"], 2) if base["price_pnl%_yr"] else None
        v["cost_cut"] = round(1 - v["cost%_yr"] / base["cost%_yr"], 2) if base["cost%_yr"] else None
    out[name] = o
    print(name, {k: (v["sr"], v["price_only_sr"], v["price_pnl%_yr"], v["cost%_yr"], v["turnover_yr"], v["keep_price"], v["cost_cut"]) for k, v in o.items()}, flush=True)
json.dump(out, open("research/is3/xsw_ab.json", "w"), indent=1, default=str)
