"""LE3 (insilico 12-04): corrected E2d (LE2: -55.8 % observed mean of open fills, on the FULL book the rule allows) on the other ladder sleeves.
  a: $200 twin small mode (5-5.5 %/order, cap N new fills/min, max open 4 + N): standalone loss at the observed loss; twin SR / P(kill) for N 5/4/3 (SLT2P's arms).
  b: main sleeve size with cap 5 under LE2 c's 1.5x headroom rule; backtest at that size vs the old uncapped 2.9 %.
  c: main_bn's directional mix on 2025-10-10 next to the sleeve's mark-low that day.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_le3 a|b|c   -> research/is3/le3_<form>.json"""
import json
import sys

import pandas as pd

from research.studies import is3_e2risk as RK
from research.studies import is3_slt2p as S2
from research.studies import is3_stk as K
from research.studies import is3_svt as V

LOSS = 0.558          # LE2 a: worst mean 1-min mark low of all open fills (top-20, 2025-10-10 21:20)
SMP = {"explore": ("2021-01-01", "2024-12-31"), "confirm": ("2025-01-01", "2026-10-31")}


def form_a():
    from kripto.research import small_minima
    t = RK.fills()
    mins = small_minima(sorted(t.coin.unique()), "bnall")
    t = t[t.coin.map(lambda c: S2.SIZE * S2.E >= mins[c])].reset_index(drop=True)
    S = pd.read_parquet("data/is3/slt_series.parquet")
    base = S["twin_live_lad"]
    out = {}
    for n in (5, 4, 3):
        k = S2.capped(RK.kept(S2.capped(t, n)), n)
        lad, _ = S2.sleeve(k)
        mo = S2.max_open(k)
        tw = (base + .5 * lad.reindex(base.index).fillna(0.0)).dropna()
        out[f"N{n}"] = {"fills": len(k), "max_open_seen": mo, "max_open_rule": 4 + n,
                        "standalone_loss_at_5.5%": round((4 + n) * LOSS * 5.5, 1), "standalone_loss_at_5%": round((4 + n) * LOSS * 5.0, 1),
                        "group_loss_at_5.5%_of_200": round((4 + n) * LOSS * 5.5 * 100 / 200, 1),
                        **{nm: {"sleeve_ann%": round(float(lad.loc[lo:hi].mean() * 365 * 100), 2)} for nm, (lo, hi) in SMP.items()},
                        "twin": {nm: {**K.st(tw.loc[lo:hi]), "p_kill_1y": V.p_kill(tw.loc[lo:hi].to_numpy())[0]} for nm, (lo, hi) in
                                 {"explore_2023H2_24": ("2023-07-01", "2024-12-31"), "confirm": SMP["confirm"]}.items()}}
        print(f"N{n}", json.dumps(out[f"N{n}"]), flush=True)
    json.dump(out, open("research/is3/le3_a.json", "w"), indent=1)


def form_b():
    """Cap-5 top-20 sleeve: max size with 1.5x headroom at the observed loss on a full book (9 open), vs the old uncapped 2.9 % live."""
    from kripto import metrics as mx
    from research.studies import is3_lcs as LC
    from research.studies import is3_le2 as L2
    P, t20, _ = L2.universe()
    s_max = 0.25 / (9 * LOSS * 1.5)
    s_use = float(int(s_max * 1000) / 1000)            # round down to 0.1 %
    arms = {"old_live_u_2.9": (RK.kept(t20), .029), "cap5_2.9": (RK.kept(t20.groupby("time", sort=True, group_keys=False).head(5)), .029),
            f"cap5_{s_use * 100:.1f}": (RK.kept(t20.groupby("time", sort=True, group_keys=False).head(5)), s_use)}
    out = {"s_max_1.5x": round(s_max * 100, 2), "s_use%": round(s_use * 100, 1), "full_book_stress_at_s_use%": round(9 * LOSS * s_use * 100, 1)}
    for nm, (k, size) in arms.items():
        r = LC.daily(k, size)
        dd, _, _ = RK.account_path(k, P, size=size)
        out[nm] = {s: {"ann%": round(float(r.loc[lo:hi].mean() * 365 * 100), 2), "SR": round(mx.sharpe(r.loc[lo:hi], 365), 2),
                       "worst_day%": round(float(r.loc[lo:hi].min() * 100), 2), "mark_low_mdd%": round(float(dd.loc[lo:hi].min() * 100), 2)}
                   for s, (lo, hi) in SMP.items()}
        print(nm, json.dumps(out[nm]), flush=True)
    print(json.dumps({k: v for k, v in out.items() if not isinstance(v, dict)}))
    json.dump(out, open("research/is3/le3_b.json", "w"), indent=1)


def form_c():
    """main_bn's directional mix ($500 live rules, svt.legs500) around 2025-10-10 next to the capped sleeve's day P&L and intraday mark-low."""
    from research.studies import is3_le2 as L2
    R, _, _ = V.legs500()
    P, t20, _ = L2.universe()
    k = RK.kept(t20.groupby("time", sort=True, group_keys=False).head(5))
    dd, _, _ = RK.account_path(k, P, size=.029)
    win = slice("2025-10-08", "2025-10-13")
    lad_day = dd.loc["2025-10-10"]
    out = {"main_bn_daily%": {str(d.date()): round(float(v) * 100, 2) for d, v in R["main_bn"].loc[win].items()},
           "main_daily%": {str(d.date()): round(float(v) * 100, 2) for d, v in R["main"].loc[win].items()},
           "sleeve_cap5_2.9_mark_low_on_10_10%": round(float(lad_day.min()) * 100, 2), "at": str(lad_day.idxmin()),
           "main_bn_worst_days%": [round(float(x) * 100, 2) for x in R["main_bn"].nsmallest(5)],
           "main_bn_worst_dates": [str(d.date()) for d in R["main_bn"].nsmallest(5).index]}
    print(json.dumps(out, indent=1))
    json.dump(out, open("research/is3/le3_c.json", "w"), indent=1)


if __name__ == "__main__":
    {"a": form_a, "b": form_b, "c": form_c}[sys.argv[1]](*sys.argv[2:])
