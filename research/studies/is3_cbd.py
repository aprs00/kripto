"""CBD (insilico 2026-11-30): shadow:carry@bn live drawdown. a: per-coin P&L since the book started = position x last mark - sum(fill size x px)
(fees and funding separately), marks = last close of data/bn/live_4h/<COIN>.parquet (the venue's own 4h bars)."""
import json
import sqlite3
import sys

import pandas as pd

BOOK = sys.argv[1] if len(sys.argv) > 1 else "shadow:carry@bn"


def mark(coin: str):
    for f in (f"data/bn/live_4h/{coin}.parquet", f"data/bn/live_4h/{coin}USDT.parquet"):
        try:
            d = pd.read_parquet(f)
            col = "c" if "c" in d else "close"
            return float(d[col].iloc[-1]), str(d.index[-1] if not "t" in d else pd.to_datetime(d.t.iloc[-1], unit="ms"))
        except Exception:
            continue
    return None, None


def main():
    con = sqlite3.connect("file:state/paper.db?mode=ro", uri=True)
    f = pd.read_sql("select * from fills where book=?", con, params=(BOOK,))
    pos = pd.read_sql("select coin, size from positions where book=?", con, params=(BOOK,)).set_index("coin")["size"]
    fund = pd.read_sql("select coin, sum(amount) a from funding where book=? group by coin", con, params=(BOOK,)).set_index("coin")["a"]
    eq = pd.read_sql("select ts, equity, gross from equity where book=? order by ts", con, params=(BOOK,))
    rows = []
    for coin, g in f.groupby("coin"):
        m, mt = mark(coin)
        p = float(pos.get(coin, 0.0))
        cost = float((g["size"] * g["px"]).sum())
        val = p * m if (m is not None and p != 0) else 0.0
        if p != 0 and m is None:
            val = float("nan")
        rows.append(dict(coin=coin, pos=p, mark=m, notional=round(p * m, 2) if m and p else 0.0, price_pnl=round(val - cost, 2),
                         fees=round(float(g["fee"].sum()), 2), funding=round(float(fund.get(coin, 0.0)), 2), n_fills=len(g),
                         first=g.ts.min()[:16], last=g.ts.max()[:16]))
    r = pd.DataFrame(rows).sort_values("price_pnl")
    out = {"book": BOOK, "equity_first_last": [eq.iloc[0].to_dict(), eq.iloc[-1].to_dict()], "sum_price_pnl": round(float(r.price_pnl.sum()), 2),
           "worst": r.head(8).to_dict("records"), "best": r.tail(4).to_dict("records"),
           "long_short_price_pnl": {"long_now": round(float(r[r.pos > 0].price_pnl.sum()), 2), "short_now": round(float(r[r.pos < 0].price_pnl.sum()), 2),
                                    "closed": round(float(r[r.pos == 0].price_pnl.sum()), 2)}}
    print(json.dumps(out, indent=1, default=str))
    return out


if __name__ == "__main__":
    o = main()
    json.dump(o, open(f"research/is3/cbd_a_{BOOK.split(':')[-1].replace('@', '_')}.json", "w"), indent=1, default=str)
