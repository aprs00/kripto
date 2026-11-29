"""DSK (11-29): DSQ event-book hedge design. Descriptive (both samples seen).
a: per uncrowded DSQ event (explore / confirm): raw short P&L vs + long hedge of equal notional in (i) equal-weight top-100 alts by trailing-30-d $vol (ex BTC/ETH/coin),
   (ii) top-10 of those, (iii) BTC x the coin's trailing-30-d hourly beta to BTC (capped [0, 2]). Hedge cost: 2 x (5 bp fee + 3 bp) per basket leg, 2 x 6.5 bp for BTC; hedge
   funding paid by the long leg is charged from each member's funding file.
b: as a book (DSB sizing: 10 % of starting equity per event, max 4 open, first come): hourly P&L summed to UTC days on one clock; SR, max DD, worst 7 d, per-year return.
Detector / trade window copied from is3_dsq2 (as in is3_dsp, whose counts reproduce DSQ exactly). Lean: float32 wide frames, raw series only for delisted coins + BTC.
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_dsk -> research/is3/dsk_ab.json"""
import json, glob, os, resource
import numpy as np, pandas as pd

CUT = pd.Timestamp("2025-06-30 23:59", tz="UTC")
H = pd.Timedelta(hours=1)
FEE = 5e-4


def cost(dv):
    return float(np.clip(3 * np.sqrt(50e6 / max(dv, 1e4)), 1.5, 25.0) / 1e4)


def detect(qv, S):
    base = qv[(qv.index > S - 240 * H - 30 * 24 * H) & (qv.index <= S - 240 * H)]
    if len(base) < 24 * 20:
        return None
    m = float(base.median())
    if m <= 0:
        return None
    w = qv[(qv.index > S - 240 * H) & (qv.index <= S - 24 * H)]
    hit = w[w > 5 * m]
    return hit.index[0] if len(hit) else None


_info = json.load(open("data/bn/live_exchange_info.json"))
TRADING = {x["symbol"] for x in _info["symbols"] if x.get("status") == "TRADING"}
C, Q, RAW, FR = {}, {}, {}, {}
for fp in sorted(glob.glob("data/bn/klines_1h_all/*.parquet")):
    sym = os.path.basename(fp)[:-8]
    d = pd.read_parquet(fp, columns=["t", "c", "qv"]); d.index = pd.to_datetime(d.t, unit="ms", utc=True) + H
    d = d[~d.index.duplicated()]
    if not (d.qv > 0).any():
        continue
    C[sym] = d.c.astype("float32"); Q[sym] = d.qv.astype("float32")
    if sym not in TRADING or sym == "BTCUSDT":
        RAW[sym] = d[["c", "qv"]]
    ff = f"data/bn/funding_all/{sym}.parquet"
    if os.path.exists(ff):
        g = pd.read_parquet(ff, columns=["time", "fundingRate"])
        FR[sym] = pd.Series(g.fundingRate.to_numpy("float32"), pd.to_datetime(g.time, unit="ms", utc=True)).sort_index()
WC = pd.DataFrame(C).sort_index().ffill(limit=72); del C
WQ = pd.DataFrame(Q).reindex(WC.index).fillna(0); del Q
DV30 = WQ.rolling(720, min_periods=480).sum().astype("float32"); del WQ
print("loaded", WC.shape, "rss GB", round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 2), flush=True)
BTC = WC["BTCUSDT"]
now = pd.Timestamp.now(tz="UTC")


def fund_sum(sym, a, b):
    f = FR.get(sym)
    return 0.0 if f is None else float(f[(f.index > a) & (f.index <= b)].sum())


events = []
for sym, d in RAW.items():
    if sym in TRADING or sym not in FR:
        continue
    live = d[d.qv > 0]
    if len(live) < 24 * 200:
        continue
    S = live.index[-1]
    if S > now - pd.Timedelta(days=5):
        continue
    A = detect(d.qv, S)
    if A is None:
        continue
    a, b = A + H, S - 24 * H
    px, fr = d.c, FR[sym]
    if b - a < 12 * H or a not in px.index or b not in px.index:
        continue
    pre = float(fr[(fr.index > a - 72 * H) & (fr.index <= a)].sum() / 3 * 1e4)
    if not (-10 <= pre < 5):
        continue
    dv = float(d.qv[(d.qv.index > a - 168 * H) & (d.qv.index <= a)].sum() / 7)
    c = FEE + cost(dv)
    path = px.loc[a:b]
    if (path <= 0).any():
        continue
    v = DV30.loc[a].drop(["BTCUSDT", "ETHUSDT", sym], errors="ignore").dropna()
    top = v[v > 0].nlargest(100).index
    seg = WC.loc[a:b, top]
    seg = seg.loc[:, seg.iloc[0].notna()]
    rel = seg / seg.iloc[0]
    i100 = rel.ffill().mean(axis=1); i10 = rel[[x for x in top[:10] if x in rel.columns]].ffill().mean(axis=1)
    r = px.pct_change(); rb = BTC.pct_change()
    j = r.loc[a - 720 * H:a].index.intersection(rb.index)
    xx, yy = rb.loc[j].astype(float), r.loc[j].astype(float)
    ok = xx.notna() & yy.notna()
    beta = float(np.clip(np.cov(yy[ok], xx[ok])[0, 1] / xx[ok].var(), 0, 2)) if ok.sum() > 300 else 1.0
    btc = (BTC.loc[a:b] / BTC.loc[a]).reindex(path.index).ffill()
    f_short = fund_sum(sym, a, b)
    f100 = float(np.mean([fund_sum(s, a, b) for s in seg.columns]))
    f10 = float(np.mean([fund_sum(s, a, b) for s in top[:10] if s in rel.columns]))
    fbtc = fund_sum("BTCUSDT", a, b)
    raw = -(path.iloc[-1] / path.iloc[0] - 1) + f_short - 2 * c
    events.append({"sym": sym, "S": S, "a": a, "b": b, "sample": "confirm" if S > CUT else "explore", "beta": beta,
                   "raw": raw, "h100": raw + (i100.iloc[-1] - 1) - f100 - 2 * 8e-4, "h10": raw + (i10.iloc[-1] - 1) - f10 - 2 * 8e-4,
                   "hbtc": raw + beta * (btc.iloc[-1] - 1 - fbtc - 2 * 6.5e-4), "cost": c,
                   # hourly paths for the book (fractions of the position notional)
                   "_p": {"raw": -(path / path.iloc[0] - 1).astype(float), "i100": (i100 - 1).astype(float), "i10": (i10 - 1).astype(float),
                          "btc": beta * (btc - 1).astype(float)}})
