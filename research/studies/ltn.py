"""LTN (research 2026-12-26): are ladder@bn fills on coins that only RECENTLY became top-20 knives rather than forced selling? (track 1)

Live prompt (ledger, shadow:ladder@bn 11-23..12-25): batch fills on majors (12-04, 12-20) are small and mixed; the lone fills sit on hot
micro-caps that recently entered the volume top 20 (AKE x4, JCT x3, MMT, FIGHT) and carry both big losses (JCT -24 %, MMT -9.5 %).
Mechanism: the ladder is paid by forced sellers (liquidations of levered longs) whose selling overshoots and comes back. A coin that is
top-20 only because of an attention burst has a different seller on a 30-sigma minute: holders/teams/market makers distributing into
thin bids after the burst (information or supply), which does not come back. The filter acts on a book that already trades money
(the main_bn / split@bn sleeve) and costs nothing: fewer fills, no extra turnover.
Formulations (all ex ante at the previous day's close):
  F1 tenure   : days in the causal top 20 over the previous 60 days (top_universe.parquet); 'hot' = tenure < 30.
  F2 age      : days of bnall daily history (listing age); 'hot' = age < 180.
  F3 surge    : 30-d mean $volume / 180-d mean $volume through the previous close; 'hot' = surge > 2.
  F4 combined : 'hot' under F1 OR F3.
  Size form   : the same split read as 'half size on hot' (account ann% / SR at .5 on hot vs base vs skip).
Non-idea failures: too few hot fills (explore 2021-23 is BTC-era altcoin top 20, fewer burst coins than 2025-26); hot coins may be where the
lottery fills are (T1: two lottery fills = 35 % of 2024-25) so the mean can look worse while the account loses its best days;
the bucket boundary is a knob (fixed above, before the run).
Samples: EXPLORE fills 2021-01..2023-12. CONFIRM 2024-01..2026-10 is not opened in `explore`; `confirm` runs one pre-registered form, once.
Explore -> confirm only if a form's hot bucket has >= 40 explore fills, 10-60 % of fills, and mean net (hot - rest) <= -100 bp with a
day-clustered t <= -2. Otherwise OPEN, no confirm spent.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.ltn explore   -> research/is3/ltn_explore.json
"""
import json
import sys

import numpy as np
import pandas as pd

from kripto import data
from kripto import metrics as mx
from research.studies import is3_e2risk as RK
from research.studies import is3_ladtop as T

SMP = {"explore": ("2021-01-01", "2023-12-31"), "confirm": ("2024-01-01", "2026-10-31")}
HOT = {"F1_tenure": lambda d: d.tenure < 30, "F2_age": lambda d: d.age < 180, "F3_surge": lambda d: d.surge > 2,
       "F4_tenure_or_surge": lambda d: (d.tenure < 30) | (d.surge > 2)}


def features(t):
    u = pd.read_parquet(T.OUT / "top_universe.parquet")
    inu = u.assign(x=1).pivot_table(index="day", columns="coin", values="x", aggfunc="max")
    days = pd.date_range(inu.index.min(), inu.index.max(), freq="D", tz=inu.index.tz)
    inu = inu.reindex(days).fillna(0)
    ten = inu.rolling(60, min_periods=1).sum().shift(1)          # days in top 20 over the previous 60 days, excluding today
    P = data.load_panel("bnall", "1d")
    dv = P["volume"] * P["close"] if "close" in P else P["volume"]
    surge = (dv.rolling(30, min_periods=20).mean() / dv.rolling(180, min_periods=60).mean()).shift(1)
    t = t.copy()
    t["tenure"] = [ten.at[d, c] if (d in ten.index and c in ten.columns) else np.nan for d, c in zip(t.day, t.coin)]
    t["surge"] = [surge.at[d, c] if (d in surge.index and c in surge.columns) else np.nan for d, c in zip(t.day, t.coin)]
    t["net"] = t.h60 - (RK.COST + t.slip)
    return t


