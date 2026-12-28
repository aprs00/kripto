"""SMEF b (12-28): main_bn's two legs on bnall 1d, the $200 robustness numbers with the old minimum (small_minima, MIN_NOTIONAL) vs the new
(effective_minima, step x price per bar). Same configs as config/strategies.json; evaluate lines are tag 'robust' (no WF, no DSR bar).
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_smef   -> research/is3/smef_b.json"""
import json
import numpy as np
from kripto import data, research as R

cfg = json.load(open("config/strategies.json"))
p = data.load_panel("bnall", "1d")
eq, sb = R.small_equity(), R.small_band()
out = {"small_equity": eq, "small_band": sb}
for ent in ("flow@bn", "blend_nested@bn"):
    name, prm = cfg[ent]["strategy"], cfg[ent]["params"]
    def ev(**kw):
        return R.evaluate(name, p, prm, "bnall", tag="robust", **kw)
    res, s = ev()
    inv = res.gross > 0; g0 = res.weights.abs().sum(axis=1)[inv].mean()
    row = {"base": s.get("sharpe")}
    for k, mw in (("old", R.small_minima(p["close"].columns, "bnall") / eq), ("new", R.effective_minima(p["close"], "bnall") / eq)):
        rm, sm = ev(band=sb, min_weight=mw)
        row[k] = {"small_acct_min": sm.get("sharpe"), "small_deployed": round(float(rm.weights.abs().sum(axis=1)[inv].mean() / g0), 3),
                  "small_acct_round": ev(band=sb, round_min=mw)[1].get("sharpe")}
    out[ent] = row
    print(ent, row, flush=True)
json.dump(out, open("research/is3/smef_b.json", "w"), indent=1)
