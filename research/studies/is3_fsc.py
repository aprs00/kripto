"""FSC a/b (insilico 11-29): fspread_hold@pair (lookback 14, enter .10, top_n 20) on the pair 1d panel, full sample (seen, descriptive).
a) per month: |s| (annualised trailing-14-d mean of HL - BN funding) over the eligible top-20 pairs: mean of the top 5, median; HAC (Newey-West, 6 lags) slope of the monthly top-5 series.
b) per month: pairs with |s| > enter among the top-20 eligible; the book's open pair-days, funding income per open pair-day (bp of equity), and per half-year.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_fsc -> research/is3/fsc_ab.json"""
import json
import numpy as np, pandas as pd
from kripto import data, backtest as bt
from kripto.research import default_band
from kripto.strategies import REGISTRY, bars_per_day, dollar_volume, _ffill_targets

p = data.load_panel("pair", "1d"); c, f = p["close"], p["funding"]
hlc = [x for x in c.columns if x.endswith("@hl") and x[:-3] + "@bn" in c.columns]; bnc = [x[:-3] + "@bn" for x in hlc]
on_bn = lambda df: df[bnc].set_axis(hlc, axis=1)
bpd = bars_per_day(c.index)
s = (f[hlc] - on_bn(f)).rolling(14 * bpd, min_periods=14 * bpd).mean() * bpd * 365
same = np.log(c[hlc] / on_bn(c)).abs().rolling(30 * bpd, min_periods=10 * bpd).median() < 0.03
dv = dollar_volume(p); dvm = np.minimum(dv[hlc], on_bn(dv))
elig = same & s.notna() & (dvm > 0)
top = elig & (dvm.where(elig).rank(axis=1, ascending=False) <= 20)
A = s.abs().where(top)
day = pd.DataFrame({"top5": A.apply(lambda r: r.dropna().nlargest(5).mean(), axis=1), "median": A.median(axis=1),
                    "n_above": (A > 0.10).sum(axis=1), "n_elig": top.sum(axis=1)})
w = _ffill_targets(REGISTRY["fspread_hold"](p, lookback=14, enter=0.10))
res = bt.run(w, c, f, bt.slippage_model(p["volume"], bpd), band=default_band())
open_pairs = (w[hlc].abs() > 1e-9).sum(axis=1)
day["open_pairs"] = open_pairs.reindex(day.index); day["fund_bp"] = res.funding.reindex(day.index) * 1e4
M = day.loc[day.n_elig > 0].groupby(day.loc[day.n_elig > 0].index.to_period("M")).agg(
    top5=("top5", "mean"), median=("median", "mean"), n_above=("n_above", "mean"), n_elig=("n_elig", "mean"), open_pairs=("open_pairs", "mean"), fund_bp=("fund_bp", "sum"))
M["fund_bp_per_pair_day"] = M.fund_bp / (M.open_pairs * M.index.days_in_month).replace(0, np.nan)


def hac_slope(y, lags=6):
    y = y.dropna().to_numpy(); n = len(y); x = np.arange(n) - (n - 1) / 2
    X = np.c_[np.ones(n), x]; b = np.linalg.lstsq(X, y, rcond=None)[0]; e = y - X @ b
    Q = X.T @ X / n; S = (X * e[:, None]).T @ (X * e[:, None]) / n
    for L in range(1, lags + 1):
        G = (X[L:] * e[L:, None]).T @ (X[:-L] * e[:-L, None]) / n; S += (1 - L / (lags + 1)) * (G + G.T)
    V = np.linalg.inv(Q) @ S @ np.linalg.inv(Q) / n
    return float(b[1]), float(b[1] / np.sqrt(V[1, 1]))


out = {"monthly": {str(k): {kk: round(float(vv), 3) for kk, vv in v.items()} for k, v in M.to_dict("index").items()}}
for col in ("top5", "median", "n_above", "fund_bp_per_pair_day"):
    b, t = hac_slope(M[col].loc["2023-07":]); out[f"hac_{col}"] = {"slope_per_yr": round(b * 12, 3), "t": round(t, 2)}
H = day.groupby([f"{t.year}H{1 if t.month <= 6 else 2}" for t in day.index]).agg(top5=("top5", "mean"), n_above=("n_above", "mean"), open_pairs=("open_pairs", "mean"), fund_bp=("fund_bp", "sum"))
H["fund_bp_per_pair_day"] = H.fund_bp / (H.open_pairs * day.groupby([f"{t.year}H{1 if t.month <= 6 else 2}" for t in day.index]).size())
out["half"] = H.round(3).to_dict("index")
print(M.round(3).to_string()); print(H.round(3).to_string()); print({k: v for k, v in out.items() if k.startswith("hac")})
json.dump(out, open("research/is3/fsc_ab.json", "w"), indent=1, default=str)
