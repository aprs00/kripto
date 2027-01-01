"""CFW a (insilico 2027-01-01): live engine3 targets (state/paper.db targets, bar 12-31 20:00) vs one.weights on the refreshed bnall panel for the same day.
Live fetched 12-31 from the fapi at 01-01 00:0x (bnall then ended 12-30); bnall now holds 12-31 from the nightly job: this is the research-vs-live input parity check.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_cfw -> research/is3/cfw_a.json"""
import json
import resource

import numpy as np
import pandas as pd

from kripto import data, one
from kripto import paper as P


def main():
    st = P.Store()
    rows = dict((s, (b, w)) for s, b, w in st.q("select strategy, bar, weights from targets where strategy like 'engine3%'"))
    hist = data.load_panel("bnall", "1d")
    out = {}
    for s, vol in (("engine3@bn", .55), ("engine3_30@bn", .30)):
        bar, w = rows[s]
        day = pd.Timestamp(bar).floor("1D")
        live = pd.Series(json.loads(w), dtype=float)
        live = live[live != 0]
        p = one.live_panel(day, hist=hist)
        assert p["close"].index[-1] == day
        r = one.weights(p, vol).iloc[-1]
        r = r[r != 0]
        u = live.index.union(r.index)
        a, b = live.reindex(u).fillna(0), r.reindex(u).fillna(0)
        out[s] = {"bar": bar, "day": str(day.date()), "n_live": int(len(live)), "n_research": int(len(r)), "corr": round(float(np.corrcoef(a, b)[0, 1]), 4),
                  "gross_live": round(float(a.abs().sum()), 3), "gross_research": round(float(b.abs().sum()), 3), "sum_abs_diff": round(float((a - b).abs().sum()), 3),
                  "only_live": {c: round(float(a[c]), 4) for c in u if b[c] == 0 and a[c] != 0},
                  "only_research": {c: round(float(b[c]), 4) for c in u if a[c] == 0 and b[c] != 0},
                  "top_diff": {c: [round(float(a[c]), 4), round(float(b[c]), 4)] for c in (a - b).abs().sort_values().index[-5:]}}
        print(s, json.dumps(out[s]))
    out["max_rss_gb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 2)
    json.dump(out, open("research/is3/cfw_a.json", "w"), indent=1)


if __name__ == "__main__":
    main()
