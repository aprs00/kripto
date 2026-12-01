"""LT40 (insilico 12-01): the ladder on Binance volume ranks 21-40.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_lt40 universe    # -> data/is3/top40_universe.parquet (ranks 21-40)
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_lt40 fetch       # 1-min archive months into data/is3/k1m_top (unit, resumable)
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_lt40 build       # events_late k30 fills for ranks 21-40 -> data/is3/lt40_fills.parquet"""
import sys
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from research.studies import is3_e2 as E
from research.studies import is3_ladtop as T

OUT = T.OUT
U40 = OUT / "top40_universe.parquet"


def universe():
    T.TOPN = 40
    u = T.universe()
    u = u[u["rank"] > 20].reset_index(drop=True)
    u.to_parquet(U40)
    print(len(u), "coin-days,", u.coin.nunique(), "coins", flush=True)


def fetch(end="2026-11"):
    from scripts import minute_study as ms
    u = pd.read_parquet(U40)
    u = u[u.day < pd.Timestamp(end, tz="UTC")]
    u["m"] = u.day.dt.strftime("%Y-%m")
    u["pm"] = (u.day - pd.Timedelta("2D")).dt.strftime("%Y-%m")
    u["nm"] = (u.day + pd.Timedelta("2D")).dt.strftime("%Y-%m")
    ms.DIR = OUT / "k1m_top"
    ms.DIR.mkdir(parents=True, exist_ok=True)

    def job(cg):
        need = sorted(set(cg[1].m) | set(cg[1].pm) | set(cg[1].nm))
        got = T.have_months(cg[0])
        need = [m for m in need if m not in got and m < end]
        if need:
            ms.download([cg[0]], need, log=lambda x: None)
            print(cg[0], len(need), "months", flush=True)
    with ThreadPoolExecutor(2) as ex:
        list(ex.map(job, u.groupby("coin")))
    print("FETCH DONE", flush=True)


def build(workers=1):
    u = pd.read_parquet(U40)
    jobs = [(c, E.LO, E.HI, g[["day", "rank", "age"]], -30) for c, g in u.groupby("coin")]
    out = [E.one_k(j) for j in jobs]
    t = pd.concat([x for x in out if len(x)]).sort_values(["time", "coin"]).reset_index(drop=True)
    t.to_parquet(OUT / "lt40_fills.parquet")
    print(len(t), "fills", t.coin.nunique(), "coins", flush=True)


if __name__ == "__main__" and sys.argv[1] in ("universe", "fetch", "build"):
    {"universe": universe, "fetch": fetch, "build": build}[sys.argv[1]](*sys.argv[2:])


# ---- b: explore (and, after prereg, confirm) -------------------------------------------------------------------------------------------------------
SMP = {"explore": ("2021-01-01", "2024-12-31"), "confirm": ("2025-01-01", "2026-10-31")}


def lt40_fills():
    t = pd.read_parquet(OUT / "lt40_fills.parquet")
    lim = t.coin.map(E.bands()).fillna(0.15)
    return t[t.depth <= lim].reset_index(drop=True)


def day_t(net, time):
    d = net.groupby(time.dt.floor("D")).sum()
    return float(d.mean() / (d.std(ddof=1) / len(d) ** .5)) if len(d) > 2 else float("nan")


def per_fill(t, lo, hi):
    import numpy as np
    from research.studies import is3_e2risk as RK
    x = t[(t.time >= pd.Timestamp(lo, tz="UTC")) & (t.time <= pd.Timestamp(hi, tz="UTC") + pd.Timedelta("1D"))]
    net = x.h60 - (RK.COST + x.slip)
    d = net.groupby(x.time.dt.floor("D")).sum()
    top3 = float(d.nlargest(3).sum() / d.sum()) if d.sum() > 0 else float("nan")
    return {"n": len(x), "mean_bp": round(float(net.mean() * 1e4), 1), "median_bp": round(float(net.median() * 1e4), 1), "day_t": round(day_t(net, x.time), 2),
            "top3_day_share": round(top3, 2), "slip_bp": round(float(x.slip.mean() * 1e4), 1),
            "by_year": {int(y): [int(len(g)), round(float((g.h60 - RK.COST - g.slip).mean() * 1e4), 1)] for y, g in x.groupby(x.time.dt.year)}}


def account(t, lo, hi, size=None):
    import numpy as np
    from kripto import metrics as mx
    from research.studies import is3_e2risk as RK
    from research.studies import is3_lcs as LC
    x = t[(t.time >= pd.Timestamp(lo, tz="UTC")) & (t.time <= pd.Timestamp(hi, tz="UTC") + pd.Timedelta("1D"))].reset_index(drop=True)
    k = RK.kept(x)
    mo = LC_max_open(k)
    if size is None:
        size = min(0.05, 0.25 / (0.5 * mo))          # E2d at this universe's own worst case (explore), capped at research's 5 %
    r = ((k.h60 - (RK.COST + k.slip)) * size).groupby(k.time.dt.floor("D")).sum()
    r = r.reindex(pd.date_range(lo, hi, tz="UTC"), fill_value=0.0)
    e = 1 + r.cumsum()
    return {"fills": len(k), "max_open": mo, "batch_max": int(k.groupby("time").size().max()), "size": round(size, 4),
            "SR": round(mx.sharpe(r, 365), 2), "ann%": round(float(r.mean() * 365 * 100), 2), "worst_day%": round(float(r.min() * 100), 2),
            "booked_mdd%": round(float((e - e.cummax()).min() * 100), 2)}, size


