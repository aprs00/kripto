"""V1E (insilico 11-30): liquidity withdrawal on HL's own book (R11). Hourly top-10 L2 snapshots (data/hl/l2, collector + fill snapshots: first per coin-hour)
-> depth state; outcomes from HL flow minute closes (data/hl/flow, ffilled) starting at the first full minute after the snapshot.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_v1e [a|b|c] [--end YYYY-MM-DD] -> research/is3/v1e_<form>.json"""
import glob, json, sys
import numpy as np, pandas as pd

END = sys.argv[sys.argv.index("--end") + 1] if "--end" in sys.argv else "2026-11-30"
START = "2026-11-09"


def snapshots(end=END) -> pd.DataFrame:
    rows = []
    for f in sorted(glob.glob("data/hl/l2/*.jsonl")):
        day = f.split("/")[-1][:10]
        if day < START or day >= end:
            continue
        for line in open(f):
            try:
                r = json.loads(line)
                b, a = r["bids"], r["asks"]
                bid, ask = float(b[0][0]), float(a[0][0])
            except Exception:
                continue
            mid = (bid + ask) / 2
            bd = sum(float(p) * float(s) for p, s, *_ in b)
            ad = sum(float(p) * float(s) for p, s, *_ in a)
            # depth within 25 bp of mid (truncated by 10 levels): the part a taker of a few $k actually meets
            b25 = sum(float(p) * float(s) for p, s, *_ in b if float(p) >= mid * (1 - 25e-4))
            a25 = sum(float(p) * float(s) for p, s, *_ in a if float(p) <= mid * (1 + 25e-4))
            span = (float(a[-1][0]) - float(b[-1][0])) / mid * 1e4
            rows.append({"ts": int(r["ts"]), "coin": r["coin"], "mid": mid, "spread_bp": (ask - bid) / mid * 1e4, "bid10": bd, "ask10": ad,
                         "b25": b25, "a25": a25, "span10_bp": span, "nb": len(b), "na": len(a)})
    S = pd.DataFrame(rows)
    S["hour"] = S.ts // 3600
    S = S.sort_values("ts").groupby(["coin", "hour"], as_index=False).first()
    return S


def minutes(end=END) -> dict:
    out = {}
    fs = [f for f in sorted(glob.glob("data/hl/flow/*.parquet")) if f.split("/")[-1][:10] < end]
    D = pd.concat([pd.read_parquet(f, columns=["coin", "minute", "c", "buy_ntl", "sell_ntl"]) for f in fs])
    for c, g in D.groupby("coin"):
        g = g.drop_duplicates("minute", keep="last").set_index("minute").sort_index()
        idx = np.arange(g.index[0], g.index[-1] + 1)
        out[c] = pd.DataFrame({"c": g["c"].reindex(idx).ffill(), "ntl": (g.buy_ntl + g.sell_ntl).reindex(idx).fillna(0.0),
                               "imb": (g.buy_ntl - g.sell_ntl).reindex(idx).fillna(0.0)}, index=idx)
    return out


