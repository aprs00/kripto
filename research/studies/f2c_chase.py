"""F2C (research 2026-12-04, pre-registered in the journal before the run): does a STOP on resting maker orders rescue the saving?
Live maker rule (kripto/maker.outcome) + stop S bp (research.studies.f2p_pair_maker.outcome_stop), S in {10, 25, 50}, W = 60.
Orders: rebalance taker fills of main, main_bn, shadow:flow@bn, shadow:blend_nested, shadow:blend_nested@bn, shadow:fspread_hold@pair, main@pair.
EXPLORE = posted before 2026-11-24; CONFIRM = 2026-11-24 .. 2026-12-03 (scored only for the explore pick and the baseline, then all for the record).
Adopt only if on CONFIRM the pick beats the no-stop baseline by > 1.5 bp/unit AND its own saving > +1.5 bp/unit.
  PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.f2c_chase"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from research.studies.f2p_pair_maker import load, replay, summary

ROOT = Path(__file__).resolve().parents[2]
BOOKS = ["main", "main_bn", "shadow:flow@bn", "shadow:blend_nested", "shadow:blend_nested@bn", "shadow:fspread_hold@pair", "main@pair"]
SPLIT = pd.Timestamp("2026-11-24", tz="UTC")
STOPS = [None, 10.0, 25.0, 50.0]


def main():
    f, mins, now = load(BOOKS)
    f = f[f.ts < pd.Timestamp("2026-12-04", tz="UTC")]
    ex, cf = f[f.ts < SPLIT], f[f.ts >= SPLIT]
    explore = {str(s): summary(replay(ex, mins, now, s)) for s in STOPS}
    cand = {k: v for k, v in explore.items() if k != "None"}
    pick = max(cand, key=lambda k: cand[k]["saving_bp_per_unit"])
    base_c = summary(replay(cf, mins, now, None))
    pick_c = summary(replay(cf, mins, now, float(pick)))
    adopt = bool(pick_c["saving_bp_per_unit"] - base_c["saving_bp_per_unit"] > 1.5 and pick_c["saving_bp_per_unit"] > 1.5)
    rest = {s: summary(replay(cf, mins, now, float(s))) for s in cand if s != pick}   # record only, after the decision
    out = {"spec": __doc__.split("\n")[1], "explore": explore, "pick": pick, "confirm_baseline": base_c, "confirm_pick": pick_c,
           "adopt": adopt, "confirm_others_after_decision": rest, "run": now.isoformat(timespec="seconds")}
    print(json.dumps(out, indent=1))
    (ROOT / "research" / "is3" / "f2c.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
