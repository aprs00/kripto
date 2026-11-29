"""LDX a (insilico 11-29): per live book, today's target weights (the book's own targets: main books from their entries' saved targets x alloc x main_scale is not reconstructed;
we use the HELD positions + the entry targets table where the book is a shadow) vs the new threshold max(venue min, .01 x equity) and the old one (venue min). Share of target gross and
names below each. Shadow/small books: targets table row of the entry (weights), equity = latest equity. Main books: positions value / equity (held, as a lower bound).
PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_ldx -> research/is3/ldx_a.json"""
import json, sqlite3
import numpy as np, pandas as pd
from kripto import paper as P

con = sqlite3.connect("file:state/paper.db?mode=ro", uri=True)
T = pd.read_sql("select * from targets", con).set_index("strategy")
books = [r[0] for r in con.execute("select name from books")]
eq = {b: (con.execute("select equity from equity where book=? order by ts desc limit 1", (b,)).fetchone() or [None])[0] for b in books}
band = P.no_trade_frac()
out = {"no_trade_frac": band, "books": {}}
for b in books:
    if eq.get(b) is None:
        continue
    entry = b.split(":", 1)[1] if ":" in b else None
    if entry is None or entry not in T.index:
        continue
    w = pd.Series(json.loads(T.loc[entry, "weights"])); w = w[w.abs() > 1e-12]
    ven = "bn" if entry.endswith("@bn") else ("pair" if entry.endswith("@pair") else "hl")
    vmin = 5.0 if ven == "bn" else 10.0
    usd = w.abs() * eq[b]
    new_thr, old_thr = max(vmin, band * eq[b]), vmin
    g = float(w.abs().sum())
    out["books"][b] = {"equity": round(eq[b], 1), "names": int(len(w)), "gross": round(g, 3), "old_thr$": old_thr, "new_thr$": round(new_thr, 1),
                       "untraded_gross_share_old": round(float(w.abs()[usd < old_thr].sum() / g), 3) if g else None,
                       "untraded_gross_share_new": round(float(w.abs()[usd < new_thr].sum() / g), 3) if g else None,
                       "untraded_names_new": int((usd < new_thr).sum())}
D = pd.DataFrame(out["books"]).T.sort_values("untraded_gross_share_new", ascending=False)
print(D.to_string())
out["flag_gt_30pct"] = [k for k, v in out["books"].items() if (v["untraded_gross_share_new"] or 0) > 0.30]
print("flag", out["flag_gt_30pct"])
json.dump(out, open("research/is3/ldx_a.json", "w"), indent=1)
