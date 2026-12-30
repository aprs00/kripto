"""engine3 (ONE3 form X, 2026-12-29; research/studies/one.py, one2.py, one3.py): three weakly related daily books netted in one Binance account.

  blend (trend + 28-d ranking + new listings), flow (taker buying) and csm (26 ranked daily signals, one ridge model); each scaled to 25 % by its own trailing
  120-d vol, averaged over the legs that exist, then the sum scaled to the account's vol target from its trailing 60-d vol. A coin may be OPENED only on a day it is
  among the TOP most traded. Limits (name caps, gross) are applied by the engine (paper.apply_risk), as research's live_clip.
The model's 26 weights are fitted on bnall once a month by scripts.one_refit and committed nowhere: config/one_beta.json (data through the first of the month only).
Input = the research panel itself (bnall, every Binance perp) plus the day that just closed, fetched after 00:00 UTC (live_panel). First version (2026-12-29) took the trader's 4h
panel of today's 100 most traded coins: 21 of the 100 coins the model ranks were missing, and so were the coins that had been in the list on earlier days; live and tested targets correlated
.86 instead of 1 (found 12-30). daily() still turns a 4h panel into days (tests, checks).
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

BETA = Path(__file__).resolve().parents[1] / "config" / "one_beta.json"
H, N, KEEP, TOP, CAP, AGE = 5, 15, 35, 100, .047, 200
FIT_FROM = "2020-06-01"
FLOW = {"lookback": 3, "cap": 0.05}      # flow@bn's live config, frozen here so a change there cannot move this account


HIST = 400          # days of the research panel used live (90-d features + 120-d vol scaling + the hysteresis path; age is capped at AGE)
_live: dict = {}


def live_panel(day: pd.Timestamp, bn=None, hist: dict | None = None, now: pd.Timestamp | None = None) -> dict:
    """Research panel through `day` (a UTC day that has closed). Days bnall does not hold yet are fetched from the public fapi: daily klines of every coin that can matter (160 most traded
    today or over 30 days, listed < 75 days, or not in bnall yet) and all funding prints. Raises rather than trading on a partial panel; the trader then retries next hour."""
    from . import data
    if day in _live and hist is None:
        return _live[day]
    now = now or pd.Timestamp.now("UTC")
    if hist is None:
        if (data.DATA / ".refreshing_bnall").exists():
            raise RuntimeError("bnall is being refreshed")
        hist = data.load_panel("bnall", "1d")
    p = {k: v.loc[v.index <= day].iloc[-HIST:] for k, v in hist.items()}
    last = p["close"].index[-1]
    if day - last > pd.Timedelta(days=7):
        raise RuntimeError(f"bnall ends {last.date()}, too old for {day.date()}")
    if last < day:
        if bn is None:
            from .bn import BN
            bn = BN(min_interval=1.0)
        p = _extend(p, last, day, bn, now)
    n = int(p["close"].iloc[-1].notna().sum())
    if p["close"].index[-1] != day or n < TOP or not np.isfinite(p["close"]["BTC"].iloc[-1]):
        raise RuntimeError(f"incomplete panel for {day.date()}: {n} coins")
    _live.clear()
    _live[day] = p
    return p


def _extend(p: dict, last: pd.Timestamp, day: pd.Timestamp, bn, now: pd.Timestamp) -> dict:
    from . import data, positioning as PO
    ms = lambda t: int(t.timestamp() * 1000)
    D1 = pd.Timedelta(days=1)
    stocks = {s.removesuffix("USDT") for s in data.bn_tradfi()}
    ok = PO.tradable_bn() - stocks
    vol = pd.Series({t["symbol"].removesuffix("USDT"): float(t["quoteVolume"]) for t in bn.ticker_24h() if t["symbol"].endswith("USDT")})
    seen = p["close"].notna().sum()
    want = set(vol[[c for c in vol.index if c in ok]].nlargest(160).index) | set(p["volume"].iloc[-30:].mean().nlargest(160).index) | set(seen[(seen > 0) & (seen < 75)].index) \
        | (ok - set(p["close"].columns)) | {"BTC"}
    col = {"close": 4, "high": 2, "low": 3, "volume": 7, "taker_buy": 10}
    new = {k: {} for k in col}
    for c in sorted(want & ok):
        old = c in seen.index and seen[c] > 0
        rows = bn.klines(c + "USDT", "1d", start_ms=ms(last + D1) if old else ms(day - 98 * D1), limit=99)
        rows = [r for r in rows if int(r[6]) < ms(now) and int(r[0]) <= ms(day) and float(r[7]) > 0]
        if rows:
            t = pd.to_datetime([int(r[0]) for r in rows], unit="ms", utc=True)
            for k, i in col.items():
                new[k][c] = pd.Series([float(r[i]) for r in rows], t)
    fr, a, end = [], ms(last + D1), ms(day + D1)
    while True:                                                  # prints of every symbol, oldest first, 1000 a page; one at tau pays for the period ending at tau
        page = bn.get("/fapi/v1/fundingRate", {"startTime": a, "endTime": end, "limit": 1000})
        fr += page
        if len(page) < 1000:
            break
        b = max(int(x["fundingTime"]) for x in page)
        a = b if b > a else b + 1
    for c in sorted(set(new["close"]) - set(p["close"].columns)):          # a coin bnall does not know yet: its earlier prints too
        fr += [{**x, "symbol": c + "USDT"} for x in bn.funding_rate(c + "USDT", ms(day - 98 * D1), ms(last + D1))]
    f = pd.DataFrame([(x["symbol"].removesuffix("USDT"), int(x["fundingTime"]), float(x["fundingRate"])) for x in fr if x["symbol"].endswith("USDT")], columns=["c", "t", "r"]).drop_duplicates(["c", "t"])
    f["d"] = pd.to_datetime(f.t - 1, unit="ms", utc=True).dt.floor("1D")
    new["funding"] = f.pivot_table(index="d", columns="c", values="r", aggfunc="sum")
    idx = pd.date_range(p["close"].index[0], day, freq="1D")
    out = {}
    for k, v in p.items():
        x = new[k] if k == "funding" else pd.DataFrame(new[k])
        cols = list(v.columns) + sorted(set(x.columns) - set(v.columns)) if k != "funding" else None
        out[k] = v.reindex(index=idx, columns=cols if cols else v.columns).combine_first(x.reindex(index=idx))
    cols = list(out["close"].columns)
    return {k: v.reindex(columns=cols).astype(float) for k, v in out.items()}


def daily(panel: dict) -> dict:
    """4h bars -> complete UTC days (the day's 20:00 bar is there). A daily panel is returned unchanged."""
    c = panel["close"]
    if len(c) < 2 or c.index.to_series().diff().median() >= pd.Timedelta(days=1):
        return panel
    d = c.index.floor("1D")
    full = c.index[c.index.hour == 20].floor("1D")
    how = {"close": "last", "high": "max", "low": "min", "volume": "sum", "taker_buy": "sum", "funding": "sum"}
    out = {}
    for k, v in panel.items():
        if k in how:
            g = v.groupby(d)
            out[k] = (getattr(g, how[k])(min_count=1) if how[k] == "sum" else getattr(g, how[k])()).reindex(full)
    # a coin counts on a day only if its last 4h bar traded (as a daily candle that closed)
    last = c[c.index.hour == 20]
    out["close"] = out["close"].where(last.set_axis(last.index.floor("1D")).reindex(full).notna())
    return out


def features(p: dict) -> tuple[dict, pd.DataFrame]:
    c, v, f, tb = p["close"], p["volume"], p["funding"].fillna(0.0), p["taker_buy"]
    r = c.pct_change(fill_method=None)
    F = {f"ret{n}": c / c.shift(n) - 1 for n in (1, 3, 7, 14, 28, 90)}
    F |= {f"vol{n}": r.rolling(n, min_periods=n // 2).std() for n in (14, 60)}
    F["max28"], F["skew28"] = r.rolling(28, min_periods=14).max(), r.rolling(28, min_periods=14).skew()
    F |= {f"dist{n}": c / p["high"].rolling(n, min_periods=n // 2).max() - 1 for n in (28, 90)}
    F["range14"] = ((p["high"] - p["low"]) / c).rolling(14, min_periods=7).mean()
    F |= {f"fund{n}": f.rolling(n, min_periods=1).mean().where(c.notna()) for n in (1, 3, 14)}
    F["fund_chg"] = F["fund3"] - F["fund14"]
    im = 2 * tb / v.where(v > 0) - 1
    F |= {f"flow{n}": im.rolling(n, min_periods=max(1, n // 2)).mean() for n in (1, 3, 14)}
    m = lambda n: v.rolling(n, min_periods=n // 2 or 1).mean()
    F["vsurge1"], F["vsurge7"] = v / m(30), m(7) / m(60)
    F["amihud"] = (r.abs() / v.where(v > 0)).rolling(30, min_periods=15).mean()
    F["dvol"] = m(30)
    n = c.notna().cumsum()
    F["age"] = n.where(c.notna()).clip(upper=AGE)
    b = r["BTC"]
    F["beta60"] = r.rolling(60, min_periods=30).cov(b).div(b.rolling(60, min_periods=30).var(), axis=0)
    uni = F["dvol"].where(c.notna() & (n >= 60)).rank(axis=1, ascending=False) <= TOP
    return F, uni


def ranks(F: dict, uni: pd.DataFrame) -> np.ndarray:
    n = uni.sum(axis=1).clip(lower=2)
    return np.stack([((x.where(uni).rank(axis=1) - 1).div(n - 1, axis=0) - .5).fillna(0.0).to_numpy(np.float32) for x in F.values()], axis=2)


def fit(p: dict, asof: pd.Timestamp) -> dict:
    """Ridge weights known at the close before `asof` (the first of a month): only days whose 5-day target had ended by then."""
    p = {k: v.loc[v.index < asof] for k, v in p.items()}
    c = p["close"]
    F, uni = features(p)
    vol = F["vol60"].to_numpy(float)
    X = ranks(F, uni)
    hold = (c.pct_change(fill_method=None) - p["funding"].fillna(0.0)).fillna(0.0)
    fwd = hold[::-1].rolling(H, min_periods=H).sum()[::-1].shift(-1).where(c.notna() & uni)
    Y = fwd.sub(fwd.mean(axis=1), axis=0).to_numpy(float) / np.where(vol > 0, vol, np.nan)
    ok = uni.to_numpy() & np.isfinite(Y)
    K = X.shape[2]
    A, b = np.zeros((K, K)), np.zeros(K)
    for t in range(c.index.searchsorted(pd.Timestamp(FIT_FROM, tz="UTC")), len(c) - H):
        m = ok[t]
        if m.sum() >= 30:
            x = X[t, m].astype(float)
            A += x.T @ x
            b += x.T @ Y[t, m]
    w = np.linalg.solve(A + np.eye(K) * .01 * np.trace(A) / K, b)
    return {"asof": str(asof.date()), "features": list(F), "beta": [float(z) for z in w]}


def csm_book(p: dict, beta: dict) -> pd.DataFrame:
    """15 long / 15 short with hysteresis (a name stays until it leaves the best / worst 35), 1/vol sizes, each side .5, a name <= CAP."""
    c = p["close"]
    F, uni = features(p)
    if list(F) != beta["features"]:
        raise ValueError("one_beta.json was fitted on other features: run scripts.one_refit")
    vol = F["vol60"].to_numpy(float)
    X, U = ranks(F, uni), uni.to_numpy()
    q = np.where(U, X @ np.asarray(beta["beta"], dtype=float), np.nan)
    S, L, Q = np.zeros(q.shape), set(), set()
    for t in range(len(q)):
        g = np.flatnonzero(np.isfinite(q[t]))
        if len(g) < 2 * KEEP:
            L, Q = set(), set()
            continue
        o = g[np.argsort(q[t][g])]
        L, Q = L & set(o[-KEEP:]), Q & set(o[:KEEP])
        for j in o[::-1]:
            if len(L) >= N:
                break
            L.add(j)
        for j in o:
            if len(Q) >= N:
                break
            Q.add(j)
        S[t, list(L)], S[t, list(Q)] = 1, -1
    iv = np.where(S != 0, 1 / np.where(vol > 0, vol, np.nan), 0.0)
    iv = np.where(np.isfinite(iv), iv, 0.0)
    W = np.zeros_like(iv)
    for sg in (1, -1):
        a = np.where(S == sg, iv, 0.0)
        W += sg * np.minimum(.5 * a / np.maximum(a.sum(1, keepdims=True), 1e-12), CAP)
    return pd.DataFrame(W, c.index, c.columns)


def legs(p: dict, beta: dict) -> dict[str, pd.DataFrame]:
    from .strategies import REGISTRY
    c = p["close"]
    out = {"csm": csm_book(p, beta)}
    ok = (p["volume"].rank(axis=1, ascending=False) <= TOP).to_numpy() | (c.columns == "BTC")[None, :]
    for k, par in (("blend", {}), ("flow", FLOW)):
        w = np.nan_to_num(REGISTRY[k](p, **par).reindex(index=c.index, columns=c.columns).ffill().to_numpy())
        on, o = np.zeros(w.shape[1], bool), np.zeros_like(w)
        for t in range(len(w)):
            on = (w[t] != 0) & (on | ok[t])
            o[t] = np.where(on, w[t], 0.0)
        out[k] = pd.DataFrame(o, c.index, c.columns)
    return out


def combine(L: dict[str, pd.DataFrame], hold: np.ndarray, target_vol: float) -> pd.DataFrame:
    def scaled(w, target, n, lo, hi):
        s = pd.Series((w.shift(1).fillna(0.0).to_numpy() * hold).sum(1), w.index)
        sd = s.where(s != 0).rolling(n, min_periods=20).std() * 365 ** .5
        return w.mul((target / sd).clip(lo, hi).fillna(1.0), axis=0)
    S = {k: scaled(w, .25, 120, .3, 3.0) for k, w in L.items()}
    n = sum((w.abs().sum(axis=1) > 0).astype(float) for w in S.values()).clip(lower=1)
    return scaled(sum(S.values()).div(n, axis=0), target_vol, 60, .3, 4.0)


def weights(panel: dict, target_vol: float, beta: dict | None = None) -> pd.DataFrame:
    """Daily target weights (before the engine's limits) for every complete UTC day in the panel."""
    p = daily(panel)
    beta = beta or json.loads(BETA.read_text())
    hold = (p["close"].pct_change(fill_method=None).fillna(0.0) - p["funding"].fillna(0.0)).to_numpy()
    return combine(legs(p, beta), hold, target_vol)
