"""DSQ b2: honest post-announcement short. Announcement hour A = first hour in [S-240h, S-24h] with hourly $vol > 5x the median hourly $vol of the 30 d
before S-240h. Short from close of A+1h to S-24h (pays entry + exit cost, receives funding if positive); buckets by trailing-3d funding at entry.
Placebo: the same detector on the same coin's earlier windows (S' = S - 30..180 d, 6 tries). EXPLORE (S <= 2025-06-30) only. NOT registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dsq2 -> research/is3/dsq_b2.json"""
import json, glob, os, sys
import numpy as np, pandas as pd
CUT = pd.Timestamp("2025-06-30 23:59", tz="UTC")   # copied from is3_dsq (importing it re-runs that script)
H = pd.Timedelta(hours=1)
CONFIRM = "--confirm" in sys.argv   # DSQ_post_announcement_short prereg: settlements after CUT, ONE look
YOUNG = "--young" in sys.argv       # DSY (11-28): the unseen coins with 40-200 d of hourly trading, all dates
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


def trade(px, qv, fr, A, S):
    a, b = A + H, S - 24 * H
    if b - a < 12 * H or a not in px.index or b not in px.index:
        return None
    pa, pb = float(px.loc[a]), float(px.loc[b])
    if not (pa > 0 and pb > 0):
        return None
    ret = pb / pa - 1; f = float(fr[(fr.index > a) & (fr.index <= b)].sum())
    pre = float(fr[(fr.index > a - 72 * H) & (fr.index <= a)].sum() / 3 * 1e4)
    dv = float(qv[(qv.index > a - 168 * H) & (qv.index <= a)].sum() / 7)
    c = FEE + cost(dv)
    return {"pnl": -ret + f - 2 * c, "ret": ret, "pre_bp": pre, "hold_h": (b - a) / H, "lead_h": (S - A) / H, "cost": c}


# a settlement = a perp Binance no longer lists as TRADING (exchangeInfo cache). The 1h archive alone ends at the last downloaded month for live coins
# (first confirm run, 11-28 23:2x: 451 of 466 'events' were live coins at 2026-11-01 00:00) -> required for both samples.
_info = json.load(open("data/bn/live_exchange_info.json"))
TRADING = {x["symbol"] for x in _info["symbols"] if x.get("status") == "TRADING"}
rows, plc, nodet = [], [], 0
rng = np.random.default_rng(13)
for fp in sorted(glob.glob("data/bn/klines_1h_all/*.parquet")):
    sym = os.path.basename(fp)[:-8]
    if sym in TRADING:
        continue
    d = pd.read_parquet(fp, columns=["t", "c", "qv"]); d.index = pd.to_datetime(d.t, unit="ms", utc=True) + H
    live = d[d.qv > 0]
    if YOUNG:
        if not (24 * 40 <= len(live) < 24 * 200):
            continue
    elif len(live) < 24 * 200:
        continue
    S = live.index[-1]
    if S > pd.Timestamp.now(tz="UTC") - pd.Timedelta(days=5) or (not YOUNG and ((S > CUT) != CONFIRM)):
        continue
    ff = f"data/bn/funding_all/{sym}.parquet"
    if not os.path.exists(ff):
        continue
    g = pd.read_parquet(ff); fr = pd.Series(g.fundingRate.to_numpy(), pd.to_datetime(g.time, unit="ms", utc=True)).sort_index()
    A = detect(d.qv, S)
    if A is None:
        nodet += 1
    else:
        t = trade(d.c, d.qv, fr, A, S)
        if t:
            rows.append({"sym": sym, "S": str(S), "year": S.year, "bucket": bucket(t["pre_bp"]), **t})
    for k in range(6):
        S2 = S - pd.Timedelta(hours=int(rng.integers(30 * 24, 180 * 24)))
        A2 = detect(d.qv, S2)
        if A2 is not None:
            t = trade(d.c, d.qv, fr, A2, S2)
            if t:
                plc.append({"sym": sym, "year": S.year, "bucket": bucket(t["pre_bp"]), **t})
ev, pl = pd.DataFrame(rows), pd.DataFrame(plc)
out = {"n_events": len(ev), "no_detection": nodet, "lead_h_median": float(ev.lead_h.median()), "lead_h_p10_p90": [float(ev.lead_h.quantile(.1)), float(ev.lead_h.quantile(.9))],
       "hold_h_median": float(ev.hold_h.median()),
       "all": {"mean%": round(ev.pnl.mean() * 100, 2), "median%": round(ev.pnl.median() * 100, 2), "hit": round(float((ev.pnl > 0).mean()), 2),
               "t": round(float(ev.pnl.mean() / (ev.pnl.std() / np.sqrt(len(ev)))), 2), "cost_median_bp": round(ev.cost.median() * 1e4, 1)},
       "placebo": {"n": len(pl), "mean%": round(pl.pnl.mean() * 100, 2) if len(pl) else None, "median%": round(pl.pnl.median() * 100, 2) if len(pl) else None},
       "by_year": {int(k): {"n": int(len(x)), "mean%": round(x.pnl.mean() * 100, 1), "median%": round(x.pnl.median() * 100, 1)} for k, x in ev.groupby("year")},
       "by_bucket": {lab: {"n": int((ev.bucket == lab).sum()), "mean%": round(ev[ev.bucket == lab].pnl.mean() * 100, 1), "median%": round(ev[ev.bucket == lab].pnl.median() * 100, 1)}
                     for lab in [b[2] for b in BUCKETS] if (ev.bucket == lab).any()},
       "worst5": ev.nsmallest(5, "pnl")[["sym", "S", "pnl", "pre_bp", "lead_h"]].round(3).to_dict("records"),
       "top5": ev.nlargest(5, "pnl")[["sym", "S", "pnl", "pre_bp", "lead_h"]].round(3).to_dict("records")}
u = ev[ev.bucket == "-10..5"].copy(); u["day"] = u.S.str[:10]
cl = u.groupby("day").pnl.mean()
out["uncrowded"] = {"n": len(u), "settle_days": int(len(cl)), "t_day_clustered": round(float(cl.mean() / (cl.std() / np.sqrt(len(cl)))), 2),
                    "top3_share": round(float(u.pnl.nlargest(3).sum() / u.pnl.sum()), 2),
                    "by_year": {int(k): {"n": int(len(x)), "mean%": round(x.pnl.mean() * 100, 1), "median%": round(x.pnl.median() * 100, 1), "hit": round(float((x.pnl > 0).mean()), 2)} for k, x in u.groupby("year")},
                    "funding_mean%": round(float((u.pnl + u.ret + 2 * u.cost).mean() * 100), 2), "ret_median%": round(u.ret.median() * 100, 1),
                    "placebo_same_bucket": {"n": int((pl.bucket == "-10..5").sum()), "mean%": round(pl[pl.bucket == "-10..5"].pnl.mean() * 100, 2), "median%": round(pl[pl.bucket == "-10..5"].pnl.median() * 100, 2)},
                    "events": u[["sym", "S", "pnl", "lead_h"]].round(3).to_dict("records")}
print(json.dumps({k: v for k, v in out.items() if k != "uncrowded"}, indent=1, default=str)); print(json.dumps({k: v for k, v in out["uncrowded"].items() if k != "events"}, indent=1))
out["events_all"] = ev.round(5).to_dict("records")   # DSC 11-28: every event (all buckets), same frozen rule
json.dump(out, open(f"research/is3/{'dsy_a' if YOUNG else ('dsq_confirm' if CONFIRM else 'dsq_b2')}.json", "w"), indent=1, default=str)
