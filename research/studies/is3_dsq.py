"""DSQ: scheduled-delisting endgame on Binance (bnall 1h archives). Settlement S = close of the last hour with volume (= Binance's settlement print, DLX).
a LONG T-3d -> S (no exit trade) and b SHORT T-7d -> T-3d, P&L incl. funding, entry cost = fee 5 bp + slippage_model(trailing 7-d $vol) (+ exit cost for b),
bucketed by trailing-3d funding before entry (bp/day). Placebo: the same coin's windows 30-180 d before S (6 per coin, same lengths, same buckets).
EXPLORE = S <= 2025-06-30 only. --confirm opens S > 2025-06-30 (ONE look, only after a written prereg). Descriptive, NOT registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dsq [--confirm] -> research/is3/dsq_ab.json (dsq_confirm.json)"""
import json, sys, glob, os
import numpy as np, pandas as pd

CONFIRM = "--confirm" in sys.argv
CUT = pd.Timestamp("2025-06-30 23:59", tz="UTC")
H = pd.Timedelta(hours=1)
BUCKETS = [(-np.inf, -50, "<-50"), (-50, -10, "-50..-10"), (-10, 5, "-10..5"), (5, np.inf, ">5")]
FEE = 5e-4


def cost(dv):   # backtest.slippage_model for one daily $ volume, as a fraction
    return float(np.clip(3 * np.sqrt(50e6 / max(dv, 1e4)), 1.5, 25.0) / 1e4)


def bucket(x):
    for lo, hi, lab in BUCKETS:
        if lo <= x < hi:
            return lab
    return None


def window(px, qv, fr, a, b, side):
    """side +1 long / -1 short from hour a to hour b (timestamps of closes). Returns (pnl, ret, fund, pre3d_bp, cost)."""
    try:
        pa, pb = float(px.loc[a]), float(px.loc[b])
    except KeyError:
        return None
    if not (pa > 0 and pb > 0):
        return None
    ret = pb / pa - 1
    f = fr[(fr.index > a) & (fr.index <= b)].sum()
    pre = fr[(fr.index > a - 72 * H) & (fr.index <= a)].sum() / 3 * 1e4
    dv = float(qv[(qv.index > a - 168 * H) & (qv.index <= a)].sum() / 7)
    c = FEE + cost(dv)
    pnl = side * ret - side * f - c * (1 if side > 0 else 2)     # long exits at settlement (no trade); short pays entry + exit
    return pnl, ret, float(f), float(pre), c, dv


rows, plc = [], []
rng = np.random.default_rng(11)
for fp in sorted(glob.glob("data/bn/klines_1h_all/*.parquet")):
    sym = os.path.basename(fp)[:-8]
    d = pd.read_parquet(fp, columns=["t", "c", "qv"])
    d.index = pd.to_datetime(d.t, unit="ms", utc=True) + H      # close time
    live = d[d.qv > 0]
    if len(live) < 24 * 200:
        continue
    S = live.index[-1]
    if S > pd.Timestamp.now(tz="UTC") - pd.Timedelta(days=5):   # still trading
        continue
    if (S > CUT) != CONFIRM:
        continue
    ff = f"data/bn/funding_all/{sym}.parquet"
    if not os.path.exists(ff):
        continue
    g = pd.read_parquet(ff); fr = pd.Series(g.fundingRate.to_numpy(), pd.to_datetime(g.time, unit="ms", utc=True)).sort_index()
    px, qv = d.c, d.qv
    for kind, side, a, b in (("long_T3", 1, S - 72 * H, S), ("short_T7_T3", -1, S - 168 * H, S - 72 * H)):
        w = window(px, qv, fr, a, b, side)
        if w:
            rows.append({"sym": sym, "S": str(S), "year": S.year, "kind": kind, "pnl": w[0], "ret": w[1], "fund": w[2], "pre_bp": w[3], "cost": w[4], "dv_musd": w[5] / 1e6,
                         "bucket": bucket(w[3])})
        for k in range(6):   # placebo: same coin, same window length, 30-180 d earlier
            off = pd.Timedelta(hours=int(rng.integers(30 * 24, 180 * 24)))
            w = window(px, qv, fr, a - off, b - off, side)
            if w:
                plc.append({"sym": sym, "year": S.year, "kind": kind, "pnl": w[0], "ret": w[1], "pre_bp": w[3], "bucket": bucket(w[3])})
ev, pl = pd.DataFrame(rows), pd.DataFrame(plc)
out = {"sample": "confirm" if CONFIRM else "explore", "n_coins": int(ev.sym.nunique()) if len(ev) else 0}
for kind in ("long_T3", "short_T7_T3"):
    e, p = ev[ev.kind == kind], pl[pl.kind == kind]
    o = {"all": {"n": len(e), "pnl_mean%": round(e.pnl.mean() * 100, 2), "pnl_median%": round(e.pnl.median() * 100, 2), "ret_median%": round(e.ret.median() * 100, 2),
                 "placebo_pnl_mean%": round(p.pnl.mean() * 100, 2), "placebo_pnl_median%": round(p.pnl.median() * 100, 2), "cost_median_bp": round(e.cost.median() * 1e4, 1)}}
    for lab in [b[2] for b in BUCKETS]:
        x, y = e[e.bucket == lab], p[p.bucket == lab]
        if len(x):
            o[lab] = {"n": len(x), "pnl_mean%": round(x.pnl.mean() * 100, 2), "pnl_median%": round(x.pnl.median() * 100, 2), "hit": round(float((x.pnl > 0).mean()), 2),
                      "top1_share": round(float(x.pnl.max() / x.pnl.sum()), 2) if x.pnl.sum() > 0 else None,
                      "by_year_mean%": {int(k): round(v * 100, 1) for k, v in x.groupby("year").pnl.mean().items()},
                      "placebo_n": len(y), "placebo_mean%": round(y.pnl.mean() * 100, 2) if len(y) else None, "placebo_median%": round(y.pnl.median() * 100, 2) if len(y) else None}
    o["by_year"] = {int(k): {"n": int(len(g)), "mean%": round(g.pnl.mean() * 100, 1), "median%": round(g.pnl.median() * 100, 1)} for k, g in e.groupby("year")}
    o["top5"] = e.nlargest(5, "pnl")[["sym", "S", "pnl", "pre_bp"]].round(3).to_dict("records")
    o["worst5"] = e.nsmallest(5, "pnl")[["sym", "S", "pnl", "pre_bp"]].round(3).to_dict("records")
    out[kind] = o
print(json.dumps(out, indent=1, default=str))
json.dump(out, open(f"research/is3/{'dsq_confirm' if CONFIRM else 'dsq_ab'}.json", "w"), indent=1, default=str)
