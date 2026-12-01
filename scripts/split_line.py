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


def scaled(eq_a: pd.Series, eq_b: pd.Series, start_a: float, start_b: float, s: float, kill: float = 0.25) -> dict:
    """SVBP a: the split at the steady-mode vol = the live split's daily returns x s (AL2b's rule on the split, research/is3/svt.json s_now),
    compounded, with a virtual ONE-kill on the combined equity (peak-to-now drawdown <= -kill = would have fired)."""
    D = pd.concat([eq_a / start_a, eq_b / start_b], axis=1, keys=["a", "b"]).dropna()
    if len(D) < 3:
        return {}
    D = D / D.iloc[0]
    r = (0.5 * D["a"] + 0.5 * D["b"]).pct_change().dropna() * s
    e = pd.concat([pd.Series([1.0], [D.index[0]]), (1 + r).cumprod()])
    dd = e / e.cummax() - 1
    return {"s": s, "ret%": round(float(e.iloc[-1] - 1) * 100, 2), "dd_now%": round(float(dd.iloc[-1]) * 100, 1),
            "mdd%": round(float(dd.min()) * 100, 1), "kill_fired": bool((dd <= -kill).any())}


def steady_scale() -> float | None:
    try:
        import json
        from pathlib import Path
        return float(json.loads((Path(__file__).resolve().parents[1] / "research" / "is3" / "svt.json").read_text())["s_now"])
    except Exception:
        return None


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
        k = steady_scale()
        sc = scaled(eq[0], eq[1], st[0][0][0], st[1][0][0], k) if k and label == "$1,000" else {}
        if sc:
            out.append(f"at steady vol x{sc['s']:.2f} (SVT, one combined 25 % kill): {sc['ret%']:+.2f} %, dd now {sc['dd_now%']} %, kill {'FIRED' if sc['kill_fired'] else 'not hit'}")
        out.append(f"{label} {r['split']['ret%']:+.2f} % (mdd {r['split']['mdd%']}; {a} {r['a']['ret%']:+.2f}, {b} {r['b']['ret%']:+.2f}; corr {r['corr']})")
    return f"Split HL main + main_bn, half each, live since {first['from'] if first else '?'} ({first['days'] if first else 0} d; backtest confirm SR 2.28 vs best single 2.04): " + "; ".join(out)


GROUPS = {"split": ("split@hl", "split@bn"), "small_split": ("small:split@hl", "small:split@bn")}


def built(store, risk: dict | None = None) -> dict:
    """SPS a (insilico 2026-12-01): the REAL split books (SVB6) per kill group: combined equity on the live ticks where every member has a
    row (kripto.live writes all books with one ts), return since the members' start equity, drawdown vs the group peak (meta group_<name>),
    halted flag, and the risk.json split_disaster bound in force. {} for a group without both books."""
    import json
    out = {}
    for g, (a, b) in GROUPS.items():
        st = [store.q("select start_equity, halted from books where name=?", x) for x in (a, b)]
        if not all(st):
            continue
        rows = store.q("select ts, sum(equity), count(distinct book) from equity where book in (?,?) group by ts having count(distinct book)=2 "
                       "order by ts", a, b)
        if not rows:
            continue
        start = st[0][0][0] + st[1][0][0]
        tot = float(rows[-1][1])
        meta = json.loads(store.get_meta(f"group_{g}") or "{}")
        peak = max(float(meta.get("peak", tot)), tot)
        first = pd.Timestamp(rows[0][0])
        r = {"from": str(first.date()), "days": round((pd.Timestamp(rows[-1][0]) - first).total_seconds() / 86400, 1), "equity": round(tot, 2),
             "ret%": round((tot / start - 1) * 100, 2), "dd%": round((tot / peak - 1) * 100, 1), "halted": bool(st[0][0][1] or st[1][0][1])}
        dc = (risk or {}).get("split_disaster") if g == "split" else None
        if dc:
            day = rows[-1][0][:10]
            bnd = next((float(x) for d, x in sorted(dc["bounds"]) if day <= d), None)
            r["bound%"] = None if bnd is None else round(bnd * 100, 1)
        out[g] = r
    return out


def built_line(store=None) -> str:
    from kripto import paper as P
    store = store or P.Store()
    _, risk = P.load_cfg()
    b = built(store, risk)
    if not b:
        return ""
    parts = []
    for g, label in (("split", "$1,000"), ("small_split", "$200")):
        if g in b:
            r = b[g]
            parts.append(f"{label} {r['equity']:.2f} ({r['ret%']:+.2f} %, dd {r['dd%']} %" + (f", disaster bound {r['bound%']} %" if r.get("bound%") is not None else "")
                         + (", HALTED" if r["halted"] else "") + ")")
    f = b.get("split") or next(iter(b.values()))
    return f"Split BOOKS (split@hl + split@bn x{risk.get('split_scale', 1):.2f}, one combined kill) live since {f['from']} ({f['days']} d): " + "; ".join(parts)


if __name__ == "__main__":
    print(built_line())
    print(line())
