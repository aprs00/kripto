"""XLC (insilico 11-29): robustness of XLS's bottom-decile drift. Same score/universe/windows as is3_xls. a) concentration (top-3 / top-10 windows' share of the
sum, median window); b) beta-adjusted: bottom-decile mean of (r_i - beta_i * m) with beta_i = 60-d daily beta of coin i to the equal-weight universe return m,
known at t; split by sign of the universe 3-d return. Descriptive, NOT registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_xlc -> research/is3/xlc_ab.json"""
import json
import numpy as np, pandas as pd
from kripto import data
from kripto.strategies import universe, ann_vol

out = {}
for ds in ("bnall", "hl"):
    p = data.load_panel(ds, "1d")
    c = p["close"]; mask = universe(p, 30)
    r1 = c.pct_change(fill_method=None)
    m1 = r1.where(mask).mean(axis=1)
    beta = r1.rolling(60, min_periods=30).cov(m1).div(m1.rolling(60, min_periods=30).var(), axis=0)
    score = (np.log(c.shift(1) / c.shift(29)) / ann_vol(p)).where(mask)
    fwd = c.shift(-3) / c - 1
    rows = []
    for t in score.index[::3]:
        s = score.loc[t]; r = fwd.loc[t]; ok = s.notna() & r.notna()
        if ok.sum() < 20:
            continue
        m = float(r[ok].mean())
        b = beta.loc[t, ok.index[ok]].clip(-1, 4).fillna(1.0)
        dec = (s[ok].rank(pct=True) * 10).clip(upper=9.999).astype(int)
        bot = dec == 0
        rows.append({"t": t, "year": t.year, "mkt": m, "raw": float(r[ok][bot].mean() - m), "badj": float((r[ok][bot] - b[bot] * m).mean() - (r[ok] - b * m).mean()),
                     "beta_bot": float(b[bot].mean()), "beta_all": float(b.mean())})
    D = pd.DataFrame(rows)
    tt = lambda x: round(float(x.mean() / x.std() * np.sqrt(len(x))), 2)
    srt = D.raw.sort_values()
    out[ds] = {"n": len(D), "raw_mean_bp": round(D.raw.mean() * 1e4, 1), "raw_median_bp": round(D.raw.median() * 1e4, 1), "t_raw": tt(D.raw),
               "top3_share_of_sum": round(float(srt.iloc[:3].sum() / srt.sum()), 2), "top10_share_of_sum": round(float(srt.iloc[:10].sum() / srt.sum()), 2),
               "mean_ex_top3_bp": round(float(srt.iloc[3:].mean() * 1e4), 1),
               "beta_bottom_mean": round(D.beta_bot.mean(), 2), "beta_all_mean": round(D.beta_all.mean(), 2),
               "badj_mean_bp": round(D.badj.mean() * 1e4, 1), "badj_median_bp": round(D.badj.median() * 1e4, 1), "t_badj": tt(D.badj),
               "up_mkt": {"n": int((D.mkt > 0).sum()), "raw_bp": round(D[D.mkt > 0].raw.mean() * 1e4, 1), "badj_bp": round(D[D.mkt > 0].badj.mean() * 1e4, 1)},
               "down_mkt": {"n": int((D.mkt <= 0).sum()), "raw_bp": round(D[D.mkt <= 0].raw.mean() * 1e4, 1), "badj_bp": round(D[D.mkt <= 0].badj.mean() * 1e4, 1)},
               "by_year": {int(y): {"raw_median_bp": round(x.raw.median() * 1e4, 1), "badj_mean_bp": round(x.badj.mean() * 1e4, 1), "badj_median_bp": round(x.badj.median() * 1e4, 1)} for y, x in D.groupby("year")}}
    print(ds, json.dumps(out[ds]))
json.dump(out, open("research/is3/xlc_ab.json", "w"), indent=1)
