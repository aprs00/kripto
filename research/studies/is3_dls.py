"""DLS b: what settling delisted coins changes for the main books' own configs (old rule = hold forever, new = settle at last price).
Descriptive, NOT registered. PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dls -> research/is3/dls_b.json"""
import json, resource
import numpy as np, pandas as pd
from kripto import backtest as bt, data
from kripto.strategies import REGISTRY
from kripto.research import bars_per_day

CFG = {"bnall": [("carry_trend", "carry_trend", {}), ("blend_nested@bn", "blend", {"components": {"carry_trend": {}, "carry": {}, "xsmom": {}}}),
                 ("flow@bn", "flow", {"lookback": 3, "cap": 0.05})],
       "hl": [("blend_nested (HL main)", "blend", {"components": {"listing_short": {}, "lowvol": {}, "tsmom": {}}, "slow_lam": 0.33})]}
FEE = {"bnall": 5e-4, "hl": 4.5e-4}
sr = lambda r: round(float(r.mean() / r.std() * np.sqrt(365)), 3) if r.std() > 0 else None
out = {}
for ds, cfgs in CFG.items():
    p = data.load_panel(ds, "1d"); c = p["close"]
    slip = bt.slippage_model(p["volume"], bars_per_day(c.index))
    lastv = c.apply(lambda s: s.last_valid_index())
    for lab, fn, prm in cfgs:
        w = REGISTRY[fn](p, **prm)
        o = {}
        for rule in (False, True):
            res = bt.run(w, c, p["funding"], slip, band=0.01, fee=FEE[ds], settle_delisted=rule)
            r = res.returns; r = r[r.index >= res.gross[res.gross > 0].index.min()]
            dead = res.weights.abs().where(c.isna() & (c.index.to_numpy()[:, None] > lastv.to_numpy()[None, :]), 0.0).sum(axis=1)
            o["new" if rule else "old"] = {"sr_full": sr(r), "sr_2024_26": sr(r.loc["2024":]), "sr_2026": sr(r.loc["2026":]),
                                         "ret_ann%": round(float(r.mean() * 365 * 100), 2), "gross_mean": round(float(res.gross.loc[r.index].mean()), 3),
                                         "dead_gross_by_year": {int(k): round(float(v), 3) for k, v in dead.groupby(dead.index.year).mean().items()},
                                         "costs_ann%": round(float(res.costs.loc[r.index].mean() * 365 * 100), 2)}
        out[f"{ds}:{lab}"] = o
        print(ds, lab, json.dumps(o), flush=True)
    del p, c, slip
out["max_rss_gb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 2)
json.dump(out, open("research/is3/dls_b.json", "w"), indent=1)
print(out["max_rss_gb"])
