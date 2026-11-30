"""DQP b (insilico 11-30): known-answer fixture for the DSQ shadow event book build (12-01 research). Three confirm-sample events through the frozen
is3_dsq2 detect()/trade() (functions copied verbatim; importing is3_dsq2 re-runs it), with every input the build's test needs, plus the study-S vs
exchangeInfo deliveryDate offset over all confirm events (the live ledger uses S = deliveryDate). Not registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dqp -> research/is3/dqp_fixture.json"""
import json
import numpy as np, pandas as pd

H = pd.Timedelta(hours=1)
FEE = 5e-4
src = open("research/studies/is3_dsq2.py").read()
ns = {"np": np, "pd": pd, "H": H, "FEE": FEE}
for name in ("cost", "bucket", "detect", "trade"):
    i = src.index(f"def {name}("); j = src.index("\n\n\n", i)
    exec(src[i:j], ns)
ns["BUCKETS"] = [(-np.inf, -50, "<-50"), (-50, -10, "-50..-10"), (-10, 5, "-10..5"), (5, np.inf, ">5")]

def load(sym):
    d = pd.read_parquet(f"data/bn/klines_1h_all/{sym}.parquet", columns=["t", "c", "qv"]); d.index = pd.to_datetime(d.t, unit="ms", utc=True) + H
    g = pd.read_parquet(f"data/bn/funding_all/{sym}.parquet"); fr = pd.Series(g.fundingRate.to_numpy(), pd.to_datetime(g.time, unit="ms", utc=True)).sort_index()
    return d, fr

conf = pd.DataFrame(json.load(open("research/is3/dsq_confirm.json"))["events_all"])
info = {s["symbol"]: s for s in json.load(open("data/bn/live_exchange_info.json"))["symbols"]}
off = []
for _, r in conf.iterrows():
    s = info.get(r.sym)
    if s:
        off.append((pd.Timestamp(r.S) - pd.Timestamp(s["deliveryDate"], unit="ms", tz="UTC")) / H)
out = {"S_study_minus_deliveryDate_h": {str(k): int(v) for k, v in pd.Series(off).value_counts().items()}, "events": []}
for sym, role in (("SWELLUSDT", "uncrowded winner"), ("HFTUSDT", "uncrowded squeeze loser"), ("DAMUSDT", "funding bucket >5: not traded")):
    d, fr = load(sym)
    live = d[d.qv > 0]; S = live.index[-1]
    A = ns["detect"](d.qv, S); t = ns["trade"](d.c, d.qv, fr, A, S)
    a, b = A + H, S - 24 * H
    ref = conf[conf.sym == sym].iloc[0]
    assert abs(t["pnl"] - ref.pnl) < 1e-4, (sym, t["pnl"], ref.pnl)   # reproduces the confirm run
    out["events"].append({"sym": sym, "role": role, "S_study": str(S), "deliveryDate": str(pd.Timestamp(info[sym]["deliveryDate"], unit="ms", tz="UTC")),
                          "A_detect": str(A), "entry_close": str(a), "exit_close": str(b), "px_entry": float(d.c.loc[a]), "px_exit": float(d.c.loc[b]),
                          "funding_sum": round(float(fr[(fr.index > a) & (fr.index <= b)].sum()), 8), "pre_bp_per_day": round(t["pre_bp"], 4),
                          "bucket": ns["bucket"](t["pre_bp"]), "traded": ns["bucket"](t["pre_bp"]) == "-10..5", "cost_one_way": round(t["cost"], 6),
                          "ret": round(t["ret"], 6), "pnl": round(t["pnl"], 6), "hold_h": t["hold_h"]})
print(json.dumps(out, indent=1))
json.dump(out, open("research/is3/dqp_fixture.json", "w"), indent=1)
