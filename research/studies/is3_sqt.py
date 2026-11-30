"""SQT (insilico 2026-11-30): intraday weight-drift trim of short legs. bt convention: target row t-1 (decided at the close of day t-1) is held over
bar t; between closes a short's weight drifts as |w0| x P_h / P0 (book's own intraday P&L ignored: trigger slightly late, conservative).
Rule: at the first hourly CLOSE of day t where |w0| x P_h/P0 > K x |target|, cut the excess x = |w0| P_h/P0 - |target| (equity units) back to target;
adjustment to day t's book return = x * ((Pc / P_h - 1) - COST - f_t * rem), rem = share of the day left (forgone funding on the cut part).
The close rebalance restores target anyway (bt), so the rule only changes the rest of the trigger day; COST 10 bp on x is charged although the close
rebalance would have paid it too (conservative). Placebo: the same trimmed sizes applied at random (held-short coin-day, hour) of the sample, 50 draws.
Hourly paths: data/bn/klines_1h_all (open-time index, ends 2026-10-31).
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_sqt a|b|c -> research/is3/sqt_<form>.json"""
import json
import os
import sys

import numpy as np
import pandas as pd

from kripto import backtest as bt, data
from kripto.research import default_band
from kripto.strategies import REGISTRY

COST = 0.001
FEE = 0.0005
SAMPLES = {"explore": ("2021-01-01", "2024-01-01"), "heldout": ("2024-01-01", "2026-11-01")}
H1 = "data/bn/klines_1h_all"
NPLAC = 50


def hourly(coin: str):
    f = f"{H1}/{coin}USDT.parquet"
    if not os.path.exists(f):
        return None
    d = pd.read_parquet(f, columns=["t", "c"])
    s = pd.Series(d.c.astype(float).to_numpy(), index=pd.to_datetime(d.t, unit="ms", utc=True))
    return s[~s.index.duplicated()].sort_index()


def paths_for(res, c: pd.DataFrame):
    """(t index, coin col) -> 24 hourly closes of bar t, for every bar where the base run holds a short (a trim only shrinks shorts)."""
    held = res.weights.reindex(columns=c.columns, fill_value=0.0).fillna(0.0).to_numpy()
    out = {}
    for j, coin in enumerate(c.columns):
        ts = np.nonzero(held[:, j] < 0)[0]
        if not len(ts):
            continue
        hs = hourly(coin)
        if hs is None:
            continue
        grp = pd.Series(np.arange(len(hs)), index=hs.index.floor("D")).groupby(level=0).first().to_dict()
        hv = hs.to_numpy()
        for t in ts:
            k0 = grp.get(c.index[t])
            if k0 is None or k0 + 24 > len(hv) or hs.index[k0 + 23].floor("D") != c.index[t]:
                continue
            out[(t, j)] = hv[k0:k0 + 24]
    return out


