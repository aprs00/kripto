"""InSilico pass 3, LTX b (12-01): the two gaps LTX a found, quantified on the main books.
(1) Binance symbol minimum above the band (BTC $50, ETH $20 at $1,000): a target change smaller than the minimum is not traded live (closing always is).
(2) live clips AFTER main_scale; research (CLP) clips the unscaled entry.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_ltx     # -> research/is3/ltx_b.json
"""
import json

import numpy as np
import pandas as pd

from kripto import backtest as bt, data
from kripto.research import default_band, small_minima, live_clip
from research.studies import is3_stk as K
from research.studies.is3_clp import clip


def sticky(w: pd.DataFrame, thr: pd.Series) -> pd.DataFrame:
    """Per column with thr > the band: keep the last traded target unless the new one differs by >= thr or is 0 (closing)."""
    out = w.copy()
    for c in thr.index:
        if c not in w:
            continue
        x = w[c].to_numpy(dtype=float).copy()
        last = np.nan
        for i in range(len(x)):
            if np.isnan(x[i]):
                continue
            if np.isnan(last) or x[i] == 0 or abs(x[i] - last) >= thr[c]:
                last = x[i]
            else:
                x[i] = last
        out[c] = x
    return out


def main():
    out = {}
    rng = {"all": ("2023-07-01", "2026-10-31"), **K.SAMPLES}
    # (1) main_bn at $1,000
    p = data.load_panel("bnall", "1d")
    w = K.weights(p, {"flow@bn": .5, "blend_nested@bn": .5}) * K.MS["main_bn"]
    w = clip(w)
    m = small_minima(p["close"].columns, "bnall") / 1000.0
    thr = m[m > default_band()]
    run = lambda ww: bt.run(ww, p["close"], p.get("funding"), bt.slippage_model(p["volume"], 1), band=default_band(), fee=0.0005)
    a, b = run(w), run(sticky(w, thr))
    for r in (a, b):
        r.returns.index = pd.to_datetime(r.returns.index, utc=True).floor("D")
    out["bn_symbol_min"] = {"columns_above_band": {k: round(float(v), 3) for k, v in thr.items()},
                            **{s: {"research": K.st(a.returns.loc[lo:hi]), "live_min": K.st(b.returns.loc[lo:hi])} for s, (lo, hi) in rng.items()},
                            "turnover_ratio": round(float(b.turnover.sum() / a.turnover.sum()), 3)}
    del p
    # (2) clip order on HL main
    p = data.load_panel("hl", "1d")
    w = K.weights(p, {"blend_nested": 1.0})
    run = lambda ww: bt.run(ww, p["close"], p.get("funding"), bt.slippage_model(p["volume"], 1), band=default_band(), fee=0.00045).returns
    before, after = run(clip(w) * K.MS["main"]), run(clip(w * K.MS["main"]))
    for r in (before, after):
        r.index = pd.to_datetime(r.index, utc=True).floor("D")
    out["hl_clip_order"] = {s: {"clip_then_scale(research)": K.st(before.loc[lo:hi]), "scale_then_clip(live)": K.st(after.loc[lo:hi])} for s, (lo, hi) in rng.items()}
    print(json.dumps(out, indent=1))
    json.dump(out, open("research/is3/ltx_b.json", "w"), indent=1)


if __name__ == "__main__":
    main()
