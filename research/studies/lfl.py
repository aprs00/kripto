"""LFL (research 2026-12-05): front-loaded ladder sizing at the SAME worst-case bound (track 1, 'sizing within the written risk limits').

Mechanism: the ladder's binding limit is the corrected E2d bound (design.md 2026-12-04): (max open the rule allows = 9) x (observed mean loss of open fills
on the worst minute, -55.8 %) x size, with 1.5x headroom <= the 25 % kill. That bound is about CORRELATED fills in a market cascade. A fill that arrives
when the book is empty is, at that moment, the book's only risk; a schedule that gives the i-th concurrently open position size s_i spends the stress budget
on what is filled first and keeps the bound: sum_{i=1..9} s_i x .558 x 1.5 <= .25 (sum <= .2987; live flat 9 x .033 = .297).
Who pays: the same forced sellers as the ladder; the change only moves size between fills by how crowded the book is when they arrive.
How it could fail for reasons that are not the idea: first fills earn less (T1: 'the cascade pays'), so moving size to them lowers return; single-fill tail
(-83 % min per fill, LE2 a) at a larger s_1.

Rule written BEFORE any run (2026-12-05 ~07:05 UTC), arms at the same bound sum s_i = .297:
  A  flat .033 x 9                                   (live since 12-05)
  B  s_1 = 3s, s_2..9 = s      -> s = .297/11 = .0270, s_1 = .0810
  C  s_1 = s_2 = 2s, s_3..9 = s -> s = .297/11 = .0270, s_1,2 = .0540
  index = number of ladder positions open at entry + 1, fills of one minute taken in volume-rank order (live rule), cap 5 new/min, slots 5 (RK.kept).
Samples: explore 2021-01..2024-12, confirm 2025-01..2026-10 (LE3's split; confirm not looked at per arm before the rule was written).
Adopt B or C (higher explore ann% if both) only if in BOTH samples: ann% >= 1.15 x A's, SR >= A's - .05, intraday mark-low mdd >= 1.25 x A's (i.e. not
more than 25 % deeper), AND worst single-fill loss x s_1 >= -8 % of equity. Otherwise live stays flat .033. If adopted, applied by the NEXT research session.
Also reported: per-index mean net bp (explore/confirm), share of fills by index.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.lfl   -> research/is3/lfl.json
"""
import json

import numpy as np
import pandas as pd

from kripto import metrics as mx
from research.studies import is3_e2risk as RK
from research.studies import is3_le2 as L2

SMP = {"explore": ("2021-01-01", "2024-12-31"), "confirm": ("2025-01-01", "2026-10-31")}
IDX = pd.date_range("2021-01-01", "2026-11-01", tz="UTC", inclusive="left")
S = .297 / 11
ARMS = {"A_flat": [.033] * 9, "B_first3x": [3 * S] + [S] * 8, "C_first2_2x": [2 * S] * 2 + [S] * 7}
SLOTS, HOLD, CAP = 5, 60, 5


def kept_idx(t):
    """RK.kept with cap 5 in rank order, plus each fill's index = open positions at entry + 1 (+ its place in the minute)."""
    until, keep = [], []
    for tm, g in t.groupby("time", sort=True):
        until = [x for x in until if x > tm]
        if len(until) < SLOTS:
            g = g.sort_values("rank").head(CAP).copy()
            g["idx"] = len(until) + np.arange(1, len(g) + 1)
            keep.append(g)
            until += [tm + pd.Timedelta(minutes=HOLD)] * len(g)
    return pd.concat(keep).reset_index(drop=True)


