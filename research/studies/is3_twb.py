"""TWB (insilico 12-01): BTC exposure of the $200 split twin's halves (SVB3 rules x s) vs the $500 halves.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_twb     # -> research/is3/twb.json"""
import json

import numpy as np
import pandas as pd

from kripto import data
from kripto.research import small_minima
from research.studies import is3_slt2p as S2
from research.studies import is3_e2risk as RK
from research.studies import is3_stk as K
from research.studies import is3_svt as V


def main():
    R5, _, _ = V.legs500()
    R5 = R5.dropna(subset=["main", "main_bn"]).fillna({"lad": 0.0})
    s = V.scale_series(.5 * R5["main"] + .5 * (R5["main_bn"] + R5["lad"]))
    R, SH = {}, {}
    btc = {}
    for venue, ds, mix, fee, mf in (("hl", "hl", {"blend_nested": 1.0}, 0.00045, lambda p: pd.Series(10.0, p["close"].columns)),
                                    ("bn", "bnall", {"flow@bn": .5, "blend_nested@bn": .5}, 0.0005, lambda p: small_minima(p["close"].columns, "bnall"))):
        p = data.load_panel(ds, "1d")
        w = K.weights(p, mix) * K.MS["main" if venue == "hl" else "main_bn"]
        w = w.mul(s.reindex(pd.to_datetime(w.index, utc=True).floor("D")).ffill().fillna(1.0).to_numpy(), axis=0)
        m = mf(p)
        for E in (100, 500):
            R[(venue, E)], _ = K.run(p, w, fee, max(m.min() / E, .01), m, E)
            wr = K.round_to_min(w, m / E)
            g = wr.abs().sum(axis=1).replace(0, np.nan)
            SH[(venue, E)] = (wr["BTC"].abs() / g) if "BTC" in wr else pd.Series(0.0, wr.index)
        btc[venue] = p["close"]["BTC"].pct_change()
        del p
    R, SH = pd.DataFrame(R), pd.DataFrame(SH)
    R.index = SH.index = pd.to_datetime(R.index, utc=True).floor("D")
    b = pd.concat(btc, axis=1); b.index = pd.to_datetime(b.index, utc=True).floor("D")
    lad, _ = S2.sleeve(S2.capped(RK.kept(S2.RK.fills()), 5))
    R[("bn", 100)] = R[("bn", 100)] + lad.reindex(R.index).fillna(0.0)
    out = {}
    for (v, E) in R.columns:
        o = {}
        for nm, (lo, hi) in {"explore_2023H2_24": ("2023-07-01", "2024-12-31"), "confirm": ("2025-01-01", "2026-10-31")}.items():
            r = R[(v, E)].loc[lo:hi].dropna(); x = b[v].reindex(r.index).fillna(0.0)
            beta = float(np.cov(r, x)[0, 1] / x.var())
            o[nm] = {"SR": K.st(r)["SR"], "btc_beta": round(beta, 2), "btc_corr": round(float(r.corr(x)), 2),
                     "btc_share_gross_median": round(float(SH[(v, E)].loc[lo:hi].median()), 2)}
        out[f"{v}_{E}"] = o
    print(json.dumps(out, indent=1))
    json.dump(out, open("research/is3/twb.json", "w"), indent=1)


if __name__ == "__main__":
    main()
