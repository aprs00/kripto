"""InSilico pass 3, SVB3 (12-01): the split's $200 twin at x s (causal, SVT): $100 HL + $100 BN, whole $200 BN, whole $200 HL.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_svb3     # -> research/is3/svb3.json
"""
import json

import numpy as np
import pandas as pd

from kripto import data
from kripto.research import small_minima
from research.studies import is3_spl as SP
from research.studies import is3_stk as K
from research.studies import is3_svt as V


def main():
    R5, _, _ = V.legs500()
    R5 = R5.dropna(subset=["main", "main_bn"]).fillna({"lad": 0.0})
    s = V.scale_series(.5 * R5["main"] + .5 * (R5["main_bn"] + R5["lad"]))
    R, G = {}, {}
    p = data.load_panel("hl", "1d")
    w = K.weights(p, {"blend_nested": 1.0}) * K.MS["main"]
    sw = s.reindex(pd.to_datetime(w.index, utc=True).floor("D")).ffill().fillna(1.0).to_numpy()
    w = w.mul(sw, axis=0)
    for E in (100, 200, 2000):
        R[("hl", E)], G[("hl", E)] = K.run(p, w, 0.00045, max(10 / E, .01), pd.Series(10.0, p["close"].columns), E)
    del p
    p = data.load_panel("bnall", "1d")
    w = K.weights(p, {"flow@bn": .5, "blend_nested@bn": .5}) * K.MS["main_bn"]
    sw = s.reindex(pd.to_datetime(w.index, utc=True).floor("D")).ffill().fillna(1.0).to_numpy()
    w = w.mul(sw, axis=0)
    m = small_minima(p["close"].columns, "bnall")
    for E in (100, 200, 2000):
        R[("bn", E)], G[("bn", E)] = K.run(p, w, 0.0005, max(5 / E, .01), m, E)
    del p
    R, G = pd.DataFrame(R), pd.DataFrame(G)
    R.index = G.index = pd.to_datetime(R.index, utc=True).floor("D")
    for E in (100, 200, 2000):
        R[("lad", E)] = SP.ladder_at(E)[0].reindex(R.index).fillna(0.0)
    R = R.loc["2023-07-01":"2026-10-31"].dropna(subset=[("hl", 100), ("bn", 100)]); G = G.reindex(R.index)
    opts = {"split_100_100": .5 * R[("hl", 100)] + .5 * (R[("bn", 100)] + R[("lad", 100)]),
            "bn_200": R[("bn", 200)] + R[("lad", 200)], "hl_200": R[("hl", 200)],
            "ref_split_2000_per_acct": .5 * R[("hl", 2000)] + .5 * (R[("bn", 2000)] + R[("lad", 2000)])}
    dep = {"split_100_100": (G[("hl", 100)] + G[("bn", 100)]) / (G[("hl", 2000)] + G[("bn", 2000)]),
           "bn_200": G[("bn", 200)] / G[("bn", 2000)], "hl_200": G[("hl", 200)] / G[("hl", 2000)]}
    rng = {"all": ("2023-07-01", "2026-10-31"), **K.SAMPLES}
    out = {k: {nm: K.st(v.loc[lo:hi]) for nm, (lo, hi) in rng.items()} for k, v in opts.items()}
    for k, d in dep.items():
        out[k]["deployed_2025_26_median"] = round(float(d.replace([np.inf], np.nan).loc["2025":].median()), 2)
    ref = out["ref_split_2000_per_acct"]["confirm"]["SR"]
    ok = {k: out[k] for k in dep if out[k]["confirm"]["SR"] >= .5 * ref}
    out["rule_c"] = {"ref_confirm_SR": ref, "eligible": list(ok), "choice": max(ok, key=lambda k: out[k]["deployed_2025_26_median"]) if ok else None}
    print(json.dumps(out, indent=1))
    json.dump(out, open("research/is3/svb3.json", "w"), indent=1)


if __name__ == "__main__":
    main()
