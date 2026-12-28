"""InSilico pass 3, S2H a/c (12-01): the $200 homes under live rules with the ladder sleeve; live twin deployed share vs the replica's band.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_s2h     # -> research/is3/s2h_ac.json
  (run research.studies.is3_s2hc first: it writes the step x price band that small:main_bn is judged against, SMEF c)
"""
import json

import numpy as np
import pandas as pd

from kripto import paper as P
from research.studies import is3_spl as SP
from research.studies import is3_stk as K


def live_share(store, twin, sib, since="2026-11-28"):
    def g(b):
        df = pd.DataFrame(store.q("select ts, equity, gross from equity where book=? and ts>=? order by ts", b, since), columns=["ts", "eq", "gross"])
        df["ts"] = pd.to_datetime(df["ts"], utc=True, format="mixed")
        return (df.set_index("ts")["gross"] / df.set_index("ts")["eq"]).resample("1D").median()
    a, b = g(twin), g(sib)
    return (a / b.replace(0, np.nan)).dropna()


def main():
    R, G, info = SP.sized()
    R = R.loc["2023-07-01":"2026-10-31"].dropna(subset=[("main", 1000), ("main_bn", 1000)])
    G = G.reindex(R.index)
    for E in SP.SIZES:
        R[("lad", E)] = R[("lad", E)].fillna(0.0)
    out = {"info": info, "usd200": {}}
    homes = {"HL main": R[("main", 200)], "main_bn (no ladder)": R[("main_bn", 200)], "ladder alone": R[("lad", 200)], "main_bn+ladder": R[("main_bn", 200)] + R[("lad", 200)]}
    for nm, (lo, hi) in {"all": ("2023-07-01", "2026-10-31"), **K.SAMPLES}.items():
        out["usd200"][nm] = {k: K.st(v.loc[lo:hi]) for k, v in homes.items()}
    out["usd200_by_year_SR"] = {k: {int(y): round(float(x.mean() / x.std() * np.sqrt(365)), 2) for y, x in v.groupby(v.index.year)} for k, v in homes.items()}
    out["pair_200_from_stk"] = {s: json.load(open("research/is3/stk.json"))[f"usd200_{s}"]["main@pair"] for s in ("all", "confirm")}
    # c: replica deployed share ($200 gross / $1,000 gross, same weights) 2025-26 band vs live twins since SMXB 11-28
    s = P.Store()
    out["c"] = {}
    for b, twin in (("main", "small:main"), ("main_bn", "small:main_bn")):
        rep = (G[(b, 200)] / G[(b, 1000)].replace(0, np.nan)).loc["2025":].dropna()
        lv = live_share(s, twin, b)
        lo, hi = float(rep.quantile(.1)), float(rep.quantile(.9))
        out["c"][twin] = {"replica_p10": round(lo, 2), "replica_p50": round(float(rep.median()), 2), "replica_p90": round(hi, 2),
                          "live_days": len(lv), "live_median": round(float(lv.median()), 2) if len(lv) else None,
                          "live_by_day": {str(k.date()): round(float(v), 2) for k, v in lv.items()},
                          "inside_band": bool(len(lv) and lo <= float(lv.median()) <= hi)}
    # SMEF c (12-28): the band above uses MIN_NOTIONAL; live rounds to whole steps (paper.effective_min). The corrected main_bn band is
    # is3_s2hc's (step x price per bar); quote it next to the live twin, and judge the twin against IT.
    try:
        e = json.load(open("research/is3/s2hc_b.json"))["new"]
        lvm = out["c"]["small:main_bn"]["live_median"]
        out["c"]["small:main_bn"]["replica_effmin"] = {**e, "inside_band": bool(lvm is not None and e["p10"] <= lvm <= e["p90"])}
    except FileNotFoundError:
        pass
    print(json.dumps(out, indent=1))
    json.dump(out, open("research/is3/s2h_ac.json", "w"), indent=1)


if __name__ == "__main__":
    main()
