"""RLG b (insilico 11-29): attribution of live main_bn's ~1.45x gross vs the bnall 1d replica.
Switches, each on the last 14 daily decision points (live 00:00 4h bar vs bnall daily bar of the previous day):
 S4  = live 4h panel (= live targets, known answer from form a)
 S4d = the SAME live panel aggregated to 1d (same universe, same funding source, same history window) -> isolates bar size
 DLU = bnall 1d restricted to the live universe (form a's D_LU)                                         -> data source
Then the mechanism inside bar size: ex-ante vol of the live weights from 4h covariance (x6x365) vs daily covariance (x365), same 60 days,
and each leg's component unit-vol scaling (ann_vol 4h vs 1d per coin).
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_rlg_b -> research/is3/rlg_b.json"""
import json
import numpy as np, pandas as pd
from kripto import data, venue_bn
from kripto.strategies import REGISTRY, _ffill_targets, ann_vol
from scripts import live_vs_backtest as LV

cfg = json.load(open("config/strategies.json"))
LEGS = {"blend_nested@bn": cfg["blend_nested@bn"], "flow@bn": cfg["flow@bn"]}
univ = LV.recorded_universe("bn"); coins = univ[max(univ)]
P4 = venue_bn.live_panel(coins)
AGG = {"close": "last", "high": "max", "low": "min", "volume": "sum", "taker_buy": "sum", "funding": "sum"}
P4d = {k: (v.resample("1D").agg(AGG[k]) if k != "close" else v.resample("1D").last()) for k, v in P4.items()}
# a day is complete only with 6 bars; drop the partial last day
nb = P4["close"].notna().resample("1D").sum().max(axis=1)
full = nb.index[nb == 6]
P4d = {k: v.loc[v.index.isin(full)] for k, v in P4d.items()}
for k in ("volume", "taker_buy", "funding"):
    P4d[k] = P4d[k].where(P4d["close"].notna())
# hand check: one coin one day
t0 = full[-3]; c0 = "ETH"
assert abs(P4d["close"].loc[t0, c0] - P4["close"].loc[t0 + pd.Timedelta(hours=20), c0]) < 1e-9
assert abs(P4d["volume"].loc[t0, c0] - P4["volume"].loc[t0:t0 + pd.Timedelta(hours=20), c0].sum()) < 1e-6
pd1 = data.load_panel("bnall", "1d")
lu = [x for x in coins if x in pd1["close"].columns]
P1u = {k: v[lu] for k, v in pd1.items()}

out = {"coins": len(coins), "days_full": len(full), "first_day": str(full[0].date()), "last_day": str(full[-1].date())}
for name, sc in LEGS.items():
    fn = REGISTRY[sc.get("strategy")]
    W = {tag: _ffill_targets(fn(p, **sc.get("params", {}))) for tag, p in (("S4", P4), ("S4d", P4d), ("DLU", P1u))}
    rows = []
    for t in [x for x in W["S4"].index if x.hour == 0][-14:]:
        d = t - pd.Timedelta(days=1)
        if d not in W["S4d"].index or d not in W["DLU"].index:
            continue
        a, b, c = W["S4"].loc[t], W["S4d"].loc[d], W["DLU"].loc[d]
        g = lambda s: float(s.abs().sum())
        cr = lambda x, y: float(pd.concat([x, y], axis=1).fillna(0).corr().iloc[0, 1])
        # ex-ante vol of the live weights a on the live panel: 4h cov vs daily cov, last 60 days before t
        r4 = P4["close"].pct_change(fill_method=None).loc[:t].iloc[-360:].fillna(0)
        rd = P4d["close"].pct_change(fill_method=None).loc[:d].iloc[-60:].fillna(0)
        wa = a.reindex(r4.columns).fillna(0).to_numpy()
        v4 = float(np.sqrt(wa @ np.cov(r4.to_numpy(), rowvar=False) @ wa * 6 * 365))
        wd = a.reindex(rd.columns).fillna(0).to_numpy()
        vd = float(np.sqrt(wd @ np.cov(rd.to_numpy(), rowvar=False) @ wd * 365))
        rows.append({"bar": str(t.date()), "g_S4": round(g(a), 3), "g_S4d": round(g(b), 3), "g_DLU": round(g(c), 3),
                     "S4/S4d": round(g(a) / g(b), 2), "S4d/DLU": round(g(b) / g(c), 2), "corr_S4d_DLU": round(cr(b, c), 2),
                     "vol4h_live_w": round(v4, 3), "vol1d_live_w": round(vd, 3), "vd/v4": round(vd / v4, 2)})
    H = pd.DataFrame(rows); print(name); print(H.to_string(), flush=True)
    out[name] = {"rows": rows, "median": {k: float(H[k].median()) for k in H.columns if k != "bar"}}
# per-coin ann vol 4h vs daily (the unit-vol scaling of each component) at the last full day, live universe
v4 = ann_vol(P4).iloc[-1]; vdd = ann_vol(P4d).iloc[-1]
rat = (vdd / v4).dropna()
out["coin_annvol_ratio_1d_over_4h"] = {"median": round(float(rat.median()), 3), "q25": round(float(rat.quantile(.25)), 3), "q75": round(float(rat.quantile(.75)), 3),
                                        "BTC": round(float(rat.get("BTC", np.nan)), 3), "n": int(len(rat))}
print(out["coin_annvol_ratio_1d_over_4h"])
json.dump(out, open("research/is3/rlg_b.json", "w"), indent=1)
