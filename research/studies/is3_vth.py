"""VTH a/b (insilico 11-29): on 4h bars, vol_target's covariance from 4h returns (x6x365, live) vs from daily-summed 4h returns (60 non-overlapping 6-bar blocks ending at the bar, x365).
Same books as RLG c: hl = HL main (blend_nested, live config) on hl 4h; bn = blend_nested@bn leg on bn100 4h (no flow: no taker-buy history). Patch applies to every vol_target call (components
and book), as an engine change would. Tracking (is3_l6v.track: quarterly log TE vs .25, worst month), rolling 60-d vol share outside .20-.35, SR/vol/maxDD/gross/turnover/costs by year. Not registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_vth hl|bn -> research/is3/vth_<venue>.json"""
import json, sys
import numpy as np, pandas as pd
from kripto import backtest as bt, data, paper as P, strategies as S
from kripto.research import bars_per_day, default_band
from research.studies.is3_l6v import track

venue = sys.argv[1]
ds = {"hl": "hl", "bn": "bn100"}[venue]
cfg, _ = P.load_cfg()
name = {"hl": "blend_nested", "bn": "blend_nested@bn"}[venue]
sc = cfg[name]
orig = S.vol_target


def vt_daily(w, panel, target, lookback_days=60, max_gross=3.0):
    r = S.returns(panel).fillna(0.0)
    bpd = S.bars_per_day(r.index)
    lb = lookback_days * bpd
    out = w.copy(); R, Wn = r.to_numpy(), w.to_numpy()
    for i in range(len(w)):
        row = Wn[i]
        if not np.isfinite(row).any():
            continue
        row = np.nan_to_num(row); nz = np.flatnonzero(row)
        if len(nz) == 0 or i < bpd * 20:
            out.iloc[i] = 0.0 if i < bpd * 20 else row
            continue
        sub = R[max(0, i - lb + 1): i + 1][:, nz]
        k = len(sub) // bpd
        sub = sub[len(sub) - k * bpd:].reshape(k, bpd, len(nz)).sum(axis=1)   # daily blocks ending at bar i
        cov = np.atleast_2d(np.cov(sub, rowvar=False) * 365)
        pv = float(np.sqrt(max(row[nz] @ cov @ row[nz], 1e-12)))
        sc_ = row * (target / pv); g = np.abs(sc_).sum()
        if g > max_gross:
            sc_ *= max_gross / g
        out.iloc[i] = sc_
    return out


# known answer: on a 1d panel vt_daily == vol_target (bpd 1: blocks of one bar)
p1 = data.load_panel("hl", "1d")
w1 = S.REGISTRY["tsmom"](p1)
S.vol_target = vt_daily
try:
    w1d = S.REGISTRY["tsmom"](p1)
finally:
    S.vol_target = orig
assert np.nanmax(np.abs(w1.to_numpy() - w1d.to_numpy())) < 1e-12, "known answer failed"
print("known answer ok (1d: identical)", flush=True)
del p1, w1, w1d

panel = data.load_panel(ds, "4h")
c = panel["close"]; slip = bt.slippage_model(panel["volume"], bars_per_day(c.index))
out = {"venue": venue, "dataset": ds, "entry": name}
for tag, fn in (("cov4h", orig), ("covdaily", vt_daily)):
    S.vol_target = fn
    try:
        w = S._ffill_targets(P.strategy_fn(name, sc)(panel, **sc.get("params", {}))).reindex(columns=c.columns).fillna(0.0)
    finally:
        S.vol_target = orig
    res = bt.run(w, c, panel.get("funding"), slip, band=default_band())
    on = (w.abs().sum(axis=1) > 0).cummax()
    r = (1 + res.returns[on]).resample("1D").prod() - 1
    r = r.iloc[90:]   # warm-up
    lo, hi = r.index[0], r.index[-1] + pd.Timedelta(days=1)
    x = track(r, 0.25, lo, hi); x.pop("q_vols", None)
    rv60 = r.rolling(60).std() * np.sqrt(365)
    e = (1 + r).cumprod()
    g = res.gross.resample("1D").mean().reindex(r.index)
    to = res.turnover.resample("1D").sum().reindex(r.index); co = res.costs.resample("1D").sum().reindex(r.index)
    x |= {"rv60_out_20_35": round(float(((rv60 < .20) | (rv60 > .35))[rv60.notna()].mean()), 3), "mdd": round(float((e / e.cummax() - 1).min()), 3),
          "gross": round(float(g.mean()), 3), "turnover_yr": round(float(to.sum() / (len(r) / 365)), 1), "cost_pct_yr": round(float(co.sum() / (len(r) / 365) * 100), 2),
          "by_year": {int(y): {"sr": round(float(v.mean() / v.std() * np.sqrt(365)), 2), "vol": round(float(v.std() * np.sqrt(365)), 3), "gross": round(float(g.loc[v.index].mean()), 2)}
                      for y, v in r.groupby(r.index.year) if len(v) > 60},
          "from": str(r.index[0].date()), "to": str(r.index[-1].date())}
    out[tag] = x; out[f"_r_{tag}"] = r
    print(tag, json.dumps(x), flush=True)
a, b = out.pop("_r_cov4h"), out.pop("_r_covdaily")
d = (b - a).dropna()
out["diff"] = {"corr": round(float(a.corr(b)), 3), "sr_diff": round(out["covdaily"]["sr"] - out["cov4h"]["sr"], 3),
               "sr_diff_se_approx": round(float(np.sqrt(2 * (1 - a.corr(b))) / np.sqrt(len(d) / 365)), 3)}
print("diff", out["diff"])
json.dump(out, open(f"research/is3/vth_{venue}.json", "w"), indent=1)
