"""LTNB (insilico 12-27): ladder breadth = surge coins (30d/180d $vol > 2, through D-1) at volume ranks 41-100.
a: precheck: point-in-time coin-days, minute coverage on disk, months to fetch + size, expected fills (top-40 surge fill rate per coin-day).
    PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_ltnb a      # -> research/is3/ltnb_a.json, data/is3/ltnb_universe.parquet"""
import json
import sys

import numpy as np
import pandas as pd

from kripto import data
from research.studies import is3_ladtop as T

OUT = T.OUT
UNI = OUT / "ltnb_universe.parquet"


def universe(lo=41, hi=100):
    P = data.load_panel("bnall", "1d")
    v = P["volume"]
    dv = v * P["close"]
    d30 = v.rolling(30, min_periods=20).mean().shift(1)            # same rank rule as is3_ladtop (base volume, D-1)
    age = v.notna().cumsum().shift(1)
    rk = d30.where(v.notna()).rank(axis=1, ascending=False, method="first")
    surge = (dv.rolling(30, min_periods=20).mean() / dv.rolling(180, min_periods=60).mean()).shift(1)   # = ltn.features
    st = lambda x, n: x.stack().rename(n)
    r = pd.concat([st(rk, "rank"), st(age, "age"), st(surge, "surge")], axis=1).reset_index()
    r.columns = ["day", "coin", "rank", "age", "surge"]
    r = r[(r.day >= "2021-01-01") & (r.day < "2026-11-01") & r["rank"].between(1, hi)]
    return r.reset_index(drop=True)


