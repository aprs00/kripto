"""CSQ replication (insilico 2026-11-30): the funding-flip exit frozen from CSQ b (zero a held SHORT on day t when funding(t) <= 0), applied
unchanged to carry_trend@bn (shipped params), bnall 1d. Per-year SR, worst 4-d, and the random-mask placebo (same count of short coin-days, 50 draws)."""
import json

import numpy as np

from kripto import backtest as bt, data
from kripto.research import default_band
from kripto.strategies import REGISTRY
from research.studies.is3_csq import SAMPLES, stats

prm = json.load(open("config/strategies.json"))["carry_trend@bn"].get("params") or {}
p = data.load_panel("bnall", "1d")
c, f = p["close"], p["funding"]
slip = bt.slippage_model(p["volume"], 1)
run = lambda w: bt.run(w, c, f, slip, band=default_band()).returns
w0 = REGISTRY["carry_trend"](p, **prm)
fr = f.reindex(index=w0.index, columns=w0.columns)
short = w0 < 0
m = short & (fr <= 0)
r0, rb = run(w0), run(w0.mask(m, 0.0))
sr = lambda x: round(float(x.mean() / x.std() * np.sqrt(365)), 2)
out = {"params": prm, "zeroed_share": round(float(m.sum().sum() / max(short.sum().sum(), 1)), 4), "plain": stats(r0), "fundflip": stats(rb),
       "years": {y: {"plain": sr(r0[r0.index.year == y]), "fundflip": sr(rb[rb.index.year == y])} for y in range(2021, 2027)}, "placebo": {}}
rng = np.random.default_rng(1)
for s, (lo, hi) in SAMPLES.items():
    rows = (w0.index >= lo) & (w0.index < hi)
    cand = np.argwhere(short.to_numpy() & rows[:, None])
    k = int((m.to_numpy() & rows[:, None]).sum())
    srs = []
    for _ in range(50):
        pick = cand[rng.choice(len(cand), size=min(k, len(cand)), replace=False)]
        mm = np.zeros(w0.shape, bool)
        mm[pick[:, 0], pick[:, 1]] = True
        srs.append(stats(run(w0.mask(mm, 0.0)))[s]["sr"])
    out["placebo"][s] = {"k": k, "sr_median": round(float(np.median(srs)), 3), "p_sr_ge": round(float((np.array(srs) >= out["fundflip"][s]["sr"]).mean()), 2)}
json.dump(out, open("research/is3/csq_ct.json", "w"), indent=1)
print(json.dumps(out))
