"""DSN (11-29): can Binance perp delistings be predicted >= 14 d before settlement from public data, and does shorting the candidates pay?
Daily data built from data/bn/klines_1h_all (resampled at load: lean) + data/bn/funding_all. A 'delisting' = a perp exchangeInfo no longer lists as TRADING, S = last
hour with volume (migrations/renames included: noise, stated). Month starts m in the sample; universe U_m = coins with >= 60 d of history and volume in the last 7 d before m.
a: label = S in (m+14 d, m+104 d]; features at m: trailing-30-d $vol percentile in U_m, 90-d return, age; base rate, precision/recall of bottom-5 % / decile / tercile, AUC.
b: short the bottom $vol decile at m for 30 d (or to S-14 d if earlier), equal weight, market-relative vs the rest of U_m (equal weight, same hold), cost 2 x (5 bp + slippage
   model at the coin's 7-d $vol) and funding received by the short; decile curve of the market-relative 30-d short P&L.
Explore = m <= 2025-06-01 (default); --confirm = m in 2025-07..2026-09 (only after a committed prereg).
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dsn -> research/is3/dsn_ab.json"""
import json, glob, os, sys, resource
import numpy as np, pandas as pd

CONFIRM = "--confirm" in sys.argv
D = pd.Timedelta(days=1)
_info = json.load(open("data/bn/live_exchange_info.json"))
TRADING = {x["symbol"] for x in _info["symbols"] if x.get("status") == "TRADING"}
C, V, S = {}, {}, {}
for fp in sorted(glob.glob("data/bn/klines_1h_all/*.parquet")):
    sym = os.path.basename(fp)[:-8]
    d = pd.read_parquet(fp, columns=["t", "c", "qv"]); d.index = pd.to_datetime(d.t, unit="ms", utc=True)
    live = d[d.qv > 0]
    if not len(live):
        continue
    g = d.resample("1D")
    C[sym] = g.c.last().astype("float32"); V[sym] = g.qv.sum().astype("float32")
    if sym not in TRADING:
        S[sym] = live.index[-1]
    del d
FR = {}
for sym in C:
    ff = f"data/bn/funding_all/{sym}.parquet"
    if os.path.exists(ff):
        g = pd.read_parquet(ff, columns=["time", "fundingRate"])
        FR[sym] = pd.Series(g.fundingRate.to_numpy("float64"), pd.to_datetime(g.time, unit="ms", utc=True)).resample("1D").sum()
WC = pd.DataFrame(C).sort_index(); WV = pd.DataFrame(V).reindex(WC.index).fillna(0); del C, V
WF = pd.DataFrame(FR).reindex(WC.index).fillna(0); del FR
FIRST = WV.gt(0).idxmax()
V30 = WV.rolling(30, min_periods=20).sum(); V7 = WV.rolling(7).sum()
print("loaded", WC.shape, "delisted", len(S), "rss GB", round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 2), flush=True)


def slip(dv):
    return np.clip(3 * np.sqrt(50e6 / np.maximum(dv, 1e4)), 1.5, 25.0) / 1e4


months = pd.date_range("2021-01-01", "2025-06-01", freq="MS", tz="UTC") if not CONFIRM else pd.date_range("2025-07-01", "2026-09-01", freq="MS", tz="UTC")
rows = []
for m in months:
    t0 = m - D          # features from bars closed by m
    if t0 not in WC.index:
        continue
    U = [s for s in WC.columns if FIRST[s] <= m - 60 * D and V7.at[t0, s] > 0 and s not in ("BTCUSDT", "ETHUSDT")
         and not (s in S and S[s] <= m + 14 * D)]          # not already settling within 14 d (announcement may be out)
    v = V30.loc[t0, U].astype(float)
    pct = v.rank(pct=True)
    r90 = (WC.loc[t0, U] / WC.shift(90).loc[t0, U] - 1).astype(float)
    age = (m - FIRST[U]).dt.days
    end = m + 30 * D
    for s in U:
        lab = s in S and m + 14 * D < S[s] <= m + 104 * D
        stop = min(end, S[s].floor("D") - 14 * D) if s in S else end
        if stop <= m:
            stop = m + D
        a, b = m, stop
        if a not in WC.index or b not in WC.index:
            continue
        pa = WC.at[t0, s]; pb = WC.loc[:b, s].dropna()
        if not len(pb) or not pa > 0:
            continue
        ret = float(pb.iloc[-1] / pa - 1)
        fund = float(WF.loc[a:b, s].sum())
        c = 5e-4 + float(slip(V7.at[t0, s] / 7))
        rows.append({"m": m, "sym": s, "lab": lab, "pct": pct[s], "r90": r90[s], "decay": float(v[s] / V30.shift(90).at[t0, s]) if V30.shift(90).at[t0, s] > 0 else np.nan, "age": age[s], "ret": ret, "short": -ret + fund - 2 * c,
                     "fund": fund, "cost": c, "days": (b - a) / D})
X = pd.DataFrame(rows)
X["dec"] = np.minimum((X.pct * 10).astype(int), 9)
mk = X.groupby("m").ret.transform("mean")
X["rel"] = X.short + mk           # short coin minus short of the universe (equal weight, same month)


def auc(score, lab):
    r = pd.Series(score).rank(); n1 = lab.sum(); n0 = len(lab) - n1
    return float((r[lab.values].sum() - n1 * (n1 + 1) / 2) / (n1 * n0)) if n1 and n0 else None


base = float(X.lab.mean())
res = {"sample": "confirm" if CONFIRM else "explore", "months": int(X.m.nunique()), "coin_months": len(X), "delisted_labels": int(X.lab.sum()), "base_rate": round(base, 4),
       "universe_median": int(X.groupby("m").size().median()),
       "auc_low_vol": round(auc(-X.pct.values, X.lab), 3), "auc_low_r90": round(auc(-X.r90.fillna(0).values, X.lab), 3), "auc_young": round(auc(-X.age.values, X.lab), 3)}
