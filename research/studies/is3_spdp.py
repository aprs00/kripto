"""SPDP: split disaster pre-read. Per-name P&L of split@hl / split@bn since start (cash flows + open size x last mark),
the component books' live returns over the same window, and the replica-distribution percentile (form c).
    PYTHONPATH=. .venv/bin/python -m research.studies.is3_spdp a
"""
import json
import sys

import pandas as pd

from kripto import paper as P

START = "2026-12-01T20:00:00Z"


def last_mark(venue, coin):
    f = f"data/hl/candles_1h/{coin}.parquet" if venue == "hl" else f"data/bn/live_4h/{coin}.parquet"
    try:
        d = pd.read_parquet(f, columns=["t", "c"])
        return float(d["c"].iloc[-1]), int(d["t"].iloc[-1])
    except Exception:
        return None, None


def per_name(store, book):
    venue = book.split("@")[1]
    df = pd.DataFrame(store.q("select ts, coin, size, px, fee, reason from fills where book=?", book),
                      columns=["ts", "coin", "size", "px", "fee", "reason"])
    df["cash"] = -df["size"] * df["px"] - df["fee"]
    df["ladder"] = df["reason"].str.startswith("ladder")
    rows = []
    for coin, g in df.groupby("coin"):
        size = g["size"].sum()
        m, t = last_mark(venue, coin.split("@")[0])
        if abs(size) * (m or 0) < 1e-6:
            m = m or g["px"].iloc[-1]
        if m is None:
            m = g["px"].iloc[-1]
        rows.append(dict(coin=coin, pnl=g["cash"].sum() + size * m, open_usd=size * m, n=len(g),
                         fees=g["fee"].sum(), ladder_pnl=(g.loc[g.ladder, "cash"].sum()
                         + g.loc[g.ladder, "size"].sum() * m) if g.ladder.any() else 0.0))
    return pd.DataFrame(rows).sort_values("pnl")


def book_ret(store, book, since=START):
    e = pd.DataFrame(store.q("select ts, equity from equity where book=? and ts>=? order by ts", book, since),
                     columns=["ts", "eq"])
    return None if e.empty else (e.eq.iloc[-1] / e.eq.iloc[0] - 1, e.ts.iloc[0], e.ts.iloc[-1])


def form_a():
    s = P.Store()
    out = {}
    for b in ["split@hl", "split@bn"]:
        d = per_name(s, b)
        fund = sum(r[0] for r in s.q("select amount from funding where book=?", b))
        eq = s.q("select equity from equity where book=? order by ts desc limit 1", b)[0][0]
        tot = d.pnl.sum()
        print(f"== {b}: equity {eq:.2f}, sum per-name trade pnl {tot:.2f} + funding {fund:.2f} = {tot + fund:.2f} (vs eq-500 {eq - 500:.2f})")
        print(d.head(6).round(2).to_string(index=False))
        print(d.tail(4).round(2).to_string(index=False))
        neg = d.loc[d.pnl < 0, "pnl"].sum()
        out[b] = dict(equity=eq, trade_pnl=round(tot, 2), funding=round(fund, 2), ladder_pnl=round(d.ladder_pnl.sum(), 2),
                      gross_losses=round(neg, 2), top5_loss_share_of_net=round(d.pnl.head(5).sum() / tot, 2) if tot < 0 else None,
                      top5=d.head(5)[["coin", "pnl"]].round(2).values.tolist(), best3=d.tail(3)[["coin", "pnl"]].round(2).values.tolist(),
                      n_names=len(d))
    json.dump(out, open("research/is3/spdp_a.json", "w"), indent=1)


def live_path(store):
    """Combined split equity (both legs, hourly, ffilled on a common clock) / base - 1."""
    risk = json.load(open("config/risk.json"))["split_disaster"]
    ss = []
    for b in risk["books"]:
        e = pd.DataFrame(store.q("select ts, equity from equity where book=? and ts>=? order by ts", b, risk["start"]),
                         columns=["ts", "eq"])
        e["ts"] = pd.to_datetime(e.ts, utc=True, format="mixed")
        ss.append(e.set_index("ts")["eq"].resample("1h").last().ffill())
    c = pd.concat(ss, axis=1).ffill().dropna().sum(axis=1)
    return c / risk["base"] - 1, risk


