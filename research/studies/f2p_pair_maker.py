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
Second use (F2PW, same session, after the pair result): --books main main_bn shadow:flow@bn shadow:blend_nested --out f2pm replays the MAIN books'
taker fills with the same rule (rebalance fills only: reason 'bar ...'), to estimate their saving and the power of the 12-03 maker-book verdict rule.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.f2p_pair_maker [--books B ...] [--out tag]"""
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


def outcome_stop(side, limit, posted, k, now, thru_bp, stop_bp, window=M.WINDOW_MIN):
    """F2C: maker.outcome plus a stop: at the close of the first minute without a trade-through whose close is > stop_bp past the limit
    (against the order), the order goes to taker at that close. Trade-through checked first within a minute (as the live rule)."""
    m0 = posted.floor("1min")
    w = k[(k.index > m0) & (k.index <= m0 + pd.Timedelta(minutes=window)) & (k.index + pd.Timedelta(minutes=1) <= now)]
    thr = limit * (1 - side * thru_bp / 1e4)
    hit = (w["l"] < thr) if side > 0 else (w["h"] > thr)
    run = side * (w["c"] / limit - 1) * 1e4 > stop_bp
    for t, h, r, c in zip(w.index, hit, run, w["c"]):
        if h:
            return "maker", t + pd.Timedelta(minutes=1), limit
        if r:
            return "residue", t + pd.Timedelta(minutes=1), float(c)
    last = m0 + pd.Timedelta(minutes=window)
    if len(w) and w.index[-1] == last:
        return "residue", last + pd.Timedelta(minutes=1), float(w["c"].iloc[-1])
    return None


def replay(f: pd.DataFrame, mins: dict, now: pd.Timestamp, stop_bp: float | None = None, window: dict | None = None) -> pd.DataFrame:
    """window: venue -> minutes (default the live 60)."""
    rows = []
    for _, r in f.iterrows():
        k = mins.get((r.venue, r.c))
        if k is None or not np.isfinite(r["mid"]) or r["mid"] <= 0:
            continue
        side = float(np.sign(r["size"]))
        slip = max(float(r["slip_bps"] or 0.0), 0.0)
        limit = r["mid"] * (1 - side * slip / 1e4)
        taker, maker, thru = FEES[r.venue]
        W = (window or {}).get(r.venue, M.WINDOW_MIN)
        out = M.outcome(side, limit, r["ts"], k, now, thru, W) if stop_bp is None else outcome_stop(side, limit, r["ts"], k, now, thru, stop_bp, W)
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


def power(d: pd.DataFrame, ns=(60, 120, 250, 500), reps=3000) -> dict:
    """Order-resampled bootstrap of the notional-weighted saving: se at n orders, false-adopt (> +2 bp when the true mean is 0) and
    false-stop (<= 0 when the true mean is +4) under this sample's own order distribution, shifted."""
    rng = np.random.default_rng(0)
    m = float((d.save_bp * d.notional).sum() / d.notional.sum())
    s, w = d.save_bp.to_numpy(), d.notional.to_numpy()
    out = {}
    for n in ns:
        i = rng.integers(0, len(d), size=(reps, n))
        ms = (s[i] * w[i]).sum(1) / w[i].sum(1)
        out[n] = {"se": round(float(ms.std()), 2), "false_adopt_gt2_if_0": round(float(((ms - m) > 2).mean()), 3),
                  "false_stop_le0_if_4": round(float(((ms - m + 4) <= 0).mean()), 3)}
    return out


def f2s_counts(d: pd.DataFrame, f: pd.DataFrame, since, now, cut=1.5, n_need=250) -> dict:
    """F2SP (insilico 12-27): COUNTS ONLY of the F2s prereg classes (research/is3/f2s_prereg.json): the half-spread at the order = the
    fill's paper slip_bps (corr .96 with the mk books' (mid-limit)/mid); per venue n >= cut and < cut, pace per day, ETA of n_need. No means."""
    m = d.merge(f[["ts", "book", "coin", "slip_bps"]], on=["ts", "book", "coin"], how="left")
    t0 = pd.Timestamp(since, tz="UTC") if since else f.ts.min()
    days = max((now - t0).total_seconds() / 86400, 1e-9)
    out = {}
    for v, x in m.groupby("venue"):
        n = int((x.slip_bps >= cut).sum())
        pace = n / days
        out[v] = {"ge": n, "lt": int((x.slip_bps < cut).sum()), "no_slip": int(x.slip_bps.isna().sum()), "per_day": round(pace, 2),
                  "eta": (now + pd.Timedelta(days=(n_need - n) / pace)).date().isoformat() if 0 < pace and n < n_need else (None if n < n_need else "reached")}
    return out


def load(books, since=None):
    con = sqlite3.connect(ROOT / "state" / "paper.db")
    f = pd.read_sql(f"select ts, book, coin, size, px, mid, slip_bps, reason from fills where book in ({','.join('?' * len(books))})", con, params=list(books))
    f["ts"] = pd.to_datetime(f["ts"], utc=True, format="ISO8601")
    f = f[f.reason.str.startswith("bar")].copy()          # rebalance fills only (no kill switch, close-outs, ladder sleeve, settlements)
    if since is not None:                                 # F2HI 12-24: the F2H verdict counts only fills after its 2026-12-04T11:00Z freeze
        f = f[f.ts >= pd.Timestamp(since, tz="UTC")].copy()
    from kripto import data
    pair = f.coin.str.contains("@")
    f["c"] = f.coin.str.split("@").str[0]
    f["venue"] = np.where(pair, f.coin.str.split("@").str[-1], np.where(f.book.str.endswith("bn"), "bn", "hl"))
    f.loc[pair & (f.venue == "bn"), "c"] = f.loc[pair & (f.venue == "bn"), "c"].map(data.hl_to_bn)   # Binance symbol base
    now = pd.Timestamp.now(tz="UTC")
    mins = {("hl", c): x for c, x in hl_minutes(sorted(f[f.venue == "hl"].c.unique())).items()}
    bnf = f[f.venue == "bn"]
    if len(bnf):
        bn = load_bn_minutes(sorted(bnf.c.unique()), bnf.ts.min(), now)
        mins.update({("bn", c): x for c, x in bn.items()})
    return f, mins, now


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--books", nargs="+", default=list(BOOKS))
    ap.add_argument("--out", default="f2p")
    ap.add_argument("--since", default=None, help="only fills at/after this UTC time (F2H verdict: 2026-12-04T11:00)")
    a = ap.parse_args()
    f, mins, now = load(a.books, a.since)
    d = replay(f, mins, now)
    out = {"spec": __doc__.split("\n")[1].strip(), "fills": int(len(f)), "replayed": int(len(d)),
           "all": summary(d), "by_venue": {v: summary(x) for v, x in d.groupby("venue")},
           "by_book": {b: summary(x) for b, x in d.groupby("book")},
           "power_12_03_rule": power(d) if len(d) > 20 else None, "since": a.since,
           "f2s_class_counts": f2s_counts(d, f, a.since, now) if len(d) else None, "run": now.isoformat(timespec="seconds")}
    out["build"] = bool(out["all"].get("saving_bp_per_unit", 0) > 1.5 and out["all"].get("maker_share_notional", 0) >= .7
                        and (out["all"].get("day_t") or 0) > 1)
    print(json.dumps(out, indent=1))
    (ROOT / "research" / "is3" / f"{a.out}.json").write_text(json.dumps(out, indent=1) + "\n")
    d.to_csv(ROOT / "research" / "is3" / f"{a.out}_orders.csv", index=False)


if __name__ == "__main__":
    main()
