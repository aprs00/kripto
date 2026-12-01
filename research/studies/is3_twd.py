"""TWD b (insilico 12-01): replica deployed share of the $200 split twin halves (SVB3 rules, x s causal) vs the live day-1 .49/.48 (twin_deployed: twin gross / $500 sibling gross).
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_twd     # -> research/is3/twd.json"""
import json

import numpy as np
import pandas as pd

from kripto import data
from kripto.research import small_minima
from research.studies import is3_stk as K
from research.studies import is3_svt as V


def main():
    R5, _, _ = V.legs500()
    R5 = R5.dropna(subset=["main", "main_bn"]).fillna({"lad": 0.0})
    s = V.scale_series(.5 * R5["main"] + .5 * (R5["main_bn"] + R5["lad"]))
    G, N = {}, {}
    for venue, ds, mix, fee, mins_fn in (("hl", "hl", {"blend_nested": 1.0}, 0.00045, lambda p: pd.Series(10.0, p["close"].columns)),
                                         ("bn", "bnall", {"flow@bn": .5, "blend_nested@bn": .5}, 0.0005, lambda p: small_minima(p["close"].columns, "bnall"))):
        p = data.load_panel(ds, "1d")
        w = K.weights(p, mix) * K.MS["main" if venue == "hl" else "main_bn"]
        w = w.mul(s.reindex(pd.to_datetime(w.index, utc=True).floor("D")).ffill().fillna(1.0).to_numpy(), axis=0)
        m = mins_fn(p)
        for E in (100, 500):
            _, G[(venue, E)] = K.run(p, w, fee, max(m.min() / E, .01), m, E)
            N[(venue, E)] = (K.round_to_min(w, m / E).abs() > 0).sum(axis=1)
        del p
    G, N = pd.DataFrame(G), pd.DataFrame(N)
    G.index = N.index = pd.to_datetime(G.index, utc=True).floor("D")
    out = {}
    for v in ("hl", "bn"):
        d = (G[(v, 100)] / G[(v, 500)].replace(0, np.nan)).loc["2025-01-01":].dropna()
        out[v] = {"p10": round(float(d.quantile(.1)), 2), "p25": round(float(d.quantile(.25)), 2), "p50": round(float(d.median()), 2), "p90": round(float(d.quantile(.9)), 2),
                  "share_le_live": round(float((d <= {"hl": .50, "bn": .48}[v]).mean()), 2),
                  "names_100_vs_500_median": [float(N[(v, 100)].loc["2025":].median()), float(N[(v, 500)].loc["2025":].median())],
                  "last10": {str(i.date()): round(float(x), 2) for i, x in d.tail(10).items()}}
    print(json.dumps(out, indent=1))
    json.dump(out, open("research/is3/twd.json", "w"), indent=1)


if __name__ == "__main__":
    main()
