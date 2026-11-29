"""DSN2 (11-29): open interest / positioning (data/bn/metrics_full, 5-min -> daily at load) as selectors for Binance perp delistings 14-104 d ahead.
Same months, universe, label and base rate as is3_dsn.py (copied, not imported: that module runs on import). Explore = m <= 2025-06-01.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dsn2 -> research/is3/dsn2_ab.json"""
import json, glob, os, resource
import numpy as np, pandas as pd

D = pd.Timedelta(days=1)
_info = json.load(open("data/bn/live_exchange_info.json"))
TRADING = {x["symbol"] for x in _info["symbols"] if x.get("status") == "TRADING"}
C, V, S, M = {}, {}, {}, {}
for fp in sorted(glob.glob("data/bn/klines_1h_all/*.parquet")):
    sym = os.path.basename(fp)[:-8]
    d = pd.read_parquet(fp, columns=["t", "c", "qv"]); d.index = pd.to_datetime(d.t, unit="ms", utc=True)
    live = d[d.qv > 0]
    if not len(live):
        continue
    g = d.resample("1D"); C[sym] = g.c.last().astype("float32"); V[sym] = g.qv.sum().astype("float32")
    if sym not in TRADING:
        S[sym] = live.index[-1]
    mf = f"data/bn/metrics_full/{sym}.parquet"
    if os.path.exists(mf):
        x = pd.read_parquet(mf); x.index = pd.to_datetime(x.t, utc=True)
        M[sym] = x[["oiv", "top_acct_ls", "top_pos_ls", "all_acct_ls", "taker_ls"]].resample("1D").mean().astype("float32")
WC = pd.DataFrame(C).sort_index(); WV = pd.DataFrame(V).reindex(WC.index).fillna(0); del C, V
FEAT = {k: pd.DataFrame({s: m[k] for s, m in M.items()}).reindex(WC.index) for k in ("oiv", "top_acct_ls", "top_pos_ls", "all_acct_ls", "taker_ls")}
del M
FIRST = WV.gt(0).idxmax(); V30 = WV.rolling(30, min_periods=20).sum(); V7 = WV.rolling(7).sum()
OI30 = FEAT["oiv"].rolling(30, min_periods=10).mean()
LS30 = {k: FEAT[k].rolling(30, min_periods=10).mean() for k in ("top_acct_ls", "top_pos_ls", "all_acct_ls", "taker_ls")}
print("loaded", WC.shape, "rss GB", round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 2), flush=True)

months = pd.date_range("2021-01-01", "2025-06-01", freq="MS", tz="UTC")
rows = []
for m in months:
    t0 = m - D
    if t0 not in WC.index:
        continue
    U = [s for s in WC.columns if FIRST[s] <= m - 60 * D and V7.at[t0, s] > 0 and s not in ("BTCUSDT", "ETHUSDT") and not (s in S and S[s] <= m + 14 * D)]
    for s in U:
        oi = OI30.at[t0, s] if s in OI30.columns else np.nan
        oi90 = OI30.shift(90).at[t0, s] if s in OI30.columns else np.nan
        rows.append({"m": m, "sym": s, "lab": bool(s in S and m + 14 * D < S[s] <= m + 104 * D), "vol": float(V30.at[t0, s]), "oi": oi,
                     "oi_trend": oi / oi90 if oi90 and oi90 > 0 else np.nan, "oi_per_vol": oi / (V30.at[t0, s] / 30) if V30.at[t0, s] > 0 else np.nan,
                     **{k: (LS30[k].at[t0, s] if s in LS30[k].columns else np.nan) for k in LS30}})
X = pd.DataFrame(rows)
X["covered"] = X.oi.notna()
base_all = float(X.lab.mean())


def auc(score, lab):
    ok = ~np.isnan(score); score, lab = score[ok], lab[ok]
    r = pd.Series(score).rank().values; n1 = lab.sum(); n0 = len(lab) - n1
    return round(float((r[lab].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)), 3) if n1 and n0 else None


res = {"coin_months": len(X), "base_rate_all": round(base_all, 4),
       "a_coverage": {"coin_months_covered": round(float(X.covered.mean()), 3), "labels_covered": round(float(X[X.lab].covered.mean()), 3),
                      "by_year_labels_covered": {int(y): round(float(g.covered.mean()), 2) for y, g in X[X.lab].groupby(X[X.lab].m.dt.year)},
                      "by_year_all_covered": {int(y): round(float(g.covered.mean()), 2) for y, g in X.groupby(X.m.dt.year)}}}
Y = X[X.covered].copy()
base = float(Y.lab.mean()); lab = Y.lab.values
for k in ("vol", "oi", "oi_trend", "oi_per_vol", "top_acct_ls", "top_pos_ls", "all_acct_ls", "taker_ls"):
    Y[k + "_p"] = Y.groupby("m")[k].rank(pct=True)
b = {"base_rate_covered": round(base, 4), "n_covered": len(Y), "labels_covered": int(Y.lab.sum())}
for k in ("vol", "oi", "oi_trend", "oi_per_vol", "top_acct_ls", "top_pos_ls", "all_acct_ls", "taker_ls"):
    p = Y[k + "_p"].values.astype(float)
    lo = Y[Y[k + "_p"] <= .1]; hi = Y[Y[k + "_p"] >= .9]
    b[k] = {"auc_low": auc(-p, lab), "bottom10_prec": round(float(lo.lab.mean()), 4), "bottom10_lift": round(float(lo.lab.mean() / base), 2),
            "top10_prec": round(float(hi.lab.mean()), 4), "top10_lift": round(float(hi.lab.mean() / base), 2)}
comb = (Y.vol_p + Y.oi_p).values
b["vol_plus_oi"] = {"auc_low": auc(-comb, lab)}
sel = Y[(Y.vol_p <= .2) & (Y.oi_p <= .2)]
b["vol_and_oi_bottom20"] = {"n": len(sel), "prec": round(float(sel.lab.mean()), 4), "lift": round(float(sel.lab.mean() / base), 2), "recall": round(float(sel.lab.sum() / Y.lab.sum()), 2)}
res["b"] = b
res["rss_gb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 2)
print(json.dumps(res, indent=1, default=str))
json.dump(res, open("research/is3/dsn2_ab.json", "w"), indent=1, default=str)
