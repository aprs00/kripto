"""CBS (insilico 2026-11-30): squeeze stop on carry's short legs (Binance). Shipped carry@bn params (config), bnall 1d weights (bt convention:
weights row t decided at the close of day t, held over day t+1). A short episode = consecutive held days with w < 0 in one coin; entry = close of
the decision day (= 00:00 UTC of the first held day), exit = close of the last held day. Hourly path from data/bn/klines_1h_all (open-time index,
ends 2026-10-31). Stop X: first hourly CLOSE >= entry x (1 + X x sigma), sigma = trailing 30-d std of the coin's daily simple returns at entry;
covered at that close + 10 bp, flat until the episode ends (forgoes the remaining days' funding). Placebo: the same stopped episodes covered at a
uniformly random hour of the episode. Book level: daily adjustment = what the stop changes in |w| x (coin P&L) from the stop on; SR / worst 4-d.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_cbs -> research/is3/cbs.json"""
import json
import os

import numpy as np
import pandas as pd

from kripto import backtest as bt, data
from kripto.research import default_band
from kripto.strategies import REGISTRY

XS = (2.0, 3.0, 4.0)
COST = 0.001
SAMPLES = {"explore": ("2021-01-01", "2024-01-01"), "heldout": ("2024-01-01", "2026-11-01")}
H1 = "data/bn/klines_1h_all"


def hourly(coin: str):
    f = f"{H1}/{coin}USDT.parquet"
    if not os.path.exists(f):
        return None
    d = pd.read_parquet(f, columns=["t", "c"])
    return pd.Series(d.c.astype(float).to_numpy(), index=pd.to_datetime(d.t, unit="ms", utc=True))


def episodes(w: pd.DataFrame, c: pd.DataFrame, fund: pd.DataFrame, lo="2021-01-01", hi="2026-11-01"):
    held = w.shift(1)
    ret_d = (c / c.shift(1) - 1)
    sig = ret_d.rolling(30, min_periods=20).std()
    out = []
    for coin in w.columns:
        h = held[coin].to_numpy()
        neg = np.nan_to_num(h) < 0
        if not neg.any():
            continue
        idx = held.index
        k = 0
        n = len(neg)
        while k < n:
            if not neg[k]:
                k += 1
                continue
            j = k
            while j + 1 < n and neg[j + 1]:
                j += 1
            first, last = idx[k], idx[j]
            if first >= pd.Timestamp(lo, tz="UTC") and first < pd.Timestamp(hi, tz="UTC") and k >= 1:
                dec = idx[k - 1]
                out.append(dict(coin=coin, first=first, last=last, entry=float(c.at[dec, coin]), exit=float(c.at[last, coin]),
                                w=float(-h[k]), sigma=float(sig.at[dec, coin]),
                                fund_days=[float(x) for x in fund[coin].iloc[k:j + 1].fillna(0.0)],
                                days=list(idx[k:j + 1]), dret=[float(x) for x in ret_d[coin].iloc[k:j + 1].fillna(0.0)]))
            k = j + 1
    return out


def add_cover(a: pd.Series, e: dict, ts, px: float) -> None:
    """Book adjustment of covering episode e's short at hour ts, price px (|w| at entry): the stop day's remaining short P&L and every later day's."""
    sd = ts.floor("D")
    ks = [k for k, d in enumerate(e["days"]) if d == sd]
    if not ks:
        return
    k = ks[0]
    close_sd = e["entry"] * np.prod([1 + x for x in e["dret"][:k + 1]])
    a.loc[sd] += e["w"] * ((close_sd / px - 1) - COST)
    for kk in range(k + 1, len(e["days"])):
        a.loc[e["days"][kk]] += e["w"] * (e["dret"][kk] - e["fund_days"][kk])


