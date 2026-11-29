"""RLG b (insilico 11-29): attribution of the live/research gross gap. The live BN panel (4h, recorded universe) resampled to 1d (close last, volume/taker_buy sum, funding sum;
day = 00:00-24:00 UTC, index shifted, not resample offset) and the two legs rebuilt on it: if the 1d live-panel gross ~ bnall's, bar size (the vol estimate) is the cause.
Direct check: for each leg's latest live weights, ex-ante vol from 60-d covariance of 4h returns (x 6 x 365) vs of daily returns (x 365) on the same panel and coins.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_rlg_b -> research/is3/rlg_b.json"""
import json
import numpy as np, pandas as pd
from kripto import venue_bn
from kripto.strategies import REGISTRY, _ffill_targets
from scripts import live_vs_backtest as LV

cfg = json.load(open("config/strategies.json"))
LEGS = {"blend_nested@bn": cfg["blend_nested@bn"], "flow@bn": cfg["flow@bn"]}
univ = LV.recorded_universe("bn"); coins = univ[max(univ)]
P4 = venue_bn.live_panel(coins)
day = P4["close"].index.floor("D")
P1 = {"close": P4["close"].groupby(day).last(), "high": P4["high"].groupby(day).max(), "low": P4["low"].groupby(day).min(),
      "volume": P4["volume"].groupby(day).sum(min_count=1), "taker_buy": P4["taker_buy"].groupby(day).sum(min_count=1),
      "funding": P4["funding"].groupby(day).sum(min_count=1)}
n6 = P4["close"].groupby(day).size(); full = n6[n6 == 6].index
P1 = {k: v.loc[full] for k, v in P1.items()}
assert abs(P1["close"].iloc[-2]["BTC"] - P4["close"].loc[:full[-2] + pd.Timedelta(hours=20), "BTC"].iloc[-1]) < 1e-9   # one bar by hand: day close = its 20:00 4h close
out = {}
for name, sc in LEGS.items():
    fn = REGISTRY[sc.get("strategy", name.split("@")[0])]
    W4 = _ffill_targets(fn(P4, **sc.get("params", {}))); W1 = _ffill_targets(fn(P1, **sc.get("params", {})))
    rows = []
    for t in [x for x in W4.index if x.hour == 0][-14:]:
        d = t - pd.Timedelta(days=1)
        if d in W1.index:
            rows.append(float(W4.loc[t].abs().sum() / W1.loc[d].abs().sum()))
    w = W4.iloc[-1].fillna(0.0); nz = w[w.abs() > 1e-9].index
    r4 = P4["close"][nz].pct_change().iloc[-360:].fillna(0.0); r1 = P1["close"][nz].pct_change().iloc[-60:].fillna(0.0)
    v4 = float(np.sqrt(w[nz] @ r4.cov().to_numpy() @ w[nz] * 6 * 365)); v1 = float(np.sqrt(w[nz] @ r1.cov().to_numpy() @ w[nz] * 365))
    # same weights, realised: daily P&L vol of the held book over the last 60 days vs its 4h-annualised vol
    out[name] = {"gross_ratio_4h_vs_1d_livepanel_median": round(float(np.median(rows)), 2), "range": [round(min(rows), 2), round(max(rows), 2)],
                 "exante_vol_4h%": round(v4 * 100, 1), "exante_vol_1d%": round(v1 * 100, 1), "vol_ratio_1d_over_4h": round(v1 / v4, 2)}
    print(name, out[name], flush=True)
json.dump(out, open("research/is3/rlg_b.json", "w"), indent=1)
