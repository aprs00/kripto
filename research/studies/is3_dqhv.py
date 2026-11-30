"""DQHV (insilico 11-30): HL other-venue clause of the delist_short WF. Events = DSV's detector (research/studies/is3_dsv.py, copied) on HL's delisted coins
(data/is3/hl_delisted_2026-11-28.json), HL daily candles (label = open; close time = label + 1 d). first_seen = close of the spike day A (A + 1 d);
S = end of the last traded day (S_label + 1 d), so S - 24 h = close of the day before the last (DSV's exit).
a: event file research/is3/dqhv_events.json + coverage in load_panel('hl','1d') (close + funding).
b: delist_short weights on that panel (plumbing: entries, exits <= S-24h, funding bucket at entry).
c: per-event P&L at the strategy's own timing (entry next daily close after first sight) vs DSV's (spike-day close), book at the DQR spec, power at n events.
Not registered. PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dqhv -> research/is3/dqhv.json"""
import json, os
import numpy as np, pandas as pd
from kripto import data
from kripto.strategies import delist_short

D = pd.Timedelta(days=1); H = pd.Timedelta(hours=1)
dl = json.load(open("data/is3/hl_delisted_2026-11-28.json"))
cost = lambda dv: float(np.clip(3 * np.sqrt(50e6 / max(dv, 1e4)), 1.5, 25.0) / 1e4)


def detect(dv, S):
    base = dv[(dv.index > S - 40 * D) & (dv.index <= S - 10 * D)]
    if len(base) < 20 or base.median() <= 0:
        return None
    w = dv[(dv.index >= S - 10 * D) & (dv.index <= S - 2 * D)]
    hit = w[w > 5 * base.median()]
    return hit.index[0] if len(hit) else None


ev, cov = [], []
for coin in dl:
    fp = f"data/hl/candles_1d/{coin}.parquet"
    if not os.path.exists(fp):
        cov.append({"coin": coin, "candles": False}); continue
    d = pd.read_parquet(fp); d.index = pd.to_datetime(d.t, unit="ms", utc=True); d = d[d.v > 0]
    cov.append({"coin": coin, "candles": True, "days": len(d), "funding": os.path.exists(f"data/hl/funding/{coin}.parquet")})
    if len(d) < 60:
        continue
    dv = (d.v * d.c).astype(float); S = d.index[-1]
    A = detect(dv, S)
    if A is None:
        continue
    ev.append({"coin": coin, "first_seen": str(A + D), "S": str(S + D), "young": bool(len(d) < 200), "A_label": str(A.date()), "S_label": str(S.date()),
               "dv7": float(dv[(dv.index > A - 7 * D) & (dv.index <= A)].mean())})
json.dump({"note": "DQHV: HL delisting events (DSV detector). first_seen = close of the spike day; S = end of the last traded day; young = < 200 traded days.", "events": ev},
          open("research/is3/dqhv_events.json", "w"), indent=0)
C = pd.DataFrame(cov)
out = {"a": {"delisted": len(dl), "with_candles": int(C.candles.sum()), "with_funding": int(C.funding.fillna(False).sum()), "events": len(ev),
             "young": sum(e["young"] for e in ev)}}

