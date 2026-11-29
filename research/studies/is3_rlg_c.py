"""RLG c (insilico 11-29): consequence of form b (live trades 4h bars; vol_target on 4h covariance under-states daily portfolio vol).
Per venue, the CURRENT live main mix (scripts.main_scale.mix_returns, no main_scale) on the live bar size (4h) vs the research bar (1d),
SAME dataset/universe: realised DAILY vol, SR, maxDD, mean gross, by year + trailing 365 d -> the main_scale each would imply.
 hl: dataset hl 4h vs hl 1d;  bn: bn100 4h vs bn100 1d, blend_nested@bn leg alone at alloc 1 (bnall is daily only; bn100 has no taker-buy, so no flow).
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_rlg_c hl|bn -> research/is3/rlg_c_<venue>.json"""
import json, sys, resource
import numpy as np, pandas as pd
from kripto import data, paper as P, backtest as bt
from kripto.research import bars_per_day, default_band
from kripto.strategies import _ffill_targets
from scripts.main_scale import scale_from_returns

venue = sys.argv[1]; ds = {"hl": "hl", "bn": "bn100"}[venue]
cfg, risk = P.load_cfg()
live = {n: sc for n, sc in cfg.items() if P.venue_of(sc) == venue and sc.get("status") in ("incubation", "active") and sc.get("alloc", 0) > 0}
if venue == "bn":   # bn100 hourly archives carry no taker-buy volume: flow@bn cannot run on 4h history; blend leg alone (flow: live panel, is3_rlg_c2)
    live = {"blend_nested@bn": {**live["blend_nested@bn"], "alloc": 1.0}}
print(venue, {n: sc["alloc"] for n, sc in live.items()}, flush=True)


def daily(r):
    return (1 + r).resample("1D").prod() - 1


out = {"venue": venue, "dataset": ds, "mix": {n: sc["alloc"] for n, sc in live.items()}}
for iv in ("1d", "4h"):
    panel = data.load_panel(ds, iv)
    w = sum(sc["alloc"] * _ffill_targets(P.strategy_fn(n, sc)(panel, **sc.get("params", {}))).reindex(columns=panel["close"].columns).fillna(0.0)
            for n, sc in live.items())
    slip = bt.slippage_model(panel["volume"], bars_per_day(panel["close"].index))
    res = bt.run(w, panel["close"], panel.get("funding"), slip, band=default_band())
    on = (w.abs().sum(axis=1) > 0).cummax()
    r = daily(res.returns[on.reindex(res.returns.index).fillna(False)])
    g = res.gross.resample("1D").mean().reindex(r.index)
    eq = (1 + r).cumprod()
    yrs = {}
    for y, ry in r.groupby(r.index.year):
        if len(ry) < 60: continue
        e = (1 + ry).cumprod()
        yrs[int(y)] = {"vol": round(float(ry.std() * np.sqrt(365)), 3), "SR": round(float(ry.mean() / ry.std() * np.sqrt(365)), 2),
                       "mdd": round(float((e / e.cummax() - 1).min()), 3), "gross": round(float(g.loc[ry.index].mean()), 2)}
    s, v365 = scale_from_returns(r)
    out[iv] = {"vol": round(float(r.std() * np.sqrt(365)), 3), "SR": round(float(r.mean() / r.std() * np.sqrt(365)), 2),
               "mdd": round(float((eq / eq.cummax() - 1).min()), 3), "gross": round(float(g.mean()), 2), "vol_365": round(v365, 3), "implied_scale": round(s, 3),
               "years": yrs, "start": str(r.index[0].date()), "end": str(r.index[-1].date()), "rss_gb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 2)}
    out[f"r_{iv}"] = r
    print(iv, json.dumps(out[iv]), flush=True)
    del panel, w, res
r1, r4 = out.pop("r_1d"), out.pop("r_4h")
j = pd.concat([r1, r4], axis=1, keys=["d", "h"]).dropna()
out["common"] = {"n": len(j), "corr": round(float(j.corr().iloc[0, 1]), 3), "vol_ratio_4h_over_1d": round(float(j["h"].std() / j["d"].std()), 3),
                 "SR_1d": round(float(j["d"].mean() / j["d"].std() * np.sqrt(365)), 2), "SR_4h": round(float(j["h"].mean() / j["h"].std() * np.sqrt(365)), 2)}
print("common", out["common"])
json.dump(out, open(f"research/is3/rlg_c_{venue}.json", "w"), indent=1)
