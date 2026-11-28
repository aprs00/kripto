"""BRD b: how often the pre-registered breadth rule (leg x min(1, names/5)) would bind, per leg per book, by year.
NO returns computed (pre-registration: binding frequency only). HL main = blend(listing_short, lowvol, tsmom); main_bn leg
blend_nested@bn = blend(carry_trend, carry, xsmom) on bnall. Descriptive, NOT registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_brd -> research/is3/brd_ab.json"""
import json, resource
import numpy as np, pandas as pd
from kripto import data, strategies as S

N = 5
BOOKS = {"hl": ("hl", {"listing_short": {}, "lowvol": {}, "tsmom": {}}),
         "bn": ("bnall", {"carry_trend": {}, "carry": {}, "xsmom": {}})}
out = {"rule": "leg x min(1, names/5), names = non-zero held weights", "form_a": "kripto/strategies.breadth_scale, tests/test_strategies.py"}
for book, (ds, comps) in BOOKS.items():
    p = data.load_panel(ds, "1d"); c = p["close"]
    out[book] = {}
    for n, prm in comps.items():
        w = S._ffill_targets(S.REGISTRY[n](p, **prm)).reindex(columns=c.columns, fill_value=0.0).fillna(0.0)
        names = (w.abs() > 1e-12).sum(axis=1)
        live = names[names > 0]
        if live.empty:
            continue
        names = names[names.index >= live.index.min()]
        scale = np.minimum(1.0, names / N)
        yr = {}
        for y, g in names.groupby(names.index.year):
            s = scale.loc[g.index]
            yr[int(y)] = {"names_mean": round(float(g.mean()), 1), "names_median": float(g.median()),
                          "bind_share": round(float((g < N).mean()), 3), "empty_share": round(float((g == 0).mean()), 3),
                          "mean_scale": round(float(s.mean()), 3)}
        out[book][n] = yr
        print(book, n, json.dumps(yr), flush=True)
    del p, c
out["max_rss_gb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 2)
json.dump(out, open("research/is3/brd_ab.json", "w"), indent=1)
print(out["max_rss_gb"])
