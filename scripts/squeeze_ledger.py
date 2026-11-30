"""Forward squeeze ledger (insilico SQT/SQF 2026-11-30): for every live Binance book, every 4h close where a short's weight (notional / book equity)
exceeds K x its weight at the book's last rebalance, and what trimming it back to that weight (+10 bp) would have saved by the next rebalance
(at the next rebalance the trimmed position is assumed restored to what live then held). Reads state/paper.db (fills, equity) read-only and
data/bn/live_4h (4h bars, open-time ms; close = open + 4 h). Descriptive: no paper book trims anything (paper.rebalance has no intraday trim).
  .venv/bin/python -m scripts.squeeze_ledger [--k 2] [--book <name>] [--json out.json]"""
import argparse
import json
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
COST = 0.001


def simulate(qty: pd.Series, px: pd.Series, eq: pd.Series, rebal: list, K: float = 2.0) -> dict:
    """qty, px, eq: series on the same 4h close grid (live position in coins, close, book equity). rebal: grid times at which the book
    rebalanced (the reference weight is the coin's weight then; the trim state resets to live's qty). Returns saved USD and the trims."""
    rebal = set(rebal)
    saved, trims = 0.0, []
    q_trim = ref_w = p_prev = q_prev = None
    for ts in qty.index:
        q, p, e = float(qty.at[ts]), float(px.at[ts]), float(eq.at[ts])
        if not (np.isfinite(p) and np.isfinite(e) and e > 0):
            continue
        if p_prev is not None:
            saved += (q_trim - q_prev) * (p - p_prev)      # trimmed path minus live over the 4h step just ended
        if q_trim is None or ts in rebal:
            if q_trim is not None and q_trim != q_prev:
                saved -= abs(q_trim - q_prev) * p * COST   # the rebalance has to restore the part that was cut
            q_trim, ref_w = q, q * p / e
        elif q != q_prev:
            q_trim += q - q_prev                            # live traded off the rebalance grid: follow the trade
        if q < 0 and ref_w < 0 and q_trim * p / e < K * ref_w:
            keep = ref_w * e / p
            saved -= abs(q_trim - keep) * p * COST
            trims.append({"ts": str(ts), "px": p, "w_then": round(q_trim * p / e, 4), "w_ref": round(ref_w, 4), "cut_qty": round(keep - q_trim, 4)})
            q_trim = keep
        p_prev, q_prev = p, q
    return {"saved_usd": round(saved, 4), "trims": trims}


def load(db: Path):
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    fills = pd.read_sql("select ts, book, coin, size, reason from fills where book like '%@bn' or book like '%main_bn'", con)
    eq = pd.read_sql("select ts, book, equity from equity where book like '%@bn' or book like '%main_bn'", con)
    fills["ts"] = pd.to_datetime(fills.ts, utc=True)
    eq["ts"] = pd.to_datetime(eq.ts, utc=True)
    return fills, eq


def bars(coin: str):
    f = ROOT / "data" / "bn" / "live_4h" / f"{coin}.parquet"
    if not f.exists():
        return None
    d = pd.read_parquet(f, columns=["t", "c"])
    return pd.Series(d.c.astype(float).to_numpy(), index=pd.to_datetime(d.t, unit="ms", utc=True) + pd.Timedelta(hours=4)).sort_index()


RETAIL_THR = 1.6253   # SQP prereg threshold (explore 20th pct of carry alt shorts' all_acct_ls)
_RL: dict = {}


def retail_ratio(coin: str, day, lag: int = 1, mdir: Path | None = None) -> float:
    """Binance retail account long/short ratio (all_acct_ls, last 5-min print) of the UTC day `lag` days before `day` (SQP/SQR feature;
    lag 1 = what live can know: metrics come from next-day archives). NaN when the coin has no metrics file or no print that day."""
    mdir = mdir or ROOT / "data" / "bn" / "metrics_full"
    key = (str(mdir), coin)
    if key not in _RL:
        f = mdir / f"{coin}USDT.parquet"
        if not f.exists():
            _RL[key] = None
        else:
            d = pd.read_parquet(f, columns=["t", "all_acct_ls"])
            t = pd.to_datetime(d.t, utc=True)
            _RL[key] = d.all_acct_ls.groupby(t.dt.floor("D").to_numpy()).last()
    s = _RL[key]
    if s is None:
        return float("nan")
    k = pd.Timestamp(day).tz_convert("UTC").floor("D") - pd.Timedelta(days=lag) if pd.Timestamp(day).tzinfo else pd.Timestamp(day).floor("D") - pd.Timedelta(days=lag)
    k = k.tz_localize(None) if k.tzinfo else k
    idx = s.index.tz_localize(None) if getattr(s.index, "tz", None) is not None else s.index
    v = pd.Series(s.to_numpy(), idx).get(k)
    return float(v) if v is not None else float("nan")


