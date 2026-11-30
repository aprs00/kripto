"""DQM (insilico 11-30): the DSQ delisting book as an overlay sleeve of main_bn (design.md 2026-11-27). Sleeve = study c's daily-entry legs (research/studies/is3_dqx.py c:
entry at the first 00:00 close >= A+2h, exit at the last 00:00 close <= S-24h; 7.5 % seasoned / 3.75 % young of WHOLE equity x alloc, max 8). Mix = live main_bn
(.5 flow@bn + .5 blend_nested@bn top3) x main_scale on bnall 1d, 5 bp, default band. Rule (notes.md, written first): alloc = min(1, mean leg vol in main_bn / sleeve vol at
the cap). One clock: hourly sleeve P&L grouped by the UTC day of the hour's open = bnall label. a: qualification + alloc; b: mix vs mix+sleeve (explore S <= 2025-06-30 /
confirm); c: $200 twin per-event $ with SMXB rounding + gross/margin. Not registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dqm -> research/is3/dqm.json"""
import json
import numpy as np, pandas as pd
from kripto import backtest as bt, data
from kripto.research import default_band
from kripto.strategies import REGISTRY

H = pd.Timedelta(hours=1)
CUT = pd.Timestamp("2025-06-30", tz="UTC")
g = {"__name__": "x"}; exec(open("research/studies/is3_dqx.py").read().split("EV = events()")[0], g)
dq = {}; exec(open("research/studies/is3_dqr.py").read().split("seasoned = legs_spec(")[0], dq)
EV = g["events"]()
L = dq["legs_spec"]([e for e in EV if e["pop"] == "seasoned"], .075, 2) + dq["legs_spec"]([e for e in EV if e["pop"] == "young"], .0375, 2)
legs = []
for l in L:
    a, b = l["a"].ceil("D"), l["b"].floor("D")
    if a in l["px"].index and b - a >= 12 * H:
        legs.append(l | {"a": a, "b": b, "px": l["px"].loc[a:b], "fr": l["fr"][(l["fr"].index > a) & (l["fr"].index <= b)]})
# hourly P&L at the cap (alloc 1) with max 8 open, and the open gross per hour
legs.sort(key=lambda l: l["a"]); hrs = pd.date_range(legs[0]["a"], legs[-1]["b"], freq="1h")
pnl = pd.Series(0.0, hrs); gross = pd.Series(0.0, hrs); openl = []; taken = []
for l in legs:
    openl = [o for o in openl if o["b"] > l["a"]]
    if len(openl) >= 8:
        continue
    openl.append(l); taken.append(l)
    pnl = pnl.add(dq["ns"]["leg_pnl"](l, l["f"]).reindex(hrs, fill_value=0.0), fill_value=0.0)
    gw = (l["f"] * l["px"] / l["px"].iloc[0]); gross = gross.add(gw.iloc[:-1].reindex(hrs, fill_value=0.0), fill_value=0.0)
day = lambda s: s.groupby((s.index - H).floor("D"))
sl = day(pnl).sum(); sg = day(gross).max()

p = data.load_panel("bnall", "1d"); c = p["close"]
cfg = json.load(open("config/strategies.json")); scale = json.load(open("config/risk.json"))["main_scale"]["main_bn"]
cost = bt.slippage_model(p["volume"], 1)
legs_w = {"flow": REGISTRY["flow"](p, **cfg["flow@bn"]["params"]), "blend": REGISTRY["blend_nested"](p, top=3)}
res = {k: bt.run(w.reindex(index=c.index, columns=c.columns).ffill().fillna(0.0) * .5 * scale, c, p["funding"], cost, band=default_band(), fee=5e-4) for k, w in legs_w.items()}
mix = res["flow"].returns + res["blend"].returns; mixg = res["flow"].gross + res["blend"].gross
idx = mix.index[mix.index >= pd.Timestamp("2021-01-01", tz="UTC")]
sl = sl.reindex(idx, fill_value=0.0); sg = sg.reindex(idx, fill_value=0.0)
vol = lambda x: float(x.std() * np.sqrt(365))
leg_vol = float(np.mean([vol(res[k].returns.reindex(idx)) for k in res])); s_vol = vol(sl)
alloc = min(1.0, leg_vol / s_vol)
sr = lambda x: round(float(x.mean() / x.std() * np.sqrt(365)), 2)
def st(x):
    eq = (1 + x).cumprod()
    return {"sr": sr(x), "ann%": round(float(x.mean() * 365 * 100), 1), "vol%": round(vol(x) * 100, 1), "max_dd%": round(float((eq / eq.cummax() - 1).min() * 100), 1), "worst_day%": round(float(x.min() * 100), 2)}
out = {"a": {"events_taken": len(taken), "flat_day_share": round(float((sg == 0).mean()), 2), "peak_gross_at_cap": round(float(sg.max()), 3), "median_gross_when_open": round(float(sg[sg > 0].median()), 3),
             "sleeve_vol_at_cap%": round(s_vol * 100, 1), "leg_vols_in_main_bn%": {k: round(vol(res[k].returns.reindex(idx)) * 100, 1) for k in res}, "mix_vol%": round(vol(mix.reindex(idx)) * 100, 1),
             "alloc_rule": round(alloc, 3), "corr_sleeve_mix": round(float(sl.corr(mix.reindex(idx))), 3)}}
out["b"] = {}
for smp, m in (("all_2021+", idx >= idx[0]), ("explore", idx <= CUT), ("confirm", idx > CUT)):
    mm, ss = mix.reindex(idx)[m], sl[m]
    out["b"][smp] = {"mix": st(mm), "mix+sleeve": st(mm + alloc * ss), "sleeve_alone_at_alloc": st(alloc * ss)}
out["b"]["by_year_sr"] = {int(y): [sr(x), sr(x + alloc * sl[x.index])] for y, x in mix.reindex(idx).groupby(idx.year)}
usd = {"seasoned": 200 * .075 * alloc, "young": 200 * .0375 * alloc}
rnd = lambda u: 5.0 if u >= 2.5 and u < 5 else (u if u >= 5 else 0.0)
out["c"] = {"twin_usd_per_event": {k: round(v, 2) for k, v in usd.items()}, "twin_usd_after_SMXB": {k: rnd(v) for k, v in usd.items()},
            "twin_size_ratio_vs_1000": {k: round(rnd(v) / v, 2) if v else 0 for k, v in usd.items()},
            "gross_worst_day": {"mix_max": round(float(mixg.reindex(idx).max()), 2), "sleeve_max_at_alloc": round(float(alloc * sg.max()), 2),
                                "sum_max_same_day": round(float((mixg.reindex(idx) + alloc * sg).max()), 2), "risk_max_gross": 3.0}}
print(json.dumps(out, indent=1)); json.dump(out, open("research/is3/dqm.json", "w"), indent=1)
