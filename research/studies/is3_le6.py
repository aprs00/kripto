"""LE6 (insilico 12-04): scripts.main_scale fits the vol multiplier on the UNCLIPPED mix; live holds apply_risk(scale x mix, venue caps).
Trailing-365-d realised vol of (i) scale x unclipped mix (what main_scale assumes) vs (ii) the live rule, per main book, and the scale that
would give the target vol under (ii) (one fixed-point step).
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_le6   -> research/is3/le6.json"""
import json

import numpy as np
import pandas as pd

from kripto import backtest as bt, data, paper as P
from kripto.research import bars_per_day, default_band, venue_fee
from kripto.strategies import _ffill_targets
from scripts import main_scale as MS

TARGET = 0.25


def run(w, panel, ds):
    slip = bt.slippage_model(panel["volume"], bars_per_day(panel["close"].index))
    r = bt.run(w, panel["close"], panel.get("funding"), slip, band=default_band(), fee=venue_fee(ds)).returns
    return r.iloc[-365:]


def main():
    cfg, risk = P.load_cfg()
    out = {}
    for book, (venue, ds) in MS.BOOKS.items():
        panel = data.load_panel(ds, "1d")
        live = {n: sc for n, sc in cfg.items() if P.venue_of(sc) == venue and sc.get("status") in ("incubation", "active") and sc.get("alloc", 0) > 0}
        w = sum(sc["alloc"] * _ffill_targets(P.strategy_fn(n, sc)(panel, **sc.get("params", {}))).reindex(columns=panel["close"].columns).fillna(0.0)
                for n, sc in live.items())
        s = float(risk["main_scale"][book])
        o = {"main_scale": s}
        for nm, f in (("unclipped", lambda x: x), ("clip_only", lambda x: x.apply(lambda r: P.apply_risk(r, risk), axis=1)),
                      ("live_rule", lambda x: x.apply(lambda r: P.apply_risk(r, risk, venue), axis=1))):
            r = run(f(w * s), panel, ds)
            vol = float(r.std() * np.sqrt(365))
            o[nm] = {"vol%": round(vol * 100, 1), "SR": round(float(r.mean() / r.std() * np.sqrt(365)), 2)}
        s2 = s * TARGET / (o["live_rule"]["vol%"] / 100)
        r2 = run((w * s2).apply(lambda r: P.apply_risk(r, risk, venue), axis=1), panel, ds)
        o["scale_for_target_live_rule"] = round(s2, 3)
        o["vol_at_that_scale%"] = round(float(r2.std() * np.sqrt(365)) * 100, 1)
        out[book] = o
        print(book, json.dumps(o), flush=True)
    json.dump(out, open("research/is3/le6.json", "w"), indent=1)


if __name__ == "__main__":
    main()
