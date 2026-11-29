"""CVX a (insilico 11-29): E1H's frozen lshock (z 8 / 6, m 5, e 1, long, taker, hold 60) on HL 1-min: real trades' mean gross vs the same rule on 10 sign-flip surrogates
(is3_lib.surrogate): the null for a judge on simple returns. PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_cvx -> research/is3/cvx_a.json"""
import json
import numpy as np, pandas as pd
from kripto import events as E
from research.studies import is3_lib as L
from research.studies.is3_e1h import hl_minute_panel

p = hl_minute_panel()
out = {}
for z in (8.0, 6.0):
    run = lambda q: E.lshock(q, z=z, m=5.0, e=1.0, side="long", entry="taker", size=0.5, max_open=2, hold=60).trades
    t = run(p)
    real = {"n": int(len(t)) if t is not None else 0, "gross_bp": round(float(t.gross.mean() * 1e4), 1) if t is not None and len(t) else None}
    nulls = []
    for s in range(10):
        ts = run(L.surrogate(p, s))
        if ts is not None and len(ts):
            nulls.append((len(ts), float(ts.gross.mean() * 1e4)))
    a = np.array([x[1] for x in nulls]); n = np.array([x[0] for x in nulls])
    out[f"z{z:g}"] = {"real": real, "null_n_mean": round(float(n.mean()), 1) if len(n) else 0, "null_gross_bp_mean": round(float(a.mean()), 1) if len(a) else None,
                      "null_gross_bp_sd": round(float(a.std(ddof=1)), 1) if len(a) > 1 else None, "surrogates_with_trades": int(len(a))}
    print(z, json.dumps(out[f"z{z:g}"]), flush=True)
json.dump(out, open("research/is3/cvx_a.json", "w"), indent=1)
