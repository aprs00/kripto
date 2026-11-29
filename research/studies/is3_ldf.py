"""LDF (insilico 11-29): power of a forward clause on ladder@bn's live fills. Backtest per-fill net returns 2024-26 from data/is3/ladtop_c + ladtop_v (frozen T1
k30, causal top-20, 60-min taker exit; h60 - costs: maker 2 bp in + taker 5 bp + modelled slip out), resampled by whole days (fills cluster in batches).
Live: shadow:ladder@bn round trips from state/paper.db. Descriptive, NOT registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_ldf -> research/is3/ldf_abc.json"""
import json, sqlite3
import numpy as np, pandas as pd

bt = pd.concat([pd.read_parquet(f"data/is3/{f}.parquet") for f in ("ladtop_c", "ladtop_v")])
bt["net"] = bt.h60 - 2e-4 - 5e-4 - bt.slip.fillna(0)
bt["dayk"] = pd.to_datetime(bt.time).dt.floor("D")
days = (pd.to_datetime(bt.time).max() - pd.to_datetime(bt.time).min()).days
B = {"n": len(bt), "fills_per_week": round(len(bt) / days * 7, 2), "mean_bp": round(bt.net.mean() * 1e4, 1), "median_bp": round(bt.net.median() * 1e4, 1),
     "sd_bp": round(bt.net.std() * 1e4, 1), "fill_days": int(bt.dayk.nunique()), "fills_per_fill_day": round(len(bt) / bt.dayk.nunique(), 2)}
con = sqlite3.connect("file:state/paper.db?mode=ro", uri=True)
f = pd.read_sql("select ts, coin, size, px, fee, reason from fills where book='shadow:ladder@bn' order by ts", con)
trips = []
for coin, g in f.groupby("coin"):
    buys = g[g.reason.str.startswith("ladder bid")]; sells = g[g.reason == "ladder exit"]
    for (_, b), (_, s) in zip(buys.iterrows(), sells.iterrows()):
        gross = s.px / b.px - 1; notional = b["size"] * b.px   # b.size would be the row length (pandas)
        trips.append({"coin": coin, "in": b.ts, "out": s.ts, "gross_bp": round(gross * 1e4, 1), "net_bp": round((gross - (b.fee + s.fee) / notional) * 1e4, 1),
                      "fee_in_bp": round(b.fee / notional * 1e4, 2), "fee_out_bp": round(s.fee / (abs(s["size"]) * s.px) * 1e4, 2)})
T = pd.DataFrame(trips).sort_values("in")
live_days = (pd.Timestamp.now(tz="UTC") - pd.Timestamp("2026-11-23", tz="UTC")).days
L = {"trips": T.to_dict("records"), "n": len(T), "fills_per_week": round(len(T) / max(live_days, 1) * 7, 2), "mean_net_bp": round(float(T.net_bp.mean()), 1) if len(T) else None,
     "median_net_bp": round(float(T.net_bp.median()), 1) if len(T) else None}
rng = np.random.default_rng(29)
groups = [g.net.to_numpy() for _, g in bt.groupby("dayk")]


def sim(n_fills, shift=0.0, reps=4000):
    """mean net per fill after drawing whole fill-days until >= n_fills fills; shift moves every fill's return (null / haircut)."""
    out = np.empty(reps)
    for r in range(reps):
        acc, k = [], 0
        while k < n_fills:
            g = groups[rng.integers(len(groups))]; acc.append(g); k += len(g)
        x = np.concatenate(acc)[:n_fills] + shift
        out[r] = x.mean()
    return out


m = bt.net.mean(); P = {}
for n in (20, 40, 60, 100):
    true_bt = sim(n); null = sim(n, -m); hair = sim(n, 116e-4 - 7e-4 - m)    # one-bar-late gross ~116 bp (E2b) minus ~7 bp costs
    P[n] = {"P_fail_if_backtest_true(mean<=0)": round(float((true_bt <= 0).mean()), 3), "P_fail_if_one_bar_late_true": round(float((hair <= 0).mean()), 3),
            "P_pass_if_zero_edge(mean>0)": round(float((null > 0).mean()), 3),
            "null_p90_bp": round(float(np.quantile(null, .9)) * 1e4, 1), "null_p95_bp": round(float(np.quantile(null, .95)) * 1e4, 1),
            "P_fail_if_one_bar_late_true_at_null_p90": round(float((hair <= np.quantile(null, .9)).mean()), 3),
            "disaster_bar_bp(5 % false-fail under one-bar-late)": round(float(np.quantile(hair, .05)) * 1e4, 1), "P_below_disaster_bar_if_zero_edge": round(float((null <= np.quantile(hair, .05)).mean()), 3)}
out = {"backtest": B, "live": L, "power": P}
print(json.dumps({"backtest": B, "live": {k: v for k, v in L.items() if k != "trips"}, "power": P}, indent=1)); print(T.to_string())
json.dump(out, open("research/is3/ldf_abc.json", "w"), indent=1, default=str)
