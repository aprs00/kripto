"""SPDP: split disaster pre-read. Per-name P&L of split@hl / split@bn since start (cash flows + open size x last mark),
the component books' live returns over the same window, and the replica-distribution percentile (form c).
    PYTHONPATH=. .venv/bin/python -m research.studies.is3_spdp a
"""
import json
import sys

import pandas as pd

from kripto import paper as P

START = "2026-12-01T20:00:00Z"


def last_mark(venue, coin):
    f = f"data/hl/candles_1h/{coin}.parquet" if venue == "hl" else f"data/bn/live_4h/{coin}.parquet"
    try:
        d = pd.read_parquet(f, columns=["t", "c"])
        return float(d["c"].iloc[-1]), int(d["t"].iloc[-1])
    except Exception:
        return None, None


def per_name(store, book):
    venue = book.split("@")[1]
    df = pd.DataFrame(store.q("select ts, coin, size, px, fee, reason from fills where book=?", book),
                      columns=["ts", "coin", "size", "px", "fee", "reason"])
    df["cash"] = -df["size"] * df["px"] - df["fee"]
    df["ladder"] = df["reason"].str.startswith("ladder")
    rows = []
    for coin, g in df.groupby("coin"):
        size = g["size"].sum()
        m, t = last_mark(venue, coin.split("@")[0])
        if abs(size) * (m or 0) < 1e-6:
            m = m or g["px"].iloc[-1]
        if m is None:
            m = g["px"].iloc[-1]
        rows.append(dict(coin=coin, pnl=g["cash"].sum() + size * m, open_usd=size * m, n=len(g),
                         fees=g["fee"].sum(), ladder_pnl=(g.loc[g.ladder, "cash"].sum()
                         + g.loc[g.ladder, "size"].sum() * m) if g.ladder.any() else 0.0))
    return pd.DataFrame(rows).sort_values("pnl")


def book_ret(store, book, since=START):
    e = pd.DataFrame(store.q("select ts, equity from equity where book=? and ts>=? order by ts", book, since),
                     columns=["ts", "eq"])
    return None if e.empty else (e.eq.iloc[-1] / e.eq.iloc[0] - 1, e.ts.iloc[0], e.ts.iloc[-1])


def form_a():
    s = P.Store()
    out = {}
    for b in ["split@hl", "split@bn"]:
        d = per_name(s, b)
        fund = sum(r[0] for r in s.q("select amount from funding where book=?", b))
        eq = s.q("select equity from equity where book=? order by ts desc limit 1", b)[0][0]
        tot = d.pnl.sum()
        print(f"== {b}: equity {eq:.2f}, sum per-name trade pnl {tot:.2f} + funding {fund:.2f} = {tot + fund:.2f} (vs eq-500 {eq - 500:.2f})")
        print(d.head(6).round(2).to_string(index=False))
        print(d.tail(4).round(2).to_string(index=False))
        neg = d.loc[d.pnl < 0, "pnl"].sum()
        out[b] = dict(equity=eq, trade_pnl=round(tot, 2), funding=round(fund, 2), ladder_pnl=round(d.ladder_pnl.sum(), 2),
                      gross_losses=round(neg, 2), top5_loss_share_of_net=round(d.pnl.head(5).sum() / tot, 2) if tot < 0 else None,
                      top5=d.head(5)[["coin", "pnl"]].round(2).values.tolist(), best3=d.tail(3)[["coin", "pnl"]].round(2).values.tolist(),
                      n_names=len(d))
    json.dump(out, open("research/is3/spdp_a.json", "w"), indent=1)


if __name__ == "__main__":
    {"a": form_a}[sys.argv[1]]()
