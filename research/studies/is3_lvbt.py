"""LVBT (insilico 2026-11-30): HL lowvol's beta leak. hl 1d, 4.5 bp, registered lowvol (default params), years 2023-26.
a: per side (long alts / short alts / BTC leg): realised beta of the side's daily P&L to BTC vs its ex-ante beta (sum w x beta_60d), and up/down-day betas.
b: hedge variants via a patched strategies.beta_to inside lowvol only: raw 60 d, 120 d, shrunk .5b+.5, ones (dollar + BTC): realised beta, SR, SR ex-beta per year.
c: HL main (blend listing_short + lowvol + tsmom, slow_lam .33) with the best b variant inside lowvol, if one zeroes realised beta in both halves.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_lvbt -> research/is3/lvbt_abc.json"""
import functools
import json

import numpy as np

from kripto import backtest as bt, data, strategies as ST
from kripto.research import default_band
from kripto.strategies import REGISTRY

RAW = ST.beta_to
VARIANTS = {"raw60": RAW, "b120": lambda panel, ref="BTC", days=60: RAW(panel, ref, 120),
            "shrink": lambda panel, ref="BTC", days=60: RAW(panel, ref, days) * 0.5 + 0.5,
            "ones": lambda panel, ref="BTC", days=60: RAW(panel, ref, days) * 0.0 + 1.0}
YEARS = range(2023, 2027)
HALVES = {"2023-24": ("2023-01-01", "2025-01-01"), "2025-26": ("2025-01-01", "2026-12-01")}
LV = REGISTRY["lowvol"]


def with_beta(f, v):
    @functools.wraps(f)
    def g(panel, **kw):
        ST.beta_to = VARIANTS[v]
        try:
            return f(panel, **kw)
        finally:
            ST.beta_to = RAW
    return g


def reg(x, b):
    return float(np.cov(x, b)[0, 1] / b.var()) if b.var() > 0 else np.nan


def stats(r, btc, periods):
    o = {}
    for k, (lo, hi) in periods.items():
        m = (r.index >= lo) & (r.index < hi)
        x, b = r[m], btc[m]
        if x.std() == 0:
            continue
        bb = reg(x, b)
        xr = x - bb * b
        o[k] = {"sr": round(float(x.mean() / x.std() * np.sqrt(365)), 2), "beta": round(bb, 3), "sr_ex_beta": round(float(xr.mean() / xr.std() * np.sqrt(365)), 2)}
    return o


def main():
    p = data.load_panel("hl", "1d")
    c = p["close"]
    btc = (c["BTC"] / c["BTC"].shift(1) - 1).fillna(0.0)
    cost = bt.slippage_model(p["volume"], 1)
    run = lambda W: bt.run(W.reindex(index=c.index, columns=c.columns), c, p["funding"], cost, band=default_band(), fee=0.00045)
    yrs = {str(y): (f"{y}-01-01", f"{y + 1}-01-01") for y in YEARS}
    out = {}
    # a
    res = run(LV(p))
    beta = RAW(p)
    h = res.weights.reindex(columns=c.columns, fill_value=0.0).fillna(0.0)
    ret = (c / c.shift(1) - 1).fillna(0.0)
    alts = [x for x in c.columns if x != "BTC"]
    sides = {"long_alts": h[alts].clip(lower=0), "short_alts": h[alts].clip(upper=0), "btc": h[["BTC"]]}
    a = {}
    for s, w in sides.items():
        pnl = (w * ret[w.columns]).sum(axis=1)
        ea = (w * beta[w.columns].fillna(1.0)).sum(axis=1)
        e = {}
        for y, (lo, hi) in yrs.items():
            m = (c.index >= lo) & (c.index < hi)
            x, b = pnl[m], btc[m]
            up, dn = b > 0, b < 0
            e[y] = {"realised": round(reg(x, b), 3), "exante": round(float(ea[m].mean()), 3),
                    "up_beta": round(reg(x[up], b[up]), 3), "down_beta": round(reg(x[dn], b[dn]), 3)}
        a[s] = e
    out["a"] = a
    # b
    bres = {}
    for v in VARIANTS:
        r = run(with_beta(LV, v)(p)).returns
        bres[v] = {**stats(r, btc, yrs), **{"half " + k: s for k, s in stats(r, btc, HALVES).items()}}
    out["b"] = bres
    best = [v for v in ("b120", "shrink", "ones") if all(abs(bres[v]["half " + k]["beta"]) < 0.03 for k in HALVES)]
    out["c_variant"] = best[0] if best else None
    # c: always report the raw HL main and, if a variant qualifies, the variant
    comps = {"listing_short": {}, "lowvol": {}, "tsmom": {}}
    cres = {}
    for v in (["raw60"] + best[:1]):
        REGISTRY["lowvol"] = with_beta(LV, v)
        ST._COMP_CACHE.clear()
        r = run(REGISTRY["blend"](p, components=comps, slow_lam=0.33)).returns
        REGISTRY["lowvol"] = LV
        cres[v] = {**stats(r, btc, yrs), **{"half " + k: s for k, s in stats(r, btc, HALVES).items()}}
    out["c"] = cres
    print(json.dumps(out, indent=0)[:6000])
    json.dump(out, open("research/is3/lvbt_abc.json", "w"), indent=1)


if __name__ == "__main__":
    main()
