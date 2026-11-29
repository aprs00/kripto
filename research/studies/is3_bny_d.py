"""BNY d (insilico 11-29): expectation for main_bn's directional mix (as bny_b: .5 blend(carry_trend, carry, xsmom) + .5 flow(3, cap .05); ladder sleeve excluded), bnall 1d,
frozen config (seen data): full sample vs 2025-01..now. $1,000 and $200 (round-to-minimum at $200, research.small_minima/round_to_min, band = small_band) side by side; SR with
20-d block-bootstrap 90 % CI, ann return, vol, max DD; scaled to the live main_scale (1.16 on the blend leg is ignored here: vol-matched numbers are quoted at 25 % vol).
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_bny_d -> research/is3/bny_d.json"""
import json
import numpy as np, pandas as pd
from kripto import data, backtest as bt, metrics as mx
from kripto.research import default_band, small_band, small_equity, small_minima, round_to_min
from kripto.strategies import REGISTRY, bars_per_day, _ffill_targets

p = data.load_panel("bnall", "1d"); c = p["close"]
slip = bt.slippage_model(p["volume"], bars_per_day(c.index))
w = 0.5 * _ffill_targets(REGISTRY["blend"](p, components={"carry_trend": {}, "carry": {}, "xsmom": {}})) + 0.5 * _ffill_targets(REGISTRY["flow"](p, lookback=3, cap=0.05))
minw = small_minima(c.columns, "bnall") / small_equity()
RES = {"$1000": bt.run(w, c, p.get("funding"), slip, band=default_band()),
       "$200": bt.run(round_to_min(w, minw), c, p.get("funding"), slip, band=small_band())}
R = {k: v.returns for k, v in RES.items()}
G = {k: v.gross for k, v in RES.items()}
rng = np.random.default_rng(29)


def card(r):
    r = r[r.ne(0).cumsum() > 0]
    T, L = len(r), 20; v = r.to_numpy(); bs = []
    for _ in range(3000):
        idx = (rng.integers(0, T - L + 1, int(np.ceil(T / L)))[:, None] + np.arange(L)).ravel()[:T]
        s = v[idx]; bs.append(s.mean() / s.std() * np.sqrt(365))
    eq = (1 + r).cumprod()
    sr = mx.sharpe(r, 365); vol = r.std() * np.sqrt(365)
    return {"from": str(r.index[0].date()), "to": str(r.index[-1].date()), "sr": round(sr, 2), "sr_ci90": [round(float(np.percentile(bs, 5)), 2), round(float(np.percentile(bs, 95)), 2)],
            "ann%": round(float(r.mean() * 365 * 100), 1), "vol%": round(float(vol * 100), 1), "ann%_at_25vol": round(float(r.mean() * 365 / vol * 25), 1),
            "maxdd%": round(float((eq / eq.cummax() - 1).min() * 100), 1)}


out = {k: {"full": card(r), "2025-26": card(r.loc["2025-01-01":]), "2023-24": card(r.loc["2023-01-01":"2024-12-31"])} for k, r in R.items()}
for per, a, b in (("full", None, None), ("2025-26", "2025-01-01", None), ("2023-24", "2023-01-01", "2024-12-31")):
    g1, g2 = G["$1000"].loc[a:b], G["$200"].loc[a:b]
    out["$200"][per]["deployed_share"] = round(float(g2.mean() / g1.mean()), 2)
    out["$200"][per]["gross_1000_vs_200"] = [round(float(g1.mean()), 2), round(float(g2.mean()), 2)]
for k, v in out.items():
    print(k, v)
json.dump(out, open("research/is3/bny_d.json", "w"), indent=1)
