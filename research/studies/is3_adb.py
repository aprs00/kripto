"""ADB b (insilico 2026-11-30): beta audit of PRB2 (HL main slow_lam .33 vs lam 1), hl 1d 4.5 bp full-sample backtests (not WF), with
scripts.sr_diff.beta_adjusted on the daily difference; plus R1's cap on flow@bn / xsmom@bn (bnall 1d 5 bp) for the record.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_adb -> research/is3/adb_ab.json"""
import json

import pandas as pd

from kripto import backtest as bt, data
from kripto.research import default_band
from kripto.strategies import REGISTRY
from scripts.sr_diff import beta_adjusted, compare


def daily(r: pd.Series) -> pd.Series:
    r = r.copy()
    r.index = r.index.tz_localize(None)
    return r


def main():
    out = {}
    for ds, fee, pairs in (("hl", 0.00045, {"PRB2 slow_lam .33 vs 1": (("blend", {"components": {"listing_short": {}, "lowvol": {}, "tsmom": {}}, "slow_lam": 0.33}),
                                                                         ("blend", {"components": {"listing_short": {}, "lowvol": {}, "tsmom": {}}})),
                                              "NPC2-HL combo vs h4 (not adopted)": (("blend_nested", {"top": 3, "select": "combo"}), ("blend_nested", {"top": 3}))}),
                           ("bnall", 0.0005, {"R1 cap flow": (("flow", {"lookback": 3, "cap": 0.05}), ("flow", {"lookback": 3})),
                                              "R1 cap xsmom": (("xsmom", {"lookback": 28, "every_days": 1, "cap": 0.05}), ("xsmom", {"lookback": 28, "every_days": 1}))})):
        p = data.load_panel(ds, "1d")
        c = p["close"]
        btc = daily((c["BTC"] / c["BTC"].shift(1) - 1).dropna())
        cost = bt.slippage_model(p["volume"], 1)
        for name, ((fa, pa), (fb, pb)) in pairs.items():
            ra, rb = (daily(bt.run(REGISTRY[f](p, **pp).reindex(index=c.index, columns=c.columns), c, p["funding"], cost, band=default_band(), fee=fee).returns)
                      for f, pp in ((fa, pa), (fb, pb)))
            m = ra.index >= ("2023-04-01" if ds == "hl" else "2021-01-01")
            ra, rb = ra[m], rb[m]
            cmp = compare(ra, rb)
            out[name] = {"sr_new": cmp["sr_new"], "sr_base": cmp["sr_base"], "diff": cmp["diff"], "years": cmp["years_new_ge_base"], **beta_adjusted(ra, rb, btc)}
            print(name, json.dumps(out[name]), flush=True)
        del p
    json.dump(out, open("research/is3/adb_ab.json", "w"), indent=1)


if __name__ == "__main__":
    main()
