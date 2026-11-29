"""KSC a/b (insilico 11-29): kill switch (-25 % from peak, risk.json kill_drawdown) from where the main books are now. Live peak/equity from the books/equity tables.
Replica daily returns at the 11-29 live rules: main_bn = RQX config (x1.156, band .01, fee 5 bp, bnall 1d), main = HLQ config (x.871, hl 1d). 20-d block bootstrap paths started at today's
drawdown: P(equity <= peak x .75 at any day) within 90 / 365 d, for 2025-26 and 2021-26 (main: 2023-26) samples, and with the sample demeaned (zero edge).
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_ksc -> research/is3/ksc_ab.json"""
import json, sqlite3
import numpy as np, pandas as pd
from kripto import backtest as bt, data
from kripto.research import default_band, venue_fee
from kripto.strategies import REGISTRY, _ffill_targets

cfg = json.load(open("config/strategies.json")); KILL = json.load(open("config/risk.json"))["kill_drawdown"]
con = sqlite3.connect("file:state/paper.db?mode=ro", uri=True)
rng = np.random.default_rng(53)


def rets(ds, ents, sc):
    p = data.load_panel(ds, "1d"); cols = p["close"].columns
    w = sum(a * _ffill_targets(REGISTRY[cfg[n].get("strategy", n.split("@")[0])](p, **cfg[n].get("params", {}))).reindex(columns=cols).fillna(0.0) for n, a in ents.items()) * sc
    return bt.run(w, p["close"], p.get("funding"), bt.slippage_model(p["volume"], 1), band=default_band(), fee=venue_fee(ds)).returns


R = {"main_bn": (rets("bnall", {"flow@bn": .5, "blend_nested@bn": .5}, 1.156), "2021-01-01"), "main": (rets("hl", {"blend_nested": 1.0}, 0.871), "2023-01-01")}


def p_kill(x, dd0, days, n=20000, L=20):
    k = int(np.ceil(days / L)); T = len(x); st = rng.integers(0, T - L + 1, (n, k))
    paths = np.cumsum(np.log1p(x[(st[:, :, None] + np.arange(L)).reshape(n, -1)[:, :days]]), axis=1) + np.log1p(dd0)   # log equity / peak at start
    peak = np.maximum.accumulate(np.concatenate([np.zeros((n, 1)), paths], axis=1), axis=1)[:, 1:]   # peak starts at 0 (= the live peak)
    return float(((paths - peak) <= np.log(1 - KILL)).any(axis=1).mean())


out = {"kill_drawdown": KILL}
for b, (r, lo) in R.items():
    peak, = con.execute("select peak from books where name=?", (b,)).fetchone()
    eq, = con.execute("select equity from equity where book=? order by ts desc limit 1", (b,)).fetchone()
    dd0 = eq / peak - 1
    o = {"peak": round(peak, 2), "equity": round(eq, 2), "drawdown%": round(dd0 * 100, 2), "distance_to_kill%": round((peak * (1 - KILL) / eq - 1) * 100, 1)}
    for nm, s in (("2025_26", "2025-01-01"), ("full", lo)):
        x = r.loc[s:"2026-11-27"].to_numpy()
        for d in (90, 365):
            o[f"P_kill_{d}d_{nm}"] = round(p_kill(x, dd0, d), 3)
            o[f"P_kill_{d}d_{nm}_zero_edge"] = round(p_kill(x - x.mean(), dd0, d), 3)
    out[b] = o; print(b, json.dumps(o), flush=True)
json.dump(out, open("research/is3/ksc_ab.json", "w"), indent=1)
