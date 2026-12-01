"""InSilico pass 3, HLT (12-01): HL main (blend_nested live config x main_scale) decomposed into its legs; state view of its 30-d P&L.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_hlt     # -> research/is3/hlt.json
"""
import json

import numpy as np
import pandas as pd

from kripto import backtest as bt, data
from kripto.strategies import REGISTRY, _ffill_targets, partial_path, breadth_scale, bars_per_day, SLOW_LEGS
from kripto.research import default_band
from research.studies import is3_stk as K

import inspect


def legs(p):
    c = K.cfg["blend_nested"]
    prm = c["params"]
    comps, lam = prm["components"], prm.get("slow_lam")
    bpd = bars_per_day(p["close"].index)
    W, tot = {}, 0.0
    for name, q in comps.items():
        tv = q.get("target_vol", inspect.signature(REGISTRY[name]).parameters["target_vol"].default)
        wi = _ffill_targets(REGISTRY[name](p, **q)) * (0.20 / tv)
        wi = breadth_scale(wi.reindex(columns=p["close"].columns, fill_value=0.0), None)
        if lam is not None and name in SLOW_LEGS:
            wi = partial_path(wi, lam, bpd)
        W[name] = wi / len(comps)
        tot = tot + W[name]
    final = _ffill_targets(REGISTRY["blend"](p, **prm)).reindex(columns=p["close"].columns).fillna(0.0)
    k = (final.abs().sum(axis=1) / tot.abs().sum(axis=1).replace(0, np.nan)).fillna(0.0)
    return {n: w.mul(k, axis=0) * K.MS["main"] for n, w in W.items()}, final * K.MS["main"]


def sr(x):
    return round(float(x.mean() / x.std() * np.sqrt(365)), 2) if x.std() > 0 else None


def main():
    p = data.load_panel("hl", "1d")
    L, final = legs(p)
    slip = bt.slippage_model(p["volume"], 1)
    run = lambda w: bt.run(w, p["close"], p.get("funding"), slip, band=default_band(), fee=0.00045).returns
    R = pd.DataFrame({n: run(w) for n, w in L.items()})
    R["book"] = run(final)
    R["sum_legs"] = R[list(L)].sum(axis=1)
    R.index = pd.to_datetime(R.index, utc=True).floor("D")
    R = R.loc["2023-07-01":"2026-10-31"]
    out = {"check_corr_book_vs_sum_legs": round(float(R.book.corr(R.sum_legs)), 3), "ann_book%": round(float(R.book.mean() * 365 * 100), 1),
           "ann_sum_legs%": round(float(R.sum_legs.mean() * 365 * 100), 1)}
    out["by_year"] = {int(y): {c: {"ann%": round(float(g[c].mean() * 365 * 100), 1), "SR": sr(g[c])} for c in [*L, "book"]} for y, g in R.groupby(R.index.year)}
    for s, (lo, hi) in K.SAMPLES.items():
        g = R.loc[lo:hi]
        out[s] = {c: {"ann%": round(float(g[c].mean() * 365 * 100), 1), "SR": sr(g[c])} for c in [*L, "book"]}
    w20 = R.book.nsmallest(20).index
    out["worst20_book"] = {c: round(float(R.loc[w20, c].sum() * 100), 2) for c in [*L, "book"]}
    # gross share per leg
    G = pd.DataFrame({n: w.abs().sum(axis=1) for n, w in L.items()}); G.index = pd.to_datetime(G.index, utc=True).floor("D")
    out["gross_share"] = {s: (G.loc[lo:hi].mean() / G.loc[lo:hi].mean().sum()).round(2).to_dict() for s, (lo, hi) in K.SAMPLES.items()}
    # b: state view
    c = p["close"]; c.index = pd.to_datetime(c.index, utc=True).floor("D")
    btc30 = c["BTC"].pct_change(30)
    breadth = (c > c.rolling(30, min_periods=20).mean()).where(c.notna()).mean(axis=1)
    first = c.apply(lambda s: s.first_valid_index())
    lst = pd.Series(1, index=pd.DatetimeIndex(first.dropna().values)).groupby(level=0).sum().reindex(c.index, fill_value=0).rolling(30).sum()
    fwd = R.book[::-1].rolling(30).sum()[::-1].shift(-1)   # next 30 d book P&L after the state day
    S = pd.DataFrame({"btc30": btc30, "breadth": breadth, "listings30": lst}).reindex(R.index)
    out["state"] = {}
    for col in S:
        row = {}
        for s, (lo, hi) in K.SAMPLES.items():
            x, y = S[col].loc[lo:hi], fwd.loc[lo:hi]
            d = pd.concat([x, y], axis=1).dropna()
            if len(d) < 60:
                continue
            q = pd.qcut(d.iloc[:, 0].rank(method="first"), 3, labels=False)
            row[s] = {"spearman": round(float(d.iloc[:, 0].corr(d.iloc[:, 1], method="spearman")), 2),
                      "tercile_next30_%": [round(float(d.iloc[:, 1][q == t].mean() * 100), 2) for t in range(int(q.max()) + 1)]}
        out["state"][col] = row
    print(json.dumps(out, indent=1))
    json.dump(out, open("research/is3/hlt.json", "w"), indent=1)




def run_c():
    """c (report only): listing_short's share of the split's (HL main + main_bn+ladder, $1,000 band) worst-20-day loss and of its variance."""
    p = data.load_panel("hl", "1d")
    L, final = legs(p)
    slip = bt.slippage_model(p["volume"], 1)
    run = lambda w: bt.run(w, p["close"], p.get("funding"), slip, band=default_band(), fee=0.00045).returns
    H = pd.DataFrame({n: run(w) for n, w in L.items()})
    H.index = pd.to_datetime(H.index, utc=True).floor("D")
    del p
    R, _ = K.legs()
    R = R.loc["2023-07-01":"2026-10-31"]
    bn = (R["main_bn"] + R["lad"].fillna(0.0)).dropna()
    D = pd.concat([.5 * H.reindex(bn.index), (.5 * bn).rename("main_bn+lad")], axis=1).dropna()
    split = D.sum(axis=1)
    w20 = split.nsmallest(20).index
    cov = D.cov().mul(1).sum(axis=1) / split.var()
    out = {"split_worst20_share": (D.loc[w20].sum() / split.loc[w20].sum()).round(2).to_dict(), "variance_share": cov.round(2).to_dict(),
           "risk_budget_equal": "each HL leg 1/6, main_bn+ladder 1/2"}
    print(json.dumps(out, indent=1))
    json.dump(out, open("research/is3/hlt_c.json", "w"), indent=1)


if __name__ == "__main__":
    import sys
    run_c() if sys.argv[1:] == ["c"] else main()
