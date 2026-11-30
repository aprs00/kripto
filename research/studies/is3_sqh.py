"""SQH (insilico 2026-11-30): the SQT drift trim (is3_sqt.run_trim, K=2 frozen) on HL listing_short and on the HL main book (blend listing_short + lowvol + tsmom,
slow_lam .33), hl 1d 4.5 bp. Intraday paths: Binance 1h klines of the same coin (HL 1h history starts 2026-04); coverage = share of held short coin-bars with a path.
Halves 2023-24 / 2025-26-10, years, 50 random equal-size bar-level trims (is3_sqt.placebo). Form c: K 1.5 / 3 and bnall listing_short (2020-23 / 2024-26-10).
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_sqh a|b|c -> research/is3/sqh_<form>.json"""
import json
import sys

import numpy as np

from kripto import backtest as bt, data
from kripto.research import default_band
from kripto.strategies import REGISTRY
from research.studies import is3_sqt as S

LS = {"skip_days": 1, "hold_days": 60, "min_dv": 1000000}
MAIN = {"components": {"listing_short": {}, "lowvol": {}, "tsmom": {}}, "slow_lam": 0.33}


def go(ds, fee, fn, prm, Ks, halves, with_placebo, rng):
    S.SAMPLES = halves
    S.FEE = fee
    p = data.load_panel(ds, "1d")
    c = p["close"]
    fund = p["funding"].reindex(index=c.index, columns=c.columns).fillna(0.0)
    W = REGISTRY[fn](p, **prm)
    o = S.study(p, c, fund, W, Ks, rng, False)
    held = bt.run(W.reindex(index=c.index, columns=c.columns), c, p["funding"], bt.slippage_model(p["volume"], 1), band=default_band(), fee=fee).weights
    o["short_coin_bars"] = int((held.drop(columns="BTC", errors="ignore") < 0).sum().sum())
    o["coverage"] = round(o["short_coin_bars_with_path"] / max(1, o["short_coin_bars"]), 3)
    if with_placebo:
        cost = bt.slippage_model(p["volume"], 1)
        res = bt.run(W.reindex(index=c.index, columns=c.columns), c, p["funding"], cost, band=default_band(), fee=fee)
        paths = S.paths_for(res, c)
        _, log = S.run_trim(W.reindex(index=c.index, columns=c.columns), c, p["funding"], cost, default_band(), fee, paths, 2.0)
        fv = fund.to_numpy()
        pool = [(t, j, pth, float(fv[t, j])) for (t, j), pth in paths.items()]
        for s, (srs, w4s) in S.placebo(res.returns, log, pool, rng, c).items():
            e = o["K2"][s]
            e["placebo"] = {"sr_median": round(float(np.median(srs)), 3), "p_sr_ge_trim": round(float((srs >= e["trim"]["sr"]).mean()), 3),
                            "worst4d_median": round(float(np.median(w4s)), 4), "p_worst4d_ge_trim": round(float((w4s >= e["trim"]["worst4d"]).mean()), 3)}
    if "K2" in o:
        o["pass"] = all(o["K2"][s]["d_sr"] >= -0.05 and o["K2"][s]["d_worst4d_pp"] >= 2.0 for s in halves)
    return o


def main(form):
    rng = np.random.default_rng(0)
    H = {"2023-24": ("2023-01-01", "2025-01-01"), "2025-26": ("2025-01-01", "2026-11-01")}
    out = {}
    if form == "a":
        out["hl:listing_short"] = go("hl", 0.00045, "listing_short", LS, (2.0,), H, True, rng)
    elif form == "b":
        out["hl:main"] = go("hl", 0.00045, "blend", MAIN, (2.0,), H, True, rng)
    else:
        out["hl:listing_short_dose"] = go("hl", 0.00045, "listing_short", LS, (1.5, 3.0), H, False, rng)
        out["bnall:listing_short"] = go("bnall", 0.0005, "listing_short", LS, (2.0,), {"2020-23": ("2020-01-01", "2024-01-01"), "2024-26": ("2024-01-01", "2026-11-01")}, False, rng)
    for k, o in out.items():
        for K in [x for x in o if x.startswith("K")]:
            for s, e in o[K].items():
                print(k, K, s, e["n_trims"], "SR", e["base"]["sr"], "->", e["trim"]["sr"], "w4", e["base"]["worst4d"], "->", e["trim"]["worst4d"], e.get("placebo"), e["trim"]["by_year"])
        print(k, "coverage", o["coverage"], "pass", o.get("pass"))
    json.dump(out, open(f"research/is3/sqh_{form}.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    main(sys.argv[1])
