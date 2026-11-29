"""DSL (11-29): spillover of a Binance delisting announcement to the OTHER small coins.
Announcement hours A = DSQ detector hits (is3_dsq2 detector, copied) on every delisted perp, clustered within 6 h into batches (A = the batch's first hit).
Peers at A = live coins (volume in the last 7 d, >= 60 d old, ex BTC/ETH, not settling within 30 d of A) in the bottom tercile of trailing-30-d $vol; benchmark = top-100 by $vol
(equal weight). Market-relative peer return over A+1h..A+1h+24h and +72h (entry at the close of A+1h). Placebo: 300 random hours in the same sample, same construction.
Explore = A <= 2025-06-30. PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dsl -> research/is3/dsl_a.json
b (--lookalike): peers = for each batch coin the 10 live coins nearest in (log 30-d $vol, trailing 30-d return) at A (union), vs the rest of the bottom tercile; placebo = random hours with a random
  delisted-at-some-point coin profile? No: placebo uses the same look-alike rule around the SAME coins at a random hour 30-180 d earlier (same-coin placebo). -> dsl_b.json"""
import json, glob, os, sys, resource
LOOK = "--lookalike" in sys.argv
import numpy as np, pandas as pd

CUT = pd.Timestamp("2025-06-30 23:59", tz="UTC")
H = pd.Timedelta(hours=1); D = pd.Timedelta(days=1)
_info = json.load(open("data/bn/live_exchange_info.json"))
TRADING = {x["symbol"] for x in _info["symbols"] if x.get("status") == "TRADING"}


def detect(qv, S):
    base = qv[(qv.index > S - 240 * H - 30 * 24 * H) & (qv.index <= S - 240 * H)]
    if len(base) < 24 * 20:
        return None
    m = float(base.median())
    if m <= 0:
        return None
    w = qv[(qv.index > S - 240 * H) & (qv.index <= S - 24 * H)]
    hit = w[w > 5 * m]
    return hit.index[0] if len(hit) else None


C, VD, S, AH = {}, {}, {}, {}
for fp in sorted(glob.glob("data/bn/klines_1h_all/*.parquet")):
    sym = os.path.basename(fp)[:-8]
    d = pd.read_parquet(fp, columns=["t", "c", "qv"]); d.index = pd.to_datetime(d.t, unit="ms", utc=True) + H
    d = d[~d.index.duplicated()]
    live = d[d.qv > 0]
    if not len(live):
        continue
    C[sym] = d.c.astype("float32"); VD[sym] = d.qv.resample("1D").sum().astype("float32")
    if sym not in TRADING:
        S[sym] = live.index[-1]
        if S[sym] < pd.Timestamp.now(tz="UTC") - 5 * D:
            a = detect(d.qv, S[sym])
            if a is not None:
                AH[sym] = a
    del d
WC = pd.DataFrame(C).sort_index(); del C
WVD = pd.DataFrame(VD).sort_index().fillna(0); del VD
V30 = WVD.rolling(30, min_periods=20).sum().shift(1)     # through the previous day
V7 = WVD.rolling(7).sum().shift(1)
FIRST = WVD.gt(0).idxmax()
print("loaded", WC.shape, "announcements", len(AH), "rss GB", round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 2), flush=True)

# batches
ah = sorted(AH.items(), key=lambda x: x[1])
batches = []
for s, a in ah:
    if batches and a - batches[-1]["A"] <= 6 * H:
        batches[-1]["syms"].append(s)
    else:
        batches.append({"A": a, "syms": [s]})


def peer_ret(A, excl, like=None):
    day = A.floor("D")
    if day not in V30.index:
        return None
    a = A + H
    out = {}
    if a not in WC.index:
        return None
    cols = [x for x in WC.columns if x not in ("BTCUSDT", "ETHUSDT") and x not in excl and V7.at[day, x] > 0 and FIRST[x] <= day - 60 * D
            and not (x in S and S[x] <= A + 30 * D)]
    v = V30.loc[day, cols].dropna(); v = v[v > 0]
    if len(v) < 60:
        return None
    lo = v[v.rank(pct=True) <= 1 / 3].index; top = v.nlargest(100).index
    if like is not None:
        r30 = (WC.loc[a] / WC.loc[a - 30 * D] - 1) if (a - 30 * D) in WC.index else None
        if r30 is None:
            return None
        lv = np.log(v.astype(float)); rr = r30.reindex(v.index).astype(float)
        f = pd.DataFrame({"lv": lv, "r": rr}).replace([np.inf, -np.inf], np.nan).dropna()
        sel = set()
        for s0 in like:
            if s0 not in V30.columns or not V30.at[day, s0] > 0 or (a - 30 * D) not in WC.index:
                continue
            x0, r0 = np.log(float(V30.at[day, s0])), float(WC.at[a, s0] / WC.at[a - 30 * D, s0] - 1) if WC.at[a - 30 * D, s0] > 0 else np.nan
            if not np.isfinite(r0):
                continue
            dd = ((f.lv - x0) / f.lv.std()) ** 2 + ((f.r - r0) / f.r.std()) ** 2
            sel |= set(dd.nsmallest(10).index)
        if not sel:
            return None
        rest = [x for x in lo if x not in sel]
        out = {}
        for hz in (24, 72):
            b = a + hz * H
            if b not in WC.index:
                return None
            rt = (WC.loc[b, top] / WC.loc[a, top] - 1).dropna().mean()
            out[hz] = float((WC.loc[b, list(sel)] / WC.loc[a, list(sel)] - 1).dropna().mean() - rt)
            out[f"rest{hz}"] = float((WC.loc[b, rest] / WC.loc[a, rest] - 1).dropna().mean() - rt)
        return out
    for hz in (24, 72):
        b = a + hz * H
        if b not in WC.index:
            return None
        rp = (WC.loc[b, lo] / WC.loc[a, lo] - 1).dropna(); rt = (WC.loc[b, top] / WC.loc[a, top] - 1).dropna()
        out[hz] = float(rp.mean() - rt.mean())
    return out


