"""SPBN a (insilico 12-27): BN tracker fidelity. Replays split@bn / main_bn exactly as scripts.live_vs_backtest --main does (its own run_replay,
captured), then splits the replay's traded notional per coin into trades live could make and trades below the symbol's MIN_NOTIONAL
(live skips |trade| < max(min_notional, .01 x equity) unless closing; paper.rebalance), and sets live's per-coin turnover from fills next to it.
    PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_spbn      # -> research/is3/spbn_a.json"""
import json

import numpy as np
import pandas as pd

from kripto import paper as P, venue_bn
from scripts import live_vs_backtest as LV

SINCE = pd.Timestamp("2026-12-02", tz="UTC")
CAP = []
_orig = LV.run_replay


def _cap(w, panel, venue, start_bar, risk, eq0, small=False, mult=1.0):
    res, pn = _orig(w, panel, venue, start_bar, risk, eq0, small=small, mult=mult)
    CAP.append((eq0, res))
    return res, pn


def main():
    LV.run_replay = _cap
    LV.main(["main_bn", "split@bn"], since=str(SINCE.date()), mains=True)
    filt = venue_bn.symbol_filters(None, max_age_h=1e9)
    c = LV._db()
    books = {}
    for b in ("main_bn", "split@bn"):
        books[float(pd.read_sql("select start_equity from books where name=?", c, params=(b,)).iloc[0, 0])] = b
    out = {}
    for eq0, res in CAP:
        b = books.get(eq0, str(eq0))
        w = res.weights.loc[res.weights.index >= SINCE]
        dw = w.diff().abs() * eq0                                   # $ traded per coin per bar (eq0 constant: approximation)
        held = w.shift(1).abs() > 0
        closing = (w == 0) & held
        mins = pd.Series({k: max(v["min_notional"], .01 * eq0) for k, v in filt.items()}).reindex(dw.columns).fillna(max(5.0, .01 * eq0))
        small = (dw > 0) & (dw < mins.to_numpy()) & ~closing
        tot = float(dw.sum().sum())
        below = float(dw.where(small, 0).sum().sum())
        per = pd.DataFrame({"replay_usd": dw.sum(), "below_min_usd": dw.where(small, 0).sum(), "min": mins})
        f = pd.read_sql("select ts, coin, size, px, reason from fills where book=? and ts>=?", c, params=(b, SINCE.isoformat()))
        f = f[f.reason.fillna("").str.startswith("bar")]
        per["live_usd"] = (f.size.abs() * f.px).groupby(f.coin).sum().reindex(per.index).fillna(0)
        per["gap"] = per.replay_usd - per.live_usd
        per = per.sort_values("gap", ascending=False)
        out[b] = {"eq0": eq0, "replay_traded_usd": round(tot, 0), "live_traded_usd": round(float(per.live_usd.sum()), 0),
                  "replay_below_symbol_min_usd": round(below, 0), "share_of_gap_below_min": round(below / max(tot - per.live_usd.sum(), 1e-9), 2),
                  "n_trades_below_min": int(small.sum().sum()),
                  "top_gap_coins": per.head(8).round(1).reset_index().values.tolist()}
        print(b, json.dumps(out[b]), flush=True)
    json.dump(out, open("research/is3/spbn_a.json", "w"), indent=1)


if __name__ == "__main__":
    main()