def book_ledger(fills: pd.DataFrame, eq: pd.DataFrame, book: str, K: float) -> dict:
    f = fills[fills.book == book].sort_values("ts")
    e = eq[eq.book == book].set_index("ts").equity.sort_index()
    rows, missing = [], []
    reb_ts = f[f.reason.str.startswith("bar")].ts.dt.floor("4h").unique()
    for coin, g in f.groupby("coin"):
        q = g.set_index("ts")["size"].cumsum()
        if (q < 0).sum() == 0:
            continue
        b = bars(coin)
        if b is None:
            missing.append(coin)
            continue
        grid = b.index[(b.index >= q.index[0].floor("4h")) & (b.index <= b.index[-1])]
        if not len(grid):
            continue
        q4 = q.groupby(q.index.floor("4h")).last()          # fills at :10 after a bar close belong to that close (held over the next 4 h)
        qq = q4.reindex(q4.index.union(grid)).ffill().reindex(grid).fillna(0.0)
        ee = e.reindex(e.index.union(grid)).ffill().reindex(grid)
        r = simulate(qq, b.reindex(grid), ee, [t for t in reb_ts if t in set(grid)], K)
        if r["trims"]:
            t0 = pd.Timestamp(r["trims"][0]["ts"])
            rl = {f"retail_ls_lag{k}": round(retail_ratio(coin, t0, k), 3) for k in (1, 2)}
            # lag k = k days before the held (trim) day. lag 1 = the decision day = SQP's lag 0 (its archive arrives a day late, live cannot
            # use it); lag 2 = SQP's lag 1 = the live-usable state. The flag uses lag 2.
            rl["retail_flag"] = bool(rl["retail_ls_lag2"] < RETAIL_THR) if rl["retail_ls_lag2"] == rl["retail_ls_lag2"] else None
            rows.append({"coin": coin, **rl, **r})
    eq0 = float(e.iloc[0]) if len(e) else np.nan
    tot = sum(x["saved_usd"] for x in rows)
    return {"book": book, "events": sum(len(x["trims"]) for x in rows), "coins": len(rows), "saved_usd": round(tot, 2),
            "saved_pct_start_equity": round(tot / eq0 * 100, 2) if eq0 == eq0 else None, "missing_bars": missing,
            "by_coin": sorted(rows, key=lambda x: -abs(x["saved_usd"]))}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=float, default=2.0)
    ap.add_argument("--book")
    ap.add_argument("--db", default=str(ROOT / "state" / "paper.db"))
    ap.add_argument("--json")
    a = ap.parse_args(argv)
    fills, eq = load(Path(a.db))
    books = [a.book] if a.book else sorted(fills.book.unique())
    out = [book_ledger(fills, eq, b, a.k) for b in books]
    for o in out:
        top = ", ".join(f"{x['coin']} {x['saved_usd']:+.0f} (retail lag2 {x['retail_ls_lag2']}{' FLAG' if x['retail_flag'] else ''})" for x in o["by_coin"][:3])
        print(f"{o['book']:28s} events {o['events']:3d} coins {o['coins']:2d} saved {o['saved_usd']:+9.2f} USD ({o['saved_pct_start_equity']}%)  {top}"
              + (f"  [no 4h bars: {len(o['missing_bars'])}]" if o["missing_bars"] else ""))
    if a.json:
        Path(a.json).write_text(json.dumps({"k": a.k, "books": out}, indent=1, default=str))


if __name__ == "__main__":
    main()
