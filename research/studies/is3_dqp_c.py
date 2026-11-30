"""DQP c (insilico 11-30): when can the DSQ forward clause be judged, and its power when events come in settlement-day clusters.
Rate from the exchangeInfo cache (SETTLING USDT perps, deliveryDate); traded share = uncrowded bucket share of the confirm events.
Power: resample whole settlement days of the explore+confirm uncrowded events until >= 20 events; clause = mean AND median > +5 % AND day-clustered t > 2.
Null: same days with every event shifted so the median is +1 % (the DSQ false-pass convention). Not registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dqp_c -> research/is3/dqp_c.json"""
import json
import numpy as np, pandas as pd

ev = []
for f in ("research/is3/dsq_b2.json", "research/is3/dsq_confirm.json"):
    e = pd.DataFrame(json.load(open(f))["events_all"]); ev.append(e[e.bucket == "-10..5"])
u = pd.concat(ev); u["day"] = u.S.str[:10]
days = [g.pnl.to_numpy() for _, g in u.groupby("day")]
size = np.array([len(x) for x in days])
rng = np.random.default_rng(7)

def clause(x_days):
    x = np.concatenate(x_days); m = np.array([d.mean() for d in x_days])
    t = m.mean() / (m.std(ddof=1) / np.sqrt(len(m))) if len(m) > 1 and m.std() > 0 else 0
    return (x.mean() > .05) and (np.median(x) > .05) and (t > 2), len(m)

def power(shift, n=20, B=4000):
    ok, nd = 0, []
    for _ in range(B):
        pick = []
        while sum(len(p) for p in pick) < n:
            pick.append(days[rng.integers(len(days))] + shift)
        r, k = clause(pick); ok += r; nd.append(k)
    return round(ok / B, 3), float(np.median(nd))

null_shift = .01 - np.median(u.pnl)
out = {"uncrowded_events": len(u), "settle_days": len(days), "events_per_day_mean": round(size.mean(), 2), "events_per_day_max": int(size.max()),
       "power": {n: power(0.0, n)[0] for n in (20, 30, 40)}, "days_at_20": power(0.0, 20, 500)[1],
       "false_pass_median_1pct": {n: power(null_shift, n)[0] for n in (20, 30)}}
d = json.load(open("data/bn/live_exchange_info.json"))
S = pd.Series([pd.Timestamp(s["deliveryDate"], unit="ms") for s in d["symbols"] if s.get("contractType") == "PERPETUAL" and s["status"] == "SETTLING" and s["quoteAsset"] == "USDT"])
conf = pd.DataFrame(json.load(open("research/is3/dsq_confirm.json"))["events_all"]); share = float((conf.bucket == "-10..5").mean())
rates = {}
for a, b in (("2025-11-01", "2026-11-01"), ("2026-05-01", "2026-11-01")):
    x = S[(S >= a) & (S < b)]; m = (pd.Timestamp(b) - pd.Timestamp(a)).days / 30.44
    tr = len(x) / m * share
    rates[f"{a}..{b}"] = {"delistings_per_month": round(len(x) / m, 2), "traded_per_month": round(tr, 2),
                          "date_20_traded": str((pd.Timestamp("2026-12-01") + pd.Timedelta(days=20 / tr * 30.44)).date())}
out.update(traded_share=round(share, 2), rates=rates,
           sizing={"shadow_2000_per_event_usd": 200, "twin_200_per_event_usd": 20, "bn_min_usd": 5, "max_open": 8, "twin_fits": True})
print(json.dumps(out, indent=1)); json.dump(out, open("research/is3/dqp_c.json", "w"), indent=1)
