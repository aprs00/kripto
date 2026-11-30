"""V1 a (insilico 11-30): HL top-10 depth (V1E rows, data/is3/v1e_rows.parquet) on weekends vs weekdays and around Binance liquidation-heavy hours.
log depth minus the coin's same-hour-of-day median (coin x hod norm), so intraday seasonality is out. Heavy hour = the coin's BN USDT-M liquidation
notional (both sides) in the 60 min before the snapshot >= its own 95th pct. Recovery: the coin's next 1..3 hourly snapshots after a heavy one.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_v1a -> research/is3/v1a.json"""
import glob, json
import numpy as np, pandas as pd

X = pd.read_parquet("data/is3/v1e_rows.parquet").sort_values(["coin", "ts"]).reset_index(drop=True)
X["ld"] = np.log(X.depth10)
X["dev"] = X.ld - X.groupby(["coin", "hod"]).ld.transform("median")
X["day"] = X.time.dt.floor("D")
X["wkend"] = X.time.dt.dayofweek >= 5
o = {"rows": len(X)}
d = X.groupby(["day", "wkend"]).dev.mean().reset_index()
w, k = d[d.wkend].dev, d[~d.wkend].dev
o["weekend"] = {"days": [int(len(w)), int(len(k))], "dev_weekend": round(float(w.mean()), 3), "dev_weekday": round(float(k.mean()), 3),
                "diff": round(float(w.mean() - k.mean()), 3), "t": round(float((w.mean() - k.mean()) / np.sqrt(w.var() / len(w) + k.var() / len(k))), 2)}
o["weekend_by_coin"] = (X[X.wkend].groupby("coin").dev.mean() - X[~X.wkend].groupby("coin").dev.mean()).round(3).to_dict()
lq = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob("data/bn/liq/*.parquet"))])
lq = lq[lq.sym.str.endswith("USDT") & (lq.status == "FILLED")].copy()
lq["coin"] = lq.sym.str[:-4].replace({"1000PEPE": "kPEPE"})
lq["s"] = lq["T"] // 1000
X["liq60"] = 0.0
for c, g in X.groupby("coin"):
    q = lq[lq.coin == c].sort_values("s")
    if q.empty:
        continue
    cs = np.concatenate([[0.0], np.cumsum(q.ntl.to_numpy())])
    a = np.searchsorted(q.s.to_numpy(), g.ts.to_numpy() - 3600)
    b = np.searchsorted(q.s.to_numpy(), g.ts.to_numpy())
    X.loc[g.index, "liq60"] = cs[b] - cs[a]
X = X[X.time >= "2026-11-17 01:00"]          # liquidation feed starts 11-17
X["heavy"] = X.liq60 >= X.groupby("coin").liq60.transform(lambda s: s.quantile(0.95))
X["heavy"] &= X.liq60 > 0
for lag in (1, 2, 3):
    X[f"dev_p{lag}"] = X.groupby("coin").dev.shift(-lag)
    X[f"gap_p{lag}"] = X.groupby("coin").ts.shift(-lag) - X.ts
H, N = X[X.heavy], X[~X.heavy]
o["heavy_n"] = int(len(H)); o["heavy_coins"] = H.coin.value_counts().to_dict()
o["dev_at_heavy"] = round(float(H.dev.mean()), 3); o["dev_normal"] = round(float(N.dev.mean()), 3)
rng = np.random.default_rng(4)
bs = [H.sample(len(H), replace=True, random_state=int(rng.integers(1e9))).dev.mean() - N.dev.mean() for _ in range(2000)]
o["diff_ci90"] = np.percentile(bs, [5, 95]).round(3).tolist()
o["recovery"] = {f"+{l}h": round(float(H[H[f"gap_p{l}"] < (l + 0.5) * 3600][f"dev_p{l}"].mean()), 3) for l in (1, 2, 3)}
X["lq"] = pd.qcut(X.groupby("coin").liq60.rank(pct=True), 5, labels=False, duplicates="drop")
o["dose_liq_quintile_dev"] = {int(q): [int(len(x)), round(float(x.dev.mean()), 3)] for q, x in X.groupby("lq")}
o["spread_at_heavy_vs_normal_bp"] = [round(float(H.spread_bp.median()), 3), round(float(N.spread_bp.median()), 3)]
json.dump(o, open("research/is3/v1a.json", "w"), indent=1, default=float)
print(json.dumps(o, indent=1, default=float))
