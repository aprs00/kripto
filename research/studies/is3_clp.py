"""InSilico pass 3, CLP a (12-01): main books with and without live's apply_risk (max_asset_weight, max_gross) on the daily weights.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_clp     # -> research/is3/clp_a.json
"""
import json

import numpy as np
import pandas as pd

from kripto import backtest as bt, data
from kripto.research import default_band
from research.studies import is3_stk as K

RISK = json.load(open("config/risk.json"))


def clip(w):
    c = w.clip(-RISK["max_asset_weight"], RISK["max_asset_weight"])
    g = c.abs().sum(axis=1)
    f = (RISK["max_gross"] / g).where(g > RISK["max_gross"], 1.0)
    return c.mul(f, axis=0).where(w.notna())


def beta(r, b):
    x = pd.concat([r, b], axis=1).dropna()
    return round(float(np.cov(x.iloc[:, 0], x.iloc[:, 1])[0, 1] / x.iloc[:, 1].var()), 3)


def main():
    out, R = {}, {}
    for book, ds, ents, sc, fee in (("main", "hl", {"blend_nested": 1.0}, K.MS["main"], 0.00045),
                                    ("main_bn", "bnall", {"flow@bn": .5, "blend_nested@bn": .5}, K.MS["main_bn"], 0.0005)):
        p = data.load_panel(ds, "1d")
        w = K.weights(p, ents) * sc
        btc = p["close"]["BTC"].pct_change()
        btc.index = pd.to_datetime(btc.index, utc=True).floor("D")
        a = w.loc["2023-07":].abs()
        m = a.max(axis=1)
        out[book] = {"share_days_any_clip": round(float((m > RISK["max_asset_weight"]).mean()), 3), "clipped_assets": a.gt(RISK["max_asset_weight"]).sum().loc[lambda s: s > 0].nlargest(5).to_dict(),
                     "share_days_gross_gt_max": round(float((a.sum(axis=1) > RISK["max_gross"]).mean()), 3)}
        for nm, ww in (("raw", w), ("clipped", clip(w))):
            r = bt.run(ww, p["close"], p.get("funding"), bt.slippage_model(p["volume"], 1), band=default_band(), fee=fee).returns
            r.index = pd.to_datetime(r.index, utc=True).floor("D")
            R[(book, nm)] = r
            out[book][nm] = {s: {**K.st(r.loc[lo:hi]), "beta_btc": beta(r.loc[lo:hi], btc.loc[lo:hi])} for s, (lo, hi) in {"all": ("2023-07-01", "2026-10-31"), **K.SAMPLES}.items()}
        del p
    for nm in ("raw", "clipped"):
        s = .5 * R[("main", nm)] + .5 * R[("main_bn", nm)]
        s = s.dropna()
        out.setdefault("split_no_ladder", {})[nm] = {x: K.st(s.loc[lo:hi]) for x, (lo, hi) in {"all": ("2023-07-01", "2026-10-31"), **K.SAMPLES}.items()}
    print(json.dumps(out, indent=1))
    json.dump(out, open("research/is3/clp_a.json", "w"), indent=1)


if __name__ == "__main__":
    main()
