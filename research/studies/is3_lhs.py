"""LHS (insilico 2026-11-30): the betas the live Binance books hedge with. 4h close panel from data/bn/live_4h (open-time index, as venue_bn), betas =
strategies.beta_to on it (60 d of 4h bars); daily betas = beta_to on bnall 1d. a: held coins now, 4h vs 1d; b: ex-ante beta of each live BN book with 4h
betas (what the hedge sees) and with 1d betas; c: since 11-10 at every 4h bar, positions from fills (cumulative), the BTC-leg share caused by coins with a
4h beta < 0 or > 4 (sum of w x beta over those coins), max per book. Reads state/paper.db read-only.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_lhs -> research/is3/lhs_abc.json"""
import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

from kripto import data, strategies as ST


def panel4h():
    cl = {}
    for f in sorted(Path("data/bn/live_4h").glob("*.parquet")):
        d = pd.read_parquet(f, columns=["t", "c"])
        cl[f.stem] = pd.Series(d.c.astype(float).to_numpy(), index=pd.to_datetime(d.t, unit="ms", utc=True))
    C = pd.DataFrame(cl).sort_index()
    return {"close": C}


def main():
    con = sqlite3.connect("file:state/paper.db?mode=ro", uri=True)
    p4 = panel4h()
    C4 = p4["close"]
    b4 = ST.beta_to(p4)
    pd1 = data.load_panel("bnall", "1d")
    b1 = ST.beta_to(pd1).iloc[-1]
    px1 = pd1["close"].ffill().iloc[-1]
    del pd1
    bn_books = lambda s: s.endswith("@bn") or s.endswith("main_bn")
    pos = pd.read_sql("select book, coin, size from positions where size != 0", con)
    pos = pos[pos.book.map(bn_books)]
    eqt = pd.read_sql("select ts, book, equity from equity", con)
    eqt["ts"] = pd.to_datetime(eqt.ts, utc=True)
    last_eq = eqt.sort_values("ts").groupby("book").equity.last()
    b4l, px4 = b4.ffill().iloc[-1], C4.ffill().iloc[-1]
    held = sorted(pos.coin.unique())
    a = [{"coin": c, "beta_4h": round(float(b4l.get(c, np.nan)), 2), "beta_1d": round(float(b1.get(c, np.nan)), 2)} for c in held]
    flag = [x for x in a if (np.isfinite(x["beta_4h"]) and (x["beta_4h"] < 0 or x["beta_4h"] > 4)) or
            (np.isfinite(x["beta_4h"]) and np.isfinite(x["beta_1d"]) and abs(x["beta_4h"] - x["beta_1d"]) > 1)]
    out = {"a_flagged": flag, "a_n_held": len(held), "a_corr_4h_1d": round(float(pd.DataFrame(a)[["beta_4h", "beta_1d"]].corr().iloc[0, 1]), 2)}
    b = []
    for book, g in pos.groupby("book"):
        e = float(last_eq[book])
        w = g.set_index("coin")["size"] * g.coin.map(px4).to_numpy() / e
        b.append({"book": book, "exante_4h": round(float((w * w.index.map(b4l).fillna(1.0)).sum()), 3),
                  "exante_1d": round(float((w * w.index.map(b1).fillna(1.0)).sum()), 3), "missing_4h_px": [c for c in w.index if not np.isfinite(px4.get(c, np.nan))]})
    out["b"] = b
    fills = pd.read_sql("select ts, book, coin, size from fills", con)
    fills = fills[fills.book.map(bn_books)]
    fills["ts"] = pd.to_datetime(fills.ts, utc=True)
    grid = C4.index[C4.index >= "2026-11-10"]
    c_out = {}
    for book, g in fills.groupby("book"):
        q = g.pivot_table(index="ts", columns="coin", values="size", aggfunc="sum").fillna(0.0).cumsum()
        q = q.groupby(q.index.floor("4h")).last().reindex(grid, method="ffill").fillna(0.0)
        cols = [c for c in q.columns if c in C4.columns]
        e = eqt[eqt.book == book].set_index("ts").equity.sort_index()
        e = e.reindex(e.index.union(grid)).ffill().reindex(grid)
        w = q[cols] * C4.loc[grid, cols].ffill() / e.to_numpy()[:, None]
        bb = b4.loc[grid, cols]
        ext = (bb < 0) | (bb > 4)
        contrib = (w * bb).where(ext, 0.0).drop(columns=[c for c in ["BTC"] if c in cols]).sum(axis=1)
        held_n = (w.drop(columns=[c for c in ["BTC"] if c in cols]).abs() > 1e-6)
        share = float((ext & held_n.reindex(columns=ext.columns, fill_value=False)).sum().sum() / max(1, held_n.sum().sum()))
        i = contrib.abs().idxmax() if len(contrib) else None
        top = None
        if i is not None:
            row = (w * bb).where(ext, 0.0).loc[i]
            top = {k: round(float(v), 3) for k, v in row[row.abs() > 0.005].items()}
        c_out[book] = {"extreme_share_held_bars": round(share, 3), "max_abs_btc_leg_from_extreme": round(float(contrib.abs().max()), 3),
                       "at": str(i), "coins_then": top}
    out["c"] = c_out
    for x in b:
        print(f"{x['book']:26s} 4h {x['exante_4h']:+.3f} 1d {x['exante_1d']:+.3f}  c: {c_out.get(x['book'])}")
    print("flagged:", flag, "corr", out["a_corr_4h_1d"])
    json.dump(out, open("research/is3/lhs_abc.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
