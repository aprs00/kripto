"""LCON40 (insilico 12-28): LCON's concentration / age / venue cuts for the top-40 capped ladder (LE2 arm ladder40_top40_cap5 = LT40S's shape, flat .029)
vs the top-20 book (LFL sizes, as live). Descriptive, NOT registered. -> research/is3/lcon40.json
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_lcon40"""
import json
import numpy as np
import pandas as pd
from kripto import data
from research.studies import is3_e2risk as RK, is3_le2 as L2, lfl as LF, pld as PL
from research.studies.is3_lcon import SMP, sr, ctab


def tag(k, first, listed):
    k["bp"] = (k.h60 - (RK.COST + k.slip)) * 1e4
    k["net"] = k.bp / 1e4 * k.sz
    k["day"] = k.time.dt.floor("D")
    k["age"] = [(t - first[c]).days if c in first else np.nan for t, c in zip(k.time, k.coin)]
    k["old"] = k.age > 365
    k["on_hl"] = [(d, c) in listed for d, c in zip(k.day, k.coin)]
    k["tier"] = np.where(k.fid >= 10 ** 6, "21-40", "1-20")
    return k


def conc(e, lo, hi):
    bc = e.groupby("coin").net.sum().sort_values(ascending=False); tot = float(bc.sum()); yrs = (pd.Timestamp(hi) - pd.Timestamp(lo)).days / 365
    row = {"fills": int(len(e)), "ann%": round(float(tot / yrs * 100), 1), "SR": sr(e.groupby("day").net.sum()),
           "top_coins": {c: round(float(v / tot), 2) for c, v in bc.head(3).items()} if tot else {}}
    for j in (1, 3, 5):
        ex = e[~e.coin.isin(bc.index[:j])]
        row[f"ex_top{j}"] = {"SR": sr(ex.groupby("day").net.sum()), "ann%": round(float(ex.net.sum() / yrs * 100), 1)}
    return row


def main():
    P, t20, t_all = L2.universe()
    bn = data.load_panel("bnall", "1d")["close"]
    first = {c: pd.Timestamp(bn[c].first_valid_index()).tz_convert("UTC") for c in bn.columns if bn[c].first_valid_index() is not None}
    hl = data.load_hl_panel("1d")["close"]; hl.index = pd.to_datetime(hl.index, utc=True).floor("D")
    listed = {(d, data.hl_to_bn(c)) for c in hl.columns for d in hl.index[hl[c].notna()]}
    k20 = LF.kept_idx(t20); k20["sz"] = np.array(PL.SCHED)[k20.idx.to_numpy() - 1]; k20 = tag(k20, first, listed)
    k40 = L2.arms(t20, t_all)["ladder40_top40_cap5"].copy(); k40["sz"] = .029; k40 = tag(k40, first, listed)
    out = {"a": {}, "b": {}, "c": {}}
    per = {**SMP, **{str(y): (f"{y}-01-01", f"{y + 1}-01-01") for y in range(2021, 2027)}}
    for nm, (lo, hi) in per.items():
        e20, e40 = (x[(x.time >= lo) & (x.time < hi)] for x in (k20, k40))
        if len(e40):
            out["a"][nm] = {"top20_LFL": conc(e20, lo, hi), "top40_cap5_029": conc(e40, lo, hi), "top40_share_from_21_40": round(float(e40[e40.tier == "21-40"].net.sum() / e40.net.sum()), 2) if e40.net.sum() else None}
    for nm, (lo, hi) in SMP.items():
        e = k40[(k40.time >= lo) & (k40.time < hi)]
        out["b"][nm] = {f"{t}_{'old' if o else 'young'}": {"all": ctab(g), "hl_listed": ctab(g[g.on_hl]), "bn_only": ctab(g[~g.on_hl])} for (t, o), g in e.groupby(["tier", "old"])}
    for (t, o), g in k40.groupby(["tier", "old"]):
        sz = pd.Series(g.sz.to_numpy(), index=g.fid.to_numpy())
        dd = LF.path(g, P, sz)
        out["c"][f"{t}_{'old' if o else 'young'}"] = {"n": int(len(g)), "worst_fill_bp": round(float(g.bp.min()), 0), "p05_bp": round(float(g.bp.quantile(.05)), 0),
                                                       "worst_minute_acct%": round(float(dd.min() * 100), 2)}
    print(json.dumps(out, indent=1, default=str))
    json.dump(out, open("research/is3/lcon40.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
