"""LOT (insilico 2027-01-01): what Binance lots and minimum orders cost the conquer books at $1,000 (CFW: conquer@bn never holds its $60 BTC).
Live rule for a position opened from flat (paper.rebalance + venue_bn.round_step): size = target rounded TOWARD ZERO to the step; not sent if its notional <
max(venue minimum, band .01 x equity). Research replica: band only (no lots). Path effects (existing positions, hysteresis) ignored: an upper bound on the gap.
  a: the 12-31 stored targets, both vols, at $1,000 and today's steps/minima (venue_bn cache, no request): lost gross share, by coin.
  b: one.weights over the last 365 days of bnall (current fit; price + funding return of the next day): daily lost gross share, SR / ann with vs without the lot rule.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_lot -> research/is3/lot_ab.json"""
import json
import math
import resource

import numpy as np
import pandas as pd

from kripto import data, one
from kripto import paper as P
from kripto.venue_bn import symbol_filters

EQ, BAND = 1000.0, .01


def held(w: pd.Series, px: pd.Series, F: dict) -> pd.Series:
    out = {}
    for c, x in w.items():
        p = px.get(c, np.nan)
        if not x or not np.isfinite(p) or p <= 0:
            continue
        f = F.get(c, {})
        st, mn = float(f.get("step", 0.0)), float(f.get("min_notional", 5.0))
        sz = abs(x) * EQ / p
        if st > 0:
            sz = math.floor(sz / st + 1e-9) * st
        if sz * p >= max(mn, BAND * EQ):
            out[c] = math.copysign(sz * p / EQ, x)
    return pd.Series(out, dtype=float)


def research(w: pd.Series) -> pd.Series:
    return w[w.abs() * EQ >= BAND * EQ]


def main():
    F = symbol_filters(None, max_age_h=1e9)
    hist = data.load_panel("bnall", "1d")
    close = hist["close"]
    st = P.Store()
    out = {"a": {}}
    for s, vol in (("engine3@bn", .55), ("engine3_30@bn", .30)):
        w = pd.Series(json.loads(st.q("select weights from targets where strategy=?", s)[0][0]), dtype=float)
        px = close.loc["2026-12-31"].squeeze() if "2026-12-31" in close.index.strftime("%Y-%m-%d") else close.iloc[-1]
        r, h = research(w), held(w, px, F)
        lost = r.index.difference(h.index)
        out["a"][s] = {"gross_research": round(float(r.abs().sum()), 3), "gross_live_lots": round(float(h.abs().sum()), 3),
                       "lost_share": round(1 - float(h.abs().sum() / r.abs().sum()), 3), "n": [int(len(r)), int(len(h))],
                       "not_opened": {c: round(float(r[c]) * EQ, 1) for c in lost}}
        print(s, out["a"][s])
    # b: last 365 days
    d0 = close.index[-1] - pd.Timedelta(days=365 + one.HIST + 5)
    p = {k: v.loc[d0:] for k, v in hist.items()}
    rows = []
    for vol in (.55, .30):
        W = one.weights(p, vol)
        W = W.loc[W.index >= close.index[-1] - pd.Timedelta(days=365)]
        ret = (close.pct_change(fill_method=None).shift(-1) - hist["funding"].shift(-1).fillna(0)).reindex(index=W.index, columns=W.columns)
        rf, rl, ls = [], [], []
        for d in W.index[:-1]:
            w = W.loc[d]; w = w[w != 0]
            r, h = research(w), held(w, close.loc[d], F)
            rr = ret.loc[d]
            rf.append(float((r * rr.reindex(r.index)).sum())); rl.append(float((h * rr.reindex(h.index)).sum()))
            ls.append(1 - float(h.abs().sum() / r.abs().sum()) if r.abs().sum() else 0.0)
        rf, rl = np.array(rf), np.array(rl)
        stat = lambda x: {"ann%": round(float(np.prod(1 + x) ** (365 / len(x)) - 1) * 100, 1), "SR": round(float(x.mean() / x.std() * 365 ** .5), 2)}
        out[f"b_vol{vol}"] = {"days": len(rf), "research": stat(rf), "live_lots": stat(rl), "lost_gross_mean": round(float(np.mean(ls)), 3),
                              "lost_gross_p90": round(float(np.quantile(ls, .9)), 3), "corr_daily": round(float(np.corrcoef(rf, rl)[0, 1]), 3)}
        print(vol, out[f"b_vol{vol}"])
    out["max_rss_gb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6, 2)
    json.dump(out, open("research/is3/lot_ab.json", "w"), indent=1)


if __name__ == "__main__":
    main()
