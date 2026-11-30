"""Forward scorer for the frozen HL event rules registered 2026-11-30 (retro step; FWE). Code paths are the explore ones, unchanged:
  V1E_thin_fade_h180     research/studies/is3_v1e.py build()  -> |z| > 2 hour, rel depth < 0, fade 180 min      (explore n 85, +37.66 bp)
  L2_tail_heavy_fade_5m  research/studies/is3_l2liq.py events() -> z <= -5, liq share >= 1.0, long 5 min         (explore n 40, +21.29 bp)
Only events at/after FROM (default 2026-12-01) and before the last complete day count. --known reproduces the explore numbers exactly.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_fwd_events [--known] -> research/is3/fwd_events.json"""
import json, sys
import numpy as np, pandas as pd
from research.studies import is3_lib as L

KNOWN = "--known" in sys.argv
FROM = "2026-11-13" if KNOWN else "2026-12-01"
END = "2026-11-30" if KNOWN else str(pd.Timestamp.now("UTC").date())
k = ["time", "coin", "side"]


def v1e():
    from research.studies import is3_v1e as V
    X = V.build(end=END)
    X["z_prev"] = X.r_prev60 / X.vol24
    e = X[(X.z_prev.abs() > 2) & X.r180.notna() & (X.rel_depth10 < 0) & (X.time >= pd.Timestamp(FROM, tz="UTC"))].copy()
    e["side"] = -np.sign(e.r_prev60)
    return e[k].assign(gross=e.side * e.r180)


def l2():
    from research.studies import is3_l2liq as Q
    Q.START = "2026-11-17" if KNOWN else str((pd.Timestamp(FROM) - pd.Timedelta(days=2)).date())
    Q.END = END
    E = Q.events(*Q.load())
    E = E[(E.z <= -5) & (E.liq_share >= 1.0) & (E.time >= pd.Timestamp(FROM, tz="UTC"))]
    return E[k].assign(gross=E.g5)


def main():
    out = {"from": FROM, "end_excl": END, "known_answer_mode": KNOWN}
    for name, fn, verdict_n in (("V1E_thin_fade_h180", v1e, 400), ("L2_tail_heavy_fade_5m", l2, 300)):
        e = fn()
        if len(e) < 3:
            out[name] = {"n": int(len(e)), "note": "too few events"}
        else:
            s = L.stats(e, reps=1000)
            out[name] = {kk: s[kk] for kk in ("n", "days", "mean_bp", "median_bp", "p", "mde80_bp", "mean_ex_top3_bp")}
        out[name]["verdict_at_n"] = verdict_n
        print(name, json.dumps(out[name]), flush=True)
    if not KNOWN:
        json.dump(out, open("research/is3/fwd_events.json", "w"), indent=1, default=float)
    return out


if __name__ == "__main__":
    main()