def path(k, P, sz):
    """RK.account_path with a per-fill size (Series on fid)."""
    q = P[P.fid.isin(k.fid)].merge(k[["fid", "slip"]], on="fid")
    q["s"] = q.fid.map(sz)
    op = q[q.m <= 60]
    kk = k.set_index("fid")
    exit_ret = (kk.h60 - (RK.COST + kk.slip)) * sz
    ex_t = q[q.m == 61].set_index("fid").time
    real = exit_ret.reindex(ex_t.index).groupby(ex_t.to_numpy()).sum()
    mtm_lo = (op.lo * op.s).groupby(op.time).sum()
    mtm_cl = (op.cl * op.s).groupby(op.time).sum()
    idx = mtm_lo.index.union(real.index)
    R = real.reindex(idx, fill_value=0).cumsum()
    Rb = R - real.reindex(idx, fill_value=0)
    eq_lo = 1 + Rb + mtm_lo.reindex(idx, fill_value=0)
    eq_cl = pd.concat([1 + Rb + mtm_cl.reindex(idx, fill_value=0), 1 + R]).groupby(level=0).max().reindex(idx)
    peak = np.maximum.accumulate(np.maximum(eq_cl.to_numpy(), 1.0))
    return pd.Series(eq_lo.to_numpy() - peak, idx)


def main():
    P, t20, _ = L2.universe()
    k = kept_idx(t20)
    assert k.idx.max() <= 9
    net = k.h60 - (RK.COST + k.slip)
    mae = P[P.m <= 60].groupby("fid").lo.min()
    out = {"fills": len(k), "max_idx": int(k.idx.max()), "worst_fill_mae%": round(float(mae.reindex(k.fid).min()) * 100, 1), "per_idx": {}}
    for nm, (lo, hi) in SMP.items():
        m = (k.time >= lo) & (k.time <= hi + " 23:59")
        g = net[m].groupby(k.idx[m])
        out["per_idx"][nm] = {int(i): {"n": int(x.size), "share": round(x.size / m.sum(), 3), "mean_bp": round(float(x.mean()) * 1e4, 1),
                                       "median_bp": round(float(x.median()) * 1e4, 1)} for i, x in g}
    for arm, sch in ARMS.items():
        sz = pd.Series(np.array(sch)[k.idx.to_numpy() - 1], index=k.fid.to_numpy())
        r = (net.to_numpy() * sz.to_numpy())
        daily = pd.Series(r, index=k.time.dt.floor("D")).groupby(level=0).sum().reindex(IDX, fill_value=0.0)
        dd = path(k, P, sz)
        out[arm] = {"sum_s": round(sum(sch), 4), "s1": round(sch[0], 4), "stress_full_book%": round(sum(sch) * .558 * 100, 1),
                    "worst_single_fill%": round(float(mae.reindex(k.fid).min()) * sch[0] * 100, 2)}
        for nm, (lo, hi) in SMP.items():
            d = daily.loc[lo:hi]
            out[arm][nm] = {"ann%": round(float(d.mean() * 365 * 100), 2), "SR": round(mx.sharpe(d, 365), 2),
                            "worst_day%": round(float(d.min() * 100), 2), "mark_low_mdd%": round(float(dd.loc[lo:hi].min() * 100), 2)}
        print(arm, json.dumps(out[arm]), flush=True)
    a = out["A_flat"]
    for arm in ("B_first3x", "C_first2_2x"):
        x = out[arm]
        out[arm]["pass"] = bool(all(x[s]["ann%"] >= 1.15 * a[s]["ann%"] and x[s]["SR"] >= a[s]["SR"] - .05
                                    and x[s]["mark_low_mdd%"] >= 1.25 * a[s]["mark_low_mdd%"] for s in SMP) and x["worst_single_fill%"] >= -8.0)
    passed = [arm for arm in ("B_first3x", "C_first2_2x") if out[arm]["pass"]]
    out["verdict"] = (max(passed, key=lambda z: out[z]["explore"]["ann%"]) + " ADOPT next research session") if passed else "no change (flat .033)"
    print(json.dumps(out["per_idx"]), "\n", out["verdict"])
    json.dump(out, open("research/is3/lfl.json", "w"), indent=1)


if __name__ == "__main__":
    main()
