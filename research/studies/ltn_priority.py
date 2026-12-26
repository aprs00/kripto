"""LTNP (research 2026-12-26): surge-first priority of same-minute ladder fills. Prereg research/is3/ltn_prereg.json (committed 8bc6b9b before confirm).
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.ltn_priority explore|confirm  -> research/is3/ltnp_<sample>.json
"""
import json
import sys

import numpy as np
import pandas as pd

from kripto import metrics as mx
from research.studies import is3_e2risk as RK, is3_lt40 as L4, ltn

SCH = np.array([.054, .054] + [.027] * 7)          # LFL form C (live since 12-22)


def kept(t, key):
    """lfl.kept_idx with a sort key: <= 5 open slots, <= 5 new per minute, idx = open at entry + place in the minute."""
    until, keep = [], []
    for tm, g in t.groupby("time", sort=True):
        until = [x for x in until if x > tm]
        if len(until) < 5:
            g = g.sort_values(key).head(5).copy()
            g["idx"] = len(until) + np.arange(1, len(g) + 1)
            keep.append(g)
            until += [tm + pd.Timedelta(minutes=60)] * len(g)
    return pd.concat(keep).reset_index(drop=True)


def daily(k, lo, hi):
    k = k[k.idx <= 9]
    r = k.net.to_numpy() * SCH[k.idx.to_numpy() - 1]
    d = pd.Series(r, index=k.time.dt.floor("D")).groupby(level=0).sum()
    return d.reindex(pd.date_range(lo, hi, freq="D", tz="UTC"), fill_value=0.0)


def main(sample):
    lo, hi = ltn.SMP[sample]
    out = {"sample": sample}
    for nm, t in (("top20", RK.fills()), ("top40", pd.concat([RK.fills(), L4.lt40_fills()]))):
        t = t[(t.time >= lo) & (t.time <= hi + " 23:59")].sort_values(["time", "coin"]).reset_index(drop=True)
        t = ltn.features(t)
        t["cold"] = ~(t.surge > 2)
        hot = ~t.cold
        a, b = daily(kept(t, ["rank"]), lo, hi), daily(kept(t, ["cold", "rank"]), lo, hi)
        dd = b - a
        nz = dd[dd.abs() > 1e-12]
        dm, dt = ltn.diff_t(t.net, hot, t.day)
        out[nm] = {"fills": len(t), "hot": int(hot.sum()), "hot_mean_bp": round(float(t.net[hot].mean() * 1e4), 1),
                   "rest_mean_bp": round(float(t.net[~hot].mean() * 1e4), 1), "hot_minus_rest_day_t": round(dt, 2),
                   "rank_first": {"ann%": round(float(a.mean() * 365 * 100), 2), "SR": round(mx.sharpe(a, 365), 2), "worst_day%": round(float(a.min() * 100), 2)},
                   "surge_first": {"ann%": round(float(b.mean() * 365 * 100), 2), "SR": round(mx.sharpe(b, 365), 2), "worst_day%": round(float(b.min() * 100), 2)},
                   "diff_days": len(nz), "diff_sum%": round(float(dd.sum() * 100), 3),
                   "diff_day_t": round(float(nz.mean() / (nz.std(ddof=1) / np.sqrt(len(nz)))), 2) if len(nz) > 2 else None,
                   "diff_sum_ex_best%": round(float((dd.sum() - nz.max()) * 100), 3) if len(nz) else None,
                   "by_year_diff%": {int(y): round(float(g.sum() * 100), 3) for y, g in dd.groupby(dd.index.year)}}
        print(nm, json.dumps(out[nm]), flush=True)
    x = out["top20"]
    if sample == "confirm":
        out["pass"] = bool(x["diff_sum%"] > 0 and (x["diff_day_t"] or 0) >= 1.5 and (x["diff_sum_ex_best%"] or 0) > 0)
        print("PASS" if out["pass"] else "FAIL")
    json.dump(out, open(f"research/is3/ltnp_{sample}.json", "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "explore")