def LC_max_open(k):
    from research.studies import is3_e2risk as RK
    ev = pd.concat([pd.Series(1, k.time), pd.Series(-1, k.time + pd.Timedelta(minutes=RK.HOLD))]).groupby(level=0).sum().sort_index()
    return int(ev.cumsum().max())


def explore(sample="explore"):
    import json
    from research.studies import is3_e2risk as RK
    t20 = RK.fills().assign(tier="1-20")
    t40 = lt40_fills().assign(tier="21-40")
    both = pd.concat([t20, t40]).sort_values(["time", "coin"]).reset_index(drop=True)
    lo, hi = SMP["explore"]
    out = {"per_fill": {"1-20": per_fill(t20, lo, hi), "21-40": per_fill(t40, lo, hi)}}
    a20, s20 = account(t20, lo, hi)
    a40, s40 = account(both, lo, hi)
    out["account"] = {"top20": a20, "top40": a40}
    if sample == "confirm":
        lo, hi = SMP["confirm"]
        out["confirm"] = {"per_fill": {"1-20": per_fill(t20, lo, hi), "21-40": per_fill(t40, lo, hi)},
                          "account": {"top20": account(t20, lo, hi, s20)[0], "top40": account(both, lo, hi, s40)[0]}}
    print(json.dumps(out, indent=1))
    json.dump(out, open(f"research/is3/lt40_{sample}.json", "w"), indent=1)


if __name__ == "__main__" and sys.argv[1] in ("explore", "confirm"):
    explore(sys.argv[1])


def paths40():
    """Minute paths (fill -> exit) for the ranks 21-40 fills, same layout as is3_e2risk.paths (fid = row in lt40_fills(), offset 10**6)."""
    import numpy as np
    t = lt40_fills()
    rows = []
    for coin, g in t.groupby("coin"):
        for x in T.series(coin, E.LO, E.HI):
            for i, f in g[(g.time >= x.index[0]) & (g.time <= x.index[-1])].iterrows():
                seg = x.loc[f.time: f.time + pd.Timedelta(minutes=61)]
                if len(seg) < 62:
                    continue
                p = seg.c.iloc[61] / (1 + f.h60)
                rows.append(pd.DataFrame({"fid": 10 ** 6 + i, "m": np.arange(62), "time": seg.index[:62],
                                          "lo": seg.l.to_numpy()[:62] / p - 1, "cl": seg.c.to_numpy()[:62] / p - 1}))
    P = pd.concat(rows, ignore_index=True)
    P.to_parquet(OUT / "lt40_paths.parquet")
    print(len(t), "fills,", P.fid.nunique(), "with paths", flush=True)


def mark_mdd(sample="explore"):
    """Mark-low mdd of the top-20 and top-40 accounts at the sizes in lt40_<sample>.json (e2_paths + lt40_paths)."""
    import json
    from research.studies import is3_e2risk as RK
    res = json.load(open(f"research/is3/lt40_{sample}.json"))
    P = pd.concat([pd.read_parquet(OUT / "e2_paths.parquet"), pd.read_parquet(OUT / "lt40_paths.parquet")], ignore_index=True)
    t20 = RK.fills().reset_index(names="fid")
    t40 = lt40_fills().reset_index(names="fid").assign(fid=lambda d: d.fid + 10 ** 6)
    out = {}
    for nm, t, key in (("top20", t20, "top20"), ("top40", pd.concat([t20, t40]).sort_values(["time", "coin"]).reset_index(drop=True), "top40")):
        t = t[t.fid.isin(P.fid.unique())]
        o = {}
        for s, (lo, hi) in SMP.items():
            if s == "confirm" and sample != "confirm":
                continue
            x = t[(t.time >= pd.Timestamp(lo, tz="UTC")) & (t.time <= pd.Timestamp(hi, tz="UTC") + pd.Timedelta("1D"))].reset_index(drop=True)
            k = RK.kept(x)
            dd, _, _ = RK.account_path(k, P, size=res["account"][key]["size"])
            o[s] = round(float(dd.min() * 100), 2)
        out[nm] = o
    res["mark_low_mdd%"] = out
    print(json.dumps(out))
    json.dump(res, open(f"research/is3/lt40_{sample}.json", "w"), indent=1)


if __name__ == "__main__" and sys.argv[1] in ("paths", "mark"):
    {"paths": paths40, "mark": mark_mdd}[sys.argv[1]](*sys.argv[2:])


