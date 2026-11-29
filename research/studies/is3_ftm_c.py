"""FTM c (insilico 11-29): research replica's funding (bt.run res.funding on bnall 1d, LDD c composition by date, x1.156 from 11-26) vs live main_bn funding per day (ledger / equity),
11-12..11-27. Sum, corr, and the coins behind the largest gaps (replica per-coin funding = held weight x daily funding sum; live per coin from the ledger).
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_ftm_c -> research/is3/ftm_c.json"""
import json, sqlite3
import numpy as np, pandas as pd
from kripto import backtest as bt, data
from kripto.research import default_band, venue_fee
from kripto.strategies import REGISTRY, _ffill_targets

cfg = json.load(open("config/strategies.json"))
p = data.load_panel("bnall", "1d"); cols = p["close"].columns
W = lambda fn, prm: _ffill_targets(REGISTRY[fn](p, **prm)).reindex(columns=cols).fillna(0.0)
old = (W("flow", cfg["flow@bn"]["params"]) + W("xsmom", cfg["xsmom@bn"]["params"]) + W("blend", {})) / 3
now = 0.5 * W("flow", cfg["flow@bn"]["params"]) + 0.5 * W("blend", cfg["blend_nested@bn"]["params"])
cut = pd.Timestamp("2026-11-26", tz="UTC")
w = old.where(np.broadcast_to((old.index < cut)[:, None], old.shape), now * 1.156)
fu = p["funding"].reindex(index=p["close"].index, columns=cols)
res = bt.run(w, p["close"], fu, bt.slippage_model(p["volume"], 1), band=default_band(), fee=venue_fee("bnall"))
H = res.weights.astype(float)
days = pd.date_range("2026-11-12", "2026-11-27", tz="UTC")
rep_coin = (-(H * fu.fillna(0))).loc[days]
con = sqlite3.connect("file:state/paper.db?mode=ro", uri=True)
L = pd.read_sql("select ts, coin, amount from funding where book='main_bn'", con); L["ts"] = pd.to_datetime(L.ts, utc=True, format="mixed")
E = pd.read_sql("select ts, equity from equity where book='main_bn'", con); E["ts"] = pd.to_datetime(E.ts, utc=True, format="mixed")
eqd = E.set_index("ts").equity.resample("1D").first().reindex(days)
L["day"] = (L.ts - pd.Timedelta(milliseconds=1)).dt.floor("1D")          # research convention: a print pays for the period ending at it
live_coin = L.pivot_table(index="day", columns="coin", values="amount", aggfunc="sum").reindex(days).fillna(0).div(eqd, axis=0)
lv, rp = live_coin.sum(axis=1), rep_coin.sum(axis=1)
gap = (live_coin.sum() - rep_coin.sum().reindex(live_coin.columns).fillna(0))
allc = sorted(set(live_coin.columns) | set(rep_coin.columns[rep_coin.abs().sum() > 0]))
g2 = (live_coin.reindex(columns=allc).fillna(0).sum() - rep_coin.reindex(columns=allc).fillna(0).sum()).sort_values()
out = {"days": len(days), "live_sum_bp": round(float(lv.sum() * 1e4), 1), "replica_sum_bp": round(float(rp.sum() * 1e4), 1), "corr_daily": round(float(lv.corr(rp)), 2),
       "largest_gaps_bp": {k: round(float(v * 1e4), 2) for k, v in pd.concat([g2.head(4), g2.tail(4)]).items()},
       "by_day_bp": {str(d.date()): [round(float(a * 1e4), 2), round(float(b * 1e4), 2)] for d, a, b in zip(days, lv, rp)}}
print(json.dumps(out, indent=0))
json.dump(out, open("research/is3/ftm_c.json", "w"), indent=1)
