"""DSB: DSQ as a book. Sizing written before running (11-28): short 10 % of equity per uncrowded event at A+1h, cover at S-24h, max 4 open (later events
skipped), hourly marks -> daily P&L incl. funding (BN prints) and costs (5 bp + slippage_model at trailing 7-d $vol, both legs). Events = the 92 uncrowded
DSQ events (explore + confirm, both seen: descriptive). b: participation at $1k/$10k/$100k; c: corr with main_bn configs. NOT registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dsb -> research/is3/dsb_abc.json"""
import json
import numpy as np, pandas as pd
from kripto import backtest as bt, data
from kripto.strategies import REGISTRY

H = pd.Timedelta(hours=1)
SIZE, MAXN = 0.10, 4
ev = []
for f in ("research/is3/dsq_b2.json", "research/is3/dsq_confirm.json"):
    ev += json.load(open(f))["uncrowded"]["events"]
ev = sorted(ev, key=lambda e: pd.Timestamp(e["S"]) - pd.Timedelta(hours=e["lead_h"]))
cost = lambda dv: float(np.clip(3 * np.sqrt(50e6 / max(dv, 1e4)), 1.5, 25.0) / 1e4)
legs, part = [], []
for e in ev:
    S = pd.Timestamp(e["S"]); A = S - pd.Timedelta(hours=e["lead_h"]); a, b = A + H, S - 24 * H
    d = pd.read_parquet(f"data/bn/klines_1h_all/{e['sym']}.parquet", columns=["t", "c", "qv"]); d.index = pd.to_datetime(d.t, unit="ms", utc=True) + H
    g = pd.read_parquet(f"data/bn/funding_all/{e['sym']}.parquet"); fr = pd.Series(g.fundingRate.to_numpy(), pd.to_datetime(g.time, unit="ms", utc=True)).sort_index()
    px = d.c.loc[a:b]
    dv = float(d.qv[(d.index > a - 168 * H) & (d.index <= a)].sum() / 7); c_ = 5e-4 + cost(dv)
    legs.append({"sym": e["sym"], "a": a, "b": b, "px": px, "fr": fr[(fr.index > a) & (fr.index <= b)], "cost": c_})
    qa, qb = float(d.qv.loc[a]), float(d.qv.loc[b])
    part.append({k: (SIZE * eq / qa if qa > 0 else np.inf, SIZE * eq / qb if qb > 0 else np.inf) for k, eq in (("1k", 1e3), ("10k", 1e4), ("100k", 1e5))})
# event book: equity-relative; P&L of a leg per hour = -w * r_h (w = SIZE at entry, drifting with price), funding +w * rate
hours = pd.date_range(min(l["a"] for l in legs), max(l["b"] for l in legs), freq="1h")
pnl = pd.Series(0.0, hours); open_ = []; taken = 0; skipped = 0
start_of = {}
for l in legs:
    open_ = [o for o in open_ if o["b"] > l["a"]]
    if len(open_) >= MAXN:
        skipped += 1
        continue
    open_.append(l); taken += 1
    r = l["px"].pct_change().dropna()
    w = SIZE * (l["px"] / l["px"].iloc[0]).shift(1).reindex(r.index)       # short notional drifts with price (fraction of start equity)
    pnl = pnl.add((-w * r).reindex(hours, fill_value=0.0), fill_value=0.0)
    fw = SIZE * (l["px"] / l["px"].iloc[0]).reindex(l["fr"].index, method="ffill")
    pnl = pnl.add((fw * l["fr"]).groupby(l["fr"].index.floor("h")).sum().reindex(hours, fill_value=0.0), fill_value=0.0)
    pnl.loc[l["a"]] -= SIZE * l["cost"]; pnl.loc[l["b"]] -= SIZE * (l["px"].iloc[-1] / l["px"].iloc[0]) * l["cost"]
daily = pnl.groupby(pnl.index.floor("D")).sum()
alld = pd.date_range(daily.index.min(), daily.index.max(), freq="1D"); daily = daily.reindex(alld, fill_value=0.0)
eq = (1 + daily).cumprod(); dd = float((eq / eq.cummax() - 1).min())
sr = lambda x: round(float(x.mean() / x.std() * np.sqrt(365)), 2) if x.std() > 0 else None
out = {"a": {"events": len(legs), "taken": taken, "skipped_cap": skipped, "days": len(daily), "sr": sr(daily), "ann%": round(float(daily.mean() * 365 * 100), 1),
             "vol%": round(float(daily.std() * np.sqrt(365) * 100), 1), "max_dd%": round(dd * 100, 1), "worst_day%": round(float(daily.min() * 100), 2),
             "invested_day_share": round(float((daily != 0).mean()), 2),
             "by_year": {int(y): {"ret%": round(float(g.sum() * 100), 1), "sr": sr(g)} for y, g in daily.groupby(daily.index.year)}}}
P = pd.DataFrame([{f"{k}_entry": v[0] for k, v in p_.items()} | {f"{k}_exit": v[1] for k, v in p_.items()} for p_ in part])
out["b"] = {k: {"median_participation%": round(float(P[k].median() * 100), 3), "share_over_5%": round(float((P[k] > 0.05).mean()), 2)} for k in P.columns}
# c: correlation with main_bn-style configs on common days
p = data.load_panel("bnall", "1d"); c = p["close"]; slip = bt.slippage_model(p["volume"], 1)
wb = REGISTRY["blend"](p, components={"carry_trend": {}, "carry": {}, "xsmom": {}}); wf = REGISTRY["flow"](p, lookback=3, cap=0.05)
rb = bt.run(wb, c, p["funding"], slip, band=0.01, fee=5e-4).returns; rf = bt.run(wf, c, p["funding"], slip, band=0.01, fee=5e-4).returns
mix = 0.5 * rb + 0.5 * rf
dd_ = daily.copy(); dd_.index = dd_.index.tz_convert("UTC") if dd_.index.tz else dd_.index.tz_localize("UTC")
common = mix.index.intersection(dd_.index)
m, d_ = mix.loc[common], dd_.loc[common]
out["c"] = {"common_days": len(common), "corr_with_main_bn_mix": round(float(m.corr(d_)), 3), "main_bn_mix_sr": sr(m),
            "mix_plus_10%_sleeve_sr": sr(0.9 * m + 0.1 * d_ / SIZE * SIZE), "mix_plus_book_at_full_size_sr": sr(m + d_),
            "book_sr_same_days": sr(d_)}
print(json.dumps(out, indent=1))
json.dump(out, open("research/is3/dsb_abc.json", "w"), indent=1)
