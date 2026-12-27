"""LT40E (insilico 12-27): E2d stress table for every config the LT40-WF may pick (top-40, <= 5 new fills/min, 2.9 %). MARKS ONLY: no returns are computed.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_lt40e a   -> research/is3/lt40e_a.json
Bound (lt40wf_prereg.json): allowed n_max (slots - 1 + cap) x size x W <= 25 %, W = worst mean 1-min mark low of the open set (all years: a bound is not an outcome)."""
import json
import sys

import pandas as pd

from research.studies import is3_e2risk as RK
from research.studies import is3_le2 as LE

SIZE, CAP, KILL = 0.029, 5, 0.25


def open_marks(k, P, hold):
    """Per minute: number of open fills and the mean / sum of their mark lows (fill-price units), positions open minutes 0..hold."""
    q = P[(P.m <= hold) & P.fid.isin(k.fid)]
    g = q.groupby("time").lo
    return pd.DataFrame({"n": g.size(), "mean": g.mean(), "sum": g.sum()})


def row(t, P, hold, slots, order):
    x = t.sort_values(["time", "rank", "coin"] if order == "rank" else ["time", "coin"])
    x = x.groupby("time", sort=True, group_keys=False).head(CAP)
    k = RK.kept(x, slots=slots, hold=hold)
    s = open_marks(k, P, hold)
    n_allowed = max(slots - 1 + CAP, int(s.n.max()))     # a position is still marked in its exit minute while new fills arrive: seen can exceed slots - 1 + cap
    W = abs(float(s["mean"].min()))
    return {"fills": int(len(k)), "n_max_open_seen": int(s.n.max()), "n_max_allowed": n_allowed, "W%": round(W * 100, 1),
            "worst_minute": str(s["mean"].idxmin()), "n_open_then": int(s.loc[s["mean"].idxmin(), "n"]),
            "W_n>=5%": round(abs(float(s.loc[s.n >= 5, "mean"].min())) * 100, 1) if (s.n >= 5).any() else None,
            "worst_sum_units": round(float(s["sum"].min()), 3), "worst_sum_minute": str(s["sum"].idxmin()),
            "bound%": round(n_allowed * SIZE * W * 100, 1), "pass": n_allowed * SIZE * W <= KILL,
            "W_max_to_pass%": round(KILL / (n_allowed * SIZE) * 100, 1), "seen_loss%": round(abs(float(s["sum"].min())) * SIZE * 100, 1)}


def form_a():
    P, _, t_all = LE.universe()
    out = {"known_answer_LE2_coin_order_h60_s5": row(t_all, P, 60, 5, "coin")}
    assert abs(out["known_answer_LE2_coin_order_h60_s5"]["W%"] - 57.7) < 0.15, out
    for hold in (15, 60):
        for slots in (5, 10):
            out[f"k30_h{hold}_s{slots}"] = row(t_all, P, hold, slots, "rank")
            print(hold, slots, json.dumps(out[f"k30_h{hold}_s{slots}"]), flush=True)
    out["note"] = "late k30 fills (e2_k-30 + lt40_fills, paths to m 61): h240 not measurable from these paths (form b)"
    json.dump(out, open("research/is3/lt40e_a.json", "w"), indent=1)


def build_paths():
    """Minute mark lows 0..241 after every NON-late fill (the WF's own fills, is3_e2.fills(k, 'top40'), band-filtered) at k 20/30/40 -> data/is3/lt40e_paths.parquet.
    Fill price p = c[t + 60] / (1 + h60) (events: h60 = c[t + 60] / p - 1). Columns k, fid (row in that k's band-filtered fills), m, time, lo (float32)."""
    import numpy as np
    from research.studies import is3_e2 as E
    from research.studies import is3_ladtop as T
    bd = E.bands()
    F = {}
    for k in (20, 30, 40):
        t = E.fills(k, "top40")
        F[k] = t[t.depth <= t.coin.map(bd).fillna(0.15)].reset_index(drop=True).assign(k=k)
    allf = pd.concat([f.reset_index(names="fid") for f in F.values()])
    rows, bad = [], 0
    for coin, g in allf.groupby("coin"):
        for x in T.series(coin, E.LO, E.HI):
            gg = g[(g.time >= x.index[0]) & (g.time <= x.index[-1])]
            if not len(gg):
                continue
            i0 = x.index.get_indexer(gg.time)
            for (_, f), i in zip(gg.iterrows(), i0):
                if i < 0 or i + 241 >= len(x):
                    bad += 1
                    continue
                p = x.c.iloc[i + 60] / (1 + f.h60)
                seg = x.l.to_numpy()[i:i + 242] / p - 1
                rows.append(pd.DataFrame({"k": np.int8(f.k), "fid": np.int32(f.fid), "m": np.arange(242, dtype=np.int16), "time": x.index[i:i + 242], "lo": seg.astype("float32")}))
    P = pd.concat(rows, ignore_index=True)
    P.to_parquet(OUT_P)
    print(len(allf), "fills,", P.groupby("k").fid.nunique().to_dict(), "with paths,", bad, "skipped", flush=True)


OUT_P = RK.OUT / "lt40e_paths.parquet"


def form_b():
    """18-config table on the WF's own (non-late) fills: cap 5 rank order, slot rule with the config's hold, W over minutes 0..hold. Marks only."""
    from research.studies import is3_e2 as E
    bd, P = E.bands(), pd.read_parquet(OUT_P)
    out = {}
    for k in (20, 30, 40):
        t = E.fills(k, "top40")
        t = t[t.depth <= t.coin.map(bd).fillna(0.15)].reset_index(drop=True).reset_index(names="fid")
        Pk = P[P.k == k]
        t = t[t.fid.isin(set(Pk.fid.unique()))]
        for hold in (15, 60, 240):
            for slots in (5, 10):
                r = row(t, Pk, hold, slots, "rank")
                out[f"k{k}_h{hold}_s{slots}"] = r
                print(k, hold, slots, r["n_max_open_seen"], r["W%"], r["bound%"], r["pass"], r["worst_minute"], flush=True)
    worst = max(out.values(), key=lambda r: r["bound%"])
    res = {"table": out, "n_pass": sum(r["pass"] for r in out.values()), "worst_row_bound%": worst["bound%"],
           "rule": "pass if n_max_allowed x .029 x W <= 25 %; LE3: a config allowing more exposure than live (s10) trades at .25 / (n_max x W x 1.5) if picked"}
    for r in out.values():
        r["size_if_picked%"] = round(min(2.9, 25 / (r["n_max_allowed"] * r["W%"] / 100 * (1.5 if r["n_max_allowed"] > 9 else 1.0))), 2)
    json.dump(res, open("research/is3/lt40e_b.json", "w"), indent=1)


if __name__ == "__main__" and sys.argv[1] == "paths":
    build_paths()
elif __name__ == "__main__":
    {"a": form_a, "b": form_b}[sys.argv[1]](*sys.argv[2:])