# ---- d: per-minute cap ------------------------------------------------------------------------------------------------------------------------------
ARMS_D = {"live_top20_u2.9": ("1-20", None, 0.029), "top20_n5_5.5": ("1-20", 5, 0.055), "top40_n5_5.5": ("all", 5, 0.055)}


def form_d(sample="explore"):
    import json
    from kripto import metrics as mx
    from research.studies import is3_e2risk as RK
    P = pd.concat([pd.read_parquet(OUT / "e2_paths.parquet"), pd.read_parquet(OUT / "lt40_paths.parquet")], ignore_index=True)
    t20 = RK.fills().reset_index(names="fid")
    t40 = lt40_fills().reset_index(names="fid").assign(fid=lambda d: d.fid + 10 ** 6)
    have = set(P.fid.unique())
    U = {"1-20": t20[t20.fid.isin(have)], "all": pd.concat([t20, t40])}
    U["all"] = U["all"][U["all"].fid.isin(have)]
    out = {}
    for s, (lo, hi) in SMP.items():
        if s == "confirm" and sample != "confirm":
            continue
        o = {}
        for nm, (u, cap, size) in ARMS_D.items():
            x = U[u]
            x = x[(x.time >= pd.Timestamp(lo, tz="UTC")) & (x.time <= pd.Timestamp(hi, tz="UTC") + pd.Timedelta("1D"))]
            x = x.sort_values(["time", "rank", "coin"]).reset_index(drop=True)          # arrival order inside a minute = volume rank
            if cap:
                x = x.groupby("time", sort=True, group_keys=False).head(cap).reset_index(drop=True)
            k = RK.kept(x)
            r = ((k.h60 - (RK.COST + k.slip)) * size).groupby(k.time.dt.floor("D")).sum().reindex(pd.date_range(lo, hi, tz="UTC"), fill_value=0.0)
            dd, _, _ = RK.account_path(k, P, size=size)
            o[nm] = {"fills": len(k), "max_open": LC_max_open(k), "SR": round(mx.sharpe(r, 365), 2), "ann%": round(float(r.mean() * 365 * 100), 2),
                     "worst_day%": round(float(r.min() * 100), 2), "mark_low_mdd%": round(float(dd.min() * 100), 2),
                     "share_21_40": round(float((k.fid >= 10 ** 6).mean()), 2)}
        out[s] = o
    print(json.dumps(out, indent=1))
    json.dump(out, open(f"research/is3/lt40_d_{sample}.json", "w"), indent=1)


if __name__ == "__main__" and sys.argv[1] in ("d",):
    form_d(*sys.argv[2:])


def form_o():
    """LT40O: cap order sensitivity at 2.9 % (rank / random x 20 / deepest first)."""
    import json
    import numpy as np
    from kripto import metrics as mx
    from research.studies import is3_e2risk as RK
    P = pd.concat([pd.read_parquet(OUT / "e2_paths.parquet"), pd.read_parquet(OUT / "lt40_paths.parquet")], ignore_index=True)
    t20 = RK.fills().reset_index(names="fid")
    t40 = lt40_fills().reset_index(names="fid").assign(fid=lambda d: d.fid + 10 ** 6)
    U = pd.concat([t20, t40]); U = U[U.fid.isin(set(P.fid.unique()))]
    size, out = 0.029, {}

    def run(x, lo, hi, mark=True):
        x = x.groupby("time", sort=True, group_keys=False).head(5).reset_index(drop=True)
        k = RK.kept(x)
        r = ((k.h60 - (RK.COST + k.slip)) * size).groupby(k.time.dt.floor("D")).sum().reindex(pd.date_range(lo, hi, tz="UTC"), fill_value=0.0)
        o = {"SR": round(mx.sharpe(r, 365), 2), "ann%": round(float(r.mean() * 365 * 100), 2), "share_21_40": round(float((k.fid >= 10 ** 6).mean()), 2)}
        if mark:
            dd, _, _ = RK.account_path(k, P, size=size)
            o["mark_low_mdd%"] = round(float(dd.min() * 100), 2)
        return o
    for s, (lo, hi) in SMP.items():
        x = U[(U.time >= pd.Timestamp(lo, tz="UTC")) & (U.time <= pd.Timestamp(hi, tz="UTC") + pd.Timedelta("1D"))]
        o = {"rank": run(x.sort_values(["time", "rank", "coin"]), lo, hi), "deepest": run(x.sort_values(["time", "depth"], ascending=[True, False]), lo, hi)}
        rs = [run(x.assign(_r=np.random.default_rng(i).random(len(x))).sort_values(["time", "_r"]), lo, hi, mark=False)["SR"] for i in range(20)]
        o["random_SR"] = {"mean": round(float(np.mean(rs)), 2), "min": round(float(min(rs)), 2), "max": round(float(max(rs)), 2)}
        out[s] = o
    print(json.dumps(out, indent=1))
    json.dump(out, open("research/is3/lt40o.json", "w"), indent=1)


if __name__ == "__main__" and sys.argv[1] == "o":
    form_o()