def form_c():
    import numpy as np
    from research.studies import is3_spw as SW
    from research.studies import is3_svt as SV
    s = P.Store()
    path, risk = live_path(s)
    days = (path.index[-1] - pd.Timestamp(risk["start"])).total_seconds() / 86400
    live = dict(days=round(days, 1), ret=round(float(path.iloc[-1]) * 100, 2), min_ret=round(float(path.min()) * 100, 2),
                min_ts=str(path.idxmin()), dd_from_peak=round(float((((1 + path) / (1 + path).cummax()) - 1).min()) * 100, 2))
    print("live", live, flush=True)
    R, _, _ = SV.legs500()
    R = R.dropna(subset=["main", "main_bn"]).fillna({"lad": 0.0})
    split = SW.S * (.5 * R["main"] + .5 * (R["main_bn"] + R["lad"]))
    split.to_frame("split").to_parquet("data/is3/spdp_replica.parquet")
    rng = np.random.default_rng(7)
    out = {"live": live, "bounds": risk["bounds"]}
    d_now, d_end = int(round(days)), 30
    for nm, lo in (("edge_2025_26", "2025-01-01"), ("full_2023H2", "2023-07-01")):
        x = split.loc[lo:"2026-10-31"].to_numpy()
        T, L, n = len(x), 20, 20000
        st = rng.integers(0, T - L + 1, (n, 5))
        paths = np.cumprod(1 + x[(st[:, :, None] + np.arange(L)).reshape(n, -1)[:, :90]], axis=1) - 1
        o = {}
        o["pct_ret_at_now"] = round(float((paths[:, d_now - 1] <= live["ret"] / 100).mean()) * 100, 1)
        o["pct_min_to_now"] = round(float((paths[:, :d_now].min(axis=1) <= live["min_ret"] / 100).mean()) * 100, 1)
        # false-alarm rate of the barrier as health.py applies it (any day <= bound date), not only the end point
        for (dd, b), h in zip(risk["bounds"], (30, 60, 90)):
            o[f"p_barrier_{h}d_{b}"] = round(float((paths[:, :h].min(axis=1) < b).mean()) * 100, 1)
            o[f"p_endpoint_{h}d_{b}"] = round(float((paths[:, h - 1] < b).mean()) * 100, 1)
        # conditional: paths at the live return at d_now (+-1 pp), P(hit -8.3 % by day 30)
        sel = np.abs(paths[:, d_now - 1] - live["ret"] / 100) < .01
        o["n_cond"] = int(sel.sum())
        o["p_cross_by_30_given_now"] = round(float((paths[sel, d_now:d_end].min(axis=1) < risk["bounds"][0][1]).mean()) * 100, 1) if sel.sum() > 50 else None
        # zero-edge version of the same conditional (the sceptic's case)
        z = x - x.mean()
        pz = np.cumprod(1 + z[(st[:, :, None] + np.arange(L)).reshape(n, -1)[:, :90]], axis=1) - 1
        sz = np.abs(pz[:, d_now - 1] - live["ret"] / 100) < .01
        o["p_cross_by_30_given_now_zero_edge"] = round(float((pz[sz, d_now:d_end].min(axis=1) < risk["bounds"][0][1]).mean()) * 100, 1) if sz.sum() > 50 else None
        o["zero_edge_p_barrier_30d"] = round(float((pz[:, :30].min(axis=1) < risk["bounds"][0][1]).mean()) * 100, 1)
        out[nm] = o
        print(nm, o, flush=True)
    json.dump(out, open("research/is3/spdp_c.json", "w"), indent=1)


if __name__ == "__main__":
    {"a": form_a, "c": form_c}[sys.argv[1]]()
