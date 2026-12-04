"""F2R (research 2026-12-04, pre-registered in the journal before the run): rest the maker order until the book's NEXT rebalance instead of 60 min.
One frozen config, no pick: W = 240 min on Binance (4h books), 1440 min on HL (daily books), taker residue at +W, otherwise the live rule unchanged.
Same orders and samples as F2C (pair books excluded: F2P showed their legs run apart). Adopt for the live mk books only if on BOTH explore (< 11-24)
and confirm (11-24..12-03) the saving > +1.5 bp/unit AND > the 60-min baseline + 1.5 bp/unit.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.f2r_rest"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from research.studies.f2p_pair_maker import load, replay, summary

ROOT = Path(__file__).resolve().parents[2]
BOOKS = ["main", "main_bn", "shadow:flow@bn", "shadow:blend_nested", "shadow:blend_nested@bn"]
SPLIT, END = pd.Timestamp("2026-11-24", tz="UTC"), pd.Timestamp("2026-12-03", tz="UTC")   # orders need their full window closed
W = {"bn": 240, "hl": 1440}


def main():
    f, mins, now = load(BOOKS)
    f = f[f.ts < END]
    out = {"spec": __doc__.split("\n")[1], "W": W}
    ok = True
    for name, x in (("explore", f[f.ts < SPLIT]), ("confirm", f[f.ts >= SPLIT])):
        b, r = summary(replay(x, mins, now)), summary(replay(x, mins, now, window=W))
        out[name] = {"base_60": b, "rest_to_next": r,
                     "by_venue": {v: summary(replay(y, mins, now, window=W)) for v, y in x.groupby("venue")}}
        ok &= r["saving_bp_per_unit"] > 1.5 and r["saving_bp_per_unit"] - b["saving_bp_per_unit"] > 1.5
    out["adopt"] = bool(ok)
    out["run"] = now.isoformat(timespec="seconds")
    print(json.dumps(out, indent=1))
    (ROOT / "research" / "is3" / "f2r.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
