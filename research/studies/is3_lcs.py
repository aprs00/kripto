"""LCS a/b (insilico 12-01): ladder sleeve (2.9 %, uncapped) vs (5.5 %, <= 5 new fills/min) vs (5 %, N5) at the same E2d worst case; the $1,000 split restated.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_lcs     # needs data/is3/slt_series.parquet, e2_paths.parquet -> research/is3/lcs.json"""
import json

import pandas as pd

from kripto import metrics as mx
from kripto.research import small_minima
from research.studies import is3_e2risk as RK
from research.studies import is3_slt as SL
from research.studies import is3_stk as K
from research.studies import is3_svt as V

ARMS = {"u2.9": (0.029, None), "n5_5.5": (0.055, 5), "n5_5": (0.05, 5)}
SMP = {"explore": ("2021-01-01", "2024-12-31"), "confirm": ("2025-01-01", "2026-10-31")}
IDX = pd.date_range("2021-01-01", "2026-11-01", tz="UTC", inclusive="left")


def kept_arm(t, cap):
    if cap is None:
        return RK.kept(t)
    return RK.kept(t.groupby("time", sort=True, group_keys=False).head(cap))


def daily(k, size, E=None):
    if E is not None:
        mins = small_minima(sorted(k.coin.unique()), "bnall")
        k = k[k.coin.map(lambda c: size * E >= mins[c])]
    return ((k.h60 - (RK.COST + k.slip)) * size).groupby(k.time.dt.floor("D")).sum().reindex(IDX, fill_value=0.0)


def main():
    t = RK.fills().reset_index(names="fid")
    P = pd.read_parquet(RK.OUT / "e2_paths.parquet")
    t = t[t.fid.isin(P.fid.unique())]
    out = {"a": {}, "b": {}}
    K_ = {nm: kept_arm(t, cap) for nm, (_, cap) in ARMS.items()}
    for nm, (size, cap) in ARMS.items():
        k = K_[nm]
        r = daily(k, size)
        dd, gross, _ = RK.account_path(k, P, size=size)
        out["a"][nm] = {"fills": len(k), "mark_low_mdd%": round(float(dd.min() * 100), 2), "max_gross": round(float(gross.max()), 3),
                        **{s: {"ann%": round(float(r.loc[lo:hi].mean() * 365 * 100), 2), "SR": round(mx.sharpe(r.loc[lo:hi], 365), 2),
                               "worst_day%": round(float(r.loc[lo:hi].min() * 100), 2),
                               "mark_low_mdd%": round(float(dd.loc[lo:hi].min() * 100), 2)} for s, (lo, hi) in SMP.items()}}
    # return-matched base: uncapped at the size giving n5_5.5's full-sample ann %
    a1 = daily(K_["u2.9"], 1.0).mean(); a2 = daily(K_["n5_5.5"], 0.055).mean()
    sm = float(a2 / a1)
    dd, _, _ = RK.account_path(K_["u2.9"], P, size=sm)
    out["a"]["return_matched_uncapped"] = {"size": round(sm, 4), "mark_low_mdd%": round(float(dd.min() * 100), 2),
                                          **{s: {"mark_low_mdd%": round(float(dd.loc[lo:hi].min() * 100), 2),
                                                 "worst_day%": round(float(daily(K_["u2.9"], sm).loc[lo:hi].min() * 100), 2)} for s, (lo, hi) in SMP.items()}}
    print(json.dumps(out["a"]), flush=True)
    # b: the $1,000 split ($500 per account): replace SLT's live ladder (2.9 % x S) by each arm at $500 live minimum, unscaled (live sleeve ignores split_scale)
    S5 = pd.read_parquet("data/is3/slt_series.parquet")
    R5, _, _ = V.legs500()
    R5 = R5.dropna(subset=["main", "main_bn"]).fillna({"lad": 0.0})
    s = V.scale_series(.5 * R5["main"] + .5 * (R5["main_bn"] + R5["lad"]))
    S = s.reindex(R5.index).ffill()
    kk = RK.kept(RK.fills())
    LL500, _ = SL.ladder_live(500, kk)
    base = (S5["split_live_lad"] - .5 * (LL500.reindex(S5.index).fillna(0) * S.reindex(S5.index))).dropna()
    smp_b = {"explore_2023H2_24": ("2023-07-01", "2024-12-31"), "confirm": ("2025-01-01", "2026-10-31")}
    for nm, (size, cap) in {"none": (0, None), **ARMS}.items():
        x = base if not size else base + .5 * daily(K_[nm].drop(columns="fid"), size, 500).reindex(base.index).fillna(0.0)
        out["b"][nm] = {sn: {**K.st(x.loc[lo:hi]), "p_kill_1y": V.p_kill(x.loc[lo:hi].to_numpy())[0]} for sn, (lo, hi) in smp_b.items()}
    print(json.dumps(out["b"]), flush=True)
    json.dump(out, open("research/is3/lcs.json", "w"), indent=1)


if __name__ == "__main__":
    main()
