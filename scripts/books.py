"""Every paper book with its result, best to worst, straight from the ledger (markdown for STATUS.md).

    .venv/bin/python -m scripts.books          # open books: $1,000 / $2,000 book and its $200 twin on one line
    .venv/bin/python -m scripts.books --all    # closed ones too

2026-12-29: a status update left out both the best (+19.9 %) and the worst (-13.6 %) test book. STATUS.md pastes this table whole; never a selection of it.
"""
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MONEY = {"main": "main book, Hyperliquid", "main_bn": "main book, Binance", "main@pair": "main book, funding pair", "best@bn": "ladder + delisting shorts, one account", "conquer@bn": "3-strategy engine + ladder + delisting shorts, high risk", "conquer2@bn": "LEAD: smaller engine + 2x ladder + delisting shorts",
         "split@hl": "split, Hyperliquid half", "split@bn": "split, Binance half", "mk:main": "main with resting orders", "mk:main_bn": "main_bn with resting orders"}


def rows(con, cfg: dict, closed: bool = False) -> list[dict]:
    eq = {b: e for b, e, _ in con.execute("select book, equity, max(ts) from equity group by book")}
    B = {n: (s, c, h) for n, s, c, h in con.execute("select name, start_equity, created, halted from books")}
    ret = lambda n: eq[n] / B[n][0] - 1 if n in B and n in eq else None
    trades = dict(con.execute("select book, count(*) from fills group by book"))
    out = []
    for n, (start, created, halted) in B.items():
        if n.startswith("small:"):
            continue
        base = n.removeprefix("shadow:")
        retired = n.startswith("shadow:") and cfg.get(base, {}).get("status", "retired") == "retired"
        if (retired and not closed) or ret(n) is None:
            continue
        out.append({"book": base, "kind": MONEY.get(n, "test book" + (", closed" if retired else "")) + (", HALTED" if halted else ""), "start": start, "equity": eq[n], "ret": ret(n),
                    "small": ret(f"small:{base}"), "since": str(created)[:10], "fills": trades.get(n, 0)})
    return sorted(out, key=lambda r: -r["ret"])


def table(rs: list[dict]) -> str:
    p = lambda x: "–" if x is None else f"{x:+.1%}"
    return "\n".join(["| book | what | start | now | result | $200 version | since | trades |", "|---|---|---|---|---|---|---|---|"]
                     + [f"| {r['book']} | {r['kind']} | ${r['start']:,.0f} | ${r['equity']:,.0f} | {p(r['ret'])} | {p(r['small'])} | {r['since'][5:]} | {r['fills']} |" for r in rs])


if __name__ == "__main__":
    con = sqlite3.connect(f"file:{ROOT / 'state/paper.db'}?mode=ro", uri=True)
    print(table(rows(con, json.loads((ROOT / "config/strategies.json").read_text()), "--all" in sys.argv)))
