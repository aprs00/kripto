"""POSR (2026-12-24): positioning@bn live vs replay, every live day.

For each day the book traded, recompute kripto.positioning.targets for the decision day (D-1) from the stored HL snapshots, HL daily volume and the
Binance tradable set, and compare with the live weights = cumulative fills x fill price / equity at the rebalance. Also the live cost per unit of
turnover (fee + modelled slippage) vs the 10 bp per unit the study charged. Writes research/is3/posr.json and, with --gate, live_corr / cost_ratio
into research/gate_evidence.json (positioning@bn; FOD clause 4).
Point-in-time caveat: the tradable set is today's live_exchange_info.json; a coin delisted since the trade day shows as 'missing_rep' (read it so).
  PYTHONPATH=. nice -n 19 .venv/bin/python -m scripts.positioning_replay [--gate]
"""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
BOOKS = ("shadow:positioning@bn", "small:positioning@bn")
MODEL_BP = 10.0


def compare(rep: pd.Series, live: pd.Series, tol: float = 1e-9) -> dict:
    """Weight vectors (coin -> weight) of the replay and of live."""
    idx = rep.index.union(live.index)
    a, b = rep.reindex(idx).fillna(0.0), live.reindex(idx).fillna(0.0)
    d = (a - b).abs()
    sa, sb = set(a[a.abs() > tol].index), set(b[b.abs() > tol].index)
    return {"n_rep": len(sa), "n_live": len(sb), "corr": round(float(a.corr(b)), 4) if len(idx) > 2 else None,
            "max_diff": round(float(d.max()), 4), "worst": d.sort_values().index[-3:].tolist()[::-1],
            "missing_live": sorted(sa - sb), "missing_rep": sorted(sb - sa),
            "gross_rep": round(float(a.abs().sum()), 3), "gross_live": round(float(b.abs().sum()), 3), "net_live": round(float(b.sum()), 3)}


def live_days(fills: pd.DataFrame, equity: pd.DataFrame) -> dict:
    """fills: ts, coin, size, px, fee, slip_bps of one book; equity: ts, equity. -> {trade day: (weights, cost_bp_per_unit, turnover)}."""
    f = fills.assign(day=pd.to_datetime(fills.ts).dt.floor("D")).sort_values("ts")
    e = equity.assign(t=pd.to_datetime(equity.ts)).sort_values("t")
    out = {}
    for day in sorted(f.day.unique()):
        g, cum = f[f.day == day], f[f.day <= day]
        last = pd.to_datetime(g.ts).max()
        eq = e[e.t >= last].equity.iloc[0] if (e.t >= last).any() else e.equity.iloc[-1]
        w = cum.groupby("coin")["size"].sum() * cum.groupby("coin")["px"].last() / eq
        notl = (g["size"] * g["px"]).abs().sum()
        cost = g.fee.sum() + (g["size"] * g["px"]).abs().mul(g.slip_bps / 1e4).sum()
        out[pd.Timestamp(day)] = (w[w.abs() > 1e-9], round(float(cost / notl * 1e4), 2) if notl else None, round(float(notl / eq), 3))
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    from kripto import data, positioning as PO
    con = sqlite3.connect(ROOT / "state" / "paper.db")
    vol, tr = data.load_panel("hl", "1d")["volume"], PO.tradable_bn()
    res = {}
    for book in BOOKS:
        fills = pd.read_sql("select ts,coin,size,px,fee,slip_bps from fills where book=?", con, params=(book,))
        eq = pd.read_sql("select ts,equity from equity where book=?", con, params=(book,))
        rows = {}
        for day, (w, cbp, turn) in live_days(fills, eq).items():
            try:
                r = compare(PO.targets(day - pd.Timedelta(days=1), vol, tr), w)
            except (ValueError, FileNotFoundError) as ex:
                r = {"error": str(ex)}
            rows[f"{day:%Y-%m-%d}"] = {**r, "cost_bp_per_unit": cbp, "turnover": turn}
        res[book] = rows
    sh = res[BOOKS[0]]
    ok = [v for v in sh.values() if v.get("corr") is not None]
    tot_turn = sum(v["turnover"] for v in sh.values() if v.get("cost_bp_per_unit") is not None)
    summ = {"days": len(sh), "corr_min": min((v["corr"] for v in ok), default=None),
            "corr_mean": round(sum(v["corr"] for v in ok) / len(ok), 4) if ok else None,
            "max_diff": max((v["max_diff"] for v in ok), default=None),
            "one_sided_names": sum(len(v["missing_live"]) + len(v["missing_rep"]) for v in ok),
            "cost_bp_per_unit": round(sum(v["cost_bp_per_unit"] * v["turnover"] for v in sh.values() if v.get("cost_bp_per_unit") is not None) / tot_turn, 2) if tot_turn else None}
    summ["cost_ratio"] = round(summ["cost_bp_per_unit"] / MODEL_BP, 3) if summ["cost_bp_per_unit"] else None
    summ["verdict"] = ("fault" if ok and (summ["corr_min"] < .99 or summ["max_diff"] > .005 or summ["one_sided_names"]) else "match") if ok else "no live days"
    out = {"summary": summ, "model_bp_per_unit": MODEL_BP, "books": res}
    (ROOT / "research" / "is3" / "posr.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(summ))
    for b, rows in res.items():
        for d, v in rows.items():
            print(b, d, {k: v.get(k) for k in ("corr", "max_diff", "n_rep", "n_live", "net_live", "cost_bp_per_unit", "turnover", "error")})
    if "--gate" in argv and ok:
        p = ROOT / "research" / "gate_evidence.json"
        g = json.loads(p.read_text())
        g["positioning@bn"].update(live_corr=summ["corr_min"], cost_ratio=summ["cost_ratio"])
        p.write_text(json.dumps(g, indent=1) + "\n")
        print("gate_evidence positioning@bn: live_corr", summ["corr_min"], "cost_ratio", summ["cost_ratio"])


if __name__ == "__main__":
    main()