def run_trim(W, close, funding, cost, band, fee, paths, K):
    """bt.run (no maker) with an intraday trim: during bar t, a short whose drifted weight |w| P_h/P0 (start-of-bar equity units) exceeds
    K x |last target| by at least `band` is cut back to |last target| at that hourly close (+COST on the cut, forgone funding for the rest of
    the bar). K = inf reproduces bt.run exactly (checked in main). Returns (daily returns, list of trims)."""
    idx, cols = close.index, close.columns
    Wn = W.reindex(index=idx, columns=cols).to_numpy(dtype=float)
    px = close.to_numpy(dtype=float)
    tradable = np.isfinite(px)
    fnd = funding.reindex(index=idx, columns=cols).to_numpy(dtype=float)
    cst = cost.reindex(index=idx, columns=cols).to_numpy(dtype=float)
    T, N = px.shape
    lastv = np.where(tradable.any(axis=0), T - 1 - np.argmax(tradable[::-1], axis=0), -1)
    step = pd.Series(idx).diff().median()
    grace = max(1, int(round(pd.Timedelta(days=3) / step)))
    gone = np.where((lastv >= 0) & (lastv < T - 1 - grace), lastv, T)
    w = np.zeros(N)
    ltg = np.zeros(N)
    out = np.zeros(T)
    log = []
    for t in range(T):
        if t == 0:
            r = np.zeros(N)
        else:
            r = px[t] / px[t - 1] - 1.0
            r[~np.isfinite(r)] = 0.0
        f = np.nan_to_num(fnd[t])
        pr_vec = w * r
        fp_vec = -w * f
        w_end = w * (1.0 + r)
        tcost = 0.0
        if np.isfinite(K) and t > 0:
            for j in np.nonzero((w < 0) & (ltg < 0))[0]:
                path = paths.get((t, j))
                if path is None or not np.isfinite(px[t - 1, j]) or not np.isfinite(px[t, j]):
                    continue
                P0, Pc = px[t - 1, j], px[t, j]
                drift = -w[j] * path / P0
                hit = np.nonzero((drift > K * -ltg[j]) & (drift - (-ltg[j]) >= band))[0]
                if not len(hit):
                    continue
                k = int(hit[0])
                x = float(drift[k] + ltg[j])
                rem = (23 - k) / 24
                pr_vec[j] = w[j] * (path[k] / P0 - 1) + ltg[j] * (Pc / path[k] - 1)
                fp_vec[j] = -w[j] * f[j] - x * f[j] * rem
                w_end[j] = ltg[j] * Pc / path[k]
                tcost += x * COST
                log.append(dict(t=t, coin=cols[j], hour=k, x=x, move=float(path[k] / P0 - 1), after=float(Pc / path[k] - 1),
                                adj=float(pr_vec[j] - w[j] * r[j] + (fp_vec[j] + w[j] * f[j]) - x * COST)))
        tot = float(pr_vec.sum() + fp_vec.sum() - tcost)
        denom = 1.0 + tot
        if denom <= 0:
            out[t] = -1.0
            break
        w = w_end / denom
        cost_t = 0.0
        sd = (t > gone) & (w != 0)
        if sd.any():
            cost_t = float(np.abs(w[sd]).sum()) * fee
            w = np.where(sd, 0.0, w)
        tgt = Wn[t]
        if np.isfinite(tgt).any():
            tgt = np.where(np.isfinite(tgt) & tradable[t], tgt, 0.0)
            tgt = np.where(tradable[t], tgt, w)
            dw = tgt - w
            if band > 0:
                dw = np.where((np.abs(dw) < band) & (tgt != 0), 0.0, dw)
            cr = fee + cst[t]
            cr = np.where(np.isfinite(cr), cr, fee + 25e-4)
            cost_t += float(np.abs(dw) @ cr)
            w = w + dw
            ltg = np.where(np.isfinite(Wn[t]) & tradable[t], Wn[t], np.where(tradable[t], 0.0, ltg))
        if cost_t > 0:
            w = w / (1.0 - cost_t) if cost_t < 1 else w
        out[t] = denom * (1.0 - cost_t) - 1.0
    return pd.Series(out, idx), log


def book_stats(r: pd.Series):
    w4 = ((1 + r).rolling(4).apply(np.prod, raw=True) - 1).min()
    return {"sr": round(float(r.mean() / r.std() * np.sqrt(365)), 3), "worst4d": round(float(w4), 4),
            "ann_ret": round(float(r.mean() * 365), 4),
            "by_year": {int(y): round(float(v.mean() / v.std() * np.sqrt(365)), 2) for y, v in r.groupby(r.index.year)}}


def evaluate(base: pd.Series, runs: dict, rng, placebo=None):
    """runs: K -> (returns, log). placebo: (W-run inputs) callable(n_by_sample) not used; random trims are built from the base run's short bars."""
    out = {}
    for K, (rt, log) in runs.items():
        o = {}
        for s, (lo, hi) in SAMPLES.items():
            m = (base.index >= lo) & (base.index < hi)
            rb, ra = base[m], rt[m]
            Ts = [q for q in log if lo <= str(base.index[q["t"]].date()) < hi]
            yrs = len(rb) / 365
            b0, n0 = book_stats(rb), book_stats(ra)
            o[s] = {"n_trims": len(Ts), "trims_per_year": round(len(Ts) / yrs, 1),
                    "turnover_added_per_year": round(sum(q["x"] for q in Ts) / yrs, 3),
                    "sum_adj_pct": round(float(sum(q["adj"] for q in Ts) * 100), 2),
                    "share_continued_up": round(float(np.mean([q["after"] > 0 for q in Ts])), 3) if Ts else None,
                    "median_trigger_move": round(float(np.median([q["move"] for q in Ts])), 3) if Ts else None,
                    "base": b0, "trim": n0, "d_sr": round(n0["sr"] - b0["sr"], 3),
                    "d_worst4d_pp": round((n0["worst4d"] - b0["worst4d"]) * 100, 2),
                    "top": sorted([{"coin": q["coin"], "day": str(base.index[q["t"]].date()), "hour": q["hour"], "move": round(q["move"], 2),
                                    "x": round(q["x"], 4), "adj_bp": round(q["adj"] * 1e4, 1)} for q in Ts], key=lambda z: -abs(z["adj_bp"]))[:6]}
        out[f"K{K:g}"] = o
    return out


