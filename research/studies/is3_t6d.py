"""T6D (2026-12-22): can the T6E signal x be traded cheaply enough? EXPLORE window only (signal days 2026-11-10..12-07, last return ends at the 12-08 close).
Written before any number below. Fixed forms, no grid:
 a  same quintile book, x from HL, executed on the coin's Binance perp (BN close, BN funding), cost 5 bp fee + 5 bp slippage per unit; on the same coins HL execution is shown beside it.
 b  slower: 3-day overlapping hold; and a rank band (enter top/bottom 20 %, leave when out of the 40 % tail). HL cost by size: ADV < $5M 53.5 bp per unit (retro 12-06: fee 4.5 + slip 14 + drift 35), else 10.5.
 c  where it works: x IC and quintile spread by HL-ADV tercile, with and without the crash returns of 12-04 and 12-05 (signal days 12-03, 12-04).
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_t6d  -> research/is3/t6d.json"""
import json

import numpy as np
import pandas as pd

from kripto import data
from research.studies import is3_t6b as T


def weights(x, ok, form="daily"):
    """Gross-1 long top / short bottom weights. ok = coin tradable that day (known at the signal time)."""
    rows, L, S = {}, set(), set()
    for t in x.index:
        s = x.loc[t][ok.loc[t].reindex(x.columns).fillna(False)].dropna().sort_values(kind="stable")
        n = len(s) // 5
        o = list(s.index)
        if form == "band":
            L = (L & set(o[-2 * n:])) | set(o[-n:])
            S = (S & set(o[:2 * n])) | set(o[:n])
        else:
            L, S = set(o[-n:]), set(o[:n])
        w = pd.Series(0.0, index=x.columns)
        w[list(L)] = .5 / max(len(L), 1); w[list(S)] = -.5 / max(len(S), 1)
        rows[t] = w
    W = pd.DataFrame(rows).T
    return W.rolling(3, min_periods=1).mean() if form == "hold3" else W


def score(W, r, f, unit_cost, btc):
    r, f = (z.reindex(W.index)[W.columns].fillna(0) for z in (r, f))
    dW = W.diff().abs(); dW.iloc[0] = W.iloc[0].abs()
    cost = (dW * unit_cost.reindex(W.index)[W.columns]).sum(axis=1)
    p, fu = (W * r).sum(axis=1), -(W * f).sum(axis=1)
    net = p + fu - cost
    b = btc.reindex(W.index); ex = net[~net.index.isin(pd.to_datetime(["2026-12-03", "2026-12-04"], utc=True))]
    bp = lambda v: round(float(v) * 1e4, 1)
    return {"price": bp(p.mean()), "funding": bp(fu.mean()), "cost": bp(cost.mean()), "net": bp(net.mean()), "median": bp(net.median()), "t": round(T.nw_t(net), 2),
            "net_ex_crash": bp(ex.mean()), "worst_day": bp(net.min()), "turn": round(float(dW.sum(axis=1).mean()), 2), "beta": round(float(p.cov(b) / b.var()), 2)}


def main():
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in T.EXPLORE)
    X = T.signal_x(T.load_positions([f for f in (data.DATA / "hl" / "positions").glob("2026-*.jsonl") if f.stem < T.EXPLORE[1]]))
    X = X[(X.index >= lo) & (X.index < hi)]
    H = {k: v[v.index <= hi] for k, v in data.load_panel("hl", "1d").items() if k in ("close", "volume", "funding")}
    B = {k: v[v.index <= hi] for k, v in data.load_panel("bnall", "1d").items() if k in ("close", "volume", "funding")}
    X = X[X.columns.intersection(H["close"].columns)]
    names = {c: T.bn_symbol(c).removesuffix("USDT") for c in X.columns}
    names = {c: b for c, b in names.items() if b in B["close"].columns}
    bn = {k: v[list(names.values())].set_axis(list(names), axis=1) for k, v in B.items()}
    ret = lambda c: c.pct_change(fill_method=None).shift(-1)
    rh, rb, fh, fb = ret(H["close"]), ret(bn["close"]), H["funding"].shift(-1), bn["funding"].shift(-1)
    adv = H["volume"].rolling(30, min_periods=10).mean()
    btc = rh["BTC"]
    ch = (adv < 5e6).astype(float) * 43e-4 + 10.5e-4
    cb = pd.DataFrame(10e-4, index=X.index, columns=list(names))
    live = H["volume"] > 0
    small = adv < 5e6
    XB = X[list(names)]
    okb = (live[list(names)] & (bn["volume"] > 0).reindex(live.index).fillna(False))
    out = {"coins_hl": int(X.notna().sum(axis=1).mean()), "coins_on_bn": int((XB.notna() & okb.reindex(X.index)).sum(axis=1).mean()),
           "daily_ret_corr_hl_bn_median": round(float(rh[list(names)].reindex(X.index).corrwith(rb.reindex(X.index)).median()), 4)}
    for u, m in (("all", okb), ("small", okb & small[list(names)])):
        for form in ("daily", "hold3", "band"):
            W = weights(XB, m, form)
            out[f"a_bn_{u}_{form}"] = score(W, rb, fb, cb, btc)
            out[f"a_hlsame_{u}_{form}"] = score(W, rh, fh, ch, btc)
    for form in ("daily", "hold3", "band"):
        out[f"b_hl_all_{form}"] = score(weights(X, live, form), rh, fh, ch, btc)
    q = adv.reindex(X.index)[X.columns].where(X.notna()).rank(axis=1, pct=True)
    crash = pd.to_datetime(["2026-12-03", "2026-12-04"], utc=True)
    for k, m in (("low", q <= 1 / 3), ("mid", (q > 1 / 3) & (q <= 2 / 3)), ("high", q > 2 / 3)):
        ic = T.daily_ic(X.where(m), rh); e = ic[~ic.index.isin(crash)]
        out[f"c_{k}"] = {"ic": round(float(ic.mean()), 3), "t": round(T.nw_t(ic), 2), "ic_ex_crash": round(float(e.mean()), 3), "t_ex_crash": round(T.nw_t(e), 2),
                         "median_adv_musd": round(float(adv.reindex(X.index)[X.columns].where(m).stack().median() / 1e6), 2)}
    json.dump(out, open(data.DATA.parent / "research" / "is3" / "t6d.json", "w"), indent=1)
    for k, v in out.items():
        print(k, json.dumps(v))


if __name__ == "__main__":
    main()
