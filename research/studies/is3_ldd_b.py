"""LDD b (insilico 11-29): attribution of main_bn's live loss 11-12..11-28 to legs. Daily returns (first equity mark of each UTC day) of main_bn and the shadow books;
leg combination by the composition of the day (11-12..11-25: flow@bn, xsmom@bn, blend@bn 1/3 each; 11-26+: flow@bn, blend_nested@bn 1/2) vs main_bn's own return.
Shadow books carry no main_scale and no ladder sleeve: the residual = scale + sleeve + rounding. Per day also BTC's daily return (live 4h file).
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_ldd_b -> research/is3/ldd_b.json"""
import json, sqlite3
import numpy as np, pandas as pd

con = sqlite3.connect("file:state/paper.db?mode=ro", uri=True)
E = pd.read_sql("select book, ts, equity from equity where book in ('main_bn','shadow:flow@bn','shadow:xsmom@bn','shadow:blend@bn','shadow:blend_nested@bn')", con)
E["ts"] = pd.to_datetime(E.ts, utc=True, format="mixed")
D = E.pivot_table(index="ts", columns="book", values="equity").sort_index().resample("1D").first()
R = D.pct_change(fill_method=None).shift(-1)       # return over day d (first mark d -> first mark d+1)
R = R.loc["2026-11-12":"2026-11-28"]
old = R.index < "2026-11-26"
comb = pd.Series(np.where(old, R[["shadow:flow@bn", "shadow:xsmom@bn", "shadow:blend@bn"]].mean(axis=1),
                          0.5 * R["shadow:flow@bn"] + 0.5 * R["shadow:blend_nested@bn"].fillna(R.get("shadow:blend@bn"))), R.index)
btc = pd.read_parquet("data/bn/live_4h/BTC.parquet"); btc.index = pd.to_datetime(btc["t"], unit="ms", utc=True)
bd = btc["c"].resample("1D").last(); bret = (bd.pct_change()).reindex(R.index)   # close-of-day approx
T = pd.DataFrame({"main_bn": R["main_bn"], "legs_comb": comb, "flow": R["shadow:flow@bn"], "xsmom": R["shadow:xsmom@bn"], "blend": R["shadow:blend@bn"],
                  "blend_nested": R["shadow:blend_nested@bn"], "BTC": bret})
T["resid"] = T.main_bn - T.legs_comb
print((T * 100).round(2).to_string())
cum = lambda s: float(((1 + s.fillna(0)).prod() - 1) * 100)
out = {"days": len(T), "cum_pct": {k: round(cum(T[k]), 2) for k in ("main_bn", "legs_comb", "flow", "xsmom", "blend", "BTC")},
       "cum_old_pct": {k: round(cum(T.loc[old, k]), 2) for k in ("main_bn", "legs_comb", "flow", "xsmom", "blend")},
       "corr_main_legs": round(float(T.main_bn.corr(T.legs_comb)), 3), "beta_main_to_comb": round(float(np.polyfit(T.legs_comb, T.main_bn, 1)[0]), 2),
       "corr_main_btc": round(float(T.main_bn.corr(T.BTC)), 2),
       "contrib_pct": {"flow": round(float((T.flow * np.where(old, 1 / 3, .5)).sum() * 100), 2), "xsmom": round(float((T.xsmom.fillna(0) * np.where(old, 1 / 3, 0)).sum() * 100), 2),
                       "blend(old)+blend_nested": round(float((T.blend.fillna(0) * np.where(old, 1 / 3, 0) + T.blend_nested.fillna(0) * np.where(old, 0, .5)).sum() * 100), 2),
                       "resid": round(float(T.resid.sum() * 100), 2)},
       "rows": {str(k.date()): {c: (round(float(v) * 100, 2) if pd.notna(v) else None) for c, v in r.items()} for k, r in T.iterrows()}}
print({k: v for k, v in out.items() if k != "rows"})
json.dump(out, open("research/is3/ldd_b.json", "w"), indent=1)
