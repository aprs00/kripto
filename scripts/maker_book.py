"""F2 tracker: the maker-execution book mk:main_bn (orders rest at the touch, kripto/venue_bn.post_maker / resolve_pending) vs main_bn's
taker fills of the same step. Per order: kind (maker / maker_residue / cancelled), minutes to fill, and the saving in bp of notional
against the taker fill main_bn got for the same coin within 30 min of the post (price + fee: positive = the maker book paid less).
Books start at the same targets, so the book-level line (equity difference) is the whole effect plus the ladder sleeve main_bn carries.
  .venv/bin/python -m scripts.maker_book [--book mk:main_bn] [--json research/maker_book.json]"""
from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MAKER, TAKER = 2.0, 5.0


def pair_orders(orders: pd.DataFrame, taker: pd.DataFrame, tol_min: float = 30) -> pd.DataFrame:
    """orders: maker_orders rows (posted, done utc; kind; size; px; limit_px). taker: sibling fills (ts, coin, size, px, fee).
    Returns one row per resolved order with the matched taker fill (same coin, same side, |ts - posted| <= tol) and saving_bp."""
    rows = []
    for _, o in orders.iterrows():
        side = np.sign(o["size"])
        t = taker[(taker["coin"] == o["coin"]) & (np.sign(taker["size"]) == side)
                  & ((taker["ts"] - o["posted"]).abs() <= pd.Timedelta(minutes=tol_min))]
        r = {"posted": o["posted"], "coin": o["coin"], "kind": o["kind"], "notional": abs(o["size"]) * (o["px"] if pd.notna(o["px"]) else o["limit_px"]),
             "fill_min": (o["done"] - o["posted"]) / pd.Timedelta("1min") if o["kind"] in ("maker", "maker_residue") else np.nan,
             "saving_bp": np.nan}
        if len(t) and o["kind"] in ("maker", "maker_residue"):
            tp = float(t["px"].iloc[0])
            fee = MAKER if o["kind"] == "maker" else TAKER
            r["saving_bp"] = side * (tp - o["px"]) / tp * 1e4 + (TAKER - fee)
        rows.append(r)
    return pd.DataFrame(rows)


def summary(p: pd.DataFrame) -> dict:
    if p.empty:
        return {"orders": 0}
    res = p[p["kind"].isin(["maker", "maker_residue"])]
    m = res.dropna(subset=["saving_bp"])
    w = lambda x: round(float(np.average(x.saving_bp, weights=x.notional)), 2) if len(x) else None
    return {"orders": int(len(p)), "by_kind": p["kind"].value_counts().to_dict(),
            "maker_share_notional": round(float(res.notional[res.kind == "maker"].sum() / res.notional.sum()), 3) if len(res) else None,
            "fill_min_q50_q90": [round(float(res.fill_min.quantile(q)), 1) for q in (.5, .9)] if len(res) else None,
            "matched": int(len(m)), "saving_bp_per_unit": w(m), "saving_maker_bp": w(m[m.kind == "maker"]),
            "saving_residue_bp": w(m[m.kind == "maker_residue"]),
            "saving_usd": round(float((m.saving_bp * m.notional).sum() / 1e4), 3)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--book", default="mk:main_bn")
    ap.add_argument("--json", default=None)
    a = ap.parse_args()
    sib = a.book.removeprefix("mk:")
    con = sqlite3.connect(ROOT / "state" / "paper.db")
    o = pd.read_sql("select * from maker_orders where book=?", con, params=(a.book,))
    f = pd.read_sql("select ts, coin, size, px, fee from fills where book=? and reason like 'bar %'", con, params=(sib,))
    for d, cols in ((o, ["posted", "done"]), (f, ["ts"])):
        for c in cols:
            d[c] = pd.to_datetime(d[c], utc=True, format="ISO8601")
    eq = {b: con.execute("select equity from equity where book=? order by ts desc limit 1", (b,)).fetchone() for b in (a.book, sib)}
    out = {"book": a.book, "sibling": sib, **summary(pair_orders(o, f)),
           "resting_now": con.execute("select count(*) from pending where book=?", (a.book,)).fetchone()[0],
           "equity": {b: (round(v[0], 2) if v else None) for b, v in eq.items()},
           "run": pd.Timestamp.now(tz="UTC").isoformat(timespec="seconds")}
    print(json.dumps(out, indent=1))
    if a.json:
        (ROOT / a.json).write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
