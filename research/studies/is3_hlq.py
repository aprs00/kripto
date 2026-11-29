"""HLQ a/b/c (insilico 11-29): HL main (config blend_nested = blend(listing_short, lowvol, tsmom), slow_lam .33) on hl 1d under live rules: fee 4.5 bp (venue_fee hl), band .01.
a: $1,000 x .871 (written main_scale) and x .83 (11-29 recompute): windows 2023-26 / 2025-26 / 2026, 20-d block CI of 2025-26 SR. b: $200 twin: SMX round-up to $10/200, band 10/200.
c: band .005/.01/.02 at x .871: SR and ann by year.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_hlq -> research/is3/hlq_abc.json"""
import json
import numpy as np, pandas as pd
from kripto import backtest as bt, data
from kripto.research import venue_fee, round_to_min, small_minima
from kripto.strategies import REGISTRY, _ffill_targets

cfg = json.load(open("config/strategies.json"))["blend_nested"]
p = data.load_panel("hl", "1d"); cols = p["close"].columns
w0 = _ffill_targets(REGISTRY[cfg["strategy"]](p, **cfg["params"])).reindex(columns=cols).fillna(0.0)
slip = bt.slippage_model(p["volume"], 1); fee = venue_fee("hl")
rng = np.random.default_rng(31)
run = lambda w, band: bt.run(w, p["close"], p.get("funding"), slip, band=band, fee=fee)


def stats(res, lo, hi="2026-11-28"):
    on = (res.gross > 0).cummax(); r = res.returns[on].loc[lo:hi]; e = (1 + r).cumprod(); m = r.resample("ME").apply(lambda x: (1 + x).prod() - 1)
    return {"SR": round(float(r.mean() / r.std() * np.sqrt(365)), 2), "ann%": round(float(r.mean() * 365 * 100), 1), "vol": round(float(r.std() * np.sqrt(365)), 3),
            "mdd%": round(float((e / e.cummax() - 1).min() * 100), 1), "worst_month%": round(float(m.min() * 100), 1), "gross": round(float(res.gross.loc[r.index].mean()), 2)}


def ci(r, n=5000, L=20):
    x = r.to_numpy(); T = len(x); k = int(np.ceil(T / L)); o = np.empty(n)
    for i in range(n):
        s = x[(rng.integers(0, T - L + 1, k)[:, None] + np.arange(L)).ravel()[:T]]; o[i] = s.mean() / s.std() * np.sqrt(365)
    return [round(float(np.percentile(o, 5)), 2), round(float(np.percentile(o, 95)), 2)]


out = {"fee": fee}
W = {"x0.871": w0 * 0.871, "x0.83": w0 * 0.83}
big = {}
for tag, w in W.items():
    res = run(w, 0.01); big[tag] = res
    out[tag] = {k: stats(res, lo) for k, lo in (("2023_26", "2023-01-01"), ("2025_26", "2025-01-01"), ("2026", "2026-01-01"))}
    out[tag]["ci90_SR_2025_26"] = ci(res.returns.loc["2025-01-01":"2026-11-28"])
    print(tag, json.dumps(out[tag]), flush=True)
ws = round_to_min(W["x0.871"], small_minima(cols, "hl") / 200.0)
sm = run(ws, 10 / 200)
out["usd200"] = {k: stats(sm, lo) for k, lo in (("2023_26", "2023-01-01"), ("2025_26", "2025-01-01"), ("2026", "2026-01-01"))}
b = big["x0.871"]
out["usd200"]["deployed_2025_26"] = round(float((sm.gross / b.gross.replace(0, np.nan)).loc["2025":].median()), 2)
out["usd200"]["names_2025_26"] = round(float((sm.weights.loc["2025":].abs() > 1e-9).sum(axis=1).mean()), 1)
out["usd200"]["corr_vs_1000"] = round(float(sm.returns.loc["2025":].corr(b.returns.loc["2025":])), 2)
print("usd200", json.dumps(out["usd200"]), flush=True)
out["band"] = {}
for band in (0.005, 0.01, 0.02):
    res = run(W["x0.871"], band); on = (res.gross > 0).cummax(); r = res.returns[on].loc["2023-01-01":"2026-11-28"]
    out["band"][str(band)] = {int(y): {"SR": round(float(g.mean() / g.std() * np.sqrt(365)), 2), "ann%": round(float(g.mean() * 365 * 100), 1)} for y, g in r.groupby(r.index.year)}
    out["band"][str(band)]["all"] = {"SR": round(float(r.mean() / r.std() * np.sqrt(365)), 2), "ann%": round(float(r.mean() * 365 * 100), 1),
                                     "turnover_yr": round(float(res.turnover.loc[r.index].sum() / (len(r) / 365)), 1)}
    print("band", band, out["band"][str(band)], flush=True)
json.dump(out, open("research/is3/hlq_abc.json", "w"), indent=1)
