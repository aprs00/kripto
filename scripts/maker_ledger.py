"""T9G forward ledger (insilico T9W 2026-11-28): shadow:flow@bn's live taker orders replayed as post-only orders at the decision mid, FROZEN spec
(T9P/T9G): k = 0 (rest at the mid), filled only if the market trades THROUGH the mid by > 3 bp within 24 h, the 4h bar containing the order excluded
(a fill inside it cannot be proven), unfilled orders skipped (the signal's 24-h move is forgone, the taker cost saved). Bars: data/bn/live_4h (kept by the
Binance venue; no extra requests). Only orders placed at/after --since (default 2026-11-29 = after the freeze) whose 24 h window has passed count.
Net per traded unit vs the live taker fill (bp): filled = taker fee 5 - maker fee 2 + the live slippage; unfilled = -(move24 - 5 - slip).
HL (insilico T9WH, T9Q frozen spec): --venue hl replays the HL books on HL's own 1-min OHLC (data/hl/flow): rest at the HL close of the order's minute,
filled on a trade-through > 5 bp from the NEXT minute within 24 h (>= 600 minutes of data), fees taker 4.5 / maker 1.5 bp.
  .venv/bin/python -m scripts.maker_ledger [--venue bn|hl] [--since YYYY-MM-DD] [--until ...] [--book B ...] [--out research/maker_forward[_hl].json]"""
from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TAKER, MAKER, Q_BP = 5.0, 2.0, 3.0               # Binance (T9G frozen)
HL_TAKER, HL_MAKER, HL_Q_BP = 4.5, 1.5, 5.0        # Hyperliquid (T9Q frozen)


def replay(fills: pd.DataFrame, bars: dict[str, pd.DataFrame | None], now: pd.Timestamp | None = None, include_first: bool = False) -> pd.DataFrame:
    """fills: ts (utc), coin (no suffix), size, px, mid, slip_bps. bars: coin -> 4h OHLC frame (index = bar open, cols h l c) or None.
    include_first=True: the optimistic bound (the containing bar counts, though part of its range may predate the order)."""
    rows = []
    for _, r in fills.iterrows():
        b = bars.get(r["coin"])
        if b is None or not np.isfinite(r["mid"]) or r["mid"] <= 0:
            continue
        if now is not None and r["ts"] + pd.Timedelta(hours=24) > now:
            continue                                                       # window not complete yet
        t0 = r["ts"].floor("4h") if include_first else r["ts"].ceil("4h")
        w = b[(b.index >= t0) & (b.index < r["ts"] + pd.Timedelta(hours=24))]
        if len(w) < 5:
            continue
        side = float(np.sign(r["size"]))
        ext = float(w["l"].min()) if side > 0 else float(w["h"].max())
        rows.append({"ts": r["ts"], "coin": r["coin"], "side": side, "notional": abs(r["size"] * r["px"]),
                     "thru_bp": side * (r["mid"] - ext) / r["mid"] * 1e4, "move24": side * (float(w["c"].iloc[-1]) / r["mid"] - 1) * 1e4,
                     "slip_bps": float(r["slip_bps"] or 0.0)})
    return pd.DataFrame(rows)


def replay_minutes(fills: pd.DataFrame, mins: dict[str, pd.DataFrame], now: pd.Timestamp | None = None, q_bp: float = HL_Q_BP) -> pd.DataFrame:
    """HL path (T9Q): mins = coin -> 1-min frame (index = minute, cols h l c). Rest at the close of the order's minute; window = next minute .. ts + 24 h."""
    end = max((x.index.max() for x in mins.values()), default=None)
    rows = []
    for _, r in fills.iterrows():
        x = mins.get(r["coin"])
        if x is None or end is None or r["ts"] < x.index.min() + pd.Timedelta(minutes=5) or r["ts"] + pd.Timedelta(hours=24) > end:
            continue
        if now is not None and r["ts"] + pd.Timedelta(hours=24) > now:
            continue
        m0 = r["ts"].floor("1min"); ref = x["c"].asof(m0)
        w = x[(x.index > m0) & (x.index < r["ts"] + pd.Timedelta(hours=24))]
        if not np.isfinite(ref) or len(w) < 600:
            continue
        side = float(np.sign(r["size"]))
        ext = float(w["l"].min()) if side > 0 else float(w["h"].max())
        thru = side * (ref - (w["l"] if side > 0 else w["h"])) / ref * 1e4
        hit = np.flatnonzero(thru.to_numpy() > q_bp)
        fill_min = float((w.index[hit[0]] - m0) / pd.Timedelta("1min")) if len(hit) else np.nan   # minutes to the first trade-through (MBN)
        rows.append({"ts": r["ts"], "coin": r["coin"], "book": r.get("book"), "side": side, "notional": abs(r["size"] * r["px"]), "fill_min": fill_min,
                     "thru_bp": side * (ref - ext) / ref * 1e4, "move24": side * (float(w["c"].iloc[-1]) / ref - 1) * 1e4,
                     "slip_bps": float(r["slip_bps"] or 0.0)})
    return pd.DataFrame(rows)