def placebo(base: pd.Series, log, pool, rng, c):
    """Outcome-blind: the real trims' sizes x applied at random (held-short coin-bar, hour) of the same sample, effect on that bar only
    (x * ((Pc/P_h - 1) - COST - f rem)); the real rule's effect is also carried to later bars, so this placebo is the bar-level analogue."""
    res = {}
    px = c.to_numpy(dtype=float)
    for s, (lo, hi) in SAMPLES.items():
        m = (base.index >= lo) & (base.index < hi)
        xs = np.array([q["x"] for q in log if lo <= str(base.index[q["t"]].date()) < hi])
        P = [k for k in pool if lo <= str(base.index[k[0]].date()) < hi]
        if not len(xs):
            continue
        srs, w4s = [], []
        for _ in range(NPLAC):
            a = np.zeros(len(base))
            for i, x in zip(rng.choice(len(P), size=len(xs), replace=False), rng.permutation(xs)):
                t, j, path, f = P[i]
                k = int(rng.integers(0, 23))
                a[t] += x * ((px[t, j] / path[k] - 1) - COST - f * (23 - k) / 24)
            st = book_stats(base[m] + a[m])
            srs.append(st["sr"])
            w4s.append(st["worst4d"])
        res[s] = (np.array(srs), np.array(w4s))
    return res


def load():
    p = data.load_panel("bnall", "1d")
    c = p["close"]
    fund = p["funding"].reindex(index=c.index, columns=c.columns).fillna(0.0)
    return p, c, fund


def study(p, c, fund, W, Ks, rng, with_placebo):
    cost = bt.slippage_model(p["volume"], 1)
    W = W.reindex(index=c.index, columns=c.columns)
    res = bt.run(W, c, p["funding"], cost, band=default_band(), fee=FEE)
    paths = paths_for(res, c)
    r_inf, _ = run_trim(W, c, p["funding"], cost, default_band(), FEE, paths, np.inf)
    gap = float((r_inf - res.returns).abs().max())
    assert gap < 1e-6, f"run_trim(K=inf) != bt.run: {gap}"
    runs = {K: run_trim(W, c, p["funding"], cost, default_band(), FEE, paths, K) for K in Ks}
    o = {"short_coin_bars_with_path": len(paths), "check_vs_bt_max_gap": gap, **evaluate(res.returns, runs, rng)}
    if with_placebo:
        fv = fund.to_numpy()
        pool = [(t, j, pth, float(fv[t, j])) for (t, j), pth in paths.items()]
        pl = placebo(res.returns, runs[2.0][1], pool, rng, c)
        for s, (srs, w4s) in pl.items():
            e = o["K2"][s]
            e["placebo"] = {"sr_median": round(float(np.median(srs)), 3), "p_sr_ge_trim": round(float((srs >= e["trim"]["sr"]).mean()), 3),
                            "worst4d_median": round(float(np.median(w4s)), 4), "p_worst4d_ge_trim": round(float((w4s >= e["trim"]["worst4d"]).mean()), 3)}
        o["pass"] = all(o["K2"][s]["d_sr"] >= -0.05 and o["K2"][s]["d_worst4d_pp"] >= 2.0 for s in SAMPLES) and \
            o["K2"]["heldout"].get("placebo", {}).get("p_sr_ge_trim", 1) <= 0.10
    return o


def main(form: str):
    cfg = json.load(open("config/strategies.json"))
    p, c, fund = load()
    rng = np.random.default_rng(0)
    out = {}
    if form in ("a", "c"):
        Ks = (2.0,) if form == "a" else (1.5, 3.0)
        for name in ("carry@bn", "carry_trend@bn"):
            prm = cfg[name].get("params") or {}
            W = REGISTRY[name.split("@")[0]](p, **prm)
            out[name] = {"params": prm, **study(p, c, fund, W, Ks, rng, form == "a")}
            print(name, json.dumps(out[name], default=str)[:3000], flush=True)
    elif form == "b":
        scale = json.load(open("config/risk.json"))["main_scale"]["main_bn"]
        ws = []
        for name in ("flow@bn", "blend_nested@bn"):
            prm = cfg[name].get("params") or {}
            if name == "blend_nested@bn":
                prm = {"top": 3}   # live trades `blend` with the latest nested choice; the backtest of that choice is blend_nested(top=3)
            ws.append(REGISTRY[name.split("@")[0]](p, **prm).reindex(index=c.index, columns=c.columns).ffill().fillna(0.0))
        W = (ws[0] * cfg["flow@bn"]["alloc"] + ws[1] * cfg["blend_nested@bn"]["alloc"]) * scale
        out["main_bn_mix"] = {"scale": scale, **study(p, c, fund, W, (2.0,), rng, True)}
        print(json.dumps(out, default=str)[:3000], flush=True)
    json.dump(out, open(f"research/is3/sqt_{form}.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    main(sys.argv[1])
