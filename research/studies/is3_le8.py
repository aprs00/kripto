"""LE8 (insilico 12-04): HL main (blend of listing_short, lowvol, tsmom; slow_lam .33) at $1,000 live rules with the LE4 caps: with vs without
listing_short; listing_short alone capped vs uncapped. Descriptive: a composition change is a research-session WF.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_le8   -> research/is3/le8.json"""
import json

import numpy as np
import pandas as pd

from kripto import data, paper as P
from kripto.strategies import REGISTRY
from research.studies import is3_stk as K

RISK = json.load(open("config/risk.json"))
CFG = json.load(open("config/strategies.json"))
SMP = {"explore_2023H2_24": ("2023-07-01", "2024-12-31"), "confirm": ("2025-01-01", "2026-10-31")}


def rule(w, caps):
    w = w.clip(-RISK["max_asset_weight"], RISK["max_asset_weight"])
    if caps:
        w = P.name_caps(w, RISK, "hl")
    g = w.abs().sum(axis=1)
    return w.mul((RISK["max_gross"] / g).where(g > RISK["max_gross"], 1.0), axis=0)


def run(p, w, caps):
    r = K.run(p, rule(w, caps), 0.00045, .01, pd.Series(10.0, p["close"].columns), 1000)[0]
    r.index = pd.to_datetime(r.index, utc=True).floor("D")
    return r


def main():
    p = data.load_panel("hl", "1d")
    prm = CFG["blend_nested"]["params"]
    ms = RISK["main_scale"]["main"]
    arms = {"with_ls": dict(prm), "without_ls": {**prm, "components": {k: v for k, v in prm["components"].items() if k != "listing_short"}}}
    R = {}
    for nm, kw in arms.items():
        w = K._ffill_targets(REGISTRY["blend"](p, **kw)) if hasattr(K, "_ffill_targets") else REGISTRY["blend"](p, **kw)
        R[nm] = run(p, w.reindex(columns=p["close"].columns).fillna(0.0) * ms, True)
    ls = REGISTRY["listing_short"](p, **CFG["listing_short"]["params"]).reindex(columns=p["close"].columns).fillna(0.0)
    R["ls_alone_uncapped"] = run(p, ls, False)
    R["ls_alone_capped"] = run(p, ls, True)
    R["lowvol_tsmom_ls_corr"] = None
    out = {}
    for nm, r in R.items():
        if r is None:
            continue
        out[nm] = {s: K.st(r.loc[lo:hi].dropna()) for s, (lo, hi) in SMP.items()}
        print(nm, json.dumps({s: {k: v[k] for k in ("SR", "ann%", "mdd%")} for s, v in out[nm].items()}), flush=True)
    d = pd.concat([R["with_ls"], R["without_ls"]], axis=1).dropna()
    out["corr_with_without"] = round(float(d.corr().iloc[0, 1]), 3)
    out["rule_c"] = {"without_beats_with_both": bool(all(out["without_ls"][s]["SR"] >= out["with_ls"][s]["SR"] for s in SMP))}
    print(out["corr_with_without"], out["rule_c"])
    json.dump(out, open("research/is3/le8.json", "w"), indent=1)


if __name__ == "__main__":
    main()
