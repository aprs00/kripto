"""DSP (11-29): DSQ placebo robustness. Descriptive (both samples were seen by DSQ; its prereg verdict stays).
a: DSQ events (explore + confirm) and the same-coin placebo re-scored market-relative: rel = short P&L + idx_ret, idx = equal-weight buy-and-hold
   of the top 100 coins by trailing-30-d $vol at entry (ex BTC, ETH and the coin itself), same hours a..b, from data/bn/klines_1h_all.
b: matched live placebo: for each event, the 5 NON-delisted coins (live >= 30 d after b) nearest in (log 30-d $vol, trailing 30-d return) at a,
   short over the same a..b with the same cost/funding model.
The detector, trade window and RNG are copied from is3_dsq2.py (importing it re-runs it); the placebo is regenerated with the same seed and its
counts are checked against dsq_b2.json / dsq_confirm.json.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dsp -> research/is3/dsp_ab.json"""
import json, glob, os, resource
import numpy as np, pandas as pd

CUT = pd.Timestamp("2025-06-30 23:59", tz="UTC")
H = pd.Timedelta(hours=1)
BUCKETS = [(-np.inf, -50, "<-50"), (-50, -10, "-50..-10"), (-10, 5, "-10..5"), (5, np.inf, ">5")]
FEE = 5e-4


def cost(dv):
    return float(np.clip(3 * np.sqrt(50e6 / max(dv, 1e4)), 1.5, 25.0) / 1e4)


def bucket(x):
    for lo, hi, lab in BUCKETS:
        if lo <= x < hi:
            return lab
    return None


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


def trade_ab(px, qv, fr, a, b):
    if b - a < 12 * H or a not in px.index or b not in px.index:
        return None
    pa, pb = float(px.loc[a]), float(px.loc[b])
    if not (pa > 0 and pb > 0):
        return None
    ret = pb / pa - 1; f = float(fr[(fr.index > a) & (fr.index <= b)].sum())
    pre = float(fr[(fr.index > a - 72 * H) & (fr.index <= a)].sum() / 3 * 1e4)
    dv = float(qv[(qv.index > a - 168 * H) & (qv.index <= a)].sum() / 7)
    c = FEE + cost(dv)
    return {"pnl": -ret + f - 2 * c, "ret": ret, "pre_bp": pre, "cost": c, "a": a, "b": b}


_info = json.load(open("data/bn/live_exchange_info.json"))
TRADING = {x["symbol"] for x in _info["symbols"] if x.get("status") == "TRADING"}
C, QV, FR, END = {}, {}, {}, {}
for fp in sorted(glob.glob("data/bn/klines_1h_all/*.parquet")):
    sym = os.path.basename(fp)[:-8]
    d = pd.read_parquet(fp, columns=["t", "c", "qv"]); d.index = pd.to_datetime(d.t, unit="ms", utc=True) + H
    d = d[~d.index.duplicated()]
    live = d[d.qv > 0]
    if not len(live):
        continue
    C[sym] = d.c.astype("float32"); QV[sym] = d.qv.astype("float32"); END[sym] = live.index[-1]
    ff = f"data/bn/funding_all/{sym}.parquet"
    if os.path.exists(ff):
        g = pd.read_parquet(ff); FR[sym] = pd.Series(g.fundingRate.to_numpy(), pd.to_datetime(g.time, unit="ms", utc=True)).sort_index()
print("loaded", len(C), "rss GB", round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 2), flush=True)
WC = pd.DataFrame(C).sort_index().ffill(limit=24 * 3)      # a coin that stops printing keeps its last price 3 d (settlement), then NaN
WQ = pd.DataFrame(QV).reindex(WC.index).fillna(0)
DV30 = WQ.rolling(24 * 30, min_periods=24 * 20).sum()
R30 = WC / WC.shift(24 * 30) - 1
now = pd.Timestamp.now(tz="UTC")


def idx_ret(a, b, excl):
    if a not in DV30.index or b not in WC.index:
        return np.nan
    v = DV30.loc[a].drop(["BTCUSDT", "ETHUSDT", excl], errors="ignore").dropna()
    top = v[v > 0].nlargest(100).index
    r = (WC.loc[b, top] / WC.loc[a, top] - 1).dropna()
    return float(r.mean()) if len(r) >= 50 else np.nan


def run(confirm):
    rng = np.random.default_rng(13)
    ev, pl = [], []
    for sym in sorted(END):
        if sym in TRADING or sym not in FR:
            continue
        px = C[sym]; qv = QV[sym]   # the coin's own rows, as in is3_dsq2
        live = qv[qv > 0]
        if len(live) < 24 * 200:
            continue
        S = END[sym]
        if S > now - pd.Timedelta(days=5) or ((S > CUT) != confirm):
            continue
        fr = FR[sym]
        A = detect(qv, S)
        if A is not None:
            t = trade_ab(px, qv, fr, A + H, S - 24 * H)
            if t:
                ev.append({"sym": sym, "S": S, "bucket": bucket(t["pre_bp"]), **t})
        for k in range(6):
            S2 = S - pd.Timedelta(hours=int(rng.integers(30 * 24, 180 * 24)))
            A2 = detect(qv, S2)
            if A2 is not None:
                t = trade_ab(px, qv, fr, A2 + H, S2 - 24 * H)
                if t:
                    pl.append({"sym": sym, "S": S2, "bucket": bucket(t["pre_bp"]), **t})
    return pd.DataFrame(ev), pd.DataFrame(pl)


