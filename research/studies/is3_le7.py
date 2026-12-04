"""LE7 (insilico 12-04): the $1,000 split ($500 HL main + $500 main_bn + ladder sleeve, x main_scale x split_scale) with and without the LE4/LE5
single-name caps (group equity: cap x 2 for each half), live minimum rounding as SVT.legs500.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_le7   -> research/is3/le7.json"""
import json

import numpy as np
import pandas as pd

from kripto import data, paper as P
from kripto.research import small_minima
from research.studies import is3_spl as SP
from research.studies import is3_stk as K
from research.studies import is3_svt as V

E = 500
RISK = json.load(open("config/risk.json"))
SMP = {"explore_2023H2_24": ("2023-07-01", "2024-12-31"), "confirm": ("2025-01-01", "2026-10-31"), "all": ("2023-07-01", "2026-10-31")}


def live_rule(w, venue, caps):
    w = w.clip(-RISK["max_asset_weight"], RISK["max_asset_weight"])
    if caps:
        w = P.name_caps(w, RISK, venue, 2.0)
    g = w.abs().sum(axis=1)
    return w.mul((RISK["max_gross"] / g).where(g > RISK["max_gross"], 1.0), axis=0)


def main():
    ss = float(RISK["split_scale"])
    R = {}
    p = data.load_panel("hl", "1d")
    w = K.weights(p, {"blend_nested": 1.0}) * K.MS["main"] * ss
    for caps in (False, True):
        R[("hl", caps)] = K.run(p, live_rule(w, "hl", caps), 0.00045, max(10 / E, .01), pd.Series(10.0, p["close"].columns), E)[0]
    del p
    p = data.load_panel("bnall", "1d")
    w = K.weights(p, {"flow@bn": .5, "blend_nested@bn": .5}) * K.MS["main_bn"] * ss
    m = small_minima(p["close"].columns, "bnall")
    for caps in (False, True):
        R[("bn", caps)] = K.run(p, live_rule(w, "bn", caps), 0.0005, max(5 / E, .01), m, E)[0]
    del p
    R = pd.DataFrame(R)
    R.index = pd.to_datetime(R.index, utc=True).floor("D")
    lad = SP.ladder_at(E)[0].reindex(R.index).fillna(0.0)
    out = {}
    for caps in (False, True):
        hl, bn = R[("hl", caps)], R[("bn", caps)] + lad
        sp = (.5 * hl + .5 * bn).dropna()
        out["caps" if caps else "no_caps"] = {s: {"HL_half": K.st(hl.loc[lo:hi].dropna()), "BN_half": K.st(bn.loc[lo:hi].dropna()), "split": K.st(sp.loc[lo:hi]),
                                                  "p_kill_1y": V.p_kill(sp.loc[lo:hi].to_numpy())[0]} for s, (lo, hi) in SMP.items()}
        print("caps" if caps else "no_caps", json.dumps({s: {"split": v["split"], "HL_SR": v["HL_half"]["SR"], "BN_SR": v["BN_half"]["SR"], "p_kill": v["p_kill_1y"]}
                                                       for s, v in out["caps" if caps else "no_caps"].items()}), flush=True)
    json.dump(out, open("research/is3/le7.json", "w"), indent=1)


if __name__ == "__main__":
    main()
