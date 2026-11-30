"""DQR (insilico 11-30): replay of the frozen DSQ event-book spec for the 12-01 build. Spec: short 7.5 % of equity per seasoned uncrowded event, 3.75 % per
young one (< 200 d listed, DSY events), entry at the close of A+2h (hourly exchangeInfo refresh, DQL), cover at S-24h, max 8 open, funding received,
5 bp + slippage_model both legs (DSB/DSZ leg model). Samples: explore (S <= 2025-06-30), confirm, all; old DSB spec beside it. $200 twin: per-event $ vs $5 min.
Not registered. PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dqr -> research/is3/dqr_spec.json"""
import json
import numpy as np, pandas as pd

ns = {}
src = open("research/studies/is3_dsz.py").read()
exec(src[:src.index("def book(")], ns)
H = pd.Timedelta(hours=1); CUT = pd.Timestamp("2025-06-30 23:59", tz="UTC")


def events(kind):
    if kind == "young":
        e = json.load(open("research/is3/dsy_a.json"))["events_all"]
        return [x | {"lead_h": x["lead_h"]} for x in e if x["bucket"] == "-10..5"]
    out = []
    for f in ("research/is3/dsq_b2.json", "research/is3/dsq_confirm.json"):
        out += json.load(open(f))["uncrowded"]["events"]
    return out


def run(legs, maxn, extra_h):
    legs = sorted(legs, key=lambda l: l["a"])
    hours = pd.date_range(min(l["a"] for l in legs), max(l["b"] for l in legs), freq="1h")
    pnl = pd.Series(0.0, hours); open_ = []; taken = []
    for l in legs:
        open_ = [o for o in open_ if o["b"] > l["a"]]
        if len(open_) >= maxn:
            continue
        open_.append(l); taken.append(l)
        pnl = pnl.add(ns["leg_pnl"](l, l["f"]).reindex(hours, fill_value=0.0), fill_value=0.0)
    daily = pnl.groupby(pnl.index.floor("D")).sum()
    daily = daily.reindex(pd.date_range(daily.index.min(), daily.index.max(), freq="1D"), fill_value=0.0)
    return daily, taken


def stats(daily, taken):
    eq = (1 + daily).cumprod()
    sr = lambda x: round(float(x.mean() / x.std() * np.sqrt(365)), 2) if x.std() > 0 else None
    return {"events": len(taken), "sr": sr(daily), "ann%": round(float(daily.mean() * 365 * 100), 1), "vol%": round(float(daily.std() * np.sqrt(365) * 100), 1),
            "max_dd%": round(float((eq / eq.cummax() - 1).min() * 100), 1),
            "worst_event%": round(min(float(ns["leg_pnl"](l, l["f"]).sum()) for l in taken) * 100, 1),
            "by_year": {int(y): {"ret%": round(float(g.sum() * 100), 1), "sr": sr(g)} for y, g in daily.groupby(daily.index.year)}}


def legs_spec(evs, f, delay_h):
    L = ns["legs_of"](evs)
    out = []
    for l in L:
        a = l["a"] + (delay_h - 1) * H
        if a not in l["px"].index or l["b"] - a < 12 * H:
            continue
        out.append(l | {"a": a, "px": l["px"].loc[a:], "fr": l["fr"][l["fr"].index > a], "f": f})
    return out


seasoned = legs_spec(events("seasoned"), 0.075, 2); young = legs_spec(events("young"), 0.0375, 2)
old = legs_spec(events("seasoned"), 0.10, 1)
out = {"spec": {"size_seasoned": 0.075, "size_young": 0.0375, "young_def": "onboardDate < 200 d before deliveryDate", "entry": "close of first full hour after first sight (hourly exchangeInfo refresh)",
                "exit": "close of the hour ending deliveryDate - 24 h", "funding_bucket_bp_per_day": [-10, 5], "max_open": 8, "kill": "standard -25 %",
                "costs": "5 bp + slippage_model(trailing 7-d $vol) each leg", "forward_look": ">= 30 traded SEASONED events, mean AND median > +5 %, settlement-day t > 2; young reported"},
       "caveats": ["A = first hour > 5x median $vol in [S-240h, S-24h] is the study's proxy for the announcement; live uses deliveryDate first sight (unverified until the first batch, MISSED guard)",
                   "young: 13 seen events (DSY), tail p5 -58 %", "explore n 38 had no squeeze > 100 %; confirm had HFT -120 %", "returns equity-relative, no compounding inside a hold"]}
for name, L in (("explore", [l for l in seasoned if l["S"] <= CUT]), ("confirm", [l for l in seasoned if l["S"] > CUT]), ("seasoned_all", seasoned),
                ("seasoned_plus_young", seasoned + young), ("old_DSB_spec_10pct_max4_A+1h", old)):
    d, t = run(L, 4 if name.startswith("old") else 8, 0)
    out[name] = stats(d, t)
# $200 twin: per-event $ vs $5 min (all event coins have min $5, DSZ d) -> every event placeable; rounding of $15 / $7.5 to step x price is below $5 here
out["twin_200"] = {"usd_seasoned": 200 * 0.075, "usd_young": 200 * 0.0375, "min_usd": 5, "placeable_share": 1.0,
                   "note": "same events, same weights as $1,000: the $200 twin's numbers equal the $1,000 ones up to rounding (DSZ d: every event coin min $5)"}
print(json.dumps({k: v for k, v in out.items() if k not in ("spec", "caveats")}, indent=1))
json.dump(out, open("research/is3/dqr_spec.json", "w"), indent=1, default=str)
