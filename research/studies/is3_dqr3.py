"""DQR3 (insilico 12-01): delist_short6@bn (6-h cover, .311/event at step entry; is3_dqsc legs) as an overlay sleeve of main_bn by the DQM rule; mix = live main_bn
(.5 flow@bn + .5 blend_nested@bn top3) x main_scale on bnall 1d (is3_dqm code). Clock: hourly sleeve P&L by the UTC day of the hour's open. 2024-01-01 .. bnall end. Descriptive.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dqr3 -> research/is3/dqr3.json"""
import json, sys, io, contextlib
import numpy as np, pandas as pd
with contextlib.redirect_stdout(io.StringIO()):
    from research.studies import is3_dqsc as C
from research.studies import is3_dql2 as Q
from kripto import backtest as bt, data
from kripto.research import default_band
from kripto.strategies import REGISTRY

H = pd.Timedelta(hours=1)
L = [l | {"f": C.f6 / 2 if l["young"] else C.f6} for l in C.unc6]
hrs = pd.date_range(min(l["a"] for l in L), max(l["b"] for l in L), freq="1h"); pnl = pd.Series(0.0, hrs)
for l in L:
    pnl = pnl.add(Q.ns["leg_pnl"](l, l["f"]).reindex(hrs, fill_value=0.0), fill_value=0.0)
sl = pnl.groupby((pnl.index - H).floor("D")).sum()
p = data.load_panel("bnall", "1d"); c = p["close"]
cfg = json.load(open("config/strategies.json")); scale = json.load(open("config/risk.json"))["main_scale"]["main_bn"]
cost = bt.slippage_model(p["volume"], 1)
legs_w = {"flow": REGISTRY["flow"](p, **cfg["flow@bn"]["params"]), "blend": REGISTRY["blend_nested"](p, top=3)}
res = {k: bt.run(w.reindex(index=c.index, columns=c.columns).ffill().fillna(0.0) * .5 * scale, c, p["funding"], cost, band=default_band(), fee=5e-4) for k, w in legs_w.items()}
mix = res["flow"].returns + res["blend"].returns
idx = mix.index[mix.index >= pd.Timestamp("2024-01-01", tz="UTC")]
sl = sl.reindex(idx, fill_value=0.0); mix = mix.reindex(idx)
vol = lambda x: float(x.std() * np.sqrt(365)); sr = lambda x: round(float(x.mean() / x.std() * np.sqrt(365)), 2) if x.std() > 0 else None
leg_vol = float(np.mean([vol(res[k].returns.reindex(idx)) for k in res])); s_vol = vol(sl); alloc = min(1.0, leg_vol / s_vol)
def stt(x):
    eq = (1 + x).cumprod()
    return {"sr": sr(x), "ann%": round(float(x.mean() * 365 * 100), 1), "vol%": round(vol(x) * 100, 1), "dd%": round(float((eq / eq.cummax() - 1).min() * 100), 1), "worst_day%": round(float(x.min() * 100), 2)}
out = {"days": len(idx), "end": str(idx[-1].date()), "sleeve_vol_at_cap%": round(s_vol * 100, 1), "leg_vol%": round(leg_vol * 100, 1), "alloc_rule": round(alloc, 3),
       "corr": round(float(sl.corr(mix)), 3), "share_days_active": round(float((sl != 0).mean()), 3),
       "mix": stt(mix), "mix+sleeve": stt(mix + alloc * sl), "sleeve_at_alloc": stt(alloc * sl),
       "by_year_sr": {int(y): [sr(x), sr(x + alloc * sl[x.index])] for y, x in mix.groupby(idx.year)},
       "twin_200_usd_per_event": round(200 * C.f6 * alloc, 1), "max_sleeve_gross": round(float(C.f6 * alloc * C.mo), 2)}
print(json.dumps(out, indent=1)); json.dump(out, open("research/is3/dqr3.json", "w"), indent=1)
