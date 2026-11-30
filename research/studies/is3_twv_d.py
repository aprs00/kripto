"""TWV d (insilico 11-30): live fills in non-small books since the LDD band change (11-29 17:10 UTC) that are below
max(venue minimum, .01 x book equity) and are not closes. Position before each fill = cumulative prior fills of that book/coin."""
import json, sqlite3
from collections import defaultdict
from pathlib import Path

DB = Path("state/paper.db")
SINCE = "2026-11-29T17:10:00Z"
BN_MIN = {"BTC": 50.0, "ETH": 20.0}


def vmin(book: str, coin: str) -> float:
    c = coin.split("@")[0]
    bn = coin.endswith("@bn") or (book.endswith("@bn") and "@" not in coin) or book == "main_bn"
    return BN_MIN.get(c, 5.0) if bn else 10.0


def main():
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    fills = con.execute("select ts, book, coin, size, px, reason from fills order by ts, rowid").fetchall()
    eq = defaultdict(list)
    for t, b, e in con.execute("select ts, book, equity from equity where ts >= '2026-11-29' order by ts"):
        eq[b].append((t, e))
    pos = defaultdict(float)
    out = {"since": SINCE, "n": 0, "by_reason": defaultdict(int), "below_not_close": [], "below_close": 0}
    for t, b, c, s, px, why in fills:
        before = pos[(b, c)]
        pos[(b, c)] += s
        if t < SINCE or b.startswith("small:"):
            continue
        out["n"] += 1
        r = (why or "").split(" ")[0]
        out["by_reason"][r] += 1
        e = [x for x in eq[b] if x[0] <= t]
        e = e[-1][1] if e else None
        if e is None:
            continue
        thr = max(vmin(b, c), 0.01 * e)
        notion = abs(s * px)
        if notion < thr * 0.999:
            closing = abs(before + s) < 1e-9 or (before != 0 and abs(before + s) < abs(before) and (before + s) * before >= 0 and abs(pos[(b, c)] * px) < 1e-6)
            if abs(before + s) < 1e-9:
                out["below_close"] += 1
            else:
                out["below_not_close"].append({"ts": t, "book": b, "coin": c, "notional": round(notion, 2), "thr": round(thr, 2),
                                               "before": before, "after": before + s, "reason": why})
    out["by_reason"] = dict(out["by_reason"])
    Path("research/is3/twv_d.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps({k: (v if k != "below_not_close" else v[:15]) for k, v in out.items()}, indent=1, default=str))
    print("below_not_close", len(out["below_not_close"]))


if __name__ == "__main__":
    main()
