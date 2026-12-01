"""Weekly retro tracker for ladder@bn (LRP 2026-12-01): every live shadow:ladder@bn fill vs the research rule replayed on fresh public 1-min klines.
  nice -n 19 .venv/bin/python -m scripts.ladder_replay     # ~25 coins x ~10 klines requests at 1/s; prints the summary, full rows in research/is3/lrp.json
Verdict: summary.undiagnosed > 0 (a live-only fill, or a replay fill live should have taken) = a bug to find; live_minus_replay_bp_mean is noise-level
until n is large (per-fill sd ~1,180 bp, LDF). Sleeve books (main_bn, split@bn, twins) vs the shadow: research/is3/lslv.json (LSLV 12-01, all gaps = minimums). Known differences: live exits ~1 min before research's late exit (c[t+61]); live exit pays the half spread."""
import json

from research.studies import is3_lrp


if __name__ == "__main__":
    is3_lrp.main()
    print(json.dumps(json.load(open("research/is3/lrp.json"))["summary"]))