def build(end=END) -> pd.DataFrame:
    S = snapshots(end)
    M = minutes(end)
    S = S[S.coin.isin(M)].copy()
    S["depth10"] = S.bid10 + S.ask10
    S["depth25"] = S.b25 + S.a25
    out = []
    for c, g in S.groupby("coin"):
        g = g.sort_values("ts").copy()
        m = M[c]
        t_min = g.ts // 60
        for k in ("depth10", "depth25", "spread_bp"):
            # trailing-72h median of the coin's OWN earlier snapshots (strictly before this one), >= 24 of them
            s = pd.Series(g[k].to_numpy(), index=pd.to_datetime(g.ts, unit="s", utc=True))
            med = s.shift(1).rolling("72h", min_periods=24).median()
            g[f"rel_{k}"] = np.log(s.to_numpy() / med.to_numpy())
        c_at = lambda mm: m["c"].reindex(mm).to_numpy()
        e0 = t_min + 1                      # entry: close of the first full minute after the snapshot
        g["p0"] = c_at(e0)
        for h in (60, 180):
            g[f"r{h}"] = c_at(e0 + h) / g.p0 - 1
        g["r_prev60"] = g.p0 / c_at(e0 - 61) - 1 if False else c_at(t_min) / c_at(t_min - 60) - 1   # last hour BEFORE the snapshot
        # trailing 24 h realised vol of 5-min returns before the snapshot (known at the decision)
        cc = m["c"]
        r5 = cc.iloc[::5].pct_change()
        vol = r5.rolling(288, min_periods=200).std().shift(1)
        g["vol24"] = vol.reindex((t_min // 5) * 5, method="ffill").to_numpy() * np.sqrt(12)        # per-hour scale
        nt = m["ntl"]
        cs = nt.cumsum()
        g["ntl_prev60"] = cs.reindex(t_min).to_numpy() - cs.reindex(t_min - 60).to_numpy()
        g["ntl_next60"] = cs.reindex(e0 + 60).to_numpy() - cs.reindex(e0).to_numpy()
        g["imb_book"] = (g.b25 - g.a25) / (g.b25 + g.a25 + 1e-9)
        out.append(g)
    X = pd.concat(out).dropna(subset=["rel_depth10", "r60", "vol24", "p0"])
    X = X[X.vol24 > 0]
    X["time"] = pd.to_datetime(X.ts, unit="s", utc=True)
    X["hod"] = X.time.dt.hour
    return X.reset_index(drop=True)


def form_a():
    X = build()
    o = {"rows": len(X), "coins": sorted(X.coin.unique().tolist()), "first": str(X.time.min()), "last": str(X.time.max()),
         "snap_sec_in_hour_q": np.percentile(X.ts % 3600, [5, 50, 95]).round().tolist(),
         "per_coin": X.groupby("coin").size().to_dict(),
         "rel_depth10_q": np.percentile(X.rel_depth10, [5, 25, 50, 75, 95]).round(3).tolist(),
         "corr_rel_depth10_logvol24": round(float(np.corrcoef(X.rel_depth10, np.log(X.vol24))[0, 1]), 3),
         "corr_rel_depth10_abs_prev": round(float(X.rel_depth10.corr(X.r_prev60.abs())), 3),
         "spread_bp_med": X.groupby("coin").spread_bp.median().round(2).to_dict(),
         "depth25_share_of_10": round(float((X.depth25 / X.depth10).median()), 3)}
    # causality: the features of rows before the cut are identical when the data after the cut are dropped
    Y = build(end="2026-11-24")
    k = ["coin", "ts", "rel_depth10", "vol24", "r_prev60", "ntl_prev60"]
    a = X[X.time < "2026-11-23"][k].sort_values(["coin", "ts"]).reset_index(drop=True)
    b = Y[Y.time < "2026-11-23"][k].sort_values(["coin", "ts"]).reset_index(drop=True)
    o["causal_ok"] = bool(len(a) == len(b) and np.allclose(a[k[2:]].to_numpy(float), b[k[2:]].to_numpy(float), equal_nan=True))
    o["causal_rows"] = [len(a), len(b)]
    # one hand-checked row printed in full
    row = X[(X.coin == "BTC")].iloc[100]
    o["hand_row"] = {k2: (str(v) if not isinstance(v, (int, float, np.floating, np.integer)) else float(v)) for k2, v in row.items()}
    json.dump(o, open("research/is3/v1e_a.json", "w"), indent=1, default=str)
    print(json.dumps(o, indent=1, default=str))
    X.to_parquet("data/is3/v1e_rows.parquet")



def design(X, cols, fe=True):
    parts = [np.ones(len(X))[:, None]] + [X[c].to_numpy(float)[:, None] for c in cols]
    if fe:
        parts += [pd.get_dummies(X.coin, drop_first=True, dtype=float).to_numpy(), pd.get_dummies(X.hod // 4, drop_first=True, dtype=float).to_numpy()]
    return np.hstack(parts)


def ols(y, A):
    b, *_ = np.linalg.lstsq(A, y, rcond=None)
    res = y - A @ b
    return b, 1 - res.var() / y.var()


def form_b(X=None, tag="b"):
    X = pd.read_parquet("data/is3/v1e_rows.parquet") if X is None else X
    X = X.copy()
    X["y"] = np.log(X.r60.abs() + 1e-5)
    X["lvol"] = np.log(X.vol24)
    X["lntl"] = np.log(X.ntl_prev60 + 1) - X.groupby("coin").ntl_prev60.transform(lambda s: np.log(s + 1).median())
    X["lprev"] = np.log(X.r_prev60.abs() + 1e-5)
    X["day"] = X.time.dt.floor("D")
    X = X.dropna(subset=["y", "lvol", "rel_depth10", "rel_spread_bp", "lntl", "lprev"])
    base_cols = ["lvol", "lprev", "lntl"]
    b0, r2_0 = ols(X.y.to_numpy(), design(X, base_cols))
    b1, r2_1 = ols(X.y.to_numpy(), design(X, base_cols + ["rel_depth10"]))
    b2, r2_2 = ols(X.y.to_numpy(), design(X, base_cols + ["rel_depth10", "rel_spread_bp"]))
    bv, r2_v = ols(X.y.to_numpy(), design(X, []))
    o = {"n": len(X), "days": int(X.day.nunique()), "r2_fe_only": round(r2_v, 4), "r2_base": round(r2_0, 4), "r2_plus_depth": round(r2_1, 4), "r2_plus_depth_spread": round(r2_2, 4),
         "coef_depth": round(float(b1[1 + len(base_cols)]), 4), "coef_lvol": round(float(b1[1]), 3),
         "coef_depth_with_spread": round(float(b2[1 + len(base_cols)]), 4), "coef_spread": round(float(b2[2 + len(base_cols)]), 4),
         "depth_share_of_base_gain": round((r2_1 - r2_0) / max(r2_0 - r2_v, 1e-9), 3)}
    # day-block bootstrap of the depth coefficient
    rng = np.random.default_rng(1)
    days = X.day.unique()
    G = {d: X[X.day == d] for d in days}
    bs = []
    for _ in range(500):
        Z = pd.concat([G[d] for d in rng.choice(days, len(days))])
        bs.append(ols(Z.y.to_numpy(), design(Z, base_cols + ["rel_depth10"]))[0][1 + len(base_cols)])
    o["coef_depth_ci90"] = np.percentile(bs, [5, 95]).round(4).tolist()
    # placebo: rel depth from another day, same coin and hour-of-day block
    pl = []
    for s in range(200):
        Z = X.copy()
        Z["rel_depth10"] = Z.groupby(["coin", Z.hod // 4]).rel_depth10.transform(lambda v: v.sample(frac=1, random_state=s).to_numpy())
        pl.append(ols(Z.y.to_numpy(), design(Z, base_cols + ["rel_depth10"]))[0][1 + len(base_cols)])
    o["placebo_q05_q95"] = np.percentile(pl, [5, 95]).round(4).tolist()
    o["placebo_p"] = round(float((np.abs(pl) >= abs(o["coef_depth"])).mean()), 3)
    # dose-response: |r60| / vol24 by rel depth quintile within vol24 terciles (within coin)
    X["vt"] = X.groupby("coin").vol24.transform(lambda s: pd.qcut(s.rank(method="first"), 3, labels=False))
    X["dq"] = pd.qcut(X.rel_depth10.rank(method="first"), 5, labels=False)
    X["z"] = X.r60.abs() / X.vol24
    o["dose_z_by_vol_tercile"] = {int(v): {int(q): [int(len(x)), round(float(x.z.mean()), 3)] for q, x in g.groupby("dq")} for v, g in X.groupby("vt")}
    o["dose_z_all"] = {int(q): [round(float(x.rel_depth10.median()), 2), int(len(x)), round(float(x.z.mean()), 3), round(float(x.z.median()), 3)] for q, x in X.groupby("dq")}
    o["by_coin_coef"] = {c: round(float(ols(g.y.to_numpy(), design(g, base_cols + ["rel_depth10"], fe=False))[0][-1]), 3)
                         for c, g in X.groupby("coin") if len(g) > 150}
    # 3-h horizon, same model
    X3 = X.dropna(subset=["r180"]).copy(); X3["y"] = np.log(X3.r180.abs() + 1e-5)
    o["coef_depth_r180"] = round(float(ols(X3.y.to_numpy(), design(X3, base_cols + ["rel_depth10"]))[0][1 + len(base_cols)]), 4)
    json.dump(o, open(f"research/is3/v1e_{tag}.json", "w"), indent=1)
    print(json.dumps(o, indent=1))
    return o


if __name__ == "__main__":
    {"a": form_a, "b": form_b}[sys.argv[1] if len(sys.argv) > 1 else "a"]()
