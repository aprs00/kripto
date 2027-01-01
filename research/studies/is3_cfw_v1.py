"""CFW a2 (insilico 2027-01-01): rebuild what the 00:03 trader step saw for day 12-31 (bnall then ended 12-30 + one.live_panel's public fapi fetch of 12-31),
vs the same day from the refreshed bnall, vs what shadow:engine3@bn actually traded/holds. Public klines/funding only (kripto/bn.py whitelist), min_interval 1 s.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_cfw_v1 -> research/is3/cfw_a2.json"""
import json

import numpy as np
import pandas as pd

from kripto import data, one
from kripto import paper as P

DAY = pd.Timestamp("2026-12-31", tz="UTC")


def cmp(a, b):
    u = a.index.union(b.index)
    a, b = a.reindex(u).fillna(0), b.reindex(u).fillna(0)
    return {"corr": round(float(np.corrcoef(a, b)[0, 1]), 4), "sum_abs_diff": round(float((a - b).abs().sum()), 3),
            "top": {c: [round(float(a[c]), 4), round(float(b[c]), 4)] for c in (a - b).abs().sort_values().index[-8:]}}


def main():
    hist = data.load_panel("bnall", "1d")
    old = {k: v.loc[v.index < DAY] for k, v in hist.items()}
    p1 = one.live_panel(DAY, hist=old, now=pd.Timestamp("2027-01-01 00:05", tz="UTC"))
    one._live.clear()
    p2 = one.live_panel(DAY, hist=hist)
    st = P.Store()
    eq = st.q("select equity from equity where book='shadow:engine3@bn' order by ts desc limit 1")[0][0]
    px = dict(st.q("select coin, px from fills order by ts"))
    held = pd.Series({c: s * px[c] / eq for c, s in st.positions("shadow:engine3@bn").items()}, dtype=float)
    out = {}
    for vol in (.55,):
        w1 = one.weights(p1, vol).iloc[-1]; w1 = w1[w1 != 0]
        w2 = one.weights(p2, vol).iloc[-1]; w2 = w2[w2 != 0]
        out = {"v1_fetch_vs_v2_bnall": cmp(w1, w2), "v1_vs_held_shadow": cmp(w1, held), "v2_vs_held_shadow": cmp(w2, held),
               "n": [int(len(w1)), int(len(w2)), int(len(held))]}
        cols = [c for c in ("ALLO", "TRX", "TRUMP", "IDOL", "BTC") if c in p1["close"].columns]
        out["close_12-31_fetch_vs_bnall"] = {c: [float(p1["close"][c].iloc[-1]), float(p2["close"][c].iloc[-1])] for c in cols}
        diffk = {}
        for k in p1:
            if isinstance(p1[k], pd.DataFrame) and k in p2:
                a, b = p1[k].iloc[-1], p2[k].reindex(columns=p1[k].columns).iloc[-1]
                m = ~(np.isclose(a.fillna(-9e9), b.fillna(-9e9), rtol=1e-6))
                diffk[k] = int(m.sum())
        out["fields_last_row_coins_differing"] = diffk
    print(json.dumps(out, indent=1))
    json.dump(out, open("research/is3/cfw_a2.json", "w"), indent=1)


if __name__ == "__main__":
    main()
