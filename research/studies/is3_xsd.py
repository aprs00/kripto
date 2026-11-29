"""XSD b/c (insilico 11-29): xsmom on HL 1d (full sample 2023-26, the panel research uses), descriptive, NOT registered.
b) dose-response: on each day, vol-normalised 28-d score (skip 1) deciles within the top-30 universe -> next-3-day simple return minus the universe mean, by decile and year.
c) slow rebalance precheck: the strategy's own daily target weights w smoothed ws_t = ws_{t-1} + lam (w_t - ws_{t-1}), lam in {1, .5, .33, .2}; bt.run with the same
   slippage model and funding (lam 1 = the strategy as evaluated); gross P&L, costs, funding, turnover, SR. Change my mind (written): lam .33 keeps >= 2/3 of the price P&L while cutting
   cost by >= 1/2 -> a WF trial is worth it.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_xsd -> research/is3/xsd_bc.json"""
import json
import numpy as np, pandas as pd
from kripto import data, backtest as bt, metrics as mx
from kripto.strategies import REGISTRY, universe, ann_vol, bars_per_day

p = data.load_panel("hl", "1d")
c = p["close"]
# b) deciles
score = (np.log(c.shift(1) / c.shift(29)) / ann_vol(p)).where(universe(p, 30))
fwd = c.shift(-3) / c - 1
rel = fwd.sub(fwd.where(score.notna()).mean(axis=1), axis=0)
dec = score.rank(axis=1, pct=True).mul(10).clip(upper=9.999).floordiv(1)
rows = []
for t in score.index[::3]:          # non-overlapping 3-day windows
    s, d, r = score.loc[t], dec.loc[t], rel.loc[t]
    ok = s.notna() & r.notna()
    if ok.sum() < 20:
        continue
    for k in range(10):
        m = ok & (d == k)
        if m.any():
            rows.append({"t": t, "year": t.year, "dec": k, "rel": float(r[m].mean())})
D = pd.DataFrame(rows)
curve = (D.groupby("dec").rel.mean() * 1e4).round(1).to_dict()
by_year = {int(y): (x.groupby("dec").rel.mean() * 1e4).round(1).to_dict() for y, x in D.groupby("year")}
spread = D.pivot_table(index="t", columns="dec", values="rel")
ls_top = (spread[9] - spread[0]).dropna(); ls_mid = ((spread[[6, 7, 8]].mean(axis=1) - spread[[1, 2, 3]].mean(axis=1))).dropna()
out = {"b": {"n_windows": int(spread.shape[0]), "decile_rel_bp_per_3d": curve, "by_year": by_year,
             "top_minus_bottom_decile_bp": round(float(ls_top.mean() * 1e4), 1), "t_top_bottom": round(float(ls_top.mean() / ls_top.std() * np.sqrt(len(ls_top))), 2),
             "d7_9_minus_d2_4_bp": round(float(ls_mid.mean() * 1e4), 1), "t_mid": round(float(ls_mid.mean() / ls_mid.std() * np.sqrt(len(ls_mid))), 2),
             "spearman_dec_vs_rel": round(float(pd.Series(curve).corr(pd.Series(range(10), index=range(10)), method="spearman")), 2)}}
# c) slow rebalance
w = REGISTRY["xsmom"](p, lookback=28, every_days=3)
slip = bt.slippage_model(p["volume"], bars_per_day(c.index))
res_c = {}
for lam in (1.0, 0.5, 0.33, 0.2):
    W = w.fillna(0.0).to_numpy(); S = np.zeros_like(W)
    for i in range(len(W)):
        S[i] = W[i] if i == 0 else S[i - 1] + lam * (W[i] - S[i - 1])
    ws = pd.DataFrame(S, index=w.index, columns=w.columns)
    res = bt.run(ws, c, p.get("funding"), slip)
    live = res.gross.cumsum() > 0
    r = res.returns[live]; f = res.funding.reindex(r.index); k = res.costs.reindex(r.index)
    yrs = len(r) / 365.0
    res_c[str(lam)] = {"sr": round(mx.sharpe(r, 365), 2), "ann_net%": round(float(r.sum() / yrs * 100), 1), "price_pnl%_yr": round(float((r - f + k).sum() / yrs * 100), 1),
                       "cost%_yr": round(float(k.sum() / yrs * 100), 1), "funding%_yr": round(float(f.sum() / yrs * 100), 1),
                       "price_only_sr": round(mx.sharpe(r - f + k, 365), 2), "avg_gross": round(float(res.gross[live].mean()), 2), "turnover_yr": round(float(res.turnover[live].sum() / yrs), 1),
                       "by_year_net%": {int(y): round(float(x.sum() * 100), 1) for y, x in r.groupby(r.index.year)}}
out["c"] = res_c
print(json.dumps(out, indent=1, default=str))
json.dump(out, open("research/is3/xsd_bc.json", "w"), indent=1, default=str)