print("events", len(events), flush=True)
E = pd.DataFrame([{k: v for k, v in e.items() if k != "_p"} for e in events])


def st(v, days=None):
    v = pd.Series(v).dropna()
    o = {"n": int(len(v)), "mean%": round(v.mean() * 100, 2), "median%": round(v.median() * 100, 2), "sd%": round(v.std() * 100, 1), "worst%": round(v.min() * 100, 1),
         "share_lt_-30": round(float((v < -.3).mean()), 3)}
    if days is not None:
        cl = v.groupby(days.loc[v.index]).mean()
        o["t_day"] = round(float(cl.mean() / (cl.std() / np.sqrt(len(cl)))), 2)
    return o


res = {"a": {}}
E["day"] = E.S.astype(str).str[:10]
for smp, x in E.groupby("sample"):
    res["a"][smp] = {k: st(x[k], x.day) for k in ("raw", "h100", "h10", "hbtc")}
    res["a"][smp]["beta_median"] = round(float(x.beta.median()), 2)
print(json.dumps(res["a"], indent=1), flush=True)

# b: book on one hourly clock
idx = pd.date_range(E.a.min(), E.b.max(), freq="h")
books = {k: pd.Series(0.0, idx) for k in ("raw", "h100", "h10", "hbtc")}
open_until = []
taken = 0
for e in sorted(events, key=lambda e: e["a"]):
    open_until = [t for t in open_until if t > e["a"]]
    if len(open_until) >= 4:
        continue
    open_until.append(e["b"]); taken += 1
    p = e["_p"]
    inc = {"raw": p["raw"].diff().fillna(0)}
    inc["h100"] = inc["raw"] + p["i100"].reindex(p["raw"].index).ffill().diff().fillna(0)
    inc["h10"] = inc["raw"] + p["i10"].reindex(p["raw"].index).ffill().diff().fillna(0)
    inc["hbtc"] = inc["raw"] + p["btc"].reindex(p["raw"].index).ffill().diff().fillna(0)
    # costs at entry, funding + exit cost at exit (simple: lump at b)
    lump = {"raw": e["raw"] - p["raw"].iloc[-1], "h100": e["h100"] - p["raw"].iloc[-1] - p["i100"].iloc[-1], "h10": e["h10"] - p["raw"].iloc[-1] - p["i10"].iloc[-1],
            "hbtc": e["hbtc"] - p["raw"].iloc[-1] - p["btc"].iloc[-1]}
    for k in books:
        books[k] = books[k].add(0.10 * inc[k], fill_value=0)
        books[k].loc[e["b"]] += 0.10 * lump[k]
res["b"] = {"events_taken": taken}
for k, s in books.items():
    dly = s.groupby(s.index.floor("D")).sum()
    dly = dly.reindex(pd.date_range(dly.index.min(), dly.index.max(), freq="D"), fill_value=0)
    eq = (1 + dly).cumprod()
    res["b"][k] = {"SR": round(float(dly.mean() / dly.std() * np.sqrt(365)), 2), "ret_yr%": round(float(dly.mean() * 365 * 100), 1),
                   "maxDD%": round(float((eq / eq.cummax() - 1).min() * 100), 1), "worst7d%": round(float(dly.rolling(7).sum().min() * 100), 1),
                   "by_year%": {int(y): round(float(v.sum() * 100), 1) for y, v in dly.groupby(dly.index.year)},
                   "SR_by_sample": {smp: round(float(v.mean() / v.std() * np.sqrt(365)), 2) for smp, v in (("explore", dly[dly.index <= CUT]), ("confirm", dly[dly.index > CUT]))}}
res["hand"] = E.iloc[0][["sym", "a", "b", "beta", "raw", "h100", "h10", "hbtc"]].astype(str).to_dict()
res["rss_gb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 2)
print(json.dumps(res["b"], indent=1), json.dumps(res["hand"]), res["rss_gb"])
json.dump(res, open("research/is3/dsk_ab.json", "w"), indent=1, default=str)
