"""DLA6 b (insilico 2027-01-01): InSilico T3 'spring strength' on the ladder's own fills, EXPLORE ONLY (2021-24; 2025-26 not opened).
Late k30 top-20 fills (is3_e2risk.fills + e2_paths, cap 5/min, 5 slots, 60-min timer). spring = close at minute 3 / entry - 1, in units of the bid depth.
Rest-of-hour = (1 + h60) / (1 + cl3) - 1 (what an exit at minute 3 gives up). Terciles and quintiles of spring; mean, median, n, t.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dla6 -> research/is3/dla6_b.json"""
import json

import numpy as np
import pandas as pd

from research.studies import is3_e2risk as RK
from research.studies import ladv as LV


def main():
    t = RK.fills().reset_index(names="fid")
    P = pd.read_parquet(RK.OUT / "e2_paths.parquet")
    t = t[t.fid.isin(P.fid.unique())]
    f = LV.keep(t, 60)
    f = f[f.time < pd.Timestamp("2025-01-01", tz="UTC")].reset_index(drop=True)
    cl = P[P.fid.isin(f.fid)].pivot(index="fid", columns="m", values="cl").loc[f.fid]
    c3 = cl[3].to_numpy()
    spring = c3 / f.depth.to_numpy()
    rest = (1 + f.h60.to_numpy()) / (1 + c3) - 1
    out = {"n": len(f), "corr_spring_rest": round(float(pd.Series(spring).corr(pd.Series(rest), method="spearman")), 3)}
    for q in (3, 5):
        b = pd.qcut(spring, q, labels=False)
        out[f"q{q}"] = [{"spring_med": round(float(np.median(spring[b == i])), 3), "n": int((b == i).sum()), "rest_mean_bp": round(float(rest[b == i].mean()) * 1e4, 1),
                         "rest_median_bp": round(float(np.median(rest[b == i])) * 1e4, 1),
                         "t": round(float(rest[b == i].mean() / rest[b == i].std() * (b == i).sum() ** .5), 2)} for i in range(q)]
    print(json.dumps(out, indent=1))
    json.dump(out, open("research/is3/dla6_b.json", "w"), indent=1)


if __name__ == "__main__":
    main()
