"""SQZ c (insilico 11-29): live now. main_bn and small:main_bn positions (positions table, read-only) x marks (live 4h last close) joined to live 7-d mean funding per day
(venue_bn.funding_panel): coins with |f7| > 50 bp/d (and > 10 bp/d for shorts), side, weight. Tail size: from bnall 1d history (2021-26, top-30 universe coin-days in the same bucket and
side), the 1st-percentile 7-d signed return (adverse to the side) -> today's weight x that move = the 7-d tail the book carries in those names.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_sqz_c -> research/is3/sqz_c.json"""
import json, sqlite3
import numpy as np, pandas as pd
from kripto import data, venue_bn
from kripto.strategies import universe

con = sqlite3.connect("file:state/paper.db?mode=ro", uri=True)
pos = pd.read_sql("select book, coin, size from positions where book in ('main_bn','small:main_bn') and abs(size) > 0", con)
eq = {b: float(pd.read_sql("select equity from equity where book=? order by ts desc limit 1", con, params=(b,)).equity.iloc[0]) for b in pos.book.unique()}
coins = sorted(pos.coin.unique())
idx = pd.date_range(pd.Timestamp.now("UTC").floor("4h") - pd.Timedelta(days=8), pd.Timestamp.now("UTC").floor("4h"), freq="4h")
F = venue_bn.funding_panel(coins, idx)
f7 = F.loc[F.index >= idx[-1] - pd.Timedelta(days=7)].sum() / 7
marks = {}
for c in coins:
    try:
        df = pd.read_parquet(f"data/bn/live_4h/{c}.parquet"); marks[c] = float(df["c"].iloc[-1])
    except Exception:
        marks[c] = np.nan
pos["w"] = pos.apply(lambda r: r["size"] * marks[r["coin"]] / eq[r["book"]], axis=1)
pos["f7_bp_d"] = pos.coin.map(f7 * 1e4)
# historical adverse 7-d tail by bucket x side
p = data.load_panel("bnall", "1d"); c = p["close"]; fu = p["funding"].reindex(index=c.index, columns=c.columns)
hf7 = fu.rolling(7, min_periods=5).mean(); u = universe(p, 30)
fwd = (c.shift(-7) / c - 1)
tails = {}
for nm, m in (("<-50", hf7 < -0.005), ("-50..-10", (hf7 >= -0.005) & (hf7 < -0.001)), ("mid", hf7.abs() <= 0.001), (">+10", hf7 > 0.001)):
    x = fwd.where(m & u).loc["2021":].stack().dropna()
    tails[nm] = {"n": int(len(x)), "q01_long_adverse%": round(float(x.quantile(0.01) * 100), 1), "q99_short_adverse%": round(float(x.quantile(0.99) * 100), 1)}
bucket = lambda v: "<-50" if v < -50 else "-50..-10" if v < -10 else "mid" if v <= 10 else ">+10"
pos["bucket"] = pos.f7_bp_d.apply(lambda v: bucket(v) if pd.notna(v) else "na")
pos["tail7d_pct_of_eq"] = pos.apply(lambda r: (r["w"] * (tails[r["bucket"]]["q01_long_adverse%"] if r["w"] > 0 else tails[r["bucket"]]["q99_short_adverse%"])) if r["bucket"] in tails else np.nan, axis=1)
out = {"asof": str(idx[-1]), "equity": eq, "tails_hist": tails, "books": {}}
for b, g in pos.groupby("book"):
    ext = g[g.bucket.isin(["<-50", ">+10"])]
    out["books"][b] = {"n_pos": len(g), "gross": round(float(g.w.abs().sum()), 3), "extreme_gross": round(float(ext.w.abs().sum()), 3),
                       "extreme_names": ext[["coin", "w", "f7_bp_d", "bucket", "tail7d_pct_of_eq"]].round(4).to_dict("records"),
                       "tail7d_extreme_pct": round(float(ext.tail7d_pct_of_eq.sum()), 2)}
    print(b, json.dumps(out["books"][b]))
print("hist tails", tails)
json.dump(out, open("research/is3/sqz_c.json", "w"), indent=1, default=str)
