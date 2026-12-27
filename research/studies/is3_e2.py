"""InSilico pass 3, E2 a: walk-forward of the resting ladder (T1, frozen mechanics) over k x hold x slots, causal top-20 Binance universe.

  .venv/bin/python -m research.studies.is3_e2 build <k>      # fills for k sigma, 2021-01..2026-10 -> data/is3/e2_k<k>.parquet (k=30 reuses ladtop_x/c/v)
  .venv/bin/python -m research.studies.is3_e2 wf             # walk-forward (18 configs), registered as one walk_forward line
  .venv/bin/python -m research.studies.is3_e2 build <k> 1 top40   # LT40Q: ranks 21-40 fills (same events) -> data/is3/e2t40_k<k>.parquet
  .venv/bin/python -m research.studies.is3_e2 wf top40       # LT40-WF: top-40, <= 5 new fills/min by volume rank, 2.9 % per order (research/is3/lt40wf_prereg.json)
  .venv/bin/python -m research.studies.is3_e2 counts top40   # fills / band / cap drops / kept per config, NO returns (sanity before the one WF)
  .venv/bin/python -m research.studies.is3_e2 dry top20      # known answer, NOT registered: must print OOS SR 1.939, grid median 1.88 (E2a)

Mechanics as is3_ladtop.events: bid k*sigma (24-h std of 1-min log returns) below the previous close, fill if the low is 30 bp through, exit at market
`hold` minutes later, one position per coin per hour. Account: 5% per order, all same-minute fills taken while fewer than `slots` are open.
Audit rules (research/is3/T1i_audit.md): fills deeper than the coin's PERCENT_PRICE band are dropped.
"""
from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from kripto import data, research
from kripto import events as ev
from kripto import metrics as mx
from research.studies import is3_ladtop as T

OUT = T.OUT
LO, HI = pd.Timestamp("2021-01-01", tz="UTC"), pd.Timestamp("2026-11-01", tz="UTC")
KS, HOLDS, SLOTS, SIZE = (20, 30, 40), (15, 60, 240), (5, 10), 0.05
# universe modes (LT40Q 12-27): top20 = E2a exactly; top40 = top20 fills + ranks 21-40 fills from the same event code, capped per minute in volume-rank order
UNIV = {"top20": {"dataset": "bntop20_1m", "cap": None, "size": 0.05, "out": "e2_wf.json"},
        "top40": {"dataset": "bntop40_1m", "cap": 5, "size": 0.029, "out": "e2_wf_top40.json"}}


def events_late(c, h, l, v, idx, k=30, through=T.THROUGH, lock=60):
    """One bar of delay on both sides: the quote uses the close two minutes back (sigma too), the exit is one minute late (hold + 1)."""
    r = np.diff(np.log(c), prepend=np.nan)
    sig = pd.Series(r).rolling(1440, min_periods=720).std().to_numpy()
    cp, sp = np.roll(c, 2), np.roll(sig, 2)
    lim = cp * (1 - k * sp)
    rows, last, T_ = [], -1, len(c)
    for t in np.flatnonzero((l <= lim * (1 - through)) & (sp > 0)):
        if t < 720 or t <= last or t + 1442 >= T_:
            continue
        p = lim[t]
        row = {"time": idx[t], "t": t, "depth": k * sp[t]}
        for hh in (15, 60, 240):
            row[f"h{hh}"] = c[t + hh + 1] / p - 1
        rows.append(row)
        last = t + lock
    return pd.DataFrame(rows)


def one_k(a):
    coin, lo, hi, days, k = a
    out = []
    late = k < 0
    for x in T.series(coin, lo, hi):
        f = events_late if late else T.events
        e = f(*(x[f_].to_numpy() for f_ in ("c", "h", "l", "qv")), x.index, k=abs(k))
        if len(e):
            e["slip"] = ev.slip_per_day(x["qv"].to_frame(coin))[coin].reindex(e.time.dt.floor("D")).to_numpy()
            out.append(e)
    if not out:
        return pd.DataFrame()
    e = pd.concat(out).assign(coin=coin, day=lambda d: d.time.dt.floor("D")).merge(days, on="day")
    return e[(e.time >= lo) & (e.time < hi)].drop(columns="t")


def build(k, workers=2, universe="top20"):
    k, workers = int(k), int(workers)
    u = pd.read_parquet(OUT / ("top_universe.parquet" if universe == "top20" else "top40_universe.parquet"))   # top40_universe = ranks 21-40 only
    u = u[(u.day >= LO) & (u.day < HI)]
    jobs = [(c, LO, HI, g[["day", "rank", "age"]], k) for c, g in u.groupby("coin")]
    with ProcessPoolExecutor(workers) as ex:
        t = pd.concat([x for x in ex.map(one_k, jobs) if len(x)]).sort_values(["time", "coin"]).reset_index(drop=True)
    t.to_parquet(OUT / (f"e2_k{k}.parquet" if universe == "top20" else f"e2t40_k{k}.parquet"))      # k < 0: the one-bar-late version of |k| (events_late)
    print(k, len(t), "fills", t.coin.nunique(), "coins", t.time.min(), t.time.max(), flush=True)


