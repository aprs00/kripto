"""SQF c (insilico 2026-11-30): is the 2024-26 single-name squeeze regime structural? Per year, for carry@bn and the momentum books that held AKE live
(xsmom@bn, flow@bn): SQT K=2 trims (drift > 2x target inside a day, is3_sqt.run_trim), distinct coin episodes, sum of the trims' effect, share of trims
on coins younger than 365 d (age = days since the coin's first close in bnall), and the young-coin share of the book's short gross (the exposure
that can be squeezed). Structural = trims/yr AND young share of short gross both rise; cluster = a few coins carry the effect.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_sqf_c -> research/is3/sqf_c.json"""
import json

import numpy as np
import pandas as pd

from kripto import backtest as bt
from kripto.research import default_band
from kripto.strategies import REGISTRY
from research.studies import is3_sqt as S


def main():
    cfg = json.load(open("config/strategies.json"))
    p, c, fund = S.load()
    first = c.apply(lambda s: s.first_valid_index())
    age = pd.DataFrame({k: (c.index - first[k]).days for k in c.columns}, index=c.index)
    cost = bt.slippage_model(p["volume"], 1)
    out = {}
    for name in ("carry@bn", "xsmom@bn", "flow@bn"):
        prm = cfg[name].get("params") or {}
        W = REGISTRY[name.split("@")[0]](p, **prm).reindex(index=c.index, columns=c.columns)
        res = bt.run(W, c, p["funding"], cost, band=default_band(), fee=S.FEE)
        paths = S.paths_for(res, c)
        _, log = S.run_trim(W, c, p["funding"], cost, default_band(), S.FEE, paths, 2.0)
        held = res.weights.reindex(columns=c.columns, fill_value=0.0).fillna(0.0)
        sh = (-held.clip(upper=0))
        young = (age < 365)
        yrs = {}
        for y in range(2021, 2027):
            m = c.index.year == y
            L = [q for q in log if c.index[q["t"]].year == y]
            eps = {(q["coin"], c.index[q["t"]].to_period("W")) for q in L}
            per_coin = pd.Series([q["adj"] for q in L], index=[q["coin"] for q in L], dtype=float).groupby(level=0).sum() if L else pd.Series(dtype=float)
            gross = float(sh[m].sum().sum())
            yrs[y] = {"trims": len(L), "episodes": len(eps), "adj_sum_pct": round(float(sum(q["adj"] for q in L) * 100), 2),
                      "top2_coins_share_of_abs_adj": round(float(per_coin.abs().nlargest(2).sum() / per_coin.abs().sum()), 2) if len(per_coin) else None,
                      "young_share_of_trims": round(float(np.mean([age.iat[q["t"], c.columns.get_loc(q["coin"])] < 365 for q in L])), 2) if L else None,
                      "young_share_short_gross": round(float(sh[m].where(young[m], 0.0).sum().sum() / gross), 3) if gross > 0 else None,
                      "short_gross_mean": round(gross / max(1, int(m.sum())), 3)}
        out[name] = {"params": prm, "by_year": yrs}
        print(name, json.dumps(yrs), flush=True)
    json.dump(out, open("research/is3/sqf_c.json", "w"), indent=1)


if __name__ == "__main__":
    main()
