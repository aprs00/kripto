"""LBH (insilico 11-29): HL daily prices around the coin's Binance USDT-M perp launch (onboardDate from data/bn/live_exchange_info.json), coins with >= 14 d of HL history before it.
Windows (daily closes, launch day L = the UTC day of onboardDate): pre = close L-4 -> close L-1, launch = close L-1 -> close L+1, post = close L+1 -> close L+7, all simple returns minus the
HL equal-weight universe (coins with a bar both days). Placebo: same coins, 10 random days each >= 30 d away from L. Descriptive, NOT registered.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_lbh -> research/is3/lbh_ab.json"""
import json, glob, os
import numpy as np, pandas as pd
D = pd.Timedelta(days=1)
closes = {}
for f in glob.glob("data/hl/candles_1d/*.parquet"):
    x = pd.read_parquet(f, columns=["t", "c", "v"]); x = x[x.v > 0]
    if len(x):
        closes[os.path.basename(f)[:-8]] = pd.Series(x.c.to_numpy(), pd.to_datetime(x.t, unit="ms", utc=True).dt.normalize())
C = pd.DataFrame(closes).sort_index()
V = {k: v for k, v in []}
mkt = C.pct_change(fill_method=None)
info = json.load(open("data/bn/live_exchange_info.json"))


def hl(sym):
    b = sym[:-4]
    return "k" + b[4:] if b.startswith("1000") else b


def rel(c, a, b):
    """coin simple return close a -> close b minus the equal-weight HL return over the same days (compounded per day)."""
    if a not in C.index or b not in C.index or pd.isna(C.at[a, c]) or pd.isna(C.at[b, c]):
        return np.nan
    r = C.at[b, c] / C.at[a, c] - 1
    m = (1 + mkt.loc[(mkt.index > a) & (mkt.index <= b)].drop(columns=c).mean(axis=1)).prod() - 1
    return r - m


def wins(c, L):
    return {"pre": rel(c, L - 4 * D, L - D), "launch": rel(c, L - D, L + D), "post": rel(c, L + D, L + 7 * D)}


rng = np.random.default_rng(29)
ev, pl = [], []
for s in info["symbols"]:
    if not s["symbol"].endswith("USDT") or s.get("contractType") != "PERPETUAL" or not s.get("onboardDate"):
        continue
    c = hl(s["symbol"])
    if c not in C:
        continue
    first = C[c].first_valid_index(); L = pd.Timestamp(s["onboardDate"], unit="ms", tz="UTC").normalize()
    if first > L - 14 * D:
        continue
    age = (L - first) / D
    dv = None
    ev.append({"sym": s["symbol"], "L": str(L.date()), "hl_age_d": int(age), **wins(c, L)})
    valid = C[c].dropna().index
    cand = valid[(abs(valid - L) > 30 * D) & (valid > first + 14 * D) & (valid < C.index[-1] - 8 * D)]
    for t in rng.choice(cand, size=min(10, len(cand)), replace=False) if len(cand) else []:
        pl.append({"sym": s["symbol"], **wins(c, pd.Timestamp(t))})
E, P = pd.DataFrame(ev), pd.DataFrame(pl)


def summ(df, k):
    x = df[k].dropna()
    return {"n": int(len(x)), "median%": round(float(x.median() * 100), 2), "mean%": round(float(x.mean() * 100), 2), "pos": int((x > 0).sum()),
            "t": round(float(x.mean() / x.std() * np.sqrt(len(x))), 2) if len(x) > 2 else None, "sd%": round(float(x.std() * 100), 1)}


out = {"events": {k: summ(E, k) for k in ("pre", "launch", "post")}, "placebo": {k: summ(P, k) for k in ("pre", "launch", "post")},
       "by_age": {lab: {k: summ(g, k) for k in ("pre", "launch", "post")} for lab, g in E.groupby(E.hl_age_d > 100)},
       "rows": E.round(4).to_dict("records")}
print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1))
print(E.round(3).to_string())
json.dump(out, open("research/is3/lbh_ab.json", "w"), indent=1, default=str)
