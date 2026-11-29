"""LBY (insilico 11-29): are LBH's events already short in the HL books? Weights of listing_short (config params) and blend_nested (config) on the HL 1d panel,
sign at L+1 and mean over L+1..L+7 for each LBH event (research/is3/lbh_ab.json rows). Descriptive, NOT registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_lby -> research/is3/lby_abc.json"""
import json
import numpy as np, pandas as pd
from kripto import data
from kripto.strategies import REGISTRY

cfg = json.load(open("config/strategies.json"))
p = data.load_panel("hl", "1d")
W = {}
for name in ("listing_short", "blend_nested"):
    c = cfg[name]
    W[name] = REGISTRY[c.get("strategy", name)](p, **c.get("params", {})).ffill()
ev = json.load(open("research/is3/lbh_ab.json"))["rows"]
rows = []
for e in ev:
    coin = e["sym"][:-4]; coin = "k" + coin[4:] if coin.startswith("1000") else coin
    L = pd.Timestamp(e["L"], tz="UTC")
    r = {"sym": e["sym"], "L": e["L"], "hl_age_d": e["hl_age_d"], "post": e["post"]}
    for n, w in W.items():
        if coin not in w.columns:
            r[n] = None; continue
        win = w.loc[(w.index >= L + pd.Timedelta(days=1)) & (w.index <= L + pd.Timedelta(days=7)), coin]
        r[n] = round(float(win.mean()), 4) if len(win) else None
    rows.append(r)
D = pd.DataFrame(rows)
D["any_short"] = (D.listing_short.fillna(0) < 0) | (D.blend_nested.fillna(0) < 0)
young = D.hl_age_d <= 100
out = {"rows": D.to_dict("records"),
       "listing_short_short_share": {"all": round(float((D.listing_short.fillna(0) < 0).mean()), 2), "young": round(float((D[young].listing_short.fillna(0) < 0).mean()), 2)},
       "blend_nested_short_share": {"all": round(float((D.blend_nested.fillna(0) < 0).mean()), 2), "young": round(float((D[young].blend_nested.fillna(0) < 0).mean()), 2)},
       "post_median%_book_short": round(float(D[D.any_short].post.median() * 100), 2), "n_book_short": int(D.any_short.sum()),
       "post_median%_book_not_short": round(float(D[~D.any_short].post.median() * 100), 2) if (~D.any_short).any() else None, "n_not_short": int((~D.any_short).sum()),
       "young_post_median%_not_short": round(float(D[young & ~D.any_short].post.median() * 100), 2) if (young & ~D.any_short).any() else None, "n_young_not_short": int((young & ~D.any_short).sum())}
print(D.to_string()); print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1))
json.dump(out, open("research/is3/lby_abc.json", "w"), indent=1, default=str)
