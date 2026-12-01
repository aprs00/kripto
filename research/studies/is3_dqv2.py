"""DQV2 b (insilico 12-01): scripts.delist_ledger.score_event_step on the 77 exact-notice events (dqn.json) vs an independent re-derivation in is3_dqsc's
conventions (fill = first hh:05 >= notice + 5 min, 1-min closes labelled by close time; 6-h exit at fill + 6 h; S-24h exit = hour close at S-24h).
Also runs the hourly frozen score_event on the same events at first_seen = the step time (must equal is3_dql2.bn_legs' price legs). Not registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dqv2 -> research/is3/dqv2.json"""
import json, os
import numpy as np, pandas as pd
from scripts import delist_ledger as D
from research.studies import is3_dql2 as Q

M = pd.Timedelta(minutes=1); H = pd.Timedelta(hours=1); ms = lambda t: int(t.timestamp() * 1000)
R = pd.DataFrame(json.load(open("research/is3/dqn.json"))["rows"]); R = R[R.exact]
legs = {l["sym"]: l for l in Q.bn_legs()}
rows, bad = [], []
for r in R.itertuples():
    if r.sym not in legs or not os.path.exists(f"data/is3/dqm1/{r.sym}.parquet"):
        continue
    l = legs[r.sym]; N = pd.Timestamp(r.notice, tz="UTC")
    fs = N.floor("h") + 5 * M; fs = fs if fs >= N else fs + H; t = (fs + 5 * M).floor("min")
    m = pd.read_parquet(f"data/is3/dqm1/{r.sym}.parquet")
    k1 = [[int(x.t), x.o, x.h, x.l, x.c, x.v, 0, x.qv, 0] for x in m.itertuples()]
    h = pd.read_parquet(f"data/bn/klines_1h_all/{r.sym}.parquet", columns=["t", "c", "qv"])
    kh = [[int(x.t), 0, 0, 0, x.c, 0, 0, x.qv, 0] for x in h.itertuples()]
    g = pd.read_parquet(f"data/bn/funding_all/{r.sym}.parquet"); fr = [{"fundingTime": int(a), "fundingRate": float(b)} for a, b in zip(g.time, g.fundingRate)]
    ev = {"first_seen_ms": ms(fs), "S_ms": ms(l["S"])}
    s = D.score_event_step(ev, k1, kh, fr)
    px = pd.Series(m.c.to_numpy(), pd.to_datetime(m.t, unit="ms", utc=True) + M); hc = Q.px1h(r.sym).c
    ind = {"ret": float(hc.loc[l["b"]] / px.loc[t] - 1) if t in px.index else None,
           "ret6": float(px.loc[t + 6 * H] / px.loc[t] - 1) if (t + 6 * H) in px.index and t + 6 * H <= l["b"] else None}
    gg = pd.Series(g.fundingRate.to_numpy(), pd.to_datetime(g.time, unit="ms", utc=True)).sort_index()
    ind["pre"] = float(gg[(gg.index > t - 72 * H) & (gg.index <= t)].sum() / 3 * 1e4)
    hr = D.score_event(ev, kh, fr)
    row = {"sym": r.sym, "S": str(l["S"]), "fill": str(t), "step": s, "ind": ind, "hourly_status": hr["status"], "hourly_pnl": hr.get("pnl")}
    ok = (s.get("step_status") == "scored" and ind["ret"] is not None and abs(s["step_ret"] - ind["ret"]) < 2e-5
          and abs(s["step_pre_bp_day"] - ind["pre"]) < .02
          and ((ind["ret6"] is None) == (s.get("h6_status") != "scored")) and (ind["ret6"] is None or abs(s["h6_ret"] - ind["ret6"]) < 2e-5))
    row["match"] = bool(ok); rows.append(row)
    if not ok:
        bad.append(r.sym)
tr = [x for x in rows if x["step"].get("step_traded")]
f = lambda k: [x["step"][k] for x in tr if x["step"].get(k) is not None]
hz = [x["hourly_pnl"] for x in tr if x["hourly_pnl"] is not None]
out = {"events": len(rows), "match": sum(x["match"] for x in rows), "mismatch": bad, "uncrowded_at_step": len(tr),
       "step_S24_mean%": round(np.mean(f("step_pnl")) * 100, 2), "step_S24_median%": round(np.median(f("step_pnl")) * 100, 2), "n_step": len(f("step_pnl")),
       "h6_mean%": round(np.mean(f("h6_pnl")) * 100, 2), "h6_median%": round(np.median(f("h6_pnl")) * 100, 2), "n_h6": len(f("h6_pnl")),
       "hourly_frozen_same_events_mean%": round(np.mean(hz) * 100, 2), "hourly_frozen_median%": round(np.median(hz) * 100, 2), "n_hourly": len(hz), "rows": rows}
json.dump(out, open("research/is3/dqv2.json", "w"), indent=1, default=str)
print({k: v for k, v in out.items() if k != "rows"})
for x in rows:
    if not x["match"]:
        print(x["sym"], x["step"], x["ind"])
