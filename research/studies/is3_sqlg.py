"""SQLG b/c (insilico 2026-11-30): forward controls for the retail-ratio squeeze flag. b: every unique (coin, held day) where a live $1,000/shadow BN book
held an alt short at the day's start (fills cumulated); flag = retail all_acct_ls 2 days before the held day (= SQP lag 1, live-usable) < 1.6253; squeeze =
day high / previous close > 1.3 or close-to-close > 3 x 30-d vol (data/bn/live_4h). c: power: history rates by the same flag (SQP held-out sample, lag 1)
and the live coin-day rate per month -> months until a forward difference reaches z > 2 with 80 % power.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_sqlg -> research/is3/sqlg_bc.json"""
import json
import sqlite3

import numpy as np
import pandas as pd

from scripts.squeeze_ledger import RETAIL_THR, bars, retail_ratio
from research.studies.is3_sqp import build


def main():
    con = sqlite3.connect("file:state/paper.db?mode=ro", uri=True)
    f = pd.read_sql("select ts, book, coin, size from fills", con)
    f = f[(f.book.str.endswith("@bn") | (f.book == "main_bn")) & ~f.book.str.startswith("small:") & (f.coin != "BTC")]
    f["ts"] = pd.to_datetime(f.ts, utc=True)
    cd = set()
    for (book, coin), g in f.groupby(["book", "coin"]):
        q = g.set_index("ts")["size"].sort_index().cumsum()
        days = pd.date_range(q.index[0].ceil("D"), pd.Timestamp.now(tz="UTC").floor("D") - pd.Timedelta(days=1), freq="D")
        for d in days:
            v = q[q.index < d]
            if len(v) and v.iloc[-1] < 0:
                cd.add((coin, d))
    rows = []
    for coin, d in sorted(cd):
        b = bars(coin)
        if b is None:
            continue
        dc = b.groupby((b.index - pd.Timedelta(seconds=1)).floor("D")).last()      # daily close from 4h closes (close-time index)
        if d not in dc.index or (d - pd.Timedelta(days=1)) not in dc.index:
            continue
        p0 = dc[d - pd.Timedelta(days=1)]
        day = b[(b.index > d) & (b.index <= d + pd.Timedelta(days=1))]
        r = dc.pct_change()
        vol = r[r.index < d].tail(30).std()
        hi = float(day.max()) if len(day) else np.nan      # 4h closes: a lower bound of the true high
        sq = bool((hi / p0 - 1 > 0.30) or (dc[d] / p0 - 1 > 3 * vol))
        rl = retail_ratio(coin, d, 2)
        rows.append({"coin": coin, "day": str(d.date()), "retail_lag": rl, "flag": bool(rl < RETAIL_THR) if rl == rl else None, "sq": sq})
    L = pd.DataFrame(rows)
    out = {"live_coin_days": int(len(L)), "days": int(L.day.nunique()) if len(L) else 0, "with_ratio": int(L.flag.notna().sum()) if len(L) else 0}
    if len(L):
        g = L.dropna(subset=["flag"]).groupby("flag").sq.agg(["mean", "size", "sum"])
        out["live_by_flag"] = {str(k): {"rate": round(float(v["mean"]), 4), "n": int(v["size"]), "squeezes": int(v["sum"])} for k, v in g.iterrows()}
        out["live_squeezes"] = L[L.sq].to_dict("records")
    H = build("2024-01-01", "2026-11-01")
    H = H[H.coin != "BTC"].copy()
    H["sq"] = ((H.hi_move > 0.30) | (H.ret > 3 * H.vol30)).astype(float)
    H["rl1"] = [retail_ratio(c, pd.Timestamp(d), 2) for c, d in zip(H.coin, H.day)]
    H = H.dropna(subset=["rl1"])
    p1, p0 = H[H.rl1 < RETAIL_THR].sq.mean(), H[H.rl1 >= RETAIL_THR].sq.mean()
    share = float((H.rl1 < RETAIL_THR).mean())
    per_month = out["with_ratio"] / max(1, out["days"]) * 30.4
    pbar = share * p1 + (1 - share) * p0
    need = (2.0 + 0.84) ** 2 * pbar * (1 - pbar) * (1 / share + 1 / (1 - share)) / (p1 - p0) ** 2
    out["history_2024_26"] = {"rate_flagged": round(float(p1), 4), "rate_unflagged": round(float(p0), 4), "flag_share": round(share, 3), "n": int(len(H))}
    out["power"] = {"coin_days_needed": int(need), "live_coin_days_per_month": round(per_month, 1), "months": round(need / per_month, 1) if per_month else None}
    print(json.dumps({k: v for k, v in out.items() if k != "live_squeezes"}, default=str))
    json.dump(out, open("research/is3/sqlg_bc.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