def matched(e, k=5):
    out = []
    for _, r in e.iterrows():
        a, b = r.a, r.b
        cand = [s for s in DV30.columns if s != r.sym and END[s] > b + pd.Timedelta(days=30) and s in FR and s not in ("BTCUSDT", "ETHUSDT")]
        x = pd.DataFrame({"lv": np.log(DV30.loc[a, cand].astype(float)), "r30": R30.loc[a, cand].astype(float)}).replace([np.inf, -np.inf], np.nan).dropna()
        x = x[np.isfinite(x.lv)]
        if len(x) < 20 or not np.isfinite(r.lv) or not np.isfinite(r.r30):
            continue
        sd = x.std()
        dist = ((x.lv - r.lv) / sd.lv) ** 2 + ((x.r30 - r.r30) / sd.r30) ** 2
        for s in dist.nsmallest(k).index:
            t = trade_ab(C[s], QV[s], FR[s], a, b)
            if t:
                out.append({"ev": r.sym, "sym": s, "S": r.S, "bucket_ev": r.bucket, "bucket": bucket(t["pre_bp"]), **t})
    return pd.DataFrame(out)


def st(x, col="pnl"):
    if not len(x):
        return {"n": 0}
    v = x[col].dropna()
    return {"n": int(len(v)), "mean%": round(v.mean() * 100, 2), "median%": round(v.median() * 100, 2), "hit": round(float((v > 0).mean()), 2),
            "t": round(float(v.mean() / (v.std() / np.sqrt(len(v)))), 2) if len(v) > 2 else None}


res = {}
for name, conf in (("explore", False), ("confirm", True)):
    ev, pl = run(conf)
    for df in (ev, pl):
        df["idx"] = [idx_ret(a, b, s) for a, b, s in zip(df.a, df.b, df.sym)]
        df["rel"] = df.pnl + df.idx
    ev["lv"] = [np.log(float(DV30.loc[a, s])) if a in DV30.index and DV30.loc[a, s] > 0 else np.nan for a, s in zip(ev.a, ev.sym)]
    ev["r30"] = [float(R30.loc[a, s]) if a in R30.index else np.nan for a, s in zip(ev.a, ev.sym)]
    m = matched(ev)
    m["idx"] = [idx_ret(a, b, s) for a, b, s in zip(m.a, m.b, m.sym)]; m["rel"] = m.pnl + m.idx
    u, pu, mu = ev[ev.bucket == "-10..5"], pl[pl.bucket == "-10..5"], m[m.bucket_ev == "-10..5"]
    res[name] = {"check_counts": {"events": len(ev), "placebo": len(pl), "placebo_uncrowded": len(pu)},
                 "events_uncrowded_raw": st(u), "events_uncrowded_rel": st(u, "rel"), "idx_over_events_median%": round(u.idx.median() * 100, 2),
                 "placebo_uncrowded_raw": st(pu), "placebo_uncrowded_rel": st(pu, "rel"), "idx_over_placebo_median%": round(pu.idx.median() * 100, 2),
                 "matched_live_raw": st(mu), "matched_live_rel": st(mu, "rel"), "matched_live_own_uncrowded_raw": st(mu[mu.bucket == "-10..5"]),
                 "matched_per_event_median_raw%": round(mu.groupby("ev").pnl.mean().median() * 100, 2) if len(mu) else None,
                 "event_minus_matched_mean%": round((u.set_index("sym").pnl - mu.groupby("ev").pnl.mean()).dropna().mean() * 100, 2) if len(mu) else None,
                 "event_minus_matched_median%": round((u.set_index("sym").pnl - mu.groupby("ev").pnl.mean()).dropna().median() * 100, 2) if len(mu) else None,
                 "events_all_raw": st(ev), "events_all_rel": st(ev, "rel"), "placebo_all_raw": st(pl), "placebo_all_rel": st(pl, "rel"),
                 "event_features_median": {"lv": round(float(u.lv.median()), 2), "r30": round(float(u.r30.median()), 3)},
                 "matched_features_median": {"r30": round(float(np.nanmedian([R30.loc[a, s] for a, s in zip(mu.a, mu.sym)])), 3)} if len(mu) else None,
                 "hand": u.head(1)[["sym", "a", "b", "ret", "pnl", "idx", "rel"]].astype(str).to_dict("records")}
    print(name, json.dumps(res[name], indent=1, default=str), flush=True)
res["rss_gb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 2)
json.dump(res, open("research/is3/dsp_ab.json", "w"), indent=1, default=str)
print("rss GB", res["rss_gb"])
