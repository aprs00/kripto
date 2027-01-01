"""LTPR a+b (insilico 2027-01-01): ladder_target@bn's expectation under the live slot rule (slots freed at the ask, kripto/ladder.py 2b).
Same fills/cost model as LADV F4 (late k30, top-20, cap 5/min rank order, 5 slots; tp fill = .5 x depth - 4 bp maker, else timer h60 - COST - slip).
Models: base (timer, no tp), F4 (tp, slots held to 60 min = LADV), refill (tp, slots freed at the ask = live). Descriptive, history seen.
b: the live stop 'mean net/fill < -142 bp at 40 fills': false-stop rate = share of 40-fill blocks (bootstrap of the refill model's fills, 20k draws,
and the chronological non-overlapping 40-fill blocks) with mean < -142 bp.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_ltpr -> research/is3/ltpr_a.json"""
import json

import numpy as np
import pandas as pd

from research.studies import is3_e2risk as RK
from research.studies import is3_ltp2 as T2
from research.studies import ladv as LV

SIZE = .033


def main():
    t = RK.fills().reset_index(names="fid")
    P = pd.read_parquet(RK.OUT / "e2_paths.parquet")
    t = t[t.fid.isin(P.fid.unique())]
    t = t.sort_values(["time", "rank", "coin"]).groupby("time", sort=True, group_keys=False).head(5).reset_index(drop=True)
    cl = P[P.fid.isin(t.fid)].pivot(index="fid", columns="m", values="cl").loc[t.fid]
    assert float(np.nanmax(np.abs(cl[61].to_numpy() - t.h60.to_numpy()))) < 1e-9
    timer = (t.h60 - RK.COST - t.slip).to_numpy()
    ask = .5 * t.depth.to_numpy()
    hit = cl.to_numpy()[:, 1:61] > ((1 + ask) * 1.0003 - 1)[:, None]
    anyh = hit.any(1)
    tpm = np.where(anyh, hit.argmax(1) + 1, 60)
    tpr = np.where(anyh, ask - 4e-4, timer)
    out = {}
    for name, rel, ret in (("base", np.full(len(t), 60), timer), ("F4_timer_slots", np.full(len(t), 60), tpr), ("refill_live", tpm, tpr)):
        f = T2.kept_var(t, pd.Series(rel, index=t.index))
        r = ret[f.index]
        d = LV.daily(f.time, r) * SIZE
        row = LV.row(d, 0.0, len(f))
        row.pop("worst_open_minute%")
        row.update({"mean_bp": round(float(r.mean()) * 1e4, 1), "median_bp": round(float(np.median(r)) * 1e4, 1),
                    "hit_share": round(float(anyh[f.index].mean()), 3) if name != "base" else None,
                    "mean_bp_by_sample": {s: round(float(r[(f.time >= a) & (f.time <= b + " 23:59")].mean()) * 1e4, 1) for s, (a, b) in LV.SMP.items()}})
        if name == "refill_live":
            rng = np.random.default_rng(7)
            bs = rng.choice(r, size=(20000, 40)).mean(1)
            blocks = r[: len(r) // 40 * 40].reshape(-1, 40).mean(1)
            row["stop"] = {"false_stop_bootstrap": round(float((bs < -.0142).mean()), 4), "p1_40fill_mean_bp": round(float(np.quantile(bs, .01)) * 1e4, 1),
                           "chrono_blocks": int(len(blocks)), "chrono_blocks_below": int((blocks < -.0142).sum()),
                           "worst_chrono_block_bp": round(float(blocks.min()) * 1e4, 1),
                           "hit_share_p05_p95_40": [round(float(q), 3) for q in np.quantile(rng.choice(anyh[f.index], size=(20000, 40)).mean(1), [.05, .95])]}
        out[name] = row
        print(name, json.dumps(row))
    json.dump(out, open("research/is3/ltpr_a.json", "w"), indent=1)


if __name__ == "__main__":
    main()
