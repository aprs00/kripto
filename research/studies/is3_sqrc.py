"""SQRC a (insilico 2026-11-30): squeeze recidivism for carry@bn's alt short coin-days (data/is3/sqp_explore.parquet from is3_sqp a, explore 2021-23).
Squeeze day (any coin-day of bnall): high / prev close > 1.3 or close-to-close > 3 x 30-d vol. History = count of the coin's squeeze days in the W days ending on
the decision day (day before the held day). Next-day squeeze rate and short P&L by count bucket (0 / 1 / 2+), within-day split, overlap with the retail flag.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_sqrc -> research/is3/sqrc_a.json"""
import json

import numpy as np
import pandas as pd

from kripto import data


def main():
    p = data.load_panel("bnall", "1d")
    c, h = p["close"], p["high"]
    ret = c / c.shift(1) - 1
    vol = ret.rolling(30, min_periods=20).std()
    sqd = ((h / c.shift(1) - 1 > 0.30) | (ret > 3 * vol.shift(1))).astype(float).where(c.notna())
    E = pd.read_parquet("data/is3/sqp_explore.parquet")
    E = E[E.coin != "BTC"].copy()
    E["sq"] = ((E.hi_move > 0.30) | (E.ret > 3 * E.vol30)).astype(float)
    out = {"n": int(len(E)), "base": round(float(E.sq.mean()), 4)}
    for W in (30, 90, 180):
        cnt = sqd.rolling(W, min_periods=1).sum()          # through day d (inclusive); the held day is d+1
        k = [cnt.at[d - pd.Timedelta(days=1), coin] if (d - pd.Timedelta(days=1)) in cnt.index else np.nan for coin, d in zip(E.coin, E.day)]
        E[f"h{W}"] = k
        b = pd.cut(E[f"h{W}"], [-0.5, 0.5, 1.5, 1e9], labels=["0", "1", "2+"])
        g = E.groupby(b, observed=True).agg(rate=("sq", "mean"), n=("sq", "size"), pnl_bp=("short_pnl", lambda x: x.mean() * 1e4), med_bp=("short_pnl", lambda x: x.median() * 1e4))
        d = E.assign(hit=(E[f"h{W}"] >= 1)).groupby(["day", "hit"]).sq.mean().unstack()
        x = (d.get(True) - d.get(False)).dropna() if True in d and False in d else pd.Series(dtype=float)
        out[f"W{W}"] = {"by_count": {str(i): {kk: round(float(vv), 4) for kk, vv in r.items()} for i, r in g.iterrows()},
                        "within_day_hit_minus_none": round(float(x.mean()), 4) if len(x) else None,
                        "within_day_t": round(float(x.mean() / (x.std() / np.sqrt(len(x)))), 2) if len(x) > 5 else None, "days": int(len(x)),
                        "by_year_rate_hit_vs_none": {int(y): [round(float(gg[gg[f"h{W}"] >= 1].sq.mean()), 4), round(float(gg[gg[f"h{W}"] < 1].sq.mean()), 4)] for y, gg in E.groupby(E.day.dt.year)}}
        print(W, json.dumps(out[f"W{W}"]), flush=True)
    if "retail_ls" in E:
        f = E.retail_ls < 1.6253
        out["overlap_retail_flag_vs_h90"] = {"corr": round(float(f.astype(float).corr((E.h90 >= 1).astype(float))), 3),
                                              "rate_flag_only": round(float(E[f & (E.h90 < 1)].sq.mean()), 4), "rate_hist_only": round(float(E[~f & (E.h90 >= 1)].sq.mean()), 4),
                                              "rate_both": round(float(E[f & (E.h90 >= 1)].sq.mean()), 4), "rate_neither": round(float(E[~f & (E.h90 < 1)].sq.mean()), 4)}
        print(out["overlap_retail_flag_vs_h90"])
    json.dump(out, open("research/is3/sqrc_a.json", "w"), indent=1)


if __name__ == "__main__":
    main()
