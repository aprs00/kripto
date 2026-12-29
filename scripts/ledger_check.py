"""Does the paper ledger add up? (2026-12-29: every book did; now checked hourly by scripts.health)

    .venv/bin/python -m scripts.ledger_check       # exit 1 and one line per problem

cash = start + trades - fees + funding (split books: + transfers); every position = the sum of its fills; no funding payment booked twice.
"""
import sqlite3
import sys
from pathlib import Path

DB = Path(__file__).resolve().parent.parent / "state" / "paper.db"


def problems(db: Path = DB, tol: float = 0.01) -> list[str]:
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    con.execute("begin")                                   # one snapshot: the live services write while this reads
    one = lambda sql: dict(con.execute(sql).fetchall())
    flow, fund = one("select book, sum(-size*px-fee) from fills group by book"), one("select book, sum(amount) from funding group by book")
    # transfers between two BOOKS (the split group); a pair book's transfers name venues and stay inside one book
    tin, tout = one("select dst, sum(amount) from transfers group by dst"), one("select src, sum(amount) from transfers group by src")
    out = []
    for b, start, cash in con.execute("select name, start_equity, cash from books").fetchall():
        gap = cash - (start + flow.get(b, 0.0) + fund.get(b, 0.0) + tin.get(b, 0.0) - tout.get(b, 0.0))
        if abs(gap) > tol:
            out.append(f"{b}: cash is off by ${gap:+.2f}")
    held = {(b, c): s for b, c, s in con.execute("select book, coin, size from positions").fetchall()}
    done = {(b, c): s for b, c, s in con.execute("select book, coin, sum(size) from fills group by book, coin").fetchall()}
    for k in sorted(set(held) | set(done)):
        a, z = held.get(k, 0.0), done.get(k, 0.0)
        if abs(a - z) > 1e-6 * max(1.0, abs(a)):
            out.append(f"{k[0]}: {k[1]} holds {a:g} but its fills add up to {z:g}")
    n = con.execute("select count(*) from (select 1 from funding group by book, coin, ts, rate, amount having count(*) > 1)").fetchone()[0]
    if n:
        out.append(f"{n} funding payments booked twice")
    con.close()
    return out


if __name__ == "__main__":
    p = problems()
    print("\n".join(p) or "ledger adds up")
    sys.exit(1 if p else 0)
