"""T6E diagnostics (2026-12-22), EXPLORE window only (signal days 2026-11-10..12-07; the last return used ends at the 12-08 close). Written after the frozen explore run
(x: IC .065, t 4.0) and before these numbers. No re-tuning: the confirm rule stays the frozen x with sign +. Questions:
 1. Is x a known factor in disguise? IC of x's rank residual on (each | all) of: past 1/7/30-d return, 30-d vol, 30-d BTC beta, 30-d $volume.
 2. Is it a few days or a few weeks? weekly ICs, share of positive days, IC without the 3 best days, IC of the return one day later (lag 2).
 3. Does it pay (x, and x with all controls removed; BTC beta of the book and what is left without it)? long top / short bottom quintile, equal weight, gross 1, daily; HL taker 4.5 bp + 6 bp modelled slippage per unit traded; funding paid; all coins and ADV >= $5M.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_t6e  -> research/is3/t6e.json"""
import json

import numpy as np
import pandas as pd

from kripto import data
from research.studies import is3_t6b as T

COST = 10.5e-4


def resid_ic(x, zs, nxt, min_coins=20, frame=False):
    out, E = {}, {}
    for t in x.index:
        df = pd.DataFrame({"x": x.loc[t], "r": nxt.loc[t].reindex(x.columns), **{k: z.loc[t].reindex(x.columns) for k, z in zs.items()}}).dropna()
        if len(df) < min_coins:
            continue
        k = df.rank()
        A = np.column_stack([np.ones(len(k))] + [k[c] for c in zs])
        e = k.x.to_numpy() - A @ np.linalg.lstsq(A, k.x.to_numpy(), rcond=None)[0]
        out[t] = float(np.corrcoef(pd.Series(e).rank(), k.r)[0, 1])
        E[t] = pd.Series(e, index=df.index)
    if frame:
        return pd.DataFrame(E).T.reindex(columns=x.columns)
    return pd.Series(out, dtype=float)


def book(x, nxt, fund_next, mask):
    """Daily quintile long-short, gross 1. Returns a frame of gross price, funding and cost per day."""
    W = pd.DataFrame(0.0, index=x.index, columns=x.columns)
    for t in x.index:
        s = x.loc[t][mask.loc[t].reindex(x.columns).fillna(False) & nxt.loc[t].reindex(x.columns).notna()].dropna()
        n = len(s) // 5
        if n < 3:
            continue
        o = s.sort_values(kind="stable").index
        W.loc[t, o[-n:]], W.loc[t, o[:n]] = .5 / n, -.5 / n
    turn = W.diff().abs().sum(axis=1)
    turn.iloc[0] = W.iloc[0].abs().sum()
    r, f = nxt.reindex(W.index)[W.columns].fillna(0), fund_next.reindex(W.index)[W.columns].fillna(0)
    return pd.DataFrame({"price": (W * r).sum(axis=1), "long": (W.clip(lower=0) * r).sum(axis=1), "short": (W.clip(upper=0) * r).sum(axis=1),
                         "funding": -(W * f).sum(axis=1), "cost": -turn * COST, "turn": turn})


def s(ic):
    return {"ic": round(float(ic.mean()), 4), "t": round(T.nw_t(ic), 2), "days": len(ic)}


def main():
    lo, hi = (pd.Timestamp(v, tz="UTC") for v in T.EXPLORE)
    files = [f for f in (data.DATA / "hl" / "positions").glob("2026-*.jsonl") if f.stem < T.EXPLORE[1]]
    X = T.signal_x(T.load_positions(files))
    X = X[(X.index >= lo) & (X.index < hi)]
    P = data.load_panel("hl", "1d")
    c, fu, v = (P[k][P[k].index <= hi] for k in ("close", "funding", "volume"))     # hard cut: nothing after the 12-08 close
    X = X[X.columns.intersection(c.columns)]
    r = c.pct_change(fill_method=None)
    nxt, nxt2 = r.shift(-1), r.shift(-2)
    nxt2 = nxt2[nxt2.index < hi - pd.Timedelta(days=1)]
    adv = v.rolling(30, min_periods=10).mean()      # panel volume is already in dollars
    m = r["BTC"]
    zs = {"ret1": r, "ret7": c / c.shift(7) - 1, "ret30": c / c.shift(30) - 1, "vol30": r.rolling(30, min_periods=20).std(),
          "beta30": r.rolling(30, min_periods=20).cov(m).div(m.rolling(30, min_periods=20).var(), axis=0), "adv": adv}
    ic = T.daily_ic(X, nxt)
    out = {"adv_btc_musd": round(float(adv["BTC"].iloc[-1] / 1e6)), "x": s(ic), "x_same_coins_as_controls": s(resid_ic(X.where(zs["ret30"].notna() & zs["vol30"].notna()), {}, nxt)),
           "resid": {k: s(resid_ic(X, {k: z}, nxt)) for k, z in zs.items()} | {"all": s(resid_ic(X, zs, nxt))},
           "control_ic": {k: s(T.daily_ic(z[(z.index >= lo) & (z.index < hi)].drop(columns="BTC"), nxt)) for k, z in zs.items()},
           "lag2": s(T.daily_ic(X, nxt2)), "weekly_ic": {str(k.date()): round(float(g), 3) for k, g in ic.resample("7D").mean().items()},
           "pos_days": round(float((ic > 0).mean()), 2), "ic_wo_best3": round(float(ic.sort_values()[:-3].mean()), 4),
           "x_rank_autocorr1": round(float(np.nanmean([X.iloc[i].corr(X.iloc[i - 1], method="spearman") for i in range(1, len(X))])), 3),
           "btc_ret_window": round(float((1 + m[(m.index > lo) & (m.index <= hi)]).prod() - 1), 3)}
    R = resid_ic(X, zs, nxt, frame=True)      # x with every control removed (rank residual)
    for name, x, mask in (("all", X, adv > 0), ("adv5m", X, adv >= 5e6), ("resid_all", R, adv > 0), ("resid_adv5m", R, adv >= 5e6)):
        b = book(x, nxt, fu.shift(-1), mask)
        ma = m.shift(-1).reindex(b.index)
        net = b.price + b.funding + b.cost
        out["book_" + name] = {k: round(float(b[k].mean() * 1e4), 1) for k in ("price", "long", "short", "funding", "cost")} | {
            "net_bp_day": round(float(net.mean() * 1e4), 1), "median_net": round(float(net.median() * 1e4), 1), "t_net": round(T.nw_t(net), 2), "turnover_day": round(float(b.turn.mean()), 2),
            "top3_share": round(float(net.sort_values()[-3:].sum() / net.sum()), 2), "btc_beta": round(float(b.price.cov(ma) / ma.var()), 2),
            "alpha_bp_day": round(float((net - b.price.cov(ma) / ma.var() * ma).mean() * 1e4), 1), "coins": int((mask.reindex(X.index)[X.columns] & X.notna()).sum(axis=1).mean())}
    print(json.dumps(out, indent=1))
    json.dump(out, open(data.DATA.parent / "research" / "is3" / "t6e.json", "w"), indent=1)


if __name__ == "__main__":
    main()
