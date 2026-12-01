"""FSCP a/b (insilico 11-29): retire-review triggers for fspread_hold@pair (live config lookback 14, enter .10) on the pair 1d panel (full sample, seen, descriptive).
a) level trigger: monthly mean of the eligible top-5 |14-d spread| (is3_fsc definition) < .10 for 3 straight months -> fire at the end of the 3rd month.
b) income trigger: at each month end, trailing 90-d funding income per open pair-day < trailing 90-d costs per open pair-day, 3 month-ends in a row.
For each fire: book net return 6 months before vs after. Placebo: every month end as a pseudo-fire (unconditional after-6m distribution), the fire's percentile in it.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_fscp -> research/is3/fscp_ab.json (+ the monthly table in fscp_c.json, read by scripts.fspread_review)"""
import json
import numpy as np, pandas as pd
from kripto import data, backtest as bt
from kripto.research import default_band
from kripto.strategies import REGISTRY, bars_per_day, dollar_volume, _ffill_targets

p = data.load_panel("pair", "1d"); c, f = p["close"], p["funding"]
hlc = [x for x in c.columns if x.endswith("@hl") and x[:-3] + "@bn" in c.columns]; bnc = [x[:-3] + "@bn" for x in hlc]
on_bn = lambda df: df[bnc].set_axis(hlc, axis=1)
s = (f[hlc] - on_bn(f)).rolling(14, min_periods=14).mean() * 365
same = np.log(c[hlc] / on_bn(c)).abs().rolling(30, min_periods=10).median() < 0.03
dv = dollar_volume(p); dvm = np.minimum(dv[hlc], on_bn(dv))
elig = same & s.notna() & (dvm > 0)
top = elig & (dvm.where(elig).rank(axis=1, ascending=False) <= 20)
A = s.abs().where(top)
top5 = A.apply(lambda r: r.dropna().nlargest(5).mean(), axis=1)
w = _ffill_targets(REGISTRY["fspread_hold"](p, lookback=14, enter=0.10))
res = bt.run(w, c, f, bt.slippage_model(p["volume"], 1), band=default_band())
on = (w.abs().sum(axis=1) > 0).cummax()
R = res.returns[on]
pairs = (w[hlc].abs() > 1e-9).sum(axis=1).reindex(R.index)
inc = res.funding.reindex(R.index); cost = res.costs.reindex(R.index)
me = R.resample("ME").sum().index
M = pd.DataFrame(index=me)
M["top5"] = top5.reindex(R.index).resample("ME").mean()
M["net"] = R.resample("ME").apply(lambda x: (1 + x).prod() - 1)
pd90 = pairs.rolling(90, min_periods=60).sum()
M["inc_ppd_bp"] = (inc.rolling(90, min_periods=60).sum() / pd90 * 1e4).resample("ME").last()
M["cost_ppd_bp"] = (cost.rolling(90, min_periods=60).sum() / pd90 * 1e4).resample("ME").last()
M["lvl"] = M.top5 < 0.10
M["incl"] = M.inc_ppd_bp < M.cost_ppd_bp
cum = (1 + M.net).cumprod()


def window(i, k):   # net over months i+1..i+k (after) or i-k+1..i (before)
    a = cum.iloc[min(i + k, len(cum) - 1)] / cum.iloc[i] - 1 if i + 1 < len(cum) else np.nan
    b = cum.iloc[i] / cum.iloc[max(i - k, 0)] - 1
    return a, b, min(k, len(cum) - 1 - i)


plac = np.array([window(i, 6)[0] for i in range(6, len(M) - 6)])
out = {"months": len(M), "from": str(M.index[0].date()), "to": str(M.index[-1].date()),
       "placebo_after6": {"mean": round(float(np.nanmean(plac) * 100), 2), "p10": round(float(np.nanpercentile(plac, 10) * 100), 2), "n": int(len(plac))}, "triggers": {}}
for tag, col in (("level_top5_lt_.10", "lvl"), ("income_lt_cost", "incl")):
    run3 = M[col].astype(int).rolling(3).sum() == 3
    fires = [i for i in range(len(M)) if run3.iloc[i] and not (i > 0 and run3.iloc[i - 1])]   # first month of each streak's fire
    ev = []
    for i in fires:
        a, b, k = window(i, 6)
        ev.append({"fire": str(M.index[i].date()), "after6_pct": round(float(a * 100), 2), "after_months": int(k), "before6_pct": round(float(b * 100), 2),
                   "after_pctile_in_placebo": round(float((plac < a).mean()), 2) if np.isfinite(a) else None})
    out["triggers"][tag] = {"fires": ev, "months_true": int(M[col].sum())}
    print(tag, ev)
out["monthly"] = {str(k.date()): {kk: (round(float(v), 4) if pd.notna(v) else None) for kk, v in r.items()} for k, r in M.iterrows()}
print(M.round(4).to_string()); print("placebo", out["placebo_after6"])
json.dump(out, open("research/is3/fscp_ab.json", "w"), indent=1)
# FSCM 12-01: scripts.fspread_review (printed by scoreboard) reads fscp_c.json; keep its monthly table in step with every re-run (it was only refreshed by hand)
_c = json.load(open("research/is3/fscp_c.json")); _c.update({k: out[k] for k in ("months", "from", "to", "monthly")}); json.dump(_c, open("research/is3/fscp_c.json", "w"), indent=1)
