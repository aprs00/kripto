"""F2 tracker: the maker-execution book mk:main_bn (orders rest at the touch, kripto/venue_bn.post_maker / resolve_pending) vs main_bn's
taker fills of the same step. Per order: kind (maker / maker_residue / cancelled), minutes to fill, and the saving in bp of notional
against the taker fill main_bn got for the same coin within 30 min of the post (price + fee: positive = the maker book paid less).
Books start at the same targets, so the book-level line (equity difference) is the whole effect plus the ladder sleeve main_bn carries.
Verdict (rewritten 2026-12-04 after F2W showed per-order sd ~52 bp with a fat left tail: at 60 orders a zero saving reads > +2 bp 43 % of the time):
judge only at >= VERDICT_N resolved orders per venue (this book's matched orders + research.studies.f2p_pair_maker's replay of the main books' later
fills); adopt maker if saving > max(2, 1.3 x se), stop if <= 0. `se_bp` = order-resampled bootstrap se of the notional-weighted saving.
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
VERDICT_N = 500


def boot_se(save: np.ndarray, w: np.ndarray, reps: int = 2000, seed: int = 0) -> float | None:
    """Order-resampled bootstrap se of sum(save*w)/sum(w)."""
    if len(save) < 3:
        return None
    i = np.random.default_rng(seed).integers(0, len(save), size=(reps, len(save)))
    return float(((save[i] * w[i]).sum(1) / w[i].sum(1)).std())


def verdict(n: int, mean: float | None, se: float | None) -> str:
    if n < VERDICT_N or mean is None or se is None:
        return f"accruing ({n}/{VERDICT_N}; no reading before that)"
    if mean <= 0:
        return "stop maker execution"
    return "adopt maker as default" if mean > max(2.0, 1.3 * se) else "undecided (positive, inside noise)"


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
            "saving_usd": round(float((m.saving_bp * m.notional).sum() / 1e4), 3),
            "se_bp": (round(se, 2) if (se := boot_se(m.saving_bp.to_numpy(), m.notional.to_numpy())) is not None else None),
            "verdict": verdict(int(len(m)), w(m), se)}


def like_for_like(con, book: str, sib: str) -> dict | None:
    """Return since the mk book's first equity row, for it and its sibling, with the sibling's ladder-sleeve P&L (closed sleeve
    trips: fills 'ladder%' after that time; their cash flow minus fees) taken out. 12-26: main_bn -2.2 % vs mk:main_bn -0.1 % looked
    like a 2-pp maker effect; $7 of the $15 gap was the sleeve the mk book does not carry (JCT -24 % on 12-04), the rest path noise."""
    first = con.execute("select ts, equity from equity where book=? order by ts limit 1", (book,)).fetchone()
    if not first:
        return None
    t0, e0 = first
    s0 = con.execute("select equity from equity where book=? and ts<=? order by ts desc limit 1", (sib, t0)).fetchone()
    e1 = con.execute("select equity from equity where book=? order by ts desc limit 1", (book,)).fetchone()[0]
    s1 = con.execute("select equity from equity where book=? order by ts desc limit 1", (sib,)).fetchone()[0]
    if not s0:
        return None
    rows = con.execute("select coin, size, px, fee, ts from fills where book=? and reason like 'ladder%' and ts>? order by ts", (sib, t0)).fetchall()
    held, sleeve = {}, 0.0
    for coin, size, px, fee, _ in rows:          # only trips opened after t0 count; an exit of a pre-t0 entry is not P&L since t0
        if size > 0:
            held[coin] = held.get(coin, 0.0) + size
            sleeve -= size * px + fee
        elif held.get(coin, 0.0) > 1e-12:
            q = min(-size, held[coin])
            held[coin] -= q
            sleeve += q * px - fee * q / -size
    sleeve_open = any(v > 1e-12 for v in held.values())
    r_mk, r_sib = e1 / e0 - 1, s1 / s0[0] - 1
    r_ex = (s1 - sleeve) / s0[0] - 1
    return {"since": t0, "mk_ret%": round(r_mk * 100, 2), "sibling_ret%": round(r_sib * 100, 2), "sibling_sleeve_usd": round(sleeve, 2),
            "sibling_ex_sleeve_ret%": round(r_ex * 100, 2), "gap_ex_sleeve_pp": round((r_mk - r_ex) * 100, 2),
            "sleeve_open_now": sleeve_open}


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
           "like_for_like": like_for_like(con, a.book, sib),
           "run": pd.Timestamp.now(tz="UTC").isoformat(timespec="seconds")}
    print(json.dumps(out, indent=1))
    if a.json:
        (ROOT / a.json).write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