def day_t(x, day):
    s = x.groupby(day).sum()
    return float(s.mean() / (s.std(ddof=1) / np.sqrt(len(s)))) if len(s) > 2 and s.std() > 0 else float("nan")


def diff_t(net, hot, day):
    """day-clustered t of mean(hot) - mean(rest): per-day sums of (hot/n_hot - rest/n_rest)."""
    nh, nr = hot.sum(), (~hot).sum()
    z = np.where(hot, net / nh, -net / nr)
    return float((net[hot].mean() - net[~hot].mean()) * 1e4), day_t(pd.Series(z, index=net.index), day)


def account(k, sz):
    r = k.net.to_numpy() * sz
    d = pd.Series(r, index=k.time.dt.floor("D")).groupby(level=0).sum()
    lo, hi = k.time.min().floor("D"), k.time.max().floor("D")
    d = d.reindex(pd.date_range(lo, hi, freq="D"), fill_value=0.0)
    return {"ann%": round(float(d.mean() * 365 * 100), 2), "SR": round(mx.sharpe(d, 365), 2), "worst_day%": round(float(d.min() * 100), 2)}


def run(sample):
    lo, hi = SMP[sample]
    t = RK.fills()
    t = t[(t.time >= lo) & (t.time <= hi + " 23:59")]
    t = features(t).reset_index(drop=True)
    out = {"sample": sample, "fills": len(t), "base_mean_bp": round(float(t.net.mean() * 1e4), 1),
           "base_day_t": round(day_t(t.net, t.day), 2), "nan_tenure": int(t.tenure.isna().sum()), "nan_surge": int(t.surge.isna().sum())}
    for nm, f in HOT.items():
        hot = f(t.fillna({"tenure": 60, "surge": 1, "age": 9999})).to_numpy()
        hot = pd.Series(hot, index=t.index)
        dm, dt = diff_t(t.net, hot, t.day)
        k_base = RK.kept(t)
        k_skip = RK.kept(t[~hot])
        hk = f(k_base.fillna({"tenure": 60, "surge": 1, "age": 9999})).to_numpy()
        out[nm] = {"n_hot": int(hot.sum()), "share": round(float(hot.mean()), 3),
                   "hot_mean_bp": round(float(t.net[hot].mean() * 1e4), 1), "hot_median_bp": round(float(t.net[hot].median() * 1e4), 1),
                   "rest_mean_bp": round(float(t.net[~hot].mean() * 1e4), 1), "rest_median_bp": round(float(t.net[~hot].median() * 1e4), 1),
                   "diff_bp": round(dm, 1), "diff_day_t": round(dt, 2),
                   "hot_worst%": round(float(t.net[hot].min() * 100), 1) if hot.any() else None,
                   "hot_coins": t.coin[hot].value_counts().head(8).to_dict(),
                   "by_year_diff_bp": {int(y): round(float((g.net[hot[g.index]].mean() - g.net[~hot[g.index]].mean()) * 1e4), 1)
                                       for y, g in t.groupby(t.time.dt.year) if hot[g.index].any() and (~hot[g.index]).any()},
                   "acct_base_.05": account(k_base, np.full(len(k_base), .05)),
                   "acct_skip_hot": account(k_skip, np.full(len(k_skip), .05)),
                   "acct_half_hot": account(k_base, np.where(hk, .025, .05))}
        out[nm]["go_confirm"] = bool(out[nm]["n_hot"] >= 40 and .10 <= out[nm]["share"] <= .60 and dm <= -100 and dt <= -2)
        print(nm, json.dumps(out[nm]), flush=True)
    print(json.dumps({k: v for k, v in out.items() if not k.startswith("F")}))
    json.dump(out, open(f"research/is3/ltn_{sample}.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "explore"
    if cmd == "confirm":
        raise SystemExit("confirm needs a committed prereg (research/is3/ltn_prereg.json) first")
    run("explore")
