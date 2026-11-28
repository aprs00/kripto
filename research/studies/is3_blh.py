"""BLH: HL price around the Binance perp listing (exchangeInfo onboardDate) of coins already on HL >= 3 d. HL 4h closes; windows -48..-24 h, -24..0 h,
0..+24 h, +24..+168 h relative to onboardDate (bars aligned to the 4h close at or before each edge); same-coin placebo = the same windows shifted by
-15..-90 d (6 per event). EXPLORE = onboard <= 2025-06-30 unless --confirm. NOT registered. PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_blh"""
import json, glob, os, sys
import numpy as np, pandas as pd

CONFIRM = "--confirm" in sys.argv
CUT = pd.Timestamp("2025-06-30 23:59", tz="UTC")
H = pd.Timedelta(hours=1)
W = {"-48..-24h": (-48, -24), "-24..0h": (-24, 0), "0..+24h": (0, 24), "+1..+7d": (24, 168)}
info = json.load(open("data/bn/live_exchange_info.json"))
ob = {x["symbol"].removesuffix("USDT"): pd.Timestamp(x["onboardDate"], unit="ms", tz="UTC") for x in info["symbols"]
      if x.get("contractType") == "PERPETUAL" and x.get("quoteAsset") == "USDT" and x.get("onboardDate")}
rng = np.random.default_rng(5)


def wret(cl, t0, a, b):
    s = cl[cl.index <= t0 + a * H]; e = cl[cl.index <= t0 + b * H]
    if not len(s) or not len(e) or (t0 + a * H) - s.index[-1] > 4 * H or (t0 + b * H) - e.index[-1] > 4 * H:
        return np.nan
    return float(e.iloc[-1] / s.iloc[-1] - 1)


rows, plc = [], []
for f in glob.glob("data/hl/candles_4h/*.parquet"):
    hc = os.path.basename(f)[:-8]
    bnn = "1000" + hc[1:] if hc.startswith("k") and hc[1:2].isupper() else hc
    if bnn not in ob:
        continue
    t0 = ob[bnn]
    d = pd.read_parquet(f, columns=["t", "c"]); cl = pd.Series(d.c.to_numpy(), pd.to_datetime(d.t, unit="ms", utc=True) + 4 * H).sort_index()
    if cl.index.min() > t0 - 72 * H or (t0 > CUT) != CONFIRM or t0 > pd.Timestamp.now(tz="UTC") - pd.Timedelta(days=8):
        continue
    r = {"coin": hc, "onboard": str(t0), "year": t0.year, "half": "H1" if t0.month <= 6 else "H2"}
    for k, (a, b) in W.items():
        r[k] = wret(cl, t0, a, b)
    rows.append(r)
    for _ in range(6):
        t1 = t0 - pd.Timedelta(hours=int(rng.integers(15 * 24, 90 * 24)))
        if cl.index.min() > t1 - 72 * H:
            continue
        plc.append({k: wret(cl, t1, a, b) for k, (a, b) in W.items()})
R, P = pd.DataFrame(rows), pd.DataFrame(plc)
out = {"sample": "confirm" if CONFIRM else "explore", "n": len(R), "placebo_n": len(P)}
for k in W:
    x, y = R[k].dropna(), P[k].dropna()
    out[k] = {"n": len(x), "mean%": round(x.mean() * 100, 2), "median%": round(x.median() * 100, 2), "t": round(float(x.mean() / (x.std() / np.sqrt(len(x)))), 2) if len(x) > 2 else None,
              "placebo_mean%": round(y.mean() * 100, 2), "placebo_median%": round(y.median() * 100, 2),
              "by_period": {f"{yy}{hh}": [int(len(g[k].dropna())), round(float(g[k].mean() * 100), 2), round(float(g[k].median() * 100), 2)] for (yy, hh), g in R.groupby(["year", "half"])}}
print(json.dumps(out, indent=1))
json.dump(out, open(f"research/is3/{'blh_confirm' if CONFIRM else 'blh_a'}.json", "w"), indent=1)
