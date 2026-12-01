"""DQL2 c (insilico 12-01): one cross-venue event book = Binance notice legs (is3_dql2.bn_legs, uncrowded) + HL's own delistings (dqhv.json c events, entered by
delist_short's funding bucket) on common hourly P&L -> UTC days. Coins in both sets are counted once (BN leg kept). HL proxy checks first: (i) first_seen vs the BN notice
on shared coins; (ii) placebo trigger rate of the DQHV detector on the same coins' earlier windows (S' = S - 30..180 d, 6 tries). HL legs: daily closes, hourly HL funding,
4.5 bp + slippage_model(dv7) each side, 7.5 % / 3.75 % young. Not registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dql2c -> research/is3/dql2_c.json"""
import json, os
import numpy as np, pandas as pd
from research.studies import is3_dql2 as Q

D = pd.Timedelta(days=1); H = pd.Timedelta(hours=1)
src = open("research/studies/is3_dqhv.py").read(); g = {"D": D}
exec(src[src.index("def detect("):src.index("\n\n\nev, cov")], g); detect = g["detect"]
cost = lambda dv: float(np.clip(3 * np.sqrt(50e6 / max(dv, 1e4)), 1.5, 25.0) / 1e4)
ev = {e["coin"]: e for e in json.load(open("research/is3/dqhv_events.json"))["events"]}
trades = json.load(open("research/is3/dqhv.json"))["c"]["events"]
bn = Q.bn_legs(); unc = [l for l in bn if l["bucket"] == "-10..5"]
bn_coins = {l["sym"].replace("USDT", "").replace("1000", "") for l in bn}
R = pd.DataFrame(json.load(open("research/is3/dqn.json"))["rows"]); note = {s.replace("USDT", "").replace("1000", ""): n for s, n in zip(R.sym, R.notice)}
out = {"shared_first_seen_minus_bn_notice_h": {c: round((pd.Timestamp(e["first_seen"]) - pd.Timestamp(note[c], tz="UTC")) / H, 1) for c, e in ev.items() if c in note}}
# placebo: detector on earlier windows of the same coins
rng = np.random.default_rng(13); fire = tries = 0
for c, e in ev.items():
    d = pd.read_parquet(f"data/hl/candles_1d/{c}.parquet"); d.index = pd.to_datetime(d.t, unit="ms", utc=True); d = d[d.v > 0]; dv = (d.v * d.c).astype(float)
    S = d.index[-1]
    for k in rng.choice(np.arange(30, 181), 6, replace=False):
        Sp = S - int(k) * D
        if Sp - 40 * D < d.index[0]:
            continue
        tries += 1; fire += detect(dv, Sp) is not None
out["placebo"] = {"tries": tries, "fires": fire, "rate": round(fire / max(tries, 1), 3), "real_rate": f"{len(ev)}/56 delisted coins (DQHV a)"}
hl = []
for t in trades:
    c = t["coin"]
    if c in bn_coins:
        continue
    d = pd.read_parquet(f"data/hl/candles_1d/{c}.parquet"); d.index = pd.to_datetime(d.t, unit="ms", utc=True) + D   # close time
    a, b = pd.Timestamp(t["entry"]), pd.Timestamp(t["exit"])
    f = pd.read_parquet(f"data/hl/funding/{c}.parquet"); fr = pd.Series(f.fundingRate.to_numpy(), pd.to_datetime(f.time, unit="ms", utc=True)).sort_index()
    hl.append({"sym": c, "venue": "hl", "S": pd.Timestamp(ev[c]["S"]), "a": a, "b": b, "px": d.c.loc[a:b].astype(float), "fr": fr[(fr.index > a) & (fr.index <= b)],
               "cost": 4.5e-4 + cost(ev[c]["dv7"]), "f": .0375 if t["young"] else .075, "venue_": "hl"})
for l in hl:
    l["pnl_h"] = Q.ns["leg_pnl"](l, l["f"]); l["venue"] = "hl"
out["hl_only_legs"] = [{"coin": l["sym"], "a": str(l["a"]), "b": str(l["b"]), "pnl%": round(float(l["pnl_h"].sum() / l["f"] * 100), 1)} for l in hl]
both = sorted(unc + hl, key=lambda l: l["a"])
out["bn_only"] = Q.samples(unc); out["bn_plus_hl"] = Q.samples(both)
hlx = sorted(hl, key=lambda l: l["a"]); out["hl_only_book"] = Q.samples(hlx)
print(json.dumps(out, indent=1, default=str)); json.dump(out, open("research/is3/dql2_c.json", "w"), indent=1, default=str)