if LOOK:
    rng2 = np.random.default_rng(31); ev, pl = [], []
    for bt in batches:
        if bt["A"] > CUT:
            continue
        r = peer_ret(bt["A"], set(bt["syms"]), like=bt["syms"])
        if r:
            ev.append({"A": bt["A"], **{str(k): v for k, v in r.items()}})
        for k in range(4):
            A2 = bt["A"] - pd.Timedelta(hours=int(rng2.integers(30 * 24, 180 * 24)))
            r2 = peer_ret(A2, set(bt["syms"]), like=bt["syms"])
            if r2:
                pl.append({"A": A2, **{str(k): v for k, v in r2.items()}})
    E, P = pd.DataFrame(ev), pd.DataFrame(pl)
    def st2(v):
        v = pd.Series(v).dropna(); return {"n": int(len(v)), "mean_bp": round(v.mean() * 1e4, 1), "median_bp": round(v.median() * 1e4, 1), "t": round(float(v.mean() / (v.std() / np.sqrt(len(v)))), 2)}
    res = {"lookalike": {k: st2(E[k]) for k in ("24", "72", "rest24", "rest72")}, "same_coin_placebo": {k: st2(P[k]) for k in ("24", "72", "rest24", "rest72")},
           "by_year_72": {int(y): round(g["72"].mean() * 1e4, 1) for y, g in E.groupby(E.A.dt.year)},
           "rss_gb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 2)}
    print(json.dumps(res, indent=1)); json.dump(res, open("research/is3/dsl_b.json", "w"), indent=1); sys.exit(0)
ev = []
for bt in batches:
    if bt["A"] > CUT:
        continue
    r = peer_ret(bt["A"], set(bt["syms"]))
    if r:
        ev.append({"A": bt["A"], "n_batch": len(bt["syms"]), "r24": r[24], "r72": r[72]})
E = pd.DataFrame(ev)
rng = np.random.default_rng(29)
hours = WC.index[(WC.index >= E.A.min()) & (WC.index <= CUT - 4 * D)]
pl = []
for h in rng.choice(hours, 300, replace=False):
    r = peer_ret(pd.Timestamp(h), set())
    if r:
        pl.append({"A": pd.Timestamp(h), "r24": r[24], "r72": r[72]})
P = pd.DataFrame(pl)


def st(v):
    v = pd.Series(v).dropna()
    return {"n": int(len(v)), "mean_bp": round(v.mean() * 1e4, 1), "median_bp": round(v.median() * 1e4, 1), "t": round(float(v.mean() / (v.std() / np.sqrt(len(v)))), 2)}


res = {"batches_explore": len(E), "batch_size_median": float(E.n_batch.median()) if len(E) else None,
       "events": {k: st(E[k]) for k in ("r24", "r72")}, "placebo": {k: st(P[k]) for k in ("r24", "r72")},
       "diff_bp": {k: round((E[k].mean() - P[k].mean()) * 1e4, 1) for k in ("r24", "r72")},
       "by_year": {int(y): {"n": int(len(g)), "r24_bp": round(g.r24.mean() * 1e4, 1), "r72_bp": round(g.r72.mean() * 1e4, 1)} for y, g in E.groupby(E.A.dt.year)},
       "placebo_by_year": {int(y): {"n": int(len(g)), "r24_bp": round(g.r24.mean() * 1e4, 1), "r72_bp": round(g.r72.mean() * 1e4, 1)} for y, g in P.groupby(P.A.dt.year)},
       "by_batch_size": {("1" if k == 1 else "2+"): {"n": int(len(g)), "r24_bp": round(g.r24.mean() * 1e4, 1), "r72_bp": round(g.r72.mean() * 1e4, 1)}
                         for k, g in E.groupby(np.minimum(E.n_batch, 2))},
       "rss_gb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 2)}
print(json.dumps(res, indent=1, default=str))
json.dump({**res, "batches": E.astype(str).to_dict("records")}, open("research/is3/dsl_a.json", "w"), indent=1, default=str)
