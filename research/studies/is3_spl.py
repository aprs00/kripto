"""InSilico pass 3, SPL a (12-01): the $1,000 split (HL main $500 + main_bn $500) on the live ledger vs each book; backtest 21-day corr band for context.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_spl a     # -> research/is3/spl_a.json
"""
import json
import sys

import numpy as np
import pandas as pd

from kripto import paper as P


def eqd(s, b):
    df = pd.DataFrame(s.q("select ts, equity from equity where book=? order by ts", b), columns=["ts", "eq"])
    df["ts"] = pd.to_datetime(df["ts"], utc=True, format="mixed")
    return df.set_index("ts")["eq"].resample("1D").first()


def st(r):
    e = (1 + r).cumprod()
    return {"n": len(r), "tot%": round(float(e.iloc[-1] - 1) * 100, 2), "SR": round(float(r.mean() / r.std() * 365 ** .5), 2),
            "vol": round(float(r.std() * 365 ** .5), 3), "mdd%": round(float((e / e.cummax() - 1).min() * 100), 1)}


def run_a():
    s = P.Store()
    D = pd.DataFrame({b: eqd(s, b) for b in ("main", "main_bn", "small:main", "small:main_bn")}).dropna().loc["2026-11-11":]
    R = D.pct_change().dropna()
    split = (.5 * D["main"] + .5 * D["main_bn"]).pct_change().dropna()          # $500 each, no rebalancing between accounts
    ssplit = (.5 * D["small:main"] + .5 * D["small:main_bn"]).pct_change().dropna()
    out = {"days": [str(D.index[0].date()), str(D.index[-1].date())], "usd1000": {"main": st(R["main"]), "main_bn": st(R["main_bn"]), "split": st(split)},
           "usd200": {"main": st(R["small:main"]), "main_bn": st(R["small:main_bn"]), "split": st(ssplit)},
           "corr_live": round(float(R["main"].corr(R["main_bn"])), 2), "corr_live_small": round(float(R["small:main"].corr(R["small:main_bn"])), 2),
           "SR_se_on_n_days": round(float((365 / len(R)) ** .5), 2)}
    from research.studies import is3_stk as K
    L, _ = K.legs()
    L = L.loc["2023-07-01":].dropna(subset=["main", "main_bn"])
    c = L["main"].rolling(len(R)).corr(L["main_bn"]).dropna()
    out["backtest_rolling_corr_same_n"] = {"p10": round(float(c.quantile(.1)), 2), "p50": round(float(c.median()), 2), "p90": round(float(c.quantile(.9)), 2),
                                           "share_above_live": round(float((c >= out["corr_live"]).mean()), 3)}
    tail = L.loc["2026-11-11":, ["main", "main_bn"]]
    if len(tail):
        out["replica_same_days"] = {"days": len(tail), "main": st(tail["main"]), "main_bn": st(tail["main_bn"]), "split": st(.5 * tail["main"] + .5 * tail["main_bn"]),
                                    "corr": round(float(tail["main"].corr(tail["main_bn"])), 2)}
    print(json.dumps(out, indent=1))
    json.dump(out, open("research/is3/spl_a.json", "w"), indent=1)


SIZES = (200, 300, 500, 1000, 2000)


def ladder_at(E, k=None):
    """Ladder sleeve daily returns on an account of $E: 2.9 % per order, SMX rule per coin (>= half the symbol minimum -> the minimum, below -> dropped)."""
    from kripto.research import small_minima
    from research.studies import is3_e2risk as RK
    k = RK.kept(RK.fills()) if k is None else k
    mins = small_minima(sorted(k.coin.unique()), "bnall")
    want = 0.029 * E
    size = k.coin.map(lambda c: 0.029 if want >= mins[c] else (mins[c] / E if want >= mins[c] / 2 else 0.0))
    net = (k.h60 - (RK.COST + k.slip)) * size
    idx = pd.date_range("2021-01-01", "2026-11-01", tz="UTC", inclusive="left")
    return net.groupby(k.time.dt.floor("D")).sum().reindex(idx, fill_value=0.0), float((size > 0).mean())


def sized():
    """HL main and main_bn(+ladder) at every account size in SIZES under the live rules: band max(venue min, .01 x equity) / equity, SMX round-up."""
    from kripto import data
    from kripto.research import small_minima
    from research.studies import is3_stk as K
    from research.studies import is3_e2risk as RK
    R, G, info = {}, {}, {}
    p = data.load_panel("hl", "1d")
    w = K.weights(p, {"blend_nested": 1.0}) * K.MS["main"]
    m = pd.Series(10.0, p["close"].columns)
    for E in SIZES:
        R[("main", E)], G[("main", E)] = K.run(p, w, 0.00045, max(10 / E, .01), m, E)
    del p
    p = data.load_panel("bnall", "1d")
    w = K.weights(p, {"flow@bn": .5, "blend_nested@bn": .5}) * K.MS["main_bn"]
    m = small_minima(p["close"].columns, "bnall")
    for E in SIZES:
        R[("main_bn", E)], G[("main_bn", E)] = K.run(p, w, 0.0005, max(5 / E, .01), m, E)
    del p
    kk = RK.kept(RK.fills())
    for E in SIZES:
        lad, share = ladder_at(E, kk)
        R[("lad", E)] = lad
        info[f"ladder_fill_share_{E}"] = round(share, 3)
    R = pd.DataFrame(R); G = pd.DataFrame(G)
    R.index = pd.to_datetime(R.index, utc=True).floor("D"); G.index = pd.to_datetime(G.index, utc=True).floor("D")
    return R, G, info


def run_b():
    from research.studies import is3_stk as K
    R, G, info = sized()
    R = R.loc["2023-07-01":"2026-10-31"].dropna(subset=[("main", 1000), ("main_bn", 1000)])
    for E in SIZES:
        R[("lad", E)] = R[("lad", E)].fillna(0.0)
    G = G.reindex(R.index)
    out = {"info": info, "by_size": {}}
    for E in SIZES:
        hl, bn = R[("main", E)], R[("main_bn", E)] + R[("lad", E)]
        row = {}
        for nm, (lo, hi) in {"all": ("2023-07-01", "2026-10-31"), **K.SAMPLES}.items():
            row[nm] = {"HL main": K.st(hl.loc[lo:hi]), "main_bn+lad": K.st(bn.loc[lo:hi]), "split": K.st((.5 * hl + .5 * bn).loc[lo:hi])}
        row["deployed_vs_2000_2025_26"] = {b: round(float((G[(b, E)] / G[(b, 2000)].replace(0, np.nan)).loc["2025":].median()), 2) for b in ("main", "main_bn")}
        out["by_size"][E] = row
    # SPL b rule: split with each account at $500 (the $1,000 split)
    s500 = out["by_size"][500]["confirm"]["split"]["SR"]
    out["verdict_b"] = {"split_500_confirm_SR": s500, "HL_main_1000_confirm_SR_STK": 2.21, "pass": bool(s500 > 2.21)}
    print(json.dumps(out, indent=1))
    json.dump(out, open("research/is3/spl_b.json", "w"), indent=1)


if __name__ == "__main__":
    {"a": run_a, "b": run_b}[sys.argv[1]]()