def score(d: pd.DataFrame, taker: float = TAKER, maker: float = MAKER, q_bp: float = Q_BP) -> dict:
    if d.empty:
        return {"orders": 0}
    fill = d.thru_bp > q_bp
    net = np.where(fill, taker - maker + d.slip_bps, -(d.move24 - taker - d.slip_bps))
    nd = pd.DataFrame({"n": d.notional, "net": net * d.notional, "day": d.ts.dt.normalize()}).groupby("day").sum()
    pdn = nd.net / nd.n
    wavg = lambda x, m: round(float(np.average(x[m], weights=d.notional[m])), 1) if m.any() else None
    return {"orders": int(len(d)), "days": int(len(nd)), "window": [str(d.ts.min()), str(d.ts.max())],
            "fill_share_notional": round(float(d.notional[fill].sum() / d.notional.sum()), 3),
            "move24_filled_bp": wavg(d.move24, fill), "move24_unfilled_bp": wavg(d.move24, ~fill),
            "net_bp_per_unit": round(float(nd.net.sum() / nd.n.sum()), 2),
            **({"fill_min_q50_q90": [round(float(d.fill_min.quantile(q)), 1) for q in (.5, .9)]} if "fill_min" in d and d.fill_min.notna().any() else {}),
            "day_t": round(float(pdn.mean() / pdn.std(ddof=1) * np.sqrt(len(pdn))), 2) if len(pdn) > 2 else None,
            "share_days_pos": round(float((pdn > 0).mean()), 2)}


def _fills(book: str, since: str, until: str | None):
    con = sqlite3.connect(ROOT / "state" / "paper.db")
    f = pd.read_sql("select ts, book, coin, size, px, mid, slip_bps from fills where book = ?", con, params=(book,))
    f["ts"] = pd.to_datetime(f["ts"], utc=True, format="ISO8601")
    f = f[f["ts"] >= pd.Timestamp(since, tz="UTC")]
    if until:
        f = f[f["ts"] < pd.Timestamp(until, tz="UTC")]
    return f.copy()


def load_hl(books: list[str], since: str, until: str | None):
    f = pd.concat([_fills(b, since, until) for b in books], ignore_index=True)
    coins = set(f["coin"])
    parts = []
    for fp in sorted((ROOT / "data" / "hl" / "flow").glob("*.parquet")):
        x = pd.read_parquet(fp, columns=["coin", "minute", "h", "l", "c"])
        parts.append(x[x["coin"].isin(coins)])
    fl = pd.concat(parts) if parts else pd.DataFrame(columns=["coin", "minute", "h", "l", "c"])
    fl["minute"] = pd.to_datetime(fl["minute"] * 60, unit="s", utc=True)      # minutes since epoch
    return f, {c: x.set_index("minute").sort_index()[["h", "l", "c"]] for c, x in fl.groupby("coin")}


def load(book: str, since: str, until: str | None = None):
    f = _fills(book, since, until)
    f["coin"] = f["coin"].str.replace("@bn", "", regex=False)
    bars = {}
    for c in f["coin"].unique():
        fp = ROOT / "data" / "bn" / "live_4h" / f"{c}.parquet"
        b = None
        if fp.exists():
            b = pd.read_parquet(fp); b.index = pd.to_datetime(b["t"], unit="ms", utc=True); b = b[~b.index.duplicated()].sort_index()
        bars[c] = b
    return f, bars


BN_1M_URL = "https://data.binance.vision/data/futures/um/daily/klines/{s}/1m/{s}-1m-{d}.zip"


