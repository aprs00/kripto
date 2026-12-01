"""DQMG a (insilico 12-01): which settled Binance USDT perps were MIGRATIONS (a successor perp continues the same asset) rather than delistings?
Settled = SETTLING in the cached exchangeInfo (no request). Successor candidates = perps onboarded in [S - 45 d, S + 7 d]. Match if daily returns over >= 5 overlapping days
correlate > .9, or (no overlap) the price ratio old last close / new first close is within 5 % of a power of 10 (incl. 1). Prints every match for a hand check.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dqmg -> research/is3/dqmg_a.json"""
import json, os
import numpy as np, pandas as pd

D = pd.Timedelta(days=1)
info = json.load(open("data/bn/live_exchange_info.json"))
P = [x for x in info["symbols"] if x.get("contractType") == "PERPETUAL" and x.get("quoteAsset") == "USDT"]
settled = [x for x in P if x["status"] == "SETTLING" and int(x.get("deliveryDate") or 4e12) < 4e12]
notice = {r["sym"] for r in json.load(open("research/is3/dqn.json"))["rows"]}


def daily(sym):
    p = f"data/bn/klines_1d_all/{sym}.parquet"
    if not os.path.exists(p):
        return None
    d = pd.read_parquet(p, columns=["t", "c"]); return pd.Series(d.c.to_numpy(), pd.to_datetime(d.t, unit="ms", utc=True))


rows = []
for x in settled:
    S = pd.Timestamp(int(x["deliveryDate"]), unit="ms", tz="UTC"); old = daily(x["symbol"])
    r = {"sym": x["symbol"], "base": x["baseAsset"], "S": str(S), "in_dqn_notices": x["symbol"] in notice, "matches": []}
    for y in P:
        if y["symbol"] == x["symbol"]:
            continue
        ob = pd.Timestamp(int(y.get("onboardDate") or 0), unit="ms", tz="UTC")
        if not (S - 45 * D <= ob <= S + 7 * D):
            continue
        new = daily(y["symbol"])
        m = {"succ": y["symbol"], "succ_base": y["baseAsset"], "onboard": str(ob)}
        if old is not None and new is not None:
            j = pd.concat([old.pct_change(), new.pct_change()], axis=1, keys=["o", "n"]).dropna()
            if len(j) >= 5:
                m["overlap_days"] = len(j); m["corr"] = round(float(j.o.corr(j.n)), 3)
            elif len(old) and len(new):
                ratio = float(old.iloc[-1] / new.iloc[0]); m["ratio"] = ratio
                m["pow10"] = bool(abs(np.log10(ratio) - round(np.log10(ratio))) < np.log10(1.05))
        if m.get("corr", 0) > .9 or m.get("pow10"):
            r["matches"].append(m)
    rows.append(r)
mig = [r for r in rows if r["matches"]]
out = {"settled": len(rows), "with_successor": len(mig), "of_which_in_dqn_notices": sum(r["in_dqn_notices"] for r in mig),
       "settled_in_dqn": sum(r["in_dqn_notices"] for r in rows), "migrations": mig}
json.dump(out, open("research/is3/dqmg_a.json", "w"), indent=1)
print({k: v for k, v in out.items() if k != "migrations"})
for r in mig:
    print(r["sym"], r["S"][:10], "dqn" if r["in_dqn_notices"] else "-", [(m["succ"], m.get("corr"), round(m.get("ratio", 0), 4), m["onboard"][:10]) for m in r["matches"]])
