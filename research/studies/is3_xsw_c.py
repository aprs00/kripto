"""XSW c (insilico 11-29): weekly xsmom_k (every_days 7; also 3 and 14 for the dose) as a 4th leg of the HL main book's blend (listing_short, lowvol, tsmom, slow_lam .33),
weight level (so legs net their trades), same target vol 25 %, research's default band. Net SR / ann by year, max DD, and daily corr of the xsmom_k leg with the
main book and with listing_short (the existing short-momentum exposure). Bar (written before): marginal SR < +.05 in every year -> DEAD as an HL leg. Full sample, seen data.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_xsw_c -> research/is3/xsw_c.json"""
import json
import numpy as np, pandas as pd
from kripto import data, backtest as bt, metrics as mx
from kripto.research import default_band
from kripto.strategies import REGISTRY, bars_per_day

p = data.load_panel("hl", "1d"); c = p["close"]
slip = bt.slippage_model(p["volume"], bars_per_day(c.index)); band = default_band()
MAIN = {"listing_short": {}, "lowvol": {}, "tsmom": {}}


def run(w):
    res = bt.run(w, c, p.get("funding"), slip, band=band)
    return res.returns, res


def summ(r):
    eq = (1 + r).cumprod()
    return {"sr": round(mx.sharpe(r, 365), 2), "ann%": round(float(r.mean() * 365 * 100), 1), "vol%": round(float(r.std() * np.sqrt(365) * 100), 1),
            "maxdd%": round(float((eq / eq.cummax() - 1).min() * 100), 1),
            "sr_by_year": {int(y): round(mx.sharpe(x, 365), 2) for y, x in r.groupby(r.index.year)}}


rm, _ = run(REGISTRY["blend"](p, components=MAIN, slow_lam=0.33))
start = rm[rm != 0].index[0]
out = {"start": str(start.date()), "end": str(rm.index[-1].date()), "main": summ(rm[start:])}
legs = {n: run(REGISTRY[n](p))[0][start:] for n in ("listing_short", "lowvol", "tsmom")}
for ed in (3, 7, 14):
    comps = dict(MAIN, xsmom_k={"every_days": ed})
    r4, _ = run(REGISTRY["blend"](p, components=comps, slow_lam=0.33))
    rk, _ = run(REGISTRY["xsmom_k"](p, every_days=ed))
    s4 = summ(r4[start:]); rk = rk[start:]
    s4["marginal_sr_by_year"] = {y: round(s4["sr_by_year"][y] - out["main"]["sr_by_year"][y], 2) for y in s4["sr_by_year"]}
    s4["marginal_sr"] = round(s4["sr"] - out["main"]["sr"], 2)
    s4["leg_alone"] = summ(rk)
    s4["corr_leg_main"] = round(float(rk.corr(rm[start:])), 2)
    s4["corr_leg_with"] = {n: round(float(rk.corr(x)), 2) for n, x in legs.items()}
    out[f"plus_xsmom_k_ed{ed}"] = s4
    print(ed, s4["sr"], s4["marginal_sr"], s4["marginal_sr_by_year"], s4["corr_leg_main"], s4["corr_leg_with"], flush=True)
print("main", out["main"])
json.dump(out, open("research/is3/xsw_c.json", "w"), indent=1, default=str)
