"""InSilico pass 3, S2HC b (12-28): small:main_bn replica with the live minimum = symbol minimum rounded UP to whole size steps at that day's close
(paper.effective_min, BNY) instead of MIN_NOTIONAL alone. Today's steps (no step history: stated). Deployed share = $200 gross / $1,000 gross.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_s2hc     # -> research/is3/s2hc_b.json
"""
import json
import math

import numpy as np
import pandas as pd

from kripto import backtest as bt, data
from kripto.research import small_minima
from kripto.venue_bn import symbol_filters
from research.studies import is3_stk as K


def round_to_min_tv(w: pd.DataFrame, minw: pd.DataFrame) -> pd.DataFrame:
    """SMX rule with a time-varying minimum weight: |w| >= min/2 -> at least min (sign kept), < min/2 -> 0."""
    m = minw.reindex_like(w).fillna(0.0)
    a = w.abs()
    out = w.where(a >= m, np.sign(w) * m)
    return out.where(a >= m / 2, 0.0).where(w.notna())


def eff_min(close: pd.DataFrame, filt: dict, mins: pd.Series) -> pd.DataFrame:
    step = pd.Series({c: float(filt.get(c, {}).get("step", 0.0)) for c in close.columns})
    unit = close * step                                  # $ per step
    n = np.ceil((mins / unit) - 1e-9).clip(lower=1)
    em = (n * unit).where(step > 0, mins, axis=1) if False else n * unit
    em = em.where(unit > 0)
    return em.fillna(pd.DataFrame(np.broadcast_to(mins.to_numpy(), close.shape), index=close.index, columns=close.columns))


def main():
    p = data.load_panel("bnall", "1d")
    w = K.weights(p, {"flow@bn": .5, "blend_nested@bn": .5}) * K.MS["main_bn"]
    mins = small_minima(p["close"].columns, "bnall")
    filt = symbol_filters(None, max_age_h=1e9)
    em = eff_min(p["close"], filt, mins)
    # known answer: BTC at 90,000, step .001, min 50 -> $90
    assert abs(eff_min(pd.DataFrame({"BTC": [90000.0]}), {"BTC": {"step": .001}}, pd.Series({"BTC": 50.0})).iloc[0, 0] - 90.0) < 1e-9
    out = {"steps_known": int(sum(c in filt for c in p["close"].columns)), "n_cols": int(p["close"].shape[1])}
    G = {}
    for E in (200, 1000):
        band = max(5 / E, .01)
        r_old, G[("old", E)] = K.run(p, w, 0.0005, band, mins, E)
        wt = round_to_min_tv(w, em / E)
        r = bt.run(wt, p["close"], p.get("funding"), bt.slippage_model(p["volume"], 1), band=band, fee=0.0005)
        G[("new", E)] = r.gross
        out[f"SR_{E}"] = {"old": round(float(r_old.loc["2025":].mean() / r_old.loc["2025":].std() * np.sqrt(365)), 2),
                         "new": round(float(r.returns.loc["2025":].mean() / r.returns.loc["2025":].std() * np.sqrt(365)), 2)}
    for k in ("old", "new"):
        s = (G[(k, 200)] / G[(k, 1000)].replace(0, np.nan)).loc["2025":].dropna()
        out[k] = {"p10": round(float(s.quantile(.1)), 2), "p50": round(float(s.median()), 2), "p90": round(float(s.quantile(.9)), 2),
                  "last60_median": round(float(s.iloc[-60:].median()), 2), "last_date": str(s.index[-1].date())}
    # median effective/notional ratio for the names main_bn holds at $200
    held = (w.loc["2025":].abs() > 0).mean().sort_values(ascending=False).index[:30]
    out["effmin_over_min_last_day_top30"] = {c: round(float(em[c].dropna().iloc[-1] / mins[c]), 2) for c in held if em[c].notna().any()}
    print(json.dumps(out, indent=1))
    json.dump(out, open("research/is3/s2hc_b.json", "w"), indent=1)


if __name__ == "__main__":
    main()