def main():
    prm = json.load(open("config/strategies.json"))["carry@bn"].get("params") or {}
    p = data.load_panel("bnall", "1d")
    c = p["close"]
    fund = p["funding"].reindex(index=c.index, columns=c.columns).fillna(0.0)
    res = bt.run(REGISTRY["carry"](p, **prm), c, p["funding"], bt.slippage_model(p["volume"], 1), band=default_band())
    w = res.weights.reindex(columns=c.columns, fill_value=0.0).fillna(0.0)
    r = res.returns
    eps = episodes(w, c, fund)
    rng = np.random.default_rng(0)
    cache, rows, adj = {}, [], {x: pd.Series(0.0, index=r.index) for x in XS}
    tot_w = sum(e["w"] for e in eps)
    cov_w = 0.0
    for e in eps:
        if e["coin"] not in cache:
            cache[e["coin"]] = hourly(e["coin"])
        hs = cache[e["coin"]]
        if hs is None or not np.isfinite(e["sigma"]) or e["sigma"] <= 0 or not np.isfinite(e["entry"]):
            continue
        t0, t1 = e["first"], e["last"] + pd.Timedelta(days=1)
        path = hs[(hs.index >= t0) & (hs.index < t1)]
        if len(path) < 12:
            continue
        cov_w += e["w"]
        f = np.array(e["fund_days"])
        r_hold = -(e["exit"] / e["entry"] - 1) + f.sum()
        mae = float((path.max() / e["entry"] - 1) / e["sigma"])
        row = dict(coin=e["coin"], first=str(e["first"].date()), w=e["w"], sigma=e["sigma"], mae_sig=mae, r_hold=r_hold, ndays=len(f))
        for X in XS:
            lvl = e["entry"] * (1 + X * e["sigma"])
            hit = path[path >= lvl]
            if len(hit) == 0:
                row[f"d{X:g}"] = 0.0
                row[f"p{X:g}"] = 0.0
                continue
            ts, px = hit.index[0], float(hit.iloc[0])
            sd = ts.floor("D")
            after = [k for k, d in enumerate(e["days"]) if d > sd]
            r_stop = -(px / e["entry"] - 1) - COST + f[[k for k, d in enumerate(e["days"]) if d <= sd]].sum()
            row[f"d{X:g}"] = r_stop - r_hold
            # placebo: same episode, random hour
            ph = path.index[rng.integers(0, len(path))]
            ppx = float(path.loc[ph])
            psd = ph.floor("D")
            row[f"p{X:g}"] = (-(ppx / e["entry"] - 1) - COST + f[[k for k, d in enumerate(e["days"]) if d <= psd]].sum()) - r_hold
            add_cover(adj[X], e, ts, px)
        row["_e"], row["_path"] = e, path
        rows.append(row)
    keep = rows
    E = pd.DataFrame([{k: v for k, v in x.items() if not k.startswith("_")} for x in rows])
    E["first"] = pd.to_datetime(E["first"])
    out = {"params": prm, "episodes": len(E), "coverage_w": round(cov_w / tot_w, 3)}
    for s, (lo, hi) in SAMPLES.items():
        m = (E["first"] >= lo) & (E["first"] < hi)
        g = E[m]
        rh = g.r_hold
        worst = g.sort_values("r_hold").head(max(1, len(g) // 100))
        o = {"n": int(len(g)), "r_hold_mean_bp": round(rh.mean() * 1e4, 1), "r_hold_median_bp": round(rh.median() * 1e4, 1),
             "worst1pct_share_of_losses": round(float(worst.r_hold.sum() / rh[rh < 0].sum()), 3),
             "mae_sig_q": {q: round(float(g.mae_sig.quantile(q)), 2) for q in (.5, .9, .99)}}
        rr = r[(r.index >= lo) & (r.index < hi)]
        o["book_plain"] = {"sr": round(float(rr.mean() / rr.std() * np.sqrt(365)), 3),
                           "worst4d": round(float(((1 + rr).rolling(4).apply(np.prod, raw=True) - 1).min()), 4)}
        for X in XS:
            d, pl = g[f"d{X:g}"], g[f"p{X:g}"]
            hitm = d != 0
            wd = (d * g.w)
            byday = wd.groupby(g["first"].dt.to_period("M")).sum()
            ra = rr + adj[X].reindex(rr.index).fillna(0.0)
            o[f"X{X:g}"] = {"stopped": int(hitm.sum()), "stop_rate": round(float(hitm.mean()), 3),
                            "delta_stopped_mean_bp": round(float(d[hitm].mean() * 1e4), 1) if hitm.any() else None,
                            "placebo_same_eps_mean_bp": round(float(pl[hitm].mean() * 1e4), 1) if hitm.any() else None,
                            "timing_edge_bp": round(float((d[hitm] - pl[hitm]).mean() * 1e4), 1) if hitm.any() else None,
                            "timing_edge_t_month": round(float(((d - pl)[hitm].groupby(g["first"][hitm].dt.to_period("M")).mean()).pipe(lambda x: x.mean() / (x.std() / np.sqrt(len(x))))), 2) if hitm.sum() > 5 else None,
                            "all_eps_w_delta_sum": round(float(wd.sum()), 4), "month_t": round(float(byday.mean() / (byday.std() / np.sqrt(len(byday)))), 2),
                            "book_sr": round(float(ra.mean() / ra.std() * np.sqrt(365)), 3),
                            "book_worst4d": round(float(((1 + ra).rolling(4).apply(np.prod, raw=True) - 1).min()), 4)}
        # outcome-blind placebo (replaces the same-episode one, which knows the episode rose): the same number of covers as stop X,
        # on episodes drawn at random from this sample, each at a random hour; book SR / worst 4-d over 200 draws
        idx_s = [i for i, x in enumerate(keep) if lo <= str(x["_e"]["first"].date()) < hi]
        for X in XS:
            ncov = o[f"X{X:g}"]["stopped"]
            srs, w4s = [], []
            for _ in range(200):
                a = pd.Series(0.0, index=r.index)
                for i in rng.choice(idx_s, size=min(ncov, len(idx_s)), replace=False):
                    e, path = keep[i]["_e"], keep[i]["_path"]
                    ts = path.index[rng.integers(0, len(path))]
                    add_cover(a, e, ts, float(path.loc[ts]))
                ra = rr + a.reindex(rr.index).fillna(0.0)
                srs.append(ra.mean() / ra.std() * np.sqrt(365))
                w4s.append(((1 + ra).rolling(4).apply(np.prod, raw=True) - 1).min())
            srs, w4s = np.array(srs), np.array(w4s)
            o[f"X{X:g}"]["blind_placebo"] = {"sr_median": round(float(np.median(srs)), 3), "p_sr_ge_stop": round(float((srs >= o[f"X{X:g}"]["book_sr"]).mean()), 3),
                                            "worst4d_median": round(float(np.median(w4s)), 4),
                                            "p_worst4d_ge_stop": round(float((w4s >= o[f"X{X:g}"]["book_worst4d"]).mean()), 3)}
        out[s] = o
    E.to_csv("data/is3/cbs_episodes.csv", index=False)
    json.dump(out, open("research/is3/cbs.json", "w"), indent=1, default=str)
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
