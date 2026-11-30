"""BLK c (insilico 2026-11-30): live ex-ante beta of every open book = sum(size x price x beta_60d) / equity, prices = last local close (BN: data/bn/live_4h,
else bnall 1d; HL: hl 1d), beta = strategies.beta_to on the venue's 1d panel (NaN -> 1, as hedge_beta). Pair legs '<COIN>@hl'/'<COIN>@bn' use their venue.
Plus the realised beta of live daily equity returns to BTC since each main book's start (n small: CI quoted). Reads state/paper.db read-only.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_blk_c -> research/is3/blk_c.json"""
import json
import sqlite3

import numpy as np
import pandas as pd

from kripto import data, strategies as ST

NEUTRAL_HINT = ("@bn", "@pair", "main_bn", "listing_short")


def main():
    con = sqlite3.connect("file:state/paper.db?mode=ro", uri=True)
    pos = pd.read_sql("select book, coin, size from positions where size != 0", con)
    eq = pd.read_sql("select ts, book, equity from equity", con)
    eq["ts"] = pd.to_datetime(eq.ts, utc=True)
    last_eq = eq.sort_values("ts").groupby("book").equity.last()
    venues = {}
    for v, ds in (("bn", "bnall"), ("hl", "hl")):
        p = data.load_panel(ds, "1d")
        venues[v] = (p["close"].ffill().iloc[-1], ST.beta_to(p).iloc[-1], (p["close"]["BTC"].pct_change()))
        del p
    rows = []
    for book, g in pos.groupby("book"):
        expo, betax, miss = 0.0, 0.0, []
        bn_book = book.endswith("@bn") or book.endswith("main_bn")
        for coin, size in zip(g.coin, g["size"]):
            if "@" in coin:
                base, v = coin.split("@")
            else:
                base, v = coin, ("bn" if bn_book else "hl")
            px, beta, _ = venues[v]
            pr = px.get(base, np.nan)
            if not np.isfinite(pr):
                miss.append(coin)
                continue
            b = beta.get(base, np.nan)
            n = size * pr
            expo += n
            betax += n * (b if np.isfinite(b) else 1.0)
        e = float(last_eq.get(book, np.nan))
        rows.append({"book": book, "equity": round(e, 1), "net_w": round(expo / e, 3), "exante_beta": round(betax / e, 3),
                     "neutral_by_design": any(h in book for h in NEUTRAL_HINT), "missing_px": miss})
    out = {"exante": rows, "realised": {}}
    btc_bn = venues["bn"][2]
    for book in ("main", "main_bn", "main@pair", "shadow:carry@bn", "shadow:flow@bn"):
        e = eq[eq.book == book].set_index("ts").equity
        d = e.resample("1D").last().dropna()
        r = d.pct_change().dropna()
        b = btc_bn.reindex(r.index.normalize()).to_numpy()
        ok = np.isfinite(b)
        r, b = r.to_numpy()[ok], b[ok]
        if len(r) < 8:
            continue
        bb = float(np.cov(r, b)[0, 1] / b.var())
        res = r - bb * b
        se = float(res.std() / (b.std() * np.sqrt(len(r))))
        out["realised"][book] = {"days": int(len(r)), "beta": round(bb, 3), "ci95": [round(bb - 2 * se, 3), round(bb + 2 * se, 3)]}
    for r in rows:
        flag = " <-- NEUTRAL BOOK |beta| > .15" if r["neutral_by_design"] and abs(r["exante_beta"]) > 0.15 else ""
        print(f"{r['book']:28s} eq {r['equity']:8.1f} net_w {r['net_w']:+.3f} beta {r['exante_beta']:+.3f} {r['missing_px'] or ''}{flag}")
    print(json.dumps(out["realised"]))
    json.dump(out, open("research/is3/blk_c.json", "w"), indent=1)


if __name__ == "__main__":
    main()
