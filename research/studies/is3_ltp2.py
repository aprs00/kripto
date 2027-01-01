"""LTP2 a (insilico 2027-01-01): does the LADV F4 take-profit leave room for larger ladder orders at the same E2d bound?
Bound only, no returns. Same fills as LADV F4 (late k30, top-20, cap 5/min in rank order, 5 slots). Two slot models:
  timer  = LADV F4 (slots freed at the 60-min timer even when the ask filled earlier: what LADV measured)
  refill = slots freed at the take-profit minute (what the live rule would do: the next fill of the cascade takes the slot)
Reported per tp x in (.5, 1.0) and base: worst simultaneous mark of all open fills (units of one order), open count then, max open,
and the size multiplier m (vs flat .033) that keeps (a) E2d: n_allowed x W x .033m x 1.5 <= .25 with the rule's allowed n and the worst
OBSERVED mean loss of open fills W; (b) the observed-units bound: worst_units x .033m x 1.5 <= .25; (c) single fill: -82.5 % x .033m >= -8 %.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_ltp2 -> research/is3/ltp2_a.json"""
import json

import numpy as np
import pandas as pd

from research.studies import is3_e2risk as RK

SIZE, SLOTS, KILL, HEAD, FILL_MIN = .033, 5, .25, 1.5, -.825


def kept_var(t, until_min):
    """RK.kept with a per-fill release minute (t sorted by time, rank)."""
    rel, keep = [], []
    for tm, g in t.groupby("time", sort=True):
        rel = [x for x in rel if x > tm]
        if len(rel) < SLOTS:
            keep.append(g)
            rel += [tm + pd.Timedelta(minutes=int(u)) for u in until_min[g.index]]
    return pd.concat(keep)


def marks(f, lo, until):
    m = np.arange(61)
    op = m[None, :] <= np.asarray(until)[:, None]
    tm = f.time.dt.tz_localize(None).to_numpy()
    T = tm[:, None] + m[None, :] * np.timedelta64(1, "m")
    L = lo.loc[f.fid].to_numpy()[:, :61]
    s = pd.DataFrame({"T": T[op], "lo": L[op]}).groupby("T").lo.agg(["sum", "count", "mean"])
    w = s["sum"].idxmin()
    nopen = int(s["count"].max())
    return {"worst_units": round(float(s.loc[w, "sum"]), 3), "worst_minute": str(w), "n_open_then": int(s.loc[w, "count"]),
            "mean_loss_open%": round(float(s.loc[w, "mean"]) * 100, 1), "n_max_open": nopen,
            "worst_mean_any_minute_n>=3%": round(float(s[s["count"] >= 3]["mean"].min()) * 100, 1)}


def main():
    t = RK.fills().reset_index(names="fid")
    P = pd.read_parquet(RK.OUT / "e2_paths.parquet")
    t = t[t.fid.isin(P.fid.unique())]
    t = t.sort_values(["time", "rank", "coin"]).groupby("time", sort=True, group_keys=False).head(5).reset_index(drop=True)
    cl = P[P.fid.isin(t.fid)].pivot(index="fid", columns="m", values="cl")
    lo = P[P.fid.isin(t.fid)].pivot(index="fid", columns="m", values="lo")
    out = {}
    for x in (None, .5, 1.0):
        if x is None:
            tp = np.full(len(t), 60)
        else:
            ask = x * t.depth.to_numpy()
            hit = cl.loc[t.fid].to_numpy()[:, 1:61] > ((1 + ask) * 1.0003 - 1)[:, None]
            tp = np.where(hit.any(1), hit.argmax(1) + 1, 60)
        for model in (("timer",) if x is None else ("timer", "refill")):
            rel = np.full(len(t), 60) if model == "timer" else tp
            f = kept_var(t, pd.Series(rel, index=t.index))
            r = marks(f, lo, tp[f.index])
            n_allowed = max(r["n_max_open"], 9)                     # E2d: the live rule allows 9 (5 slots + cap 5 in one minute - 1)
            W = min(r["mean_loss_open%"], -55.8) / 100             # never below the venue's observed worst mean (LE2 a, 10-10-2025)
            m = {"E2d": KILL / (HEAD * n_allowed * -W * SIZE), "observed_units": KILL / (HEAD * -r["worst_units"] * SIZE),
                 "single_fill": .08 / (-FILL_MIN * SIZE)}
            r.update({"fills": len(f), "n_allowed": n_allowed, "W_used%": round(W * 100, 1), "max_mult": {k: round(v, 2) for k, v in m.items()},
                      "binding_mult": round(min(m.values()), 2)})
            out[f"{'base' if x is None else f'tp{x}'}_{model}"] = r
            print(f"{'base' if x is None else f'tp{x}'}_{model}", r)
    json.dump(out, open("research/is3/ltp2_a.json", "w"), indent=1)


if __name__ == "__main__":
    main()
