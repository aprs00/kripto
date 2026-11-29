"""LDD c (insilico 11-29): the research replica on the live days. bnall 1d (now to 11-28), composition by date as live (OLD 11-12..11-25: flow, xsmom, blend 1/3; NOW 11-26+: flow, blend_nested 1/2),
x main_scale 1.156 from 11-26 (AL2b went live then; 1.0 before). bt return at label d = move over day d (close d-1 -> close d) = live day d (first mark d -> d+1). Corr, cum, per-day gap,
and the replica's own share of the loss on the three worst live days.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_ldd_c -> research/is3/ldd_c.json"""
import json
import numpy as np, pandas as pd
from kripto import backtest as bt, data
from kripto.research import default_band
from kripto.strategies import REGISTRY, _ffill_targets

cfg = json.load(open("config/strategies.json"))
p = data.load_panel("bnall", "1d"); cols = p["close"].columns
W = lambda fn, prm: _ffill_targets(REGISTRY[fn](p, **prm)).reindex(columns=cols).fillna(0.0)
flow, bln, xs, blo = W("flow", cfg["flow@bn"]["params"]), W("blend", cfg["blend_nested@bn"]["params"]), W("xsmom", cfg["xsmom@bn"]["params"]), W("blend", {})
slip = bt.slippage_model(p["volume"], 1)
old = (flow + xs + blo) / 3; now = 0.5 * flow + 0.5 * bln
cut = pd.Timestamp("2026-11-26", tz="UTC")
w = old.where(np.broadcast_to((old.index < cut)[:, None], old.shape), now * 1.156)
r = bt.run(w, p["close"], p.get("funding"), slip, band=default_band()).returns
live = pd.Series(json.load(open("research/is3/ldd_b.json"))["rows"]).apply(lambda d: d["main_bn"] / 100)
live.index = pd.to_datetime(live.index).tz_localize("UTC")
J = pd.DataFrame({"live": live, "replica": r.reindex(live.index)}).dropna()
cum = lambda s: round(float(((1 + s).prod() - 1) * 100), 2)
out = {"days": len(J), "from": str(J.index[0].date()), "to": str(J.index[-1].date()), "cum_live": cum(J.live), "cum_replica": cum(J.replica),
       "corr": round(float(J.live.corr(J.replica)), 3), "gap_sd_bp": round(float((J.live - J.replica).std() * 1e4), 1),
       "worst3": {str(d.date()): {"live%": round(float(J.live[d] * 100), 2), "replica%": round(float(J.replica[d] * 100), 2)} for d in J.live.nsmallest(3).index},
       "rows": {str(k.date()): [round(float(a) * 100, 2), round(float(b) * 100, 2)] for k, (a, b) in J.iterrows()}}
print(json.dumps(out, indent=0))
json.dump(out, open("research/is3/ldd_c.json", "w"), indent=1)