def form_a():
    r = universe()
    r.to_parquet(UNI)
    r["yr"] = r.day.dt.year
    r["band"] = np.where(r["rank"] <= 40, "top40", "41_100")
    r["hot"] = r.surge > 2
    out = {"coin_days": r.groupby(["band", "hot"]).size().rename(index=str).to_dict()}
    out["coin_days"] = {f"{b}_{'surge' if h else 'not'}": int(n) for (b, h), n in r.groupby(["band", "hot"]).size().items()}
    x = r[(r.band == "41_100") & r.hot]
    out["per_day_41_100_surge_by_year"] = (x.groupby("yr").size() / r.groupby("yr").day.nunique()).round(2).to_dict()
    # expected fills from LTN's top-40 surge fill rate per coin-day (lt40_fills + top-20 fills carry 'day','coin')
    f = pd.concat([pd.read_parquet(OUT / n) for n in ("lt40_fills.parquet",) if (OUT / n).exists()])
    f["day"] = pd.to_datetime(f["time"], utc=True).dt.floor("D") if "day" not in f else f["day"]
    k = r[(r.band == "top40") & (r["rank"] > 20)][["day", "coin", "hot"]]
    fk = f.merge(k, on=["day", "coin"])
    rate = {str(h): float(len(fk[fk.hot == h]) / max(len(k[k.hot == h]), 1)) for h in (True, False)}
    out["fill_rate_per_coin_day_ranks21_40"] = {kk: round(v, 4) for kk, v in rate.items()}
    exp = x[x.day < "2024-01-01"]
    out["explore_coin_days_2021_23"] = int(len(exp))
    out["expected_explore_fills"] = round(len(exp) * rate["True"], 0)
    out["expected_confirm_fills_2024_26"] = round(len(x[x.day >= "2024-01-01"]) * rate["True"], 0)
    # coverage: months needed (day +-2 d) vs months on disk
    need = {}
    for c, g in exp.groupby("coin"):
        ms = set(g.day.dt.strftime("%Y-%m")) | set((g.day - pd.Timedelta("2D")).dt.strftime("%Y-%m")) | set((g.day + pd.Timedelta("2D")).dt.strftime("%Y-%m"))
        have = T.have_months(c)
        need[c] = sorted(m for m in ms if m not in have and m < "2024-01")
    n_need = sum(len(v) for v in need.values())
    sizes = [f.stat().st_size for d in T.DIRS for f in d.glob("*.parquet")]
    mo_on_disk = 0
    out["coins_explore"] = int(exp.coin.nunique())
    out["coin_months_to_fetch"] = n_need
    out["coins_to_fetch"] = int(sum(1 for v in need.values() if v))
    # size per coin-month on disk: k1m_top bytes / its coin-months
    tb = sum(f.stat().st_size for f in (OUT / "k1m_top").glob("*.parquet"))
    cm = sum(len(T.have_months(f.stem.replace("USDT", ""))) for f in list((OUT / "k1m_top").glob("*.parquet"))[:40])
    per = tb / len(list((OUT / "k1m_top").glob("*.parquet"))) / max(cm / 40, 1)
    out["mb_per_coin_month"] = round(per / 1e6, 2)
    out["fetch_gb"] = round(n_need * per / 1e9, 2)
    out["go"] = bool(out["expected_explore_fills"] >= 300 and out["fetch_gb"] < 10)
    json.dump({"out": out, "need": need}, open("research/is3/ltnb_a.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


def months_needed(u, end="2026-11"):
    need = {}
    for c, g in u.groupby("coin"):
        ms = set(g.day.dt.strftime("%Y-%m")) | set((g.day - pd.Timedelta("2D")).dt.strftime("%Y-%m")) | set((g.day + pd.Timedelta("2D")).dt.strftime("%Y-%m"))
        have = T.have_months(c)
        n = sorted(m for m in ms if m not in have and m < end)
        if n:
            need[c] = n
    return need


def base_sample(u):
    """Baseline (ii): non-surge ranks 41-100 coin-days on a seeded 30 % of their coins (bounds the fetch; fixed before any fill is seen)."""
    x = u[(u["rank"] > 40) & ~(u.surge > 2)]
    coins = np.array(sorted(x.coin.unique()))
    keep = set(np.random.default_rng(1227).choice(coins, int(round(.3 * len(coins))), replace=False))
    return x[x.coin.isin(keep)]


def fetch(which, dry="0"):
    from scripts import minute_study as ms
    u = pd.read_parquet(UNI)
    u = u[u["rank"] > 40]
    x = u[u.surge > 2] if which == "surge" else base_sample(u)
    if which == "base":
        x = x[x.day < "2025-01-01"]                                   # explore only for the baseline
    need = months_needed(x)
    print(which, sum(map(len, need.values())), "coin-months", len(need), "coins", flush=True)
    if dry == "1":
        return
    ms.DIR = OUT / "k1m_top"
    for i, (c, m) in enumerate(sorted(need.items())):
        ms.download([c], m, log=lambda x: None)
        print(i, c, len(m), "months", flush=True)
    print("FETCH DONE", which, flush=True)


def build(which):
    """Fills with the frozen LT40/E2 rule (k=30 one-bar-late, 30 bp through, h60) on the coin-days of `which`, exchange band filter as lt40_fills."""
    from research.studies import is3_e2 as E
    u = pd.read_parquet(UNI)
    u = u[u["rank"] > 40]
    x = u[u.surge > 2] if which == "surge" else base_sample(u)
    jobs = [(c, E.LO, E.HI, g[["day", "rank", "age"]], -30) for c, g in x.groupby("coin")]
    out = []
    for j in jobs:
        try:
            out.append(E.one_k(j))
        except Exception as e:                                       # coin with no minute file
            print("skip", j[0], type(e).__name__, flush=True)
    t = pd.concat([o for o in out if len(o)]).sort_values(["time", "coin"]).reset_index(drop=True)
    lim = t.coin.map(E.bands()).fillna(0.15)
    t = t[t.depth <= lim].reset_index(drop=True)
    t = t.merge(u[["day", "coin", "surge"]], on=["day", "coin"], how="left")
    t.to_parquet(OUT / f"ltnb_fills_{which}.parquet")
    print(which, len(t), "fills", t.coin.nunique(), "coins", flush=True)


def form_b(sample="explore"):
    from research.studies import is3_lt40 as L4
    lo, hi = {"explore": ("2021-01-01", "2024-12-31"), "confirm": ("2025-01-01", "2026-10-31")}[sample]
    s = pd.read_parquet(OUT / "ltnb_fills_surge.parquet")
    u = pd.read_parquet(UNI)
    b40 = L4.lt40_fills().merge(u[["day", "coin", "surge"]], on=["day", "coin"], how="left")
    out = {"sample": sample, "surge_41_100": L4.per_fill(s, lo, hi),
           "base_i_surge_21_40": L4.per_fill(b40[b40.surge > 2], lo, hi),
           "ref_nonsurge_21_40": L4.per_fill(b40[~(b40.surge > 2)], lo, hi)}
    if sample == "explore":
        b = pd.read_parquet(OUT / "ltnb_fills_base.parquet")
        out["base_ii_nonsurge_41_100_30pct"] = L4.per_fill(b, lo, hi)
        dose = pd.cut(s.surge, [2, 3, 5, 1e9])
        out["dose_surge"] = {str(k): L4.per_fill(g, lo, hi) for k, g in s.groupby(dose, observed=True)}
    json.dump(out, open(f"research/is3/ltnb_b_{sample}.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


def paths_surge():
    """Minute paths of the surge 41-100 fills (fid = row in ltnb_fills_surge + 2*10**6), layout as is3_e2risk.paths."""
    from research.studies import is3_e2 as E
    t = pd.read_parquet(OUT / "ltnb_fills_surge.parquet")
    rows = []
    for coin, g in t.groupby("coin"):
        for x in T.series(coin, E.LO, E.HI):
            for i, f in g[(g.time >= x.index[0]) & (g.time <= x.index[-1])].iterrows():
                seg = x.loc[f.time: f.time + pd.Timedelta(minutes=61)]
                if len(seg) < 62:
                    continue
                p = seg.c.iloc[61] / (1 + f.h60)
                rows.append(pd.DataFrame({"fid": 2 * 10 ** 6 + i, "m": np.arange(62), "time": seg.index[:62],
                                          "lo": seg.l.to_numpy()[:62] / p - 1, "cl": seg.c.to_numpy()[:62] / p - 1}))
    P = pd.concat(rows, ignore_index=True)
    P.to_parquet(OUT / "ltnb_paths.parquet")
    chk = P[P.m == 61].set_index("fid").cl - t.h60.reindex(P[P.m == 61].fid - 2 * 10 ** 6).to_numpy()
    print(len(t), "fills,", P.fid.nunique(), "with paths; max |exit - h60|", float(chk.abs().max()), flush=True)


def form_c(size=0.029):
    """E2d with the surge 41-100 quotes sharing ladder40's queue (slots 5 open, cap 5 new/min, volume-rank priority)."""
    from kripto import metrics as mx
    from research.studies import is3_e2risk as RK
    from research.studies import is3_le2 as LE
    from research.studies import is3_lcs as LC
    size = float(size)
    P0, t20, t_all = LE.universe()
    P = pd.concat([P0, pd.read_parquet(OUT / "ltnb_paths.parquet")], ignore_index=True)
    s = pd.read_parquet(OUT / "ltnb_fills_surge.parquet").reset_index(names="fid").assign(fid=lambda d: d.fid + 2 * 10 ** 6)
    s = s[s.fid.isin(set(P.fid.unique()))].drop(columns="surge")
    base = t_all.sort_values(["time", "rank"])
    plus = pd.concat([t_all, s]).sort_values(["time", "rank"]).reset_index(drop=True)
    cap = lambda t, n: RK.kept(t.groupby("time", sort=True, group_keys=False).head(n))
    K = {"ladder40_cap5": cap(base, 5), "plus_surge_cap5": cap(plus, 5), "plus_surge_uncapped": RK.kept(plus)}
    out = {"size": size}
    op_all = P[P.m <= 60]
    for nm, k in K.items():
        q = op_all[op_all.fid.isin(k.fid)]
        g = q.groupby("time").lo
        st = pd.DataFrame({"n": g.size(), "mean": g.mean(), "sum": g.sum()})
        dd, _, _ = RK.account_path(k, P, size=1.0)
        nmax, wm = int(st.n.max()), float(st["mean"].min())
        r = LC.daily(k, size)
        out[nm] = {"fills": int(len(k)), "extra_fills": int((k.fid >= 2 * 10 ** 6).sum()), "n_max_open": nmax,
                   "worst_mean_of_open%": round(wm * 100, 1), "worst_minute": str(st["mean"].idxmin()),
                   "worst_sum_units": round(float(st["sum"].min()), 3), "mark_low_dd_units": round(float(dd.min()), 3),
                   "full_book_stress%": round(nmax * abs(wm) * size * 100, 1), "e2d_size_limit%": round(25 / (nmax * abs(wm)), 2),
                   "explore": {"ann%": round(float(r.loc[LC.SMP["explore"][0]:LC.SMP["explore"][1]].mean() * 365 * 100), 2),
                               "SR": round(mx.sharpe(r.loc[LC.SMP["explore"][0]:LC.SMP["explore"][1]], 365), 2),
                               "worst_day%": round(float(r.loc[LC.SMP["explore"][0]:LC.SMP["explore"][1]].min() * 100), 2)}}
        print(nm, json.dumps(out[nm]), flush=True)
    a, b = K["ladder40_cap5"], K["plus_surge_cap5"]
    lost = a[~a.fid.isin(b.fid)]
    big = plus.groupby("time").size()
    crash = big[big >= 5].index                                   # minutes with >= 5 candidate hits = cascades
    bc = b[b.time.isin(crash)]
    out["displaced_top40_fills"] = {"n": int(len(lost)), "mean_net_bp": round(float(((lost.h60 - (RK.COST + lost.slip)) * 1e4).mean()), 1) if len(lost) else None,
                                    "explore_n": int((lost.time < "2025-01-01").sum())}
    out["crash_minutes"] = {"n": int(len(crash)), "fills_taken": int(len(bc)), "extra_share": round(float((bc.fid >= 2 * 10 ** 6).mean()), 3) if len(bc) else None}
    print(json.dumps({k_: out[k_] for k_ in ("displaced_top40_fills", "crash_minutes")}), flush=True)
    json.dump(out, open("research/is3/ltnb_c.json", "w"), indent=1)


if __name__ == "__main__":
    {"a": form_a, "fetch": fetch, "build": build, "b": form_b, "paths": paths_surge, "c": form_c}[sys.argv[1]](*sys.argv[2:])
