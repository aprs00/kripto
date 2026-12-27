"""SPBR (insilico 12-27): split disaster bounds as the 2.5 % quantile of the RUNNING MIN of the replica's cum return (health applies a barrier).
  a: running-min vs endpoint q025 at 30/60/90 d, both windows (stored replica data/is3/spdp_replica.parquet, 20-d blocks as SPW/SPDP).
  b: power: P(barrier fires by d90) for the true replica, zero edge (mean removed), SR -1 (mean shifted to -vol/sqrt(365)/day... annual SR -1).
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_spbr a|b   -> research/is3/spbr_a.json / spbr_b.json"""
import json
import sys

import numpy as np
import pandas as pd

H = (30, 60, 90)
WIN = {"edge_2025_26": "2025-01-01", "full_2023H2": "2023-07-01"}


def paths(x, n=20000, L=20, seed=7):
    rng = np.random.default_rng(seed)
    st = rng.integers(0, len(x) - L + 1, (n, 5))
    return np.cumprod(1 + x[(st[:, :, None] + np.arange(L)).reshape(n, -1)[:, :90]], axis=1) - 1


def series(lo):
    s = pd.read_parquet("data/is3/spdp_replica.parquet")["split"]
    return s.loc[lo:"2026-10-31"].to_numpy()


def form_a():
    out = {}
    for nm, lo in WIN.items():
        x = series(lo)
        p = paths(x)
        rm = np.minimum.accumulate(p, axis=1)
        out[nm] = {"n_days": len(x), "ann%": round(float(x.mean() * 365 * 100), 1), "vol%": round(float(x.std() * np.sqrt(365) * 100), 1),
                   **{f"d{h}": {"endpoint_q025%": round(float(np.quantile(p[:, h - 1], .025)) * 100, 1),
                                "runmin_q025%": round(float(np.quantile(rm[:, h - 1], .025)) * 100, 1)} for h in H}}
        # a staircase barrier: bound for days (prev h, h]; joint false alarm of the three runmin bounds together
        b = [out[nm][f"d{h}"]["runmin_q025%"] / 100 for h in H]
        fire = np.zeros(len(p), bool)
        for i, h in enumerate(H):
            a0 = 0 if i == 0 else H[i - 1]
            fire |= p[:, a0:h].min(axis=1) < b[i]
        out[nm]["staircase_false_alarm_90d%"] = round(float(fire.mean()) * 100, 1)
        print(nm, json.dumps(out[nm]), flush=True)
    json.dump(out, open("research/is3/spbr_a.json", "w"), indent=1)


def form_b():
    a = json.load(open("research/is3/spbr_a.json"))
    inforce = [-.083, -.091, -.094]
    out = {}
    for nm, lo in WIN.items():
        x = series(lo)
        prop = [max(a[k][f"d{h}"]["runmin_q025%"] for k in WIN) / 100 for h in H]   # the tighter of the two windows
        sd = x.std()
        arms = {"replica": x, "zero_edge": x - x.mean(), "sr_minus1": x - x.mean() - sd / np.sqrt(365)}
        o = {"proposed_bounds": prop}
        for an, y in arms.items():
            p = paths(y)
            for bn, b in (("in_force", inforce), ("proposed", prop)):
                fire = np.zeros(len(p), bool)
                for i, h in enumerate(H):
                    a0 = 0 if i == 0 else H[i - 1]
                    fire |= p[:, a0:h].min(axis=1) < b[i]
                o[f"{an}_{bn}_fire90%"] = round(float(fire.mean()) * 100, 1)
        out[nm] = o
        print(nm, json.dumps(o), flush=True)
    json.dump(out, open("research/is3/spbr_b.json", "w"), indent=1)


if __name__ == "__main__":
    {"a": form_a, "b": form_b}[sys.argv[1]]()
