"""DSF: DSQ events as a filter on the main configs (bnall 1d, new engine). Windows = UTC day after the detected announcement A .. settlement day S
(events from research/is3/dsq_b2.json + dsq_confirm.json, all buckets). a: long / short P&L of each config inside windows, crowded (funding < -10 bp/d at A)
vs uncrowded; b: guard = target 0 in those windows (uncrowded only / all), SR etc. vs unchanged. Both samples already seen: descriptive. NOT registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dsf -> research/is3/dsf_ab.json"""
import json
import numpy as np, pandas as pd
from kripto import backtest as bt, data
from kripto.strategies import REGISTRY

CFG = [("carry_trend", "carry_trend", {}), ("blend_nested@bn", "blend", {"components": {"carry_trend": {}, "carry": {}, "xsmom": {}}}),
       ("flow@bn", "flow", {"lookback": 3, "cap": 0.05})]
sr = lambda r: round(float(r.mean() / r.std() * np.sqrt(365)), 3)
p = data.load_panel("bnall", "1d"); c = p["close"]; cols = c.columns
ret = (c / c.shift(1) - 1).replace([np.inf, -np.inf], np.nan).fillna(0.0); fund = p["funding"].reindex(index=c.index, columns=cols).fillna(0.0)
slip = bt.slippage_model(p["volume"], 1)
ev = []
for f in ("research/is3/dsq_b2.json", "research/is3/dsq_confirm.json"):
    for e in json.load(open(f))["uncrowded"]["events"]:   # only the uncrowded events are stored (the guard's target)
        ev.append({**e, "pre_bp": 0.0})
win = {"uncrowded": pd.DataFrame(False, c.index, cols), "crowded": pd.DataFrame(False, c.index, cols)}
n = {"uncrowded": 0, "crowded": 0}
for e in ev:
    coin = e["sym"].removesuffix("USDT")
    if coin not in cols:
        continue
    S = pd.Timestamp(e["S"]); A = S - pd.Timedelta(hours=e["lead_h"])
    k = "uncrowded" if -10 <= e["pre_bp"] < 5 else "crowded"
    d0, d1 = (A + pd.Timedelta(days=1)).floor("D"), S.floor("D")
    win[k].loc[d0:d1, coin] = True; n[k] += 1
allw = win["uncrowded"] | win["crowded"]
out = {"n_events": n}
for lab, fn, prm in CFG:
    w = REGISTRY[fn](p, **prm)
    o = {}
    base = bt.run(w, c, p["funding"], slip, band=0.01, fee=5e-4)
    wl = base.weights.reindex(columns=cols, fill_value=0.0).fillna(0.0); pnl = wl * ret - wl * fund
    for k, m in win.items():
        for side, sm in (("long", wl > 0), ("short", wl < 0)):
            x = pnl.where(m & sm, 0.0).sum(axis=1)
            o[f"{k}_{side}_pnl%"] = {str(y): round(float(g.sum() * 100), 2) for y, g in x.groupby(x.index.year) if abs(g.sum()) > 1e-6}
    start = base.gross[base.gross > 0].index.min()
    def summ(r):
        r = r.loc[start:]
        return {"sr": sr(r), "ann%": round(float(r.mean() * 365 * 100), 2), "worst_day%": round(float(r.min() * 100), 2), "sr_2025": sr(r.loc["2025"]), "sr_2026": sr(r.loc["2026"])}
    o["unchanged"] = summ(base.returns)
    for gl, m in (("guard_uncrowded", win["uncrowded"]),):
        wg = w.copy()
        mm = m.reindex(index=wg.index, columns=wg.columns, fill_value=False)
        wg = wg.where(~(mm & wg.notna()), 0.0)
        o[gl] = summ(bt.run(wg, c, p["funding"], slip, band=0.01, fee=5e-4).returns)
    out[lab] = o
    print(lab, json.dumps(o), flush=True)
json.dump(out, open("research/is3/dsf_ab.json", "w"), indent=1)