for name, q in (("bottom5", .05), ("bottom10", .10), ("bottom33", 1 / 3)):
    sel = X[X.pct <= q]
    res[name] = {"n": len(sel), "precision": round(float(sel.lab.mean()), 4), "lift": round(float(sel.lab.mean() / base), 2) if base else None,
                 "recall": round(float(sel.lab.sum() / max(X.lab.sum(), 1)), 2)}
low = X[X.pct <= .1]
both = X[(X.pct <= .1) & (X.r90 < X.groupby("m").r90.transform("median"))]
res["bottom10_and_r90_below_median"] = {"n": len(both), "precision": round(float(both.lab.mean()), 4), "lift": round(float(both.lab.mean() / base), 2)}
pm = low.groupby("m")[["short", "rel"]].mean()
res["b_bottom10_short"] = {"months": len(pm), "mean_short%": round(pm.short.mean() * 100, 2), "median_short%": round(pm.short.median() * 100, 2),
                          "mean_rel%": round(pm.rel.mean() * 100, 2), "median_rel%": round(pm.rel.median() * 100, 2),
                          "t_rel_month": round(float(pm.rel.mean() / (pm.rel.std() / np.sqrt(len(pm)))), 2),
                          "cost_median_bp": round(low.cost.median() * 1e4, 1), "fund_mean%": round(low.fund.mean() * 100, 2),
                          "by_year_rel%": {int(y): round(float(g.mean() * 100), 2) for y, g in pm.rel.groupby(pm.index.year)},
                          "labelled_in_selection_rel%": round(float(low[low.lab].rel.mean() * 100), 2) if low.lab.any() else None,
                          "unlabelled_in_selection_rel%": round(float(low[~low.lab].rel.mean() * 100), 2)}
dc = X.groupby(["m", "dec"]).rel.mean().unstack()
res["b_decile_rel_mean%"] = {int(k): round(float(v * 100), 2) for k, v in dc.mean().items()}
res["b_decile_rel_t"] = {int(k): round(float(dc[k].mean() / (dc[k].std() / np.sqrt(dc[k].count()))), 2) for k in dc.columns}
res["labelled_rel_by_days_before_S"] = {"n": int(X.lab.sum()), "mean_rel%": round(float(X[X.lab].rel.mean() * 100), 2), "median_rel%": round(float(X[X.lab].rel.median() * 100), 2)}
# c (diagnosis): ORACLE upper bound = perfect knowledge of who is delisted; short each delisted coin over 30-d windows ending 14 / 44 / 74 d before S,
# market-relative vs the equal-weight universe of coins with volume at the window start (ex BTC/ETH), cost + funding as in b
orc = {}
alive = WV.rolling(7).sum() > 0
for lead in (14, 44, 74):
    vals = []
    for s, Sx in S.items():
        b = Sx.floor("D") - lead * D; a = b - 30 * D
        if a not in WC.index or b not in WC.index or (a < months[0]) or (a > months[-1] + 30 * D) or FIRST[s] > a - 60 * D:
            continue
        pa, pb = WC.at[a, s], WC.at[b, s]
        if not (pa > 0 and pb > 0):
            continue
        u = [x for x in WC.columns if alive.at[a, x] and x not in ("BTCUSDT", "ETHUSDT", s)]
        mr = (WC.loc[b, u] / WC.loc[a, u] - 1).dropna().mean()
        c = 5e-4 + float(slip(V7.at[a, s] / 7))
        vals.append(-(pb / pa - 1) + float(WF.loc[a:b, s].sum()) - 2 * c + mr)
    v = pd.Series(vals)
    orc[f"window_ends_S-{lead}d"] = {"n": len(v), "mean_rel%": round(v.mean() * 100, 2), "median_rel%": round(v.median() * 100, 2), "t": round(float(v.mean() / (v.std() / np.sqrt(len(v)))), 2)}
res["c_oracle"] = orc
# d: volume decay as the second feature
X["dpct"] = X.groupby("m").decay.rank(pct=True)
sel = X[(X.pct <= .1) & (X.dpct <= 1 / 3)]
pmd = sel.groupby("m")[["short", "rel"]].mean()
res["d_decay"] = {"auc_decay": round(auc(-X.decay.fillna(1).values, X.lab), 3), "auc_vol_plus_decay": round(auc(-(X.pct + X.dpct.fillna(.5)).values, X.lab), 3),
                  "sel_n": len(sel), "precision": round(float(sel.lab.mean()), 4), "lift": round(float(sel.lab.mean() / base), 2),
                  "months": len(pmd), "mean_rel%": round(pmd.rel.mean() * 100, 2), "median_rel%": round(pmd.rel.median() * 100, 2),
                  "t_rel_month": round(float(pmd.rel.mean() / (pmd.rel.std() / np.sqrt(len(pmd)))), 2),
                  "by_year_rel%": {int(y): round(float(g.mean() * 100), 2) for y, g in pmd.rel.groupby(pmd.index.year)}}
dd = X.dropna(subset=["dpct"]).assign(q=lambda z: np.minimum((z.dpct * 5).astype(int), 4)).groupby(["m", "q"]).rel.mean().unstack()
res["d_decay_quintile_rel_mean%"] = {int(k): round(float(v * 100), 2) for k, v in dd.mean().items()}
res["hand"] = X[X.lab].head(2).astype(str).to_dict("records")
res["rss_gb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 2)
print(json.dumps(res, indent=1, default=str))
json.dump(res, open(f"research/is3/dsn_{'confirm' if CONFIRM else 'ab'}.json", "w"), indent=1, default=str)
