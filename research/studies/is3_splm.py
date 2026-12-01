"""InSilico pass 3, SPLM (12-01): the split's two accounts with no rebalancing / monthly 50-50 / back to 50-50 outside 40-60 %.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_splm     # -> research/is3/splm.json
"""
import json

import numpy as np
import pandas as pd

from research.studies import is3_svt as V
from research.studies import is3_stk as K


def path(ra, rb, rule, months=None):
    A = B = 0.5
    tot, share, ntr = [], [], 0
    for i, (a, b) in enumerate(zip(ra, rb)):
        A *= 1 + a; B *= 1 + b
        T = A + B
        if rule == "monthly" and months is not None and months[i]:
            if abs(A / T - .5) > 1e-9:
                ntr += 1
            A = B = T / 2
        elif rule == "band" and not (.4 <= A / T <= .6):
            A = B = T / 2; ntr += 1
        tot.append(T); share.append(A / T)
    return np.array(tot), np.array(share), ntr


def main():
    R, _, _ = V.legs500()
    R = R.dropna(subset=["main", "main_bn"]).fillna({"lad": 0.0})
    hl, bn = R["main"], R["main_bn"] + R["lad"]
    s = V.scale_series(.5 * hl + .5 * bn)
    hs, bs = (hl * s).loc["2023-07-01":"2026-10-31"], (bn * s).loc["2023-07-01":"2026-10-31"]
    first_of_month = np.r_[False, hs.index.month[1:] != hs.index.month[:-1]]
    out = {"history": {}}
    for rule in ("never", "monthly", "band"):
        tot, share, ntr = path(hs.to_numpy(), bs.to_numpy(), rule, first_of_month)
        r = pd.Series(tot, hs.index).pct_change().fillna(tot[0] - 1)
        out["history"][rule] = {**K.st(r), "transfers": ntr, "transfers_per_y": round(ntr / (len(r) / 365), 1),
                                "hl_share_min": round(float(share.min()), 2), "hl_share_max": round(float(share.max()), 2), "hl_share_end": round(float(share[-1]), 2),
                                "confirm": K.st(r.loc["2025-01-01":])}
    # a: drift distribution with no rebalancing (block bootstrap, joint days)
    X = np.column_stack([hs.to_numpy(), bs.to_numpy()]); rng = np.random.default_rng(11); block = 30
    dr = {}
    for m in (6, 12, 24):
        h = m * 30; nb = int(np.ceil(h / block)); sh = []
        kills = {"never": 0, "monthly": 0, "band": 0}; ntrs = {"monthly": [], "band": []}
        for _ in range(2000):
            st = rng.integers(0, len(X) - block, nb)
            p = np.concatenate([X[i:i + block] for i in st])[:h]
            A, B = np.cumprod(1 + p[:, 0]) * .5, np.cumprod(1 + p[:, 1]) * .5
            sh.append(A[-1] / (A[-1] + B[-1]))
            if m == 12:
                fm = np.zeros(h, bool); fm[30::30] = True
                for rule in kills:
                    tot, _, n = path(p[:, 0], p[:, 1], rule, fm)
                    dd = tot / np.maximum.accumulate(np.maximum(tot, 1.0)) - 1
                    kills[rule] += dd.min() <= -.25
                    if rule in ntrs:
                        ntrs[rule].append(n)
        dr[m] = {"hl_share_p5_p50_p95": [round(float(np.quantile(sh, q)), 2) for q in (.05, .5, .95)], "P_outside_40_60": round(float(np.mean([(x < .4) or (x > .6) for x in sh])), 3)}
        if m == 12:
            out["kill_1y_combined"] = {k: round(v / 2000, 3) for k, v in kills.items()}
            out["transfers_1y_median"] = {k: float(np.median(v)) for k, v in ntrs.items()}
    out["drift_no_rebalance"] = dr
    print(json.dumps(out, indent=1))
    json.dump(out, open("research/is3/splm.json", "w"), indent=1)


if __name__ == "__main__":
    main()
