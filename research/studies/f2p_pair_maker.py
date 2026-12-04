"""F2P (research 2026-12-04, focus track 2): would maker execution pay on the funding PAIR book (main@pair / fspread_hold@pair)?
Pre-registered before the run (journal 2026-12-04 06:40): replay every live taker fill of shadow:fspread_hold@pair and main@pair since 2026-11-12
(small twins excluded: same orders, smaller) with the LIVE maker rule (kripto/maker.outcome, unchanged): limit at the touch, approximated by the
mid mirrored by the taker fill's half-spread (limit = mid - side * max(slip, 0) bp; slip includes depth walk, so the posted price is never better
than the real touch), maker fill on a 1-min trade-through > 3 bp (BN) / > 5 bp (HL) after the posting minute, else taker residue at the +60 min close
worse by the same slip. Saving per unit (bp) = side * (taker px - maker px) / mid + (taker fee - fee used). HL minutes: data/hl/flow (websocket
collector, 60 coins); BN minutes: data.binance.vision daily 1-min archive (scripts.maker_ledger.load_bn_minutes, cached).
No parameter is chosen here (the rule is the frozen live one), so there is no explore/confirm split; this decides only whether to BUILD
mk:main@pair. Build rule written before the run: notional-weighted saving > +1.5 bp/unit AND maker share >= 70 % of notional AND day-clustered t > 1
(across rebalance days). The book is then judged by the 12-03 maker-book verdict rule.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.f2p_pair_maker"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

from kripto import maker as M
from scripts.maker_ledger import load_bn_minutes

ROOT = Path(__file__).resolve().parents[2]
FEES = {"hl": (4.5, 1.5, 5.0), "bn": (5.0, 2.0, 3.0)}   # taker, maker, trade-through bp (T9Q / T9G, as live)
BOOKS = ("shadow:fspread_hold@pair", "main@pair")


def hl_minutes(coins) -> dict[str, pd.DataFrame]:
    parts = []
    for fp in sorted((ROOT / "data" / "hl" / "flow").glob("*.parquet")):
        x = pd.read_parquet(fp, columns=["coin", "minute", "h", "l", "c"])
        parts.append(x[x["coin"].isin(coins)])
    fl = pd.concat(parts)
    fl["minute"] = pd.to_datetime(fl["minute"] * 60, unit="s", utc=True)
    return {c: x.drop_duplicates("minute").set_index("minute").sort_index()[["h", "l", "c"]] for c, x in fl.groupby("coin")}


def replay(f: pd.DataFrame, mins: dict, now: pd.Timestamp) -> pd.DataFrame:
    rows = []
    for _, r in f.iterrows():
        k = mins.get((r.venue, r.c))
        if k is None or not np.isfinite(r["mid"]) or r["mid"] <= 0:
            continue
        side = float(np.sign(r["size"]))
        slip = max(float(r["slip_bps"] or 0.0), 0.0)
        limit = r["mid"] * (1 - side * slip / 1e4)
        taker, maker, thru = FEES[r.venue]
        out = M.outcome(side, limit, r["ts"], k, now, thru)
        if out is None:
            continue                     # minute data missing / window not complete
        kind, t, px = out
        if kind == "residue":
            px = px * (1 + side * slip / 1e4)
        fee = maker if kind == "maker" else taker
        save = side * (r["px"] - px) / r["mid"] * 1e4 + (taker - fee)
        rows.append({"ts": r["ts"], "book": r["book"], "venue": r.venue, "coin": r.c, "kind": kind, "notional": abs(r["size"] * r["px"]),
                     "save_bp": save, "fill_min": (t - r["ts"].floor("1min")) / pd.Timedelta("1min")})
    return pd.DataFrame(rows)


def summary(d: pd.DataFrame) -> dict:
    if d.empty:
        return {"orders": 0}
    w = d.notional
    day = d.assign(x=d.save_bp * w, day=d.ts.dt.normalize()).groupby("day")[["x", "notional"]].sum()
    pdn = day.x / day.notional
    mk = d.kind == "maker"
    return {"orders": int(len(d)), "days": int(len(day)), "maker_share_notional": round(float(w[mk].sum() / w.sum()), 3),
            "saving_bp_per_unit": round(float((d.save_bp * w).sum() / w.sum()), 2),
            "saving_maker_bp": round(float(np.average(d.save_bp[mk], weights=w[mk])), 2) if mk.any() else None,
            "saving_residue_bp": round(float(np.average(d.save_bp[~mk], weights=w[~mk])), 2) if (~mk).any() else None,
            "residue_p10_bp": round(float(d.save_bp[~mk].quantile(.1)), 1) if (~mk).sum() > 2 else None,
            "fill_min_q50_q90": [round(float(d.fill_min[mk].quantile(q)), 1) for q in (.5, .9)] if mk.any() else None,
            "day_t": round(float(pdn.mean() / pdn.std(ddof=1) * np.sqrt(len(pdn))), 2) if len(pdn) > 2 else None,
            "share_days_pos": round(float((pdn > 0).mean()), 2)}


def main():
    con = sqlite3.connect(ROOT / "state" / "paper.db")
    f = pd.read_sql(f"select ts, book, coin, size, px, mid, slip_bps, reason from fills where book in ({','.join('?' * len(BOOKS))})", con, params=BOOKS)
    f["ts"] = pd.to_datetime(f["ts"], utc=True, format="ISO8601")
    f = f[~f.reason.isin(["kill_switch", "retired"])].copy()
    f["c"], f["venue"] = f.coin.str.split("@").str[0], f.coin.str.split("@").str[1]
    now = pd.Timestamp.now(tz="UTC")
    mins = {("hl", c): x for c, x in hl_minutes(sorted(f[f.venue == "hl"].c.unique())).items()}
    bnf = f[f.venue == "bn"]
    from kripto import data
    bn = load_bn_minutes(sorted({data.hl_to_bn(c) for c in bnf.c.unique()}), bnf.ts.min(), now)
    mins.update({("bn", c): bn[data.hl_to_bn(c)] for c in bnf.c.unique() if data.hl_to_bn(c) in bn})
    d = replay(f, mins, now)
    out = {"spec": __doc__.split("\n")[1].strip(), "fills": int(len(f)), "replayed": int(len(d)),
           "all": summary(d), "by_venue": {v: summary(x) for v, x in d.groupby("venue")},
           "by_book": {b: summary(x) for b, x in d.groupby("book")},
           "fees_paid_usd": None, "run": now.isoformat(timespec="seconds")}
    out["build"] = bool(out["all"].get("saving_bp_per_unit", 0) > 1.5 and out["all"].get("maker_share_notional", 0) >= .7
                        and (out["all"].get("day_t") or 0) > 1)
    print(json.dumps(out, indent=1))
    (ROOT / "research" / "is3" / "f2p.json").write_text(json.dumps(out, indent=1) + "\n")
    d.to_csv(ROOT / "research" / "is3" / "f2p_orders.csv", index=False)


if __name__ == "__main__":
    main()
