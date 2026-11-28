"""DLX: delisting windows. a: event study of delisted coins' last 30 days (bnall; HL); b: main configs' P&L from positions in a coin's final 30 days, by side
and year, SR without them; c: volume / modelled cost in those windows. New engine (settle_delisted). Descriptive, NOT registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dlx -> research/is3/dlx_abc.json"""
import json
import numpy as np, pandas as pd
from kripto import backtest as bt, data
from kripto.strategies import REGISTRY
from kripto.research import bars_per_day

CFG = {"bnall": [("carry_trend", "carry_trend", {}), ("blend_nested@bn", "blend", {"components": {"carry_trend": {}, "carry": {}, "xsmom": {}}}),
                 ("flow@bn", "flow", {"lookback": 3, "cap": 0.05})],
       "hl": [("HL main", "blend", {"components": {"listing_short": {}, "lowvol": {}, "tsmom": {}}, "slow_lam": 0.33})]}
FEE = {"bnall": 5e-4, "hl": 4.5e-4}
W = 30
sr = lambda r: round(float(r.mean() / r.std() * np.sqrt(365)), 2) if r.std() > 0 else None
out = {"a": {}, "b": {}, "c": {}}
for ds, cfgs in CFG.items():
    p = data.load_panel(ds, "1d"); c = p["close"]; v = p["volume"]
    ret = (c / c.shift(1) - 1).replace([np.inf, -np.inf], np.nan)
    fund = p["funding"].reindex(index=c.index, columns=c.columns)
    lastv = c.apply(lambda s: s.last_valid_index()); end = c.index[-1]
    dead = lastv[lastv < end - pd.Timedelta(days=3)]
    win = pd.DataFrame(False, c.index, c.columns)
    rows = []
    for k, t in dead.items():
        i = c.index.get_loc(t); s = max(0, i - W + 1)
        win.iloc[s:i + 1, c.columns.get_loc(k)] = True
        if i - W < 90:
            continue
        r30 = float(c[k].iloc[i] / c[k].iloc[i - W] - 1); b30 = float(c["BTC"].iloc[i] / c["BTC"].iloc[i - W] - 1)
        r7 = float(c[k].iloc[i] / c[k].iloc[i - 7] - 1)
        vm = float(v[k].iloc[i - 120:i - W].median())
        rows.append({"coin": k, "last": str(t.date()), "ret30": r30, "ret30_vs_btc": r30 - b30, "ret7": r7, "vol_last7_vs_med": float(v[k].iloc[i - 6:i + 1].mean() / vm) if vm > 0 else np.nan,
                     "fund30_bp_d": float(fund[k].iloc[i - W + 1:i + 1].mean() * 1e4), "dv_med_musd": vm / 1e6})
    ev = pd.DataFrame(rows)
    if len(ev):
        out["a"][ds] = {"n": len(ev), "ret30_mean%": round(ev.ret30.mean() * 100, 1), "ret30_median%": round(ev.ret30.median() * 100, 1),
                        "ret30_vs_btc_median%": round(ev.ret30_vs_btc.median() * 100, 1), "ret7_median%": round(ev.ret7.median() * 100, 1),
                        "share_down30": round(float((ev.ret30 < 0).mean()), 2), "vol_last7_vs_med_median": round(float(ev.vol_last7_vs_med.median()), 2),
                        "fund30_bp_d_median": round(float(ev.fund30_bp_d.median()), 2), "dv_med_musd_median": round(float(ev.dv_med_musd.median()), 2),
                        "by_year_n": ev.groupby(ev["last"].str[:4]).size().to_dict()}
        print(ds, out["a"][ds], flush=True)
    slip = bt.slippage_model(v, bars_per_day(c.index))
    for lab, fn, prm in cfgs:
        res = bt.run(REGISTRY[fn](p, **prm), c, p["funding"], slip, band=0.01, fee=FEE[ds])
        wl = res.weights.reindex(columns=c.columns, fill_value=0.0).fillna(0.0)
        pnl = wl * ret.fillna(0.0) - wl * fund.fillna(0.0)
        tot = res.returns + res.costs
        start = res.gross[res.gross > 0].index.min()
        o = {}
        for side, m in (("long", (wl > 0) & win), ("short", (wl < 0) & win)):
            x = pnl.where(m, 0.0).sum(axis=1)
            o[side] = {str(y): round(float(g.sum() * 100), 2) for y, g in x.loc[start:].groupby(x.loc[start:].index.year)}
            o[side + "_gross_mean"] = round(float(wl.abs().where(m, 0.0).sum(axis=1).loc[start:].mean()), 4)
        o["book_gross_pnl%_by_year"] = {str(y): round(float(g.sum() * 100), 1) for y, g in tot.loc[start:].groupby(tot.loc[start:].index.year)}
        inwin = pnl.where(win, 0.0).sum(axis=1)
        r = res.returns.loc[start:]; r_wo = (res.returns - inwin).loc[start:]
        o["sr"] = sr(r); o["sr_without_window_pnl"] = sr(r_wo)
        tr = (wl.diff().abs()).where(win, 0.0)
        o["window_cost_bp_per_unit_traded"] = round(float((tr * slip.reindex_like(tr)).sum().sum() / max(tr.sum().sum(), 1e-12) * 1e4), 1)
        o["rest_cost_bp_per_unit_traded"] = round(float((wl.diff().abs().where(~win, 0.0) * slip.reindex_like(tr)).sum().sum() / max(wl.diff().abs().where(~win, 0.0).sum().sum(), 1e-12) * 1e4), 1)
        out["b"][f"{ds}:{lab}"] = o
        print(ds, lab, json.dumps(o), flush=True)
    del p, c, v, ret, fund, slip
json.dump(out, open("research/is3/dlx_abc.json", "w"), indent=1, default=str)
