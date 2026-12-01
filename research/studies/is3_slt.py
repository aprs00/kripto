"""SLT a/b (insilico 12-01): the ladder sleeve at the LIVE rule (kripto/ladder.py: 2.9 % of equity per order, skipped below the symbol minimum)
vs the research rule is3_spl.ladder_at (>= half the minimum rounded up), at $100/$200/$500, and the split / $200 twin restated (SVT causal s).
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_slt     # -> research/is3/slt.json"""
import json

import numpy as np
import pandas as pd

from kripto import data
from kripto.research import small_minima
from research.studies import is3_e2risk as RK
from research.studies import is3_spl as SP
from research.studies import is3_stk as K
from research.studies import is3_svt as V


def ladder_live(E, k):
    mins = small_minima(sorted(k.coin.unique()), "bnall")
    size = k.coin.map(lambda c: 0.029 if 0.029 * E >= mins[c] else 0.0)
    net = (k.h60 - (RK.COST + k.slip)) * size
    idx = pd.date_range("2021-01-01", "2026-11-01", tz="UTC", inclusive="left")
    return net.groupby(k.time.dt.floor("D")).sum().reindex(idx, fill_value=0.0), float((size > 0).mean())


def main():
    k = RK.kept(RK.fills())
    out = {"a": {}}
    LR, LL = {}, {}
    for E in (100, 200, 500):
        LR[E], kr = SP.ladder_at(E, k)
        LL[E], kl = ladder_live(E, k)
        out["a"][E] = {"research_ann%": round(float(LR[E].loc["2023-07":"2026-10"].mean() * 365 * 100), 2), "research_kept": round(kr, 3),
                       "live_ann%": round(float(LL[E].loc["2023-07":"2026-10"].mean() * 365 * 100), 2), "live_kept": round(kl, 3)}
    print(json.dumps(out["a"]), flush=True)
    R5, _, _ = V.legs500()
    R5 = R5.dropna(subset=["main", "main_bn"]).fillna({"lad": 0.0})
    s = V.scale_series(.5 * R5["main"] + .5 * (R5["main_bn"] + R5["lad"]))
    R = {}
    p = data.load_panel("hl", "1d")
    w = K.weights(p, {"blend_nested": 1.0}) * K.MS["main"]
    w = w.mul(s.reindex(pd.to_datetime(w.index, utc=True).floor("D")).ffill().fillna(1.0).to_numpy(), axis=0)
    R["hl100"], _ = K.run(p, w, 0.00045, max(10 / 100, .01), pd.Series(10.0, p["close"].columns), 100)
    del p
    p = data.load_panel("bnall", "1d")
    w = K.weights(p, {"flow@bn": .5, "blend_nested@bn": .5}) * K.MS["main_bn"]
    w = w.mul(s.reindex(pd.to_datetime(w.index, utc=True).floor("D")).ffill().fillna(1.0).to_numpy(), axis=0)
    R["bn100"], _ = K.run(p, w, 0.0005, max(5 / 100, .01), small_minima(p["close"].columns, "bnall"), 100)
    del p, w
    R = pd.DataFrame(R); R.index = pd.to_datetime(R.index, utc=True).floor("D")
    R = R.loc["2023-07-01":"2026-10-31"].dropna()
    S = s.reindex(R5.index).ffill()
    hl5, bn5 = R5["main"] * S, R5["main_bn"] * S
    opts = {"split_research_lad": .5 * hl5 + .5 * (bn5 + LR[500].reindex(R5.index).fillna(0) * S),
            "split_live_lad": .5 * hl5 + .5 * (bn5 + LL[500].reindex(R5.index).fillna(0) * S),
            "twin_research_lad": .5 * R["hl100"] + .5 * (R["bn100"] + LR[100].reindex(R.index).fillna(0)),
            "twin_live_lad": .5 * R["hl100"] + .5 * (R["bn100"] + LL[100].reindex(R.index).fillna(0))}
    rng = {"all": ("2023-07-01", "2026-10-31"), **K.SAMPLES}
    out["b"] = {kk: {nm: K.st(v.loc[lo:hi]) for nm, (lo, hi) in rng.items()} for kk, v in opts.items()}
    print(json.dumps(out["b"]), flush=True)
    json.dump(out, open("research/is3/slt.json", "w"), indent=1)
    pd.DataFrame(opts).to_parquet("data/is3/slt_series.parquet")   # SKT reuses the four daily series


if __name__ == "__main__":
    main()