p = data.load_panel("hl", "1d")
c, fund = p["close"], p["funding"]
out["a"]["event_coins_in_panel"] = sum(e["coin"] in c.columns for e in ev)
out["a"]["event_coins_with_funding_in_panel"] = sum(e["coin"] in fund.columns and fund[e["coin"]].notna().any() for e in ev)
E = [{"coin": e["coin"], "first_seen": pd.Timestamp(e["first_seen"]), "S": pd.Timestamp(e["S"]), "young": e["young"]} for e in ev]
w = delist_short(p, events=E)
bpd_f = fund.rolling(3, min_periods=3).sum() / 3 * 1e4
rows = []
for e, raw in zip(E, ev):
    s = w[e["coin"]] if e["coin"] in w else pd.Series(dtype=float)
    held = (s.index + D)[(s < 0).to_numpy()] if len(s) else []
    held = [t for t in held if e["first_seen"] - 2 * D <= t <= e["S"]]
    stop = e["S"] - 24 * H
    lbl = (e["first_seen"]).floor("D")              # close of A = label A+1d's start = first_seen; bucket read at the entry decision bar
    r = {"coin": e["coin"], "entered": bool(held), "young": e["young"]}
    if held:
        a, b = min(held), max(held) + D            # entry close, exit close
        r.update(entry=str(a), exit=str(b), exit_le_stop=bool(b <= stop))
        cl = c[e["coin"]]; ca, cb = float(cl.loc[a - D]), float(cl.loc[b - D])   # close at time t = close of the bar labelled t - 1 d
        fr = fund[e["coin"]][(fund.index >= a) & (fund.index < b)].sum()
        k = cost(raw["dv7"]) + 4.5e-4
        r.update(ret=cb / ca - 1, pnl=-(cb / ca - 1) + float(fr) - 2 * k, hold_d=(b - a) / D)
    else:
        i = (c.index + D >= e["first_seen"] + H)
        r["bucket_bp_at_entry"] = float(bpd_f[e["coin"]][i].iloc[0]) if e["coin"] in bpd_f and i.any() and not np.isnan(bpd_f[e["coin"]][i].iloc[0]) else None
    rows.append(r)
R = pd.DataFrame(rows)
T = R[R.entered]
out["b"] = {"entered": int(R.entered.sum()), "of": len(R), "exits_after_S-24h": int((~T.exit_le_stop.astype(bool)).sum()) if len(T) else 0,
            "hold_d_median": float(T.hold_d.median()) if len(T) else None,
            "not_entered": R[~R.entered][["coin", "bucket_bp_at_entry"]].round(1).to_dict("records")}
dsv = {x["coin"]: x for x in json.load(open("research/is3/dsv_abc.json"))["list"]}
unc_dsv = [k for k, x in dsv.items() if -10 <= x["pre_bp"] < 5]
out["b"]["dsv_uncrowded_entered"] = f"{sum(k in set(T.coin) for k in unc_dsv)}/{len(unc_dsv)}"
sr_like = lambda x: {"n": len(x), "mean%": round(float(x.mean() * 100), 2), "median%": round(float(x.median() * 100), 2), "hit": round(float((x > 0).mean()), 2),
                     "t": round(float(x.mean() / (x.std() / np.sqrt(len(x)))), 2) if len(x) > 2 else None}
out["c"] = {"strategy_timing": sr_like(T.pnl) if len(T) else {"n": 0},
            "dsv_timing_same_events": sr_like(pd.Series([dsv[k]["pnl"] for k in T.coin if k in dsv])),
            "events": T[["coin", "entry", "exit", "ret", "pnl", "young"]].round(4).to_dict("records")}
# book at the DQR spec (7.5 % / 3.75 %, max 8): daily P&L by exit-day attribution is too coarse; report event-level and the sum per year
if len(T):
    T = T.assign(f=np.where(T.young, .0375, .075), yr=pd.to_datetime(T.exit).dt.year)
    out["c"]["book_ret_by_year%"] = {int(y): round(float((g.pnl * g.f).sum() * 100), 2) for y, g in T.groupby("yr")}
# power: bootstrap n events from Binance's 92 uncrowded seasoned events (the edge as seen there)
bn = []
for f in ("research/is3/dsq_b2.json", "research/is3/dsq_confirm.json"):
    bn += [e["pnl"] for e in json.load(open(f))["uncrowded"]["events"]]
bn = np.array(bn); rng = np.random.default_rng(3)
for n in sorted({max(len(T), 3), 13, 20, 30}):
    m = rng.choice(bn, (20000, n)).mean(1); md = np.median(rng.choice(bn, (20000, n)), 1)
    out["c"][f"power_n{n}"] = {"P_mean_gt0": round(float((m > 0).mean()), 3), "P_median_gt5%": round(float((md > .05).mean()), 3)}
print(json.dumps({k: (v if k != "c" else {kk: vv for kk, vv in v.items() if kk != "events"}) for k, v in out.items()}, indent=1, default=str))
json.dump(out, open("research/is3/dqhv.json", "w"), indent=1, default=str)
