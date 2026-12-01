"""DQWS (insilico 12-01): DSR precheck of the delist_short6 step-entry spec. Daily book return = sum over events filled that UTC day of size x h6_pnl
(research/is3/dqv2.json = scripts.delist_ledger.score_event_step on the 77 exact notices; .311 seasoned / .1555 young; uncrowded at the step). The 6-h hold closes the
same day or the next; booked on the fill day (SR over days is barely affected; stated). Samples: clean 2025-01-01..2026-11-30, all 2024-01-01..2026-11-30.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dqws -> research/is3/dqws.json"""
import json
import numpy as np, pandas as pd
from kripto import metrics as mx

young = {r["sym"]: r["pop"] == "young" for r in json.load(open("research/is3/dqn.json"))["rows"]}
# (fill day, size, net 6-h P&L per unit, cost per side): x2 costs = another 2 x cost per unit at the event's size
E = [(pd.Timestamp(x["fill"]).normalize(), .1555 if young[x["sym"]] else .311, x["step"]["h6_pnl"], x["step"]["step_cost"])
     for x in json.load(open("research/is3/dqv2.json"))["rows"] if x["step"].get("step_traded") and x["step"].get("h6_pnl") is not None]
out = {"events": len(E)}
for nm, a, b in (("clean_2025_26", "2025-01-01", "2026-11-30"), ("all_2024_26", "2024-01-01", "2026-11-30")):
    days = pd.date_range(a, b, freq="D", tz="UTC")
    for cm in (1, 2):
        r = pd.Series(0.0, days)
        for d, f, p, c in E:
            if d in r.index:
                r[d] += f * (p - (cm - 1) * 2 * c)
        k = f"{nm}_x{cm}"
        out[k] = {"days": len(r), "event_days": int((r != 0).sum()), "ann_ret%": round(r.mean() * 365 * 100, 1), "ann_vol%": round(r.std() * np.sqrt(365) * 100, 1),
                  "SR": round(mx.sharpe(r, 365), 2), "mdd%": round(mx.max_drawdown(r) * 100, 1), "skew": round(float(r.skew()), 2), "kurt": round(float(r.kurt()), 1),
                  "PSR0": round(mx.psr(r), 3), "DSR_N97": round(mx.dsr(r, 97), 3), "DSR_N250": round(mx.dsr(r, 250), 3)}
json.dump(out, open("research/is3/dqws.json", "w"), indent=1)
print(json.dumps(out, indent=1))
