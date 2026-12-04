"""LE2 (insilico 12-04): is E2d's assumed -50 % on every open ladder fill the right worst case?
  a: per-fill adverse excursion (worst 1-min low in the hour) and, per account arm, the worst simultaneous mark of all open fills
     and the worst mark-low drawdown in units of ONE order (E2d assumes n_max x .5).
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_le2 a    -> research/is3/le2_a.json"""
import json
import sys

import numpy as np
import pandas as pd

from research.studies import is3_e2risk as RK
from research.studies import is3_lt40 as L4

OUT = RK.OUT


def universe():
    P = pd.concat([pd.read_parquet(OUT / "e2_paths.parquet"), pd.read_parquet(OUT / "lt40_paths.parquet")], ignore_index=True)
    t20 = RK.fills().reset_index(names="fid")
    t40 = L4.lt40_fills().reset_index(names="fid").assign(fid=lambda d: d.fid + 10 ** 6)
    have = set(P.fid.unique())
    t20, t40 = t20[t20.fid.isin(have)], t40[t40.fid.isin(have)]
    t_all = pd.concat([t20, t40]).sort_values(["time", "coin"]).reset_index(drop=True)
    return P, t20.reset_index(drop=True), t_all


def arms(t20, t_all):
    cap = lambda t, n: RK.kept(t.groupby("time", sort=True, group_keys=False).head(n))
    return {"live_top20_uncapped": RK.kept(t20), "ladder40_top40_cap5": cap(t_all, 5), "top40_uncapped": RK.kept(t_all)}


def form_a():
    P, t20, t_all = universe()
    op = P[P.m <= 60]
    mae = op.groupby("fid").lo.min()
    tt = t_all.set_index("fid")
    yr = tt.time.dt.year.reindex(mae.index)
    out = {"per_fill": {"n": int(len(mae)), **{f"p{q}": round(float(mae.quantile(q / 100)) * 100, 1) for q in (50, 10, 1)},
                        "min%": round(float(mae.min()) * 100, 1), "worst": tt.loc[mae.idxmin(), ["coin"]].tolist() + [str(tt.loc[mae.idxmin(), "time"])],
                        "share_below_-25%": round(float((mae < -.25).mean()), 4), "share_below_-50%": round(float((mae < -.5).mean()), 4),
                        "by_year_min%": {int(y): round(float(g.min()) * 100, 1) for y, g in mae.groupby(yr)}}}
    for nm, k in arms(t20, t_all).items():
        q = op[op.fid.isin(k.fid)]
        g = q.groupby("time").lo
        s = pd.DataFrame({"n": g.size(), "mean": g.mean(), "sum": g.sum()})
        dd, _, _ = RK.account_path(k, P, size=1.0)           # mark-low dd in units of one order (realised + open)
        n_max = int(s.n.max())
        w = s["sum"].idxmin()
        yrs = {int(y): {"worst_sum_units": round(float(x["sum"].min()), 3), "worst_mean%": round(float(x["mean"].min()) * 100, 1),
                        "dd_units": round(float(dd[dd.index.year == y].min()), 3), "n_max": int(x.n.max())}
               for y, x in s.groupby(s.index.year)}
        out[nm] = {"fills": int(len(k)), "n_max_open": n_max, "e2d_assumed_units": n_max * .5,
                   "worst_minute": str(w), "worst_sum_units": round(float(s["sum"].min()), 3), "n_open_then": int(s.loc[w, "n"]),
                   "worst_mean_of_open%": round(float(s["mean"].min()) * 100, 1),
                   "worst_mean_with_n>=5%": round(float(s.loc[s.n >= 5, "mean"].min()) * 100, 1) if (s.n >= 5).any() else None,
                   "mark_low_dd_units": round(float(dd.min()), 3), "dd_minute": str(dd.idxmin()),
                   "headroom_x": round(n_max * .5 / abs(float(dd.min())), 2), "by_year": yrs}
        print(nm, json.dumps({k_: v for k_, v in out[nm].items() if k_ != "by_year"}), flush=True)
    print(json.dumps(out["per_fill"]))
    json.dump(out, open("research/is3/le2_a.json", "w"), indent=1)




def form_c():
    """Stress: the worst historical minute's mean low (a) deepened x1.5 / x2 (floored at -100 %) on a FULL book (n_max open);
    the order size at which that stays inside the 25 % kill, vs the live 2.9 %."""
    a = json.load(open("research/is3/le2_a.json"))
    out = {}
    for nm in ("live_top20_uncapped", "ladder40_top40_cap5", "top40_uncapped"):
        r = a[nm]
        m = abs(r["worst_mean_of_open%"]) / 100
        o = {"n_max_open": r["n_max_open"], "hist_worst_units": abs(r["mark_low_dd_units"]),
             "size_at_hist%": round(25 / abs(r["mark_low_dd_units"]), 2)}
        for f in (1.0, 1.5, 2.0):
            u = r["n_max_open"] * min(1.0, m * f)
            o[f"full_book_x{f}"] = {"loss_per_fill%": round(min(1.0, m * f) * 100, 1), "units": round(u, 2), "max_size%": round(25 / u, 2),
                                    "loss_at_2.9%": round(u * 2.9, 1)}
        out[nm] = o
        print(nm, json.dumps(o))
    json.dump(out, open("research/is3/le2_c.json", "w"), indent=1)


if __name__ == "__main__":
    {"a": form_a, "c": form_c}[sys.argv[1]](*sys.argv[2:])
