"""RQX a/b (insilico 11-29): main_bn's expectation under the live rules as of 11-29 (band .01 live = research, BN fee 5 bp): frozen mix flow@bn .5 + blend_nested@bn .5 on bnall 1d
x main_scale 1.156. $1,000: SR, ann, vol, maxDD, worst month by window, 20-d block bootstrap 90 % CI of the 2025-26 SR. $200: targets x scale rounded by the SMX rule to per-symbol minimums
(research.small_minima / 200), band 5/200; deployed share = held gross / $1,000 sibling's held gross.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_rqx -> research/is3/rqx_ab.json"""
import json
import numpy as np, pandas as pd
from kripto import backtest as bt, data
from kripto.research import default_band, venue_fee, round_to_min, small_minima
from kripto.strategies import REGISTRY, _ffill_targets

cfg = json.load(open("config/strategies.json")); SCALE = 1.156
p = data.load_panel("bnall", "1d"); cols = p["close"].columns
W = lambda fn, prm: _ffill_targets(REGISTRY[fn](p, **prm)).reindex(columns=cols).fillna(0.0)
w = (0.5 * W("flow", cfg["flow@bn"]["params"]) + 0.5 * W("blend", cfg["blend_nested@bn"]["params"])) * SCALE
slip = bt.slippage_model(p["volume"], 1); fee = venue_fee("bnall")
big = bt.run(w, p["close"], p.get("funding"), slip, band=default_band(), fee=fee)
mins = small_minima(cols, "bnall") / 200.0
ws = round_to_min(w, mins)
sm = bt.run(ws, p["close"], p.get("funding"), slip, band=5 / 200, fee=fee)
rng = np.random.default_rng(29)


def stats(res, lo, hi="2026-11-27"):
    r = res.returns.loc[lo:hi]; e = (1 + r).cumprod(); m = r.resample("ME").apply(lambda x: (1 + x).prod() - 1)
    return {"SR": round(float(r.mean() / r.std() * np.sqrt(365)), 2), "ann%": round(float(r.mean() * 365 * 100), 1), "vol": round(float(r.std() * np.sqrt(365)), 3),
            "mdd%": round(float((e / e.cummax() - 1).min() * 100), 1), "worst_month%": round(float(m.min() * 100), 1), "gross": round(float(res.gross.loc[r.index].mean()), 2)}


def boot_ci(r, n=5000, L=20):
    x = r.to_numpy(); T = len(x); k = int(np.ceil(T / L)); out = np.empty(n)
    for i in range(n):
        idx = (rng.integers(0, T - L + 1, k)[:, None] + np.arange(L)).ravel()[:T]; s = x[idx]; out[i] = s.mean() / s.std() * np.sqrt(365)
    return [round(float(np.percentile(out, 5)), 2), round(float(np.percentile(out, 95)), 2)]


out = {"scale": SCALE, "fee": fee, "band": default_band()}
for tag, res in (("usd1000", big), ("usd200", sm)):
    out[tag] = {k: stats(res, lo) for k, lo in (("2021_26", "2021-01-01"), ("2025_26", "2025-01-01"), ("2026", "2026-01-01"))}
    out[tag]["ci90_SR_2025_26"] = boot_ci(res.returns.loc["2025-01-01":"2026-11-27"])
    print(tag, json.dumps(out[tag]), flush=True)
dep = (sm.gross / big.gross.replace(0, np.nan)).loc["2025-01-01":"2026-11-27"]
out["usd200"]["deployed_share_2025_26"] = round(float(dep.median()), 2)
out["usd200"]["names_2025_26"] = round(float((sm.weights.loc["2025-01-01":"2026-11-27"].abs() > 1e-9).sum(axis=1).mean()), 1)
out["corr_200_vs_1000_2025_26"] = round(float(sm.returns.loc["2025":].corr(big.returns.loc["2025":])), 2)
print("deployed", out["usd200"]["deployed_share_2025_26"], "names", out["usd200"]["names_2025_26"], "corr", out["corr_200_vs_1000_2025_26"])
json.dump(out, open("research/is3/rqx_ab.json", "w"), indent=1)
