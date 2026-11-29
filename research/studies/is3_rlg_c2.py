"""RLG c2 (insilico 11-29): both main_bn legs on the LIVE BN panel (venue_bn.live_panel, 220 d of 4h bars, recorded universe of the last bar) traded at 4h (= live)
vs the same panel aggregated to 1d (= the research replica, form b showed it equals bnall 1d): realised daily vol, gross, SR of each leg and of the 1/2-1/2 mix.
Short sample (~170 invested days): a vol ratio, not an SR test. PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_rlg_c2 -> research/is3/rlg_c2.json"""
import json
import numpy as np, pandas as pd
from kripto import venue_bn, backtest as bt
from kripto.research import bars_per_day, default_band
from kripto.strategies import REGISTRY, _ffill_targets
from scripts import live_vs_backtest as LV

cfg = json.load(open("config/strategies.json"))
LEGS = {"blend_nested@bn": cfg["blend_nested@bn"], "flow@bn": cfg["flow@bn"]}
univ = LV.recorded_universe("bn"); coins = univ[max(univ)]
P4 = venue_bn.live_panel(coins)
AGG = {"close": "last", "high": "max", "low": "min", "volume": "sum", "taker_buy": "sum", "funding": "sum"}
P4d = {k: v.resample("1D").agg(AGG[k]) for k, v in P4.items()}
nb = P4["close"].notna().resample("1D").sum().max(axis=1); full = nb.index[nb == 6]
P4d = {k: v.loc[v.index.isin(full)] for k, v in P4d.items()}
for k in ("volume", "taker_buy", "funding"):
    P4d[k] = P4d[k].where(P4d["close"].notna())
BURN = 70   # days; without it the 1d book trades its first weeks on a 20-day covariance (mean gross 1.22 vs .65 at steady state)
out, R = {}, {}
for tag, p in (("4h", P4), ("1d", P4d)):
    slip = bt.slippage_model(p["volume"], bars_per_day(p["close"].index))
    for name, sc in LEGS.items():
        w = _ffill_targets(REGISTRY[sc["strategy"]](p, **sc.get("params", {}))).reindex(columns=p["close"].columns).fillna(0.0)
        res = bt.run(w, p["close"], p.get("funding"), slip, band=default_band())
        on = (w.abs().sum(axis=1) > 0).cummax()
        on &= on.index >= p["close"].index[0] + pd.Timedelta(days=BURN)   # covariance (60 d) and ann_vol (min 10 d, hl 20 d) warm-up
        r = (1 + res.returns[on]).resample("1D").prod() - 1
        R[(tag, name)] = r; out.setdefault(name, {})[tag] = {"gross": round(float(res.gross[on].mean()), 3)}
J = pd.DataFrame(R).dropna()
J = J.loc[J.index.isin(full)]
for name in LEGS:
    for tag in ("4h", "1d"):
        x = J[(tag, name)]
        out[name][tag].update({"vol": round(float(x.std() * np.sqrt(365)), 3), "SR": round(float(x.mean() / x.std() * np.sqrt(365)), 2)})
    out[name]["vol_ratio_4h_1d"] = round(out[name]["4h"]["vol"] / out[name]["1d"]["vol"], 2)
for tag in ("4h", "1d"):
    m = 0.5 * J[(tag, "blend_nested@bn")] + 0.5 * J[(tag, "flow@bn")]
    out.setdefault("mix", {})[tag] = {"vol": round(float(m.std() * np.sqrt(365)), 3), "SR": round(float(m.mean() / m.std() * np.sqrt(365)), 2)}
out["mix"]["vol_ratio_4h_1d"] = round(out["mix"]["4h"]["vol"] / out["mix"]["1d"]["vol"], 2)
out["n_days"] = len(J); out["from"] = str(J.index[0].date()); out["to"] = str(J.index[-1].date())
# sampling error of a vol ratio on n days (normal approx, correlated series ignored -> conservative)
out["vol_se_rel"] = round(float(1 / np.sqrt(2 * len(J))), 3)
print(json.dumps(out, indent=1))
json.dump(out, open("research/is3/rlg_c2.json", "w"), indent=1)
