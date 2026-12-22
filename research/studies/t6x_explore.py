"""T6X (research 2026-12-22): EXPLORE-ONLY diagnostics of T6b's level signal x (HL top-account net positioning, follow sign), written after
the pre-registered explore (research/is3/t6b_explore.json: IC .065, t 4.0) and BEFORE any confirm-window return is looked at.
Uses only signal days in [2026-11-10, 2026-12-08) (the explore window; the outcome of 12-07 is the 12-08 close). Questions:
 a. bar alignment: HL daily close(d) == last hourly close of day d (so x(d) -> close(d+1)/close(d) is causal)
 b. is x a proxy for past returns? partial IC on ret_1d(d), ret_7d(d)
 c. where it lives: IC on the more vs less liquid half (by 7-d dollar volume)
 d. a book: equal-weight top-quintile long / bottom-quintile short, daily rebalance; gross bp/day, turnover, net at 10 bp per unit traded
    (HL taker 4.5 + slippage on thin names), top-3-day share, long and short legs separately
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.t6x_explore  -> research/is3/t6x_explore.json"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd

from research.studies import is3_t6b as T

LO, HI = pd.Timestamp("2026-11-10", tz="UTC"), pd.Timestamp("2026-12-08", tz="UTC")
COST = 10e-4


def resid(a: pd.Series, Z: list[pd.Series]) -> pd.Series:
    m = a.notna()
    for z in Z:
        m &= z.notna()
    y = a[m].rank()
    X = np.column_stack([np.ones(m.sum())] + [z[m].rank().values for z in Z])
    b, *_ = np.linalg.lstsq(X, y.values, rcond=None)
    return pd.Series(y.values - X @ b, index=y.index)


def main():
    from kripto import data
    from kripto.data import DATA
    d = T.load_positions((DATA / "hl" / "positions").glob("*.jsonl"))
    X = T.signal_x(d)
    X = X[(X.index >= LO) & (X.index < HI)]
    p1 = data.load_panel("hl", "1d")
    c, v = p1["close"], p1["volume"]          # HL panel volume is already in USD (12-22: price x volume was wrong)
    out = {}
    # a. alignment
    h = data.load_panel("hl", "1h")["close"]
    day = pd.Timestamp("2026-12-01", tz="UTC")
    hl_last = h.loc[(h.index >= day) & (h.index < day + pd.Timedelta(days=1))].iloc[-1]
    cc = c.loc[day]
    common = cc.dropna().index.intersection(hl_last.dropna().index)
    out["a_align_maxrel"] = float((cc[common] / hl_last[common] - 1).abs().max())
    nxt = c.shift(-1) / c - 1
    nxt = nxt[nxt.index < HI]
    r1, r7 = c / c.shift(1) - 1, c / c.shift(7) - 1
    dv = v.rolling(7).mean() if v is not None else None
    ic, pic, ic_liq, ic_ill = {}, {}, {}, {}
    rows = []
    prev_w = None
    for t in X.index:
        if t not in nxt.index:
            continue
        a, b = X.loc[t], nxt.loc[t]
        m = a.notna() & b.notna()
        if m.sum() < 10:
            continue
        ic[t] = float(np.corrcoef(a[m].rank(), b[m].rank())[0, 1])
        ra = resid(a[m], [r1.loc[t][m], r7.loc[t][m]])
        bb = b[ra.index]
        pic[t] = float(np.corrcoef(ra.rank(), bb.rank())[0, 1])
        if dv is not None:
            q = dv.loc[t][m]
            med = q.median()
            for sel, dd in ((q >= med, ic_liq), (q < med, ic_ill)):
                s = sel & q.notna()
                if s.sum() >= 10:
                    dd[t] = float(np.corrcoef(a[m][s].rank(), b[m][s].rank())[0, 1])
        aa = a[m]
        n = max(int(len(aa) * 0.2), 1)
        top, bot = aa.nlargest(n).index, aa.nsmallest(n).index
        w = pd.Series(0.0, index=aa.index)
        w[top] = 0.5 / n
        w[bot] = -0.5 / n
        to = float((w - (prev_w.reindex(w.index).fillna(0) if prev_w is not None else 0)).abs().sum()
                   + (prev_w.drop(w.index, errors="ignore").abs().sum() if prev_w is not None else 0))
        prev_w = w
        g = float((w * b[m]).sum())
        rows.append({"t": t, "gross": g, "long": float(b[m][top].mean()), "short": float(-b[m][bot].mean()), "all": float(b[m].mean()), "to": to})
    s = pd.Series(ic)
    out["b_ic"] = {"days": len(s), "ic": round(s.mean(), 4), "t": round(T.nw_t(s), 2)}
    sp = pd.Series(pic)
    out["b_partial_ret1_ret7"] = {"ic": round(sp.mean(), 4), "t": round(T.nw_t(sp), 2)}
    for k, dd in (("c_liquid_half", ic_liq), ("c_illiquid_half", ic_ill)):
        q = pd.Series(dd)
        out[k] = {"days": len(q), "ic": round(q.mean(), 4), "t": round(T.nw_t(q), 2) if len(q) > 4 else None}
    r = pd.DataFrame(rows).set_index("t")
    net = r.gross - COST * r.to
    out["d_book"] = {"days": len(r), "gross_bp_day": round(r.gross.mean() * 1e4, 1), "median_gross_bp": round(r.gross.median() * 1e4, 1),
                     "turnover_day": round(r.to.iloc[1:].mean(), 3), "net_bp_day": round(net.mean() * 1e4, 1),
                     "net_t": round(T.nw_t(net), 2), "pos_days": round(float((net > 0).mean()), 2),
                     "top3_share": round(float(net.nlargest(3).sum() / net.sum()), 2) if net.sum() > 0 else None,
                     "long_leg_minus_all_bp": round((r["long"] - r["all"]).mean() * 1e4, 1), "short_leg_plus_all_bp": round((r["short"] + r["all"]).mean() * 1e4, 1),
                     "ann_sr_net": round(float(net.mean() / net.std() * np.sqrt(365)), 2)}
    print(json.dumps(out, indent=1, default=str))
    json.dump(out, open(DATA.parent / "research" / "is3" / "t6x_explore.json", "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
