"""LSQ (insilico 2027-01-01): ladder STRICT QUOTING. Prereg = this docstring, committed before the first run.

Mechanism: the ladder's size is set by E2d: n_allowed x W x s x 1.5 <= .25 (W = -55.8 %, 10-10-2025). Live allows 9 open (5 slots, but every resting bid hit in a
minute fills, capped 5/min), so s = .033 while the book usually holds 1-2. If bids rest only on the top (m - open) ranked coins that are not held, no more than m
fills can ever be open (resting orders that do not exist cannot fill), so s = .033 x 9/m at the SAME bound. Cost: fills on ranks the rule does not quote.
Who pays: the same forced sellers; the change trades breadth for size. How it could fail: the quoted top ranks (most liquid) earn less per fill (LCON: old
liquid coins +60-80 bp/fill vs the young windfall), so fewer, bigger fills may not pay.

Data: late k30 top-20 fills (is3_e2risk.fills, band-filtered) with 1-min lows/closes from e2_paths (0..61 min), net = h60 - COST - slip (as LADV F4 base).
Base = live rule: <= 5 new fills a minute in rank order, 5 slots (RK.kept), size .033. Arms m = 3, 4, 5, 6: at each fill minute, open = fills with exit > now;
quoted = the first (m - open) ranks of 1..20 not held; a fill is kept if its rank is quoted; size .033 x 9/m.
Samples: 2021-24 and 2025-26 (both SEEN by earlier ladder work: a pass earns a forward paper book, never main money).
PASS (per arm) if in BOTH samples: ann% >= 1.15 x base, SR >= base - .05, and worst open minute (% of equity, all open fills' 1-min lows) not deeper than base;
plus single fill: -82.5 % x s >= -8 %. If several pass, the smallest m that passes is reported as the candidate (the least breadth lost is not the point; the bound is).
Form d (added after a failed, 01-01): quote the LOWEST (m - open) free ranks instead (m 5, 6), same size and PASS rule: `... is3_lsq d` -> research/is3/lsq_d.json
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_lsq -> research/is3/lsq_a.json
"""
import json
import sys

import numpy as np
import pandas as pd

from research.studies import is3_e2risk as RK
from research.studies import ladv as LV

BASE, ARMS = .033, (3, 4, 5, 6)


def strict(t, m, low=False):
    """t sorted by time, rank. Kept rows under quoting only the top (m - open) non-held ranks."""
    open_, keep = [], []                     # (exit time, rank)
    for tm, g in t.groupby("time", sort=True):
        open_ = [x for x in open_ if x[0] > tm]
        free = m - len(open_)
        if free <= 0:
            continue
        held = {r for _, r in open_}
        quoted = [r for r in (range(20, 0, -1) if low else range(1, 21)) if r not in held][:free]
        k = g[g["rank"].isin(quoted)].drop_duplicates("rank")
        if len(k):
            keep.append(k)
            open_ += [(tm + pd.Timedelta(minutes=60), r) for r in k["rank"]]
    return pd.concat(keep)


def worst(f, lo, size):
    m = np.arange(61)
    tm = f.time.dt.tz_localize(None).to_numpy()
    T = (tm[:, None] + m[None, :] * np.timedelta64(1, "m")).ravel()
    s = pd.Series(lo.loc[f.fid].to_numpy()[:, :61].ravel()).groupby(T).agg(["sum", "count"])
    return float(s["sum"].min()) * size, int(s["count"].max())


def main():
    t = RK.fills().reset_index(names="fid")
    P = pd.read_parquet(RK.OUT / "e2_paths.parquet")
    t = t[t.fid.isin(P.fid.unique())].sort_values(["time", "rank", "coin"]).reset_index(drop=True)
    lo = P[P.fid.isin(t.fid)].pivot(index="fid", columns="m", values="lo")
    net = lambda f: (f.h60 - RK.COST - f.slip).to_numpy()
    out = {}
    b = LV.keep(t, 60)
    w, n = worst(b, lo, BASE)
    out["base"] = {**LV.row(LV.daily(b.time, net(b)) * BASE, w, len(b)), "size": BASE, "n_max_open": n, "mean_bp": round(float(net(b).mean()) * 1e4, 1)}
    low = sys.argv[1:] == ["d"]
    for m in ((5, 6) if low else ARMS):
        s = BASE * 9 / m
        f = strict(t, m, low)
        w, n = worst(f, lo, s)
        r = {**LV.row(LV.daily(f.time, net(f)) * s, w, len(f)), "size": round(s, 4), "n_max_open": n, "mean_bp": round(float(net(f).mean()) * 1e4, 1),
             "single_fill_worst%": round(-82.5 * s, 1)}
        bb = out["base"]
        r["PASS"] = bool(all(r[k]["ann%"] >= 1.15 * bb[k]["ann%"] and r[k]["SR"] >= bb[k]["SR"] - .05 for k in LV.SMP)
                         and r["worst_open_minute%"] >= bb["worst_open_minute%"] - 1e-9 and r["single_fill_worst%"] >= -8)
        out[f"m{m}"] = r
    for k, r in out.items():
        print(f"{k:5s}", " | ".join(f"{s} {r[s]['ann%']:5.1f}%/y SR {r[s]['SR']:5.2f} dd {r[s]['mdd%']:5.1f}" for s in LV.SMP),
              f"| worst {r['worst_open_minute%']:6.1f} n_max {r['n_max_open']} | fills {r['fills']} mean {r['mean_bp']} | size {r['size']}", r.get("PASS", ""), r["by_year%"])
    json.dump(out, open(f"research/is3/lsq_{'d' if low else 'a'}.json", "w"), indent=1)


if __name__ == "__main__":
    main()
