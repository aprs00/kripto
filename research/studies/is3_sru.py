"""SRU a (insilico 12-01): the split's $500 accounts under three minimum-order rules, x main_scale x split_scale (built config).
none = no minimum; roundup = SMX round_to_min (what is3_stk.run / SVT assumed); trunc = targets below the venue minimum -> 0 (what live split books do).
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_sru     # -> research/is3/sru.json"""
import json

import numpy as np
import pandas as pd

from kripto import backtest as bt, data
from kripto.research import round_to_min, small_minima
from research.studies import is3_stk as K

risk = json.load(open("config/risk.json"))
SS, E = risk["split_scale"], 500.0
SAMP = {"all": ("2023-07-01", "2026-10-31"), **K.SAMPLES}


def trunc(w, minw):
    rm = minw.reindex(w.columns).fillna(0.0).to_numpy()
    return w.where(w.isna() | (w.abs() >= rm), 0.0)


def variants(p, w, fee, mins):
    m = mins / E
    band = max(float(mins.min()) / E, .01)
    out = {}
    for nm, ww in (("none", w), ("roundup", round_to_min(w, m)), ("trunc", trunc(w, m))):
        r = bt.run(ww, p["close"], p.get("funding"), bt.slippage_model(p["volume"], 1), band=band, fee=fee)
        out[nm] = (r.returns, r.gross)
    return out


def st(r):
    r = r.dropna(); e = (1 + r).cumprod()
    return {"SR": round(float(r.mean() / r.std() * np.sqrt(365)), 2), "ann%": round(float(r.mean() * 365 * 100), 1),
            "vol": round(float(r.std() * np.sqrt(365)), 3), "mdd%": round(float((e / e.cummax() - 1).min() * 100), 1)}


def main():
    V = {}
    p = data.load_panel("hl", "1d")
    w = K.weights(p, {"blend_nested": 1.0}) * K.MS["main"] * SS
    V["hl"] = variants(p, w, 0.00045, pd.Series(10.0, p["close"].columns))
    del p
    p = data.load_panel("bnall", "1d")
    w = K.weights(p, {"flow@bn": .5, "blend_nested@bn": .5}) * K.MS["main_bn"] * SS
    V["bn"] = variants(p, w, 0.0005, small_minima(p["close"].columns, "bnall"))
    del p, w
    out = {"split_scale": SS}
    sp = {}
    for nm in ("none", "roundup", "trunc"):
        R = {v: V[v][nm][0] for v in ("hl", "bn")}
        for v in R:
            R[v].index = pd.to_datetime(R[v].index, utc=True).floor("D")
        sp[nm] = (.5 * R["hl"] + .5 * R["bn"].reindex(R["hl"].index), None)
    V["split"] = sp
    for v in ("hl", "bn", "split"):
        o = {}
        for nm in ("none", "roundup", "trunc"):
            r = V[v][nm][0]
            r.index = pd.to_datetime(r.index, utc=True).floor("D")
            o[nm] = {s: st(r.loc[lo:hi]) for s, (lo, hi) in SAMP.items()}
            if V[v][nm][1] is not None:
                g = V[v][nm][1]; g0 = V[v]["none"][1]
                g.index = g0.index = pd.to_datetime(g.index, utc=True).floor("D")
                o[nm]["deployed_med"] = round(float((g / g0.replace(0, np.nan)).loc["2023-07":].median()), 2)
            if nm != "none":
                r0 = V[v]["none"][0]
                o[nm]["corr_none"] = round(float(r.loc["2023-07":].corr(r0.loc["2023-07":])), 3)
        out[v] = o
        print(v, json.dumps(o), flush=True)
    json.dump(out, open("research/is3/sru.json", "w"), indent=1)


if __name__ == "__main__":
    main()
