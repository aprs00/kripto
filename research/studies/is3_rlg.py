"""RLG a/b (insilico 11-29): main_bn's directional legs (blend(carry_trend, carry, xsmom) as blend_nested@bn, flow(3, cap .05) as flow@bn) on the latest bar:
 L  = live saved targets (targets table)                       -> known answer
 R4 = rebuilt on the live BN panel (4h, venue_bn.live_panel, recorded universe of the last bar) -> must match L
 D30 = bnall 1d (research replica), D_LU = bnall 1d restricted to the live recorded universe.
Per leg: gross, names, BTC weight, corr of weights with L. Plus each leg's ex-ante scale factor: vol_target's multiplier on 4h vs 1d (component ann vol).
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_rlg -> research/is3/rlg_ab.json"""
import json, sqlite3
import numpy as np, pandas as pd
from kripto import data, venue_bn
from kripto.strategies import REGISTRY, _ffill_targets
from scripts import live_vs_backtest as LV

cfg = json.load(open("config/strategies.json"))
LEGS = {"blend_nested@bn": cfg["blend_nested@bn"], "flow@bn": cfg["flow@bn"]}
con = sqlite3.connect("file:state/paper.db?mode=ro", uri=True)
T = pd.read_sql("select * from targets", con).set_index("strategy")
univ = LV.recorded_universe("bn"); last_bar = max(univ); coins = univ[last_bar]
P4 = venue_bn.live_panel(coins)
pd1 = data.load_panel("bnall", "1d")
lu = [x for x in coins if x in pd1["close"].columns]
P1u = {k: v[lu] for k, v in pd1.items()}


def row(name, sc, panel):
    fn = REGISTRY[sc.get("strategy", name.split("@")[0])]
    w = _ffill_targets(fn(panel, **sc.get("params", {})))
    return w.iloc[-1], w.index[-1]


def desc(w, ref=None):
    w = w[w.abs() > 1e-9]
    d = {"gross": round(float(w.abs().sum()), 3), "names": int(len(w)), "BTC": round(float(w.get("BTC", 0.0)), 3)}
    if ref is not None:
        j = pd.concat([w, ref], axis=1).fillna(0.0)
        d["corr_with_live"] = round(float(j.iloc[:, 0].corr(j.iloc[:, 1])), 3)
    return d


out = {"last_bar_live": str(last_bar), "live_universe_n": len(coins), "in_bnall": len(lu)}
for name, sc in LEGS.items():
    L = pd.Series(json.loads(T.loc[name, "weights"]))
    o = {"L": {**desc(L), "bar": T.loc[name, "bar"]}}
    for tag, panel in (("R4", P4), ("D30", pd1), ("D_LU", P1u)):
        w, t = row(name, sc, panel)
        o[tag] = {**desc(w, L), "bar": str(t)}
    out[name] = o; print(name, json.dumps(o), flush=True)
json.dump(out, open("research/is3/rlg_ab.json", "w"), indent=1)

# a2: last 14 days, live-panel rebuild (R4 = live, known answer above) at each 00:00 4h bar vs the bnall daily bar of the previous day (same information up to 00:00)
hist = {}
for name, sc in LEGS.items():
    fn = REGISTRY[sc.get("strategy", name.split("@")[0])]
    W4 = _ffill_targets(fn(P4, **sc.get("params", {}))); W1 = _ffill_targets(fn(pd1, **sc.get("params", {})))
    rows = []
    for t in [x for x in W4.index if x.hour == 0][-14:]:
        d = t - pd.Timedelta(days=1)
        if d not in W1.index:
            continue
        a, b = W4.loc[t], W1.loc[d]
        j = pd.concat([a, b], axis=1).fillna(0.0); j = j[(j.abs() > 1e-9).any(axis=1)]
        jx = j.drop(index="BTC", errors="ignore")
        rows.append({"bar": str(t.date()), "gross_live": round(float(a.abs().sum()), 3), "gross_bnall": round(float(b.abs().sum()), 3),
                     "ratio": round(float(a.abs().sum() / b.abs().sum()), 2), "corr": round(float(j.iloc[:, 0].corr(j.iloc[:, 1])), 2),
                     "corr_exBTC": round(float(jx.iloc[:, 0].corr(jx.iloc[:, 1])), 2), "BTC_live": round(float(a.get("BTC", 0)), 3), "BTC_bnall": round(float(b.get("BTC", 0)), 3),
                     "names_overlap": int(((jx.iloc[:, 0].abs() > 1e-9) & (jx.iloc[:, 1].abs() > 1e-9)).sum()), "names_live": int((jx.iloc[:, 0].abs() > 1e-9).sum())})
    H = pd.DataFrame(rows); hist[name] = rows
    print(name); print(H.to_string())
    out[name]["hist_median"] = {k: float(H[k].median()) for k in ("ratio", "corr", "corr_exBTC", "names_overlap")}
json.dump({**out, "hist": hist}, open("research/is3/rlg_ab.json", "w"), indent=1)
