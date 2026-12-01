"""SLT2P a/b (insilico 12-01): a ladder sleeve for the $100 twin BN account: 5 % per order ($5), skipped below the symbol minimum, at most N NEW fills
per minute (arrival order = row order within the minute in kept()), vs no sleeve; twin split ($100 + $100) restated with SLT's series.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_slt2p     # needs data/is3/slt_series.parquet -> research/is3/slt2p.json"""
import json

import pandas as pd

from kripto.research import small_minima
from research.studies import is3_e2risk as RK
from research.studies import is3_stk as K
from research.studies import is3_svt as V

E, SIZE = 100, 0.05


def capped(k, n):
    """kept() fills with at most n new fills per minute; the slot rule (< 5 open) applies to the capped set, so recompute kept on the capped arrivals."""
    if n is None:
        return k
    return k.groupby("time", sort=True, group_keys=False).head(n)


def sleeve(k):
    mins = small_minima(sorted(k.coin.unique()), "bnall")
    ok = k.coin.map(lambda c: SIZE * E >= mins[c])
    kk = k[ok]
    net = (kk.h60 - (RK.COST + kk.slip)) * SIZE
    idx = pd.date_range("2021-01-01", "2026-11-01", tz="UTC", inclusive="left")
    return net.groupby(kk.time.dt.floor("D")).sum().reindex(idx, fill_value=0.0), kk


def main():
    t = RK.fills()
    mins = small_minima(sorted(t.coin.unique()), "bnall")
    t = t[t.coin.map(lambda c: SIZE * E >= mins[c])].reset_index(drop=True)      # only tradable names arrive in the $100 account
    out = {"a": {}, "b": {}}
    S = pd.read_parquet("data/is3/slt_series.parquet")
    base = S["twin_live_lad"]                                                    # SLT: live rule = no ladder at $100
    smp = {"explore": ("2021-01-01", "2024-12-31"), "confirm": ("2025-01-01", "2026-10-31")}
    for n in (None, 5, 10):
        k = RK.kept(capped(t, n) if n else t)
        if n:
            k = capped(k, n)
        b = k.groupby("time").size()
        lad, kk = sleeve(k)
        key = f"N{n}" if n else "uncapped"
        open_max = max_open(k)
        out["a"][key] = {"fills": len(k), "batch_p99": float(b.quantile(.99)), "batch_max": int(b.max()), "max_open": open_max,
                         "worst_standalone_loss%": round(open_max * .5 * SIZE * 100, 1), "worst_group_loss%": round(open_max * .5 * SIZE * 50, 1),
                         **{nm: {"ann%": round(float(lad.loc[lo:hi].mean() * 365 * 100), 2), "worst_day%": round(float(lad.loc[lo:hi].min() * 100), 2)} for nm, (lo, hi) in smp.items()}}
        tw = (base + .5 * lad.reindex(base.index).fillna(0.0)).dropna()
        out["b"][key] = {nm: {**K.st(tw.loc[lo:hi]), "p_kill_1y": V.p_kill(tw.loc[lo:hi].to_numpy())[0]} for nm, (lo, hi) in
                         {"explore_2023H2_24": ("2023-07-01", "2024-12-31"), "confirm": smp["confirm"]}.items()}
    out["b"]["no_sleeve"] = {nm: {**K.st(base.loc[lo:hi].dropna()), "p_kill_1y": V.p_kill(base.loc[lo:hi].dropna().to_numpy())[0]} for nm, (lo, hi) in
                             {"explore_2023H2_24": ("2023-07-01", "2024-12-31"), "confirm": smp["confirm"]}.items()}
    print(json.dumps(out, indent=1))
    json.dump(out, open("research/is3/slt2p.json", "w"), indent=1)


def max_open(k):
    ev = pd.concat([pd.Series(1, k.time), pd.Series(-1, k.time + pd.Timedelta(minutes=RK.HOLD))]).groupby(level=0).sum().sort_index()
    return int(ev.cumsum().max())


if __name__ == "__main__":
    main()
