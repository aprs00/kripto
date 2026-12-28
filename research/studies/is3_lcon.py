"""LCON (insilico 12-28): where the live ladder rule's (top-20, cap 5/min, slots 5, LFL form C sizes) net comes from: per coin, listing age at the fill,
HL-listed vs BN-only. Descriptive, NOT registered, no rule change. Net = (h60 - (7 bp + slip)) x size, on the account.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_lcon   -> research/is3/lcon.json"""
import json
import numpy as np
import pandas as pd
from kripto import data
from research.studies import is3_e2risk as RK, is3_le2 as L2, lfl as LF, pld as PL

SMP = {"explore": ("2023-07-01", "2025-01-01"), "confirm": ("2025-01-01", "2026-11-01")}


def sr(d):
    idx = pd.date_range(d.index.min().floor("D"), d.index.max().floor("D"), freq="D") if len(d) else []
    x = d.reindex(idx, fill_value=0.0) if len(d) else d
    return round(float(x.mean() / x.std() * np.sqrt(365)), 2) if len(x) > 30 and x.std() > 0 else None


def ctab(e):
    g = e.groupby("day").net
    dm = e.groupby("day").bp.mean()
    t = float(dm.mean() / (dm.std() / np.sqrt(len(dm)))) if len(dm) > 2 and dm.std() > 0 else None
    return {"n": int(len(e)), "days": int(e.day.nunique()), "mean_bp": round(float(e.bp.mean()), 1), "median_bp": round(float(e.bp.median()), 1),
            "day_t": round(t, 2) if t is not None else None, "sum_acct": round(float(e.net.sum()), 4), "worst_bp": round(float(e.bp.min()), 0) if len(e) else None}


def main():
    P, t20, _ = L2.universe()
    k = LF.kept_idx(t20)
    k["sz"] = np.array(PL.SCHED)[k.idx.to_numpy() - 1]
    k["bp"] = (k.h60 - (RK.COST + k.slip)) * 1e4
    k["net"] = k.bp / 1e4 * k.sz
    k["day"] = k.time.dt.floor("D")
    bn = data.load_panel("bnall", "1d")["close"]
    first = {c: pd.Timestamp(bn[c].first_valid_index()).tz_convert("UTC") if bn[c].first_valid_index() is not None else pd.NaT for c in bn.columns}
    k["age"] = [(t - first.get(c, pd.NaT)).days if pd.notna(first.get(c, pd.NaT)) else np.nan for t, c in zip(k.time, k.coin)]
    hl = data.load_hl_panel("1d")["close"]; hl.index = pd.to_datetime(hl.index, utc=True).floor("D")
    listed = {(d, data.hl_to_bn(c)) for c in hl.columns for d in hl.index[hl[c].notna()]}
    k["on_hl"] = [(d, c) in listed for d, c in zip(k.day, k.coin)]
    k["agebin"] = pd.cut(k.age, [-1, 30, 90, 365, 1e6], labels=["<30d", "30-90d", "90-365d", ">365d"])
    out = {"n_fills": int(len(k)), "age_unknown": int(k.age.isna().sum()), "a": {}, "b": {}, "c": {}}
    # a: concentration per sample and year
    per = {**SMP, **{str(y): (f"{y}-01-01", f"{y + 1}-01-01") for y in range(2021, 2027)}}
    for nm, (lo, hi) in per.items():
        e = k[(k.time >= lo) & (k.time < hi)]
        if not len(e):
            continue
        bc = e.groupby("coin").net.sum().sort_values(ascending=False)
        tot = float(bc.sum())
        d = e.groupby("day").net.sum()
        row = {"fills": int(len(e)), "coins": int(bc.size), "coins_net_pos": int((bc > 0).sum()), "sum_acct": round(tot, 4),
               "ann%": round(float(d.sum() / ((pd.Timestamp(hi) - pd.Timestamp(lo)).days / 365) * 100), 1), "SR": sr(d),
               "top_coins": {c: round(float(v / tot), 2) for c, v in bc.head(5).items()} if tot else {}}
        for j in (1, 3, 5):
            ex = e[~e.coin.isin(bc.index[:j])]
            dx = ex.groupby("day").net.sum()
            row[f"ex_top{j}"] = {"SR": sr(dx), "ann%": round(float(dx.sum() / ((pd.Timestamp(hi) - pd.Timestamp(lo)).days / 365) * 100), 1)}
        out["a"][nm] = row
    # b: age x venue
    for nm, (lo, hi) in {**SMP, "all": ("2021-01-01", "2026-11-01")}.items():
        e = k[(k.time >= lo) & (k.time < hi)]
        out["b"][nm] = {str(b): {"all": ctab(g), "hl_listed": ctab(g[g.on_hl]), "bn_only": ctab(g[~g.on_hl])} for b, g in e.groupby("agebin", observed=True)}
    # c: tails per bin (E2d-style worst minute mark on the account, LF.path per bin), live fills by bin
    for b, g in k.groupby("agebin", observed=True):
        sz = pd.Series(g.sz.to_numpy(), index=g.fid.to_numpy())
        dd = LF.path(g, P, sz)
        out["c"][str(b)] = {"worst_fill_bp": round(float(g.bp.min()), 0), "p05_bp": round(float(g.bp.quantile(.05)), 0),
                            "worst_minute_acct%": round(float(dd.min() * 100), 2), "share_of_fills": round(len(g) / len(k), 3)}
    print(json.dumps(out, indent=1, default=str))
    json.dump(out, open("research/is3/lcon.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
