"""SPL c (insilico 2026-12-01): the $1,000 split = HL main on $500 + main_bn (with its ladder sleeve) on $500, two accounts, no transfers.
Report-only: no book, no trade. Live value = .5 x main/start + .5 x main_bn/start from the ledger's first equity row of each UTC day
(each book trades $1,000, so its return is the same as a $500 account's up to min-order rounding; research/is3/spl_b.json: $500 rules cost ~.14 SR).
Backtest reference (research/is3/spl_b.json, configs seen): split confirm 2025-26 SR 2.28 at $500 rules vs HL main 2.04, main_bn+ladder 1.40.

    .venv/bin/python -m scripts.split_line            # one line (scoreboard prints it too)
"""
from __future__ import annotations

import numpy as np
import pandas as pd

BOOKS = ("main", "main_bn")
SMALL = ("small:main", "small:main_bn")


def daily_equity(rows) -> pd.Series:
    """rows = [(ts, equity), ...] -> first equity of each UTC day."""
    df = pd.DataFrame(rows, columns=["ts", "eq"])
    df["ts"] = pd.to_datetime(df["ts"], utc=True, format="mixed")
    return df.set_index("ts")["eq"].resample("1D").first().dropna()


def split(eq_a: pd.Series, eq_b: pd.Series, start_a: float, start_b: float) -> dict:
    """Half the money in each book from their common first day, never rebalanced. Returns stats of the split and of each book."""
    D = pd.concat([eq_a / start_a, eq_b / start_b], axis=1, keys=["a", "b"]).dropna()
    if len(D) < 3:
        return {}
    D = D / D.iloc[0]
    s = 0.5 * D["a"] + 0.5 * D["b"]

    def st(e):
        r = e.pct_change().dropna()
        return {"ret%": round(float(e.iloc[-1] / e.iloc[0] - 1) * 100, 2), "mdd%": round(float((e / e.cummax() - 1).min()) * 100, 1),
                "sr": round(float(r.mean() / r.std() * np.sqrt(365)), 2) if r.std() > 0 else float("nan")}
    ra, rb = D["a"].pct_change().dropna(), D["b"].pct_change().dropna()
    return {"days": len(D) - 1, "from": str(D.index[0].date()), "split": st(s), "a": st(D["a"]), "b": st(D["b"]), "corr": round(float(ra.corr(rb)), 2)}


def line(store=None) -> str:
    from kripto import paper as P
    store = store or P.Store()
    out, first = [], None
    for label, (a, b) in (("$1,000", BOOKS), ("$200", SMALL)):
        eq = [daily_equity(store.q("select ts, equity from equity where book=? order by ts", x)) for x in (a, b)]
        st = [store.q("select start_equity from books where name=?", x) for x in (a, b)]
        if any(e.empty for e in eq) or not all(st):
            out.append(f"{label}: no ledger")
            continue
        r = split(eq[0], eq[1], st[0][0][0], st[1][0][0])
        if not r:
            out.append(f"{label}: < 3 days")
            continue
        first = first or r
        out.append(f"{label} {r['split']['ret%']:+.2f} % (mdd {r['split']['mdd%']}; {a} {r['a']['ret%']:+.2f}, {b} {r['b']['ret%']:+.2f}; corr {r['corr']})")
    return f"Split HL main + main_bn, half each, live since {first['from'] if first else '?'} ({first['days'] if first else 0} d; backtest confirm SR 2.28 vs best single 2.04): " + "; ".join(out)


if __name__ == "__main__":
    print(line())