def fills(k, universe="top20") -> pd.DataFrame:
    if k == 30:
        t = pd.concat([pd.read_parquet(OUT / f"ladtop_{s}.parquet") for s in "xcv"])
    else:
        t = pd.read_parquet(OUT / f"e2_k{k}.parquet")
    if universe == "top40":
        t = pd.concat([t, pd.read_parquet(OUT / f"e2t40_k{k}.parquet")])
    return t[(t.time >= LO) & (t.time < HI)].sort_values(["time", "coin"]).reset_index(drop=True)


def capped(t, cap):
    """At most `cap` new fills per minute, most liquid first (volume rank), as kripto.ladder's ladder_caps and LT40O."""
    if not cap:
        return t
    return t.sort_values(["time", "rank", "coin"]).groupby("time", sort=True, group_keys=False).head(cap).reset_index(drop=True)


def bands() -> dict:
    """multiplierDown of PERCENT_PRICE per base coin (how far below mark a bid may rest)."""
    d = json.load(open(data.DATA / "bn" / "live_exchange_info.json"))
    out = {}
    for s in d["symbols"]:
        if s.get("quoteAsset") != "USDT" or s.get("contractType") != "PERPETUAL":
            continue
        for f in s["filters"]:
            if f["filterType"] == "PERCENT_PRICE":
                out[s["symbol"][:-4]] = 1 - float(f["multiplierDown"])
    return out


def daily(t, hold, slots, cost=1.0, drop=(), size=SIZE):
    """Daily account returns (P&L booked on the fill day), as is3_ladtop.account but 5% per order and a cost multiplier."""
    t = t[~t.coin.isin(drop)]
    until, keep = [], []
    for tm, g in t.groupby("time", sort=True):
        until = [x for x in until if x > tm]
        if len(until) < slots:
            keep.append(g)
            until += [tm + pd.Timedelta(minutes=hold)] * len(g)
    g = pd.concat(keep)
    net = g[f"h{hold}"] - cost * (7e-4 + g.slip)
    idx = pd.date_range(LO, HI, tz="UTC", inclusive="left")
    return (net * size).groupby(g.time.dt.floor("D")).sum().reindex(idx, fill_value=0.0), len(g)


def wf(universe="top20", dry=False, train_days=240, test_days=60):
    U = UNIV[universe]
    bd = bands()
    configs = [{"k": k, "hold": h, "slots": s} for k in KS for h in HOLDS for s in SLOTS]
    F = {}
    for k in KS:
        t = fills(k, universe)
        lim = t.coin.map(bd).fillna(0.15)
        n0 = len(t)
        F[k] = t[t.depth <= lim]
        n1 = len(F[k])
        F[k] = capped(F[k], U["cap"])                      # band first (a bid outside the band never rests), then the per-minute cap
        print(f"k{k}: {n0} fills, {n0 - n1} beyond the PERCENT_PRICE band dropped, {n1 - len(F[k])} over the per-minute cap", flush=True)
    R, sums, n = {}, [], {}
    for i, p in enumerate(configs):
        R[i], n[i] = daily(F[p["k"]], p["hold"], p["slots"], size=U["size"])
        sums.append({"i": i, **p, "n": n[i], "sharpe": round(mx.sharpe(R[i], 365), 2), "cagr": round(float((1 + R[i]).prod() ** (365 / len(R[i])) - 1), 4)})
    R = pd.DataFrame(R)
    folds, oos, avg, start = [], [], [], LO + pd.Timedelta(days=train_days)
    while start < HI:
        end = start + pd.Timedelta(days=test_days)
        ins = R[R.index < start]
        score = ins.mean() / ins.std() * np.sqrt(365)
        b = int(score.idxmax())
        seg = R.loc[(R.index >= start) & (R.index < end), b]
        oos.append(seg)
        avg.append(R.loc[(R.index >= start) & (R.index < end)].mean(axis=1))
        folds.append({"from": str(start.date()), **configs[b], "is_sr": round(float(score[b]), 2), "oos_sr": round(mx.sharpe(seg, 365), 2)})
        start = end
    o, a = pd.concat(oos), pd.concat(avg)
    last = folds[-1]
    stress = {}
    for lab, kw in (("cost2x", {"cost": 2.0}), ("small200", {"drop": ("BTC", "ETH")}), ("small200_cost2x", {"cost": 2.0, "drop": ("BTC", "ETH")})):
        stress[lab] = []
        for f in folds:                                    # the same causal choices, re-priced
            r, _ = daily(F[f["k"]], f["hold"], f["slots"], size=U["size"], **kw)
            fr = pd.Timestamp(f["from"], tz="UTC")
            stress[lab].append(r[(r.index >= fr) & (r.index < fr + pd.Timedelta(days=test_days))])
        stress[lab] = round(mx.sharpe(pd.concat(stress[lab]), 365), 2)
    eq = (1 + o).cumprod()
    out = {"strategy": "ladder", "dataset": U["dataset"], "n_configs": len(configs),
           "grid_median_sharpe": float(pd.DataFrame(sums).sharpe.median()), "grid_frac_positive": float((pd.DataFrame(sums).sharpe > 0).mean()),
           "oos": mx.summary(o, n_trials=research.n_trials("walk_forward") + 1), "oos_grid_avg": round(mx.sharpe(a, 365), 3),
           "oos_by_year": {str(y): round(float(x.sum()), 4) for y, x in o.groupby(o.index.year)},
           "oos_mdd": round(float((eq / eq.cummax() - 1).min()), 4), "oos_worst_day": round(float(o.min()), 4),
           "stress_sr": stress, "chosen_today": last, "size_per_order": U["size"], "cap_per_min": U["cap"], "band_rule": "PERCENT_PRICE multiplierDown, delisted 0.15",
           "note": "InSilico E2a; fills from research/studies/is3_e2.py; P&L booked on fill day; 2026 = vault year (spent for T1k30 h60)"}
    res = {**out, "folds": folds, "grid": sorted(sums, key=lambda d: -d["sharpe"])}
    if dry:                                                # known-answer run: not registered, not written over the registered result
        print(json.dumps({"dry": universe, "oos_sr": out["oos"].get("sharpe"), "grid_median": out["grid_median_sharpe"], "n_fills": n}, default=str))
        return res
    research.log_trial({"kind": "walk_forward", **out})
    (OUT / U["out"]).write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({k: v for k, v in res.items() if k != "folds"}, indent=1, default=str))
    print("\n".join(f"{f['from']} k{f['k']} h{f['hold']} s{f['slots']} is {f['is_sr']} oos {f['oos_sr']}" for f in folds))


