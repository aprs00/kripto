"""T7L (insilico 2026-11-30): liquidation-cluster proximity from HL top-account positions (data/hl/positions, liq px = field 6).
Form a: magnet / cascade-touch test. Per coin-hour snapshot h (floored), price px = value/|szi| (mark at snapshot), sigma = std of the coin's
hourly simple returns over the 168 h ending at h (closes <= h) x sqrt(24). Near cluster on a side = positions whose liq px lies within K sigma on that
side (longs below, shorts above). Event = first snapshot of the UTC day with near notional >= MIN_USD on that side (one per coin/side/day).
Level = notional-weighted mean liq px of the near positions. Outcome: does price touch the level in the next 24 h (candles opening h+1 .. h+24)?
Placebo: the mirror level at the same distance on the other side, same hours. Only hours < 2026-12-08 (T6b explore window).
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_t7l a|b|c"""
from __future__ import annotations

import glob
import json
import sys

import numpy as np
import pandas as pd

HI = pd.Timestamp("2026-12-08", tz="UTC")
import os
K = float(os.environ.get("T7L_K", "1.0"))
MIN_USD = float(os.environ.get("T7L_MIN", "100000"))


def load_pos() -> pd.DataFrame:
    rows = []
    for f in sorted(glob.glob("data/hl/positions/2026-*.jsonl")):
        for line in open(f):
            try:
                r = json.loads(line)
            except Exception:
                continue
            for p in r.get("pos") or []:
                try:
                    if p[6] is None:
                        continue
                    sz, val, lq = float(p[1]), float(p[3]), float(p[6])
                    if sz == 0 or lq <= 0:
                        continue
                    rows.append((r["ts"], r["user"], p[0], sz, val, lq))
                except Exception:
                    pass
    d = pd.DataFrame(rows, columns=["ts", "user", "coin", "szi", "value", "liq"])
    d["h"] = pd.to_datetime(d.ts, unit="s", utc=True).dt.floor("1h")
    d = d[d.h < HI]
    d["px"] = d.value / d.szi.abs()
    return d.drop_duplicates(["h", "user", "coin"], keep="last")


def candles(coin: str) -> pd.DataFrame | None:
    try:
        c = pd.read_parquet(f"data/hl/candles_1h/{coin}.parquet")
    except Exception:
        return None
    c.index = pd.to_datetime(c.t, unit="ms", utc=True)          # open time
    return c[["h", "l", "c"]].astype(float)


def events(d: pd.DataFrame) -> pd.DataFrame:
    out = []
    for coin, g in d.groupby("coin"):
        c = candles(coin)
        if c is None or len(c) < 200:
            continue
        ret = c.c.pct_change()
        # sigma at snapshot hour h: returns of candles CLOSING <= h, i.e. opening <= h - 1h
        sig = ret.rolling(168, min_periods=120).std().mul(np.sqrt(24)).shift(1)
        for h, gh in g.groupby("h"):
            if h not in sig.index or not np.isfinite(sig.loc[h]):
                continue
            s, px = float(sig.loc[h]), float(np.median(gh.px))
            dist = (gh.liq - px) / px / s
            for side, m in (("above", (gh.szi < 0) & (dist > 0) & (dist <= K)), ("below", (gh.szi > 0) & (dist < 0) & (dist >= -K))):
                usd = float(gh.value[m].sum())
                if usd < MIN_USD:
                    continue
                lvl = float(np.average(gh.liq[m], weights=gh.value[m]))
                mirror = 2 * px - lvl
                fut = c.loc[(c.index >= h + pd.Timedelta(hours=1)) & (c.index <= h + pd.Timedelta(hours=24))]
                if len(fut) < 20:
                    continue
                hi, lo = fut.h.max(), fut.l.min()
                touch = hi >= lvl if side == "above" else lo <= lvl
                ptouch = lo <= mirror if side == "above" else hi >= mirror
                r24 = fut.c.iloc[-1] / px - 1
                out.append(dict(coin=coin, h=h, day=h.floor("D"), side=side, usd=usd, n_acc=int(gh.user[m].nunique()), px=px, sigma=s,
                                level=lvl, dist_sig=abs(lvl / px - 1) / s, touch=bool(touch), placebo=bool(ptouch),
                                r24_toward=float(r24 if side == "above" else -r24)))
    e = pd.DataFrame(out)
    return e.sort_values("h").drop_duplicates(["coin", "side", "day"], keep="first").reset_index(drop=True) if len(e) else e


def day_t(x: pd.Series, day: pd.Series) -> tuple[float, float, int]:
    m = x.groupby(day).mean()
    return float(x.mean()), float(m.mean() / (m.std() / np.sqrt(len(m)))) if len(m) > 2 and m.std() > 0 else float("nan"), len(m)


def form_a() -> dict:
    d = load_pos()
    e = events(d)
    res = {"positions_rows": len(d), "hours": int(d.h.nunique()), "coins_with_liq": int(d.coin.nunique()), "K_sigma": K, "min_usd": MIN_USD,
           "span": [str(d.h.min()), str(d.h.max())], "n_events": len(e)}
    if len(e):
        diff = e.touch.astype(float) - e.placebo.astype(float)
        mu, t, nd = day_t(diff, e.day)
        res.update(touch=round(e.touch.mean(), 3), placebo=round(e.placebo.mean(), 3), diff=round(mu, 3), day_t=round(t, 2), days=nd,
                   by_side={s: [int(len(g)), round(g.touch.mean(), 3), round(g.placebo.mean(), 3)] for s, g in e.groupby("side")},
                   by_usd_tercile={str(k): [int(len(g)), round(g.touch.mean(), 3), round(g.placebo.mean(), 3)]
                                   for k, g in e.groupby(pd.qcut(e.usd, 3, labels=["low", "mid", "high"], duplicates="drop"), observed=True)},
                   by_dist={str(k): [int(len(g)), round(g.touch.mean(), 3), round(g.placebo.mean(), 3)]
                            for k, g in e.groupby(pd.cut(e.dist_sig, [0, K / 3, 2 * K / 3, K]), observed=True)},
                   coins=e.coin.value_counts().head(10).to_dict(), r24_toward_mean_bp=round(e.r24_toward.mean() * 1e4, 1),
                   r24_toward_day_t=round(day_t(e.r24_toward, e.day)[1], 2),
                   mde80_pp=round(2.8 * float(diff.groupby(e.day).mean().std() / np.sqrt(nd)) * 100, 1) if nd > 2 else None,
                   hand=e.iloc[len(e) // 2].astype(str).to_dict())
    e.to_csv("data/is3/t7l_events.csv", index=False)
    return res


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "a"
    if mode == "a":
        r = form_a()
        json.dump(r, open(os.environ.get("T7L_OUT", "research/is3/t7l_a.json"), "w"), indent=1, default=str)
        print(json.dumps(r, indent=1, default=str))
