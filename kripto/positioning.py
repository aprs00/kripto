# MERGE NOTE 2026-12-22 ([pc] session, commit 912d78d): the 13:58 server research session built the same book in parallel. On conflict keep ONE
# implementation; whichever it is, these two must survive: (1) config "band": 0 -> venue_bn.reb(band=...) -> paper.rebalance: the study had no
# no-trade band, and the default 1 % of equity ($20) would swallow the $12 thirds of the 3-day hold; (2) config "no_klines" -> held_coins(skip):
# ~66 small coins must not join the shared Binance panel the other strategies rank (the PCS lesson of 12-06). Then delete this note.
"""T6L (2026-12-22): live weights of the HL top-account positioning signal, traded on Binance (config entry positioning@bn).

Frozen rule (research/studies/is3_t6b.signal_x + is3_t6d.weights form hold3; explore 2026-11-10..12-07 only, confirm = T6C 2027-02-07; do not tune):
  x(coin, day)  = mean over the day's hourly snapshots (data/hl/positions) of sum(sign(szi) x value) / sum(value) over accounts holding the coin (>= 3);
  day's weights = long the top / short the bottom quintile by x, equal weight, gross 1, among coins with HL 30-d ADV < $5M and a trading Binance perp;
  target        = mean of the last three days' weights (3-day overlapping hold), decided once a day at the 00:00 UTC close.
One difference from the study: HL ADV runs through day D-1, because day D's HL candle is still partial when the 00:xx step trades.
Missing or thin snapshots raise: compute_targets logs an ERROR event (the watchdog sees it) and the book HOLDS; it is never flattened by missing data.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from . import data

ADV_MAX, HOLD, MIN_COINS, MIN_ACCOUNTS, MIN_HOURS = 5e6, 3, 20, 3, 12


def bn_coin(coin: str) -> str:
    """HL coin -> Binance coin name (kPEPE -> 1000PEPE), as is3_t6b.bn_symbol."""
    return "1000" + coin[1:] if coin.startswith("k") and coin[1:2].isupper() else coin


def day_x(path) -> tuple[pd.Series, int]:
    """x per HL coin for one day file, and the number of hours with a snapshot."""
    rows = []
    with open(path) as fh:
        for line in fh:
            try:
                r = json.loads(line)
            except ValueError:
                continue                       # a torn line of the collector
            for p in r.get("pos") or []:
                try:
                    rows.append((int(r["ts"] // 3600), r["user"], p[0], np.sign(float(p[1])) * float(p[3]), float(p[3])))
                except (KeyError, TypeError, ValueError, IndexError):
                    pass
    d = pd.DataFrame(rows, columns=["hour", "user", "coin", "sv", "value"])
    g = d.groupby(["hour", "coin"]).agg(net=("sv", "sum"), gross=("value", "sum"), n=("user", "nunique"))
    g = g[g.n >= MIN_ACCOUNTS]
    return (g.net / g.gross).groupby("coin").mean(), int(d.hour.nunique())


def quintile(x: pd.Series) -> pd.Series:
    o = x.dropna().sort_values(kind="stable").index
    n = len(o) // 5
    w = pd.Series(0.0, index=o)
    if len(o) < MIN_COINS:
        raise ValueError(f"positioning: only {len(o)} coins with a signal")
    w[o[-n:]], w[o[:n]] = .5 / n, -.5 / n
    return w


def targets(day: pd.Timestamp, hl_volume: pd.DataFrame, tradable: set[str], pos_dir=None) -> pd.Series:
    """Target weights (Binance coin names) decided at the end of UTC day `day`."""
    pos_dir = pos_dir or data.DATA / "hl" / "positions"
    parts = []
    for k in range(HOLD):
        d = day - pd.Timedelta(days=k)
        f = pos_dir / f"{d:%Y-%m-%d}.jsonl"
        if not f.exists():
            if k == 0:
                raise FileNotFoundError(f"positioning: no snapshots for {d:%Y-%m-%d}")
            continue
        x, hours = day_x(f)
        if k == 0 and hours < MIN_HOURS:
            raise ValueError(f"positioning: only {hours} h of snapshots on {d:%Y-%m-%d}")
        v = hl_volume[hl_volume.index < d]
        if not len(v) or d - v.index[-1] > pd.Timedelta(days=3):
            raise ValueError(f"positioning: HL daily volume is stale (last {v.index[-1] if len(v) else None})")
        adv = v.iloc[-30:].mean().where(v.iloc[-30:].notna().sum() >= 10)
        ok = adv.index[(adv < ADV_MAX) & (v.iloc[-1] > 0)]
        x = x[[c for c in x.index if c in ok and bn_coin(c) in tradable]]
        parts.append(quintile(x))
    w = pd.concat(parts, axis=1).fillna(0.0).mean(axis=1)
    return w.rename(index=bn_coin)


def tradable_bn() -> set[str]:
    info = json.loads((data.DATA / "bn" / "live_exchange_info.json").read_text())
    return {s["symbol"].removesuffix("USDT") for s in info["symbols"]
            if s.get("contractType") == "PERPETUAL" and s.get("quoteAsset") == "USDT" and s.get("status") == "TRADING"}