def counts(universe="top40"):
    """Sanity numbers for a universe WITHOUT any return (LT40Q: the top-40 WF's numbers belong to its one registered run): fills, band and cap drops,
    kept fills per config, wall time of one config."""
    import time
    U, bd, out = UNIV[universe], bands(), {}
    for k in KS:
        t = fills(k, universe)
        b = t[t.depth <= t.coin.map(bd).fillna(0.15)]
        c = capped(b, U["cap"])
        t0 = time.time()
        kept = {f"h{h}s{s}": daily(c, h, s, size=U["size"])[1] for h in HOLDS for s in SLOTS}
        out[f"k{k}"] = {"fills": len(t), "band_dropped": len(t) - len(b), "cap_dropped": len(b) - len(c), "share_21_40": round(float((c["rank"] > 20).mean()), 3),
                        "kept": kept, "s_per_config": round((time.time() - t0) / 6, 2)}
    print(json.dumps(out, indent=1))
    return out


def robust(universe="top40", k=30, hold=60, slots=5):
    """E2b robustness block of one frozen config (design.md robust.worst): base, 2x cost, one bar late (fills(-k)), first 6 / 12 months dropped, $200 (no BTC/ETH).
    Written as code in LT40Q (E2b 11-23 was run by hand: base 2.14, 2x 2.04, late 2.14, drop6 2.11, drop12 2.00 -> worst 2.00 for top20 k30 h60 s5)."""
    U, bd = UNIV[universe], bands()
    k, hold, slots = int(k), int(hold), int(slots)

    def prep(kk):
        t = fills(kk, universe)
        return capped(t[t.depth <= t.coin.map(bd).fillna(0.15)], U["cap"])
    F, L = prep(k), prep(-k)
    sr = lambda r: round(mx.sharpe(r, 365), 2)
    base, n = daily(F, hold, slots, size=U["size"])
    out = {"base": sr(base), "cost2x": sr(daily(F, hold, slots, cost=2.0, size=U["size"])[0]), "late": sr(daily(L, hold, slots, size=U["size"])[0]),
           "drop6": sr(base[base.index >= LO + pd.DateOffset(months=6)]), "drop12": sr(base[base.index >= LO + pd.DateOffset(months=12)]),
           "small200": sr(daily(F, hold, slots, drop=("BTC", "ETH"), size=U["size"])[0]), "n_fills": n}
    out["worst"] = min(out[x] for x in ("base", "cost2x", "late", "drop6", "drop12"))
    out = {"universe": universe, "params": {"k": k, "hold": hold, "slots": slots, "cap": U["cap"], "size": U["size"]}, **out}
    print(json.dumps(out))
    return out


if __name__ == "__main__":
    if sys.argv[1] == "counts":
        counts(*sys.argv[2:])
    elif sys.argv[1] == "robust":
        robust(*sys.argv[2:])
    elif sys.argv[1] == "build":
        build(*sys.argv[2:])
    elif sys.argv[1] == "wf":
        wf(*sys.argv[2:3])
    elif sys.argv[1] == "dry":
        r = wf(sys.argv[2] if len(sys.argv) > 2 else "top20", dry=True)
        if (sys.argv[2:3] or ["top20"])[0] == "top20":
            assert abs(r["oos"]["sharpe"] - 1.939) < 0.0015 and r["grid_median_sharpe"] == 1.88, "E2a known answer broken"
            print("E2a KNOWN ANSWER OK")