def load_bn_minutes(coins, start: pd.Timestamp, end: pd.Timestamp, cache: Path | None = None) -> dict[str, pd.DataFrame]:
    """Binance 1-min OHLC from the public daily archive (data.binance.vision; one small zip per coin-day, cached; a day not yet
    published is skipped, so the 24-h window check in replay_minutes drops the orders it would cut). MBN 2026-12-02."""
    import io, time, urllib.request, zipfile
    cache = cache or ROOT / "data" / "bn" / "maker_1m"
    cache.mkdir(parents=True, exist_ok=True)
    out = {}
    for c in coins:
        parts = []
        for d in pd.date_range(start.normalize(), end.normalize(), freq="D").strftime("%Y-%m-%d"):
            fp, miss = cache / f"{c}USDT-{d}.parquet", cache / f"{c}USDT-{d}.missing"
            if not fp.exists():
                # F2HI 12-24: a marker is final only if written >= 3 days after the day (the archive was really absent then); one written
                # while the day was not yet published (12-05/12-06, marked 12-06) must be retried, else the day is a permanent hole.
                if miss.exists() and pd.Timestamp(miss.stat().st_mtime, unit="s", tz="UTC") >= pd.Timestamp(d, tz="UTC") + pd.Timedelta("3D"):
                    continue
                try:
                    b = urllib.request.urlopen(BN_1M_URL.format(s=f"{c}USDT", d=d), timeout=30).read()
                except Exception:
                    miss.touch()
                    continue
                z = zipfile.ZipFile(io.BytesIO(b))
                rows = [r.split(",") for r in z.read(z.namelist()[0]).decode().strip().splitlines() if r[:1].isdigit()]
                pd.DataFrame({"t": [int(r[0]) for r in rows], "h": [float(r[2]) for r in rows], "l": [float(r[3]) for r in rows],
                              "c": [float(r[4]) for r in rows]}).to_parquet(fp)
                time.sleep(0.2)
            parts.append(pd.read_parquet(fp))
        if parts:
            x = pd.concat(parts).drop_duplicates("t").sort_values("t")
            x.index = pd.to_datetime(x["t"], unit="ms", utc=True)
            out[c] = x[["h", "l", "c"]]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="2026-11-29")
    ap.add_argument("--until", default=None)
    ap.add_argument("--venue", default="bn", choices=("bn", "hl"))
    ap.add_argument("--book", action="append", default=None)
    ap.add_argument("--out", default=None)
    ap.add_argument("--minutes", action="store_true", help="Binance: replay on 1-min archive bars (MBN, T9Q-style k0 q3) instead of 4h bars")
    a = ap.parse_args()
    now = pd.Timestamp.now(tz="UTC")
    if a.venue == "hl":
        books = a.book or ["main", "shadow:blend_nested"]
        f, mins = load_hl(books, a.since, a.until)
        d = replay_minutes(f, mins, now=now)
        out = {"venue": "hl", "books": books, "since": a.since, "until": a.until, "spec": "k0 q5 skip, 24 h, HL 1-min, fees 4.5/1.5", "fills_since": int(len(f)),
               "all": score(d, HL_TAKER, HL_MAKER, HL_Q_BP),
               "by_book": {b: score(x.reset_index(drop=True), HL_TAKER, HL_MAKER, HL_Q_BP) for b, x in d.groupby("book")} if len(d) else {},
               "run": now.isoformat(timespec="seconds")}
        print(json.dumps(out, indent=1))
        out_path = "research/maker_forward_hl.json" if a.out is None else a.out
        if out_path:
            (ROOT / out_path).write_text(json.dumps(out, indent=1) + "\n")
        return
    a.book = (a.book or ["shadow:flow@bn"])[0]
    a.out = "research/maker_forward.json" if a.out is None else a.out
    f, bars = load(a.book, a.since, a.until)
    if a.minutes:
        mins = load_bn_minutes(sorted(f["coin"].unique()), f["ts"].min(), now) if len(f) else {}
        d = replay_minutes(f, mins, now=now, q_bp=Q_BP)
        out = {"book": a.book, "since": a.since, "spec": "MBN: k0 q3, rest at the close of the order's minute, fill on a trade-through > 3 bp from the next minute "
               "within 24 h, Binance 1-min archive, fees 5/2", "fills_since": int(len(f)), "minutes": score(d), "run": now.isoformat(timespec="seconds")}
        print(json.dumps(out, indent=1))
        if a.out:
            p = (ROOT / a.out)
            p = p.with_name(p.stem + "_1m.json") if a.out == "research/maker_forward.json" else p
            p.write_text(json.dumps(out, indent=1) + "\n")
        return
    out = {"book": a.book, "since": a.since, "spec": "k0 q3 skip, 24 h, 4h bars", "fills_since": int(len(f)),
           "conservative_first_bar_excluded": score(replay(f, bars, now=now)),
           "optimistic_first_bar_included": score(replay(f, bars, now=now, include_first=True)),
           "run": now.isoformat(timespec="seconds")}
    print(json.dumps(out, indent=1))
    if a.out:
        (ROOT / a.out).write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
