"""T3P c (12-28, prereg T3P_hlmain_long_filter): the SHIPPED HL main (blend_nested, config params) held longs split by the HL-BN 7-d funding spread
(above / below the day's cross-sectional median, known when set). Day-paired diff long_hi - long_lo bp/unit/day, NW t (L3).
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_t3p explore|confirm   -> research/is3/t3p_<sample>.json
confirm runs only if explore diff > 0 and t >= 1.5 (prereg)."""
import json, sys
import numpy as np, pandas as pd
from kripto import backtest as bt, data
from kripto.research import bars_per_day
from research.studies import is3_t3s as T
from research.studies import is3_stk as K

S = sys.argv[1] if len(sys.argv) > 1 else "explore"
LO, HI = {"explore": ("2023-05-15", "2025-04-01"), "confirm": ("2025-04-01", "2026-11-22")}[S]
if S == "confirm":
    ex = json.load(open("research/is3/t3p_explore.json"))
    assert ex["diff"]["bp"] > 0 and ex["diff"]["t_nw"] >= 1.5, "prereg: no confirm"
p = data.load_panel("hl", "1d")
w = K.weights(p, {"blend_nested": 1.0})
res = bt.run(w, p["close"], p.get("funding"), bt.slippage_model(p["volume"], bars_per_day(p["close"].index)), band=0.005)
H = res.weights
r = p["close"].pct_change()
sp = T.spread.reindex(index=H.index, columns=H.columns).shift(1)
hi = sp.gt(sp.median(axis=1), axis=0); have = sp.notna()
ix = H.index[(H.index >= pd.Timestamp(LO, tz="UTC")) & (H.index < pd.Timestamp(HI, tz="UTC"))]
out = {"sample": S, "lo": LO, "hi": HI, "coverage_of_long_gross": round(float(H.clip(lower=0).where(have).loc[ix].sum().sum() / H.clip(lower=0).loc[ix].sum().sum()), 3)}
d = {}
for side, m in (("long", H > 0), ("short", H < 0)):
    for grp, g in (("hi", hi & have), ("lo", ~hi & have)):
        pnl = (H * r).where(m & g).loc[ix].sum(axis=1); gross = H.abs().where(m & g).loc[ix].sum(axis=1)
        d[f"{side}_{grp}"] = (pnl / gross.replace(0, np.nan))
        x = d[f"{side}_{grp}"].dropna()
        out[f"{side}_{grp}"] = {"bp": round(float(x.mean() * 1e4), 2), "median_bp": round(float(x.median() * 1e4), 2), "t_nw": round(T.nw_t(x, 3)[0], 2), "days": len(x),
                                "gross_share": round(float(gross.sum() / H.abs().loc[ix].sum().sum()), 3)}
diff = (d["long_hi"] - d["long_lo"]).dropna()
out["diff"] = {"bp": round(float(diff.mean() * 1e4), 2), "t_nw": round(T.nw_t(diff, 3)[0], 2), "days": len(diff),
               "mde_bp": round(float(2 * diff.std() / np.sqrt(len(diff)) * 1e4), 1)}
print(json.dumps(out, indent=1)); json.dump(out, open(f"research/is3/t3p_{S}.json", "w"), indent=1)
