"""Every ladder variation side by side, from the live paper ledger only (LADV 2026-12-29).

    .venv/bin/python -m scripts.ladder_variants

One row per $2,000 book: closed trades, share won, mean / median net return per trade (bp, after fees), profit in $, trades open now.
STOP = the written disaster check (mean net < -142 bp at >= 40 closed trades, LDF; ladder40@bn has its own in scripts.ladder40_ledger).
A few dozen trades cannot rank the variations (per-trade sd ~1,180 bp): read it for faults and disasters, not for a winner.
"""
import sys

import numpy as np

from kripto import ladder as LD
from kripto import paper as P

STOP_BP, STOP_N = -142.0, 40


def trades(store: P.Store, book: str) -> list[tuple]:
    """Closed round trips (entry ts, coin, net return bp, net $). One entry and one exit per coin at a time (ladder._fill)."""
    op, out = {}, []
    for ts, c, s, px, fee in store.q("select ts, coin, size, px, fee from fills where book=? order by ts, rowid", book):
        if s > 0:
            op[c] = (ts, s, px, fee)
        elif c in op:
            t0, q, p0, f0 = op.pop(c)
            usd = q * (px - p0) - f0 - fee
            out.append((t0, c, usd / (q * p0) * 1e4, usd))
    return out


def summary(store: P.Store, rule: str) -> dict:
    b = f"shadow:{rule}"
    t = trades(store, b)
    r = np.array([x[2] for x in t])
    return {"rule": rule, "trades": len(t), "won": float((r > 0).mean()) if len(t) else float("nan"), "mean_bp": float(r.mean()) if len(t) else float("nan"),
            "median_bp": float(np.median(r)) if len(t) else float("nan"), "usd": float(sum(x[3] for x in t)), "open": len(store.positions(b)),
            "stop": bool(rule != "ladder40@bn" and len(t) >= STOP_N and r.mean() < STOP_BP)}


def main() -> int:
    store, bad = P.Store(), False
    print(f"{'variation':18s} {'trades':>6s} {'won':>5s} {'mean bp':>8s} {'median':>7s} {'profit $':>9s} {'open':>5s}")
    for rule in LD.RULES:
        s = summary(store, rule)
        bad |= s["stop"]
        print(f"{rule:18s} {s['trades']:6d} {s['won']:5.0%} {s['mean_bp']:8.0f} {s['median_bp']:7.0f} {s['usd']:9.2f} {s['open']:5d}" + ("  STOP: retire" if s["stop"] else ""))
    return int(bad)


if __name__ == "__main__":
    sys.exit(main())
