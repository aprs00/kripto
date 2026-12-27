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
    CAP.append((eq0, res, pn["close"]))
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
    for eq0, res, close in CAP:
        b = books.get(eq0, str(eq0))
        H = res.weights.fillna(0.0)
        r = close.reindex(index=H.index, columns=H.columns).pct_change().fillna(0.0)   # bt.ret_row: px[t]/px[t-1]-1
        drift = H.mul(1 + r).div(1 + (H * r).sum(axis=1), axis=0)                         # weights after bar t, before the rebalance at its close
        trade = H.shift(-1) - drift                                                      # bt.run: held[t+1] = drifted + trade at close of t
        keep = trade.index >= SINCE
        trade, Hn = trade.loc[keep], H.shift(-1).loc[keep]
        dw = trade.abs() * eq0                                       # $ traded per coin per bar (eq0 constant: approximation)
        dw = dw.where(dw > 1e-6, 0.0)
        closing = (Hn == 0) & (dw > 0)
        mins = pd.Series({k: max(v["min_notional"], .01 * eq0) for k, v in filt.items()}).reindex(dw.columns).fillna(max(5.0, .01 * eq0))
        small = (dw > 0) & (dw < mins.to_numpy()) & ~closing
        tot = float(dw.sum().sum())
        below = float(dw.where(small, 0).sum().sum())
        per = pd.DataFrame({"replay_usd": dw.sum(), "below_min_usd": dw.where(small, 0).sum(), "min": mins})
        f = pd.read_sql("select ts, coin, size, px, reason from fills where book=? and ts>=?", c, params=(b, SINCE.isoformat()))
        f = f[f.reason.fillna("").str.startswith("bar")]
        per["live_usd"] = (f["size"].abs() * f["px"]).groupby(f.coin).sum().reindex(per.index).fillna(0)
        per["gap"] = per.replay_usd - per.live_usd
        per = per.sort_values("gap", ascending=False)
        out[b] = {"eq0": eq0, "replay_traded_usd": round(tot, 0), "live_traded_usd": round(float(per.live_usd.sum()), 0),
                  "replay_below_symbol_min_usd": round(below, 0), "share_of_gap_below_min": round(below / max(tot - per.live_usd.sum(), 1e-9), 2),
                  "n_trades_below_min": int(small.sum().sum()),
                  "top_gap_coins": per.head(8).round(1).reset_index().values.tolist(),
                  "bar": str(H.index[1] - H.index[0]),
                  "replay_usd_by_hour": dw.sum(axis=1).groupby(dw.index.hour).sum().round(0).to_dict(),
                  "replay_usd_by_hour_ex_btc": dw.drop(columns=[x for x in ("BTC",) if x in dw]).sum(axis=1).groupby(dw.index.hour).sum().round(0).to_dict(),
                  "live_usd_by_fill_hour": (f["size"].abs() * f["px"]).groupby(pd.to_datetime(f.ts, utc=True, format="mixed").dt.hour).sum().round(0).to_dict()}
        # a3: per coin x day at the daily 00:00 bar, replay trade vs live 'bar D 00:00' fills (ex BTC)
        rt = dw[dw.index.hour == 0].stack().rename("rep").reset_index()
        rt.columns = ["bar", "coin", "rep"]
        rt = rt[rt.rep > 0]
        f2 = f[f.reason.str.contains("00:00:00")].copy()
        f2["bar"] = pd.to_datetime(f2.reason.str.slice(4), utc=True)
        lt = (f2["size"].abs() * f2["px"]).groupby([f2.bar, f2.coin]).sum().rename("live").reset_index()
        m = rt.merge(lt, on=["bar", "coin"], how="outer").fillna(0.0)
        m = m[(m.coin != "BTC") & (m.bar >= SINCE)]
        both, ronly, lonly = m[(m.rep > 0) & (m.live > 0)], m[(m.rep > 0) & (m.live == 0)], m[(m.rep == 0) & (m.live > 0)]
        out[b]["a3"] = {"coin_days": int(len(m)), "both": [int(len(both)), round(float(both.rep.sum()), 0), round(float(both.live.sum()), 0)],
                        "replay_only": [int(len(ronly)), round(float(ronly.rep.sum()), 0), round(float(ronly.rep.median()), 1) if len(ronly) else None],
                        "live_only": [int(len(lonly)), round(float(lonly.live.sum()), 0)],
                        "replay_only_lt_2x_min": int((ronly.rep < 2 * mins.reindex(ronly.coin).to_numpy()).sum()),
                        "both_size_ratio_median": round(float((both.live / both.rep).median()), 2) if len(both) else None}
        print(b, json.dumps(out[b]), flush=True)
    json.dump(out, open("research/is3/spbn_a.json", "w"), indent=1)


if __name__ == "__main__":
    main()
