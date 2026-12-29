#!/usr/bin/env bash
# Every Sunday-retro ledger in one background job (retro 2026-12-06: the prompt listed ~17 commands by hand; easy to skip one).
# Outputs: logs/retro/<date>/<name>.txt (+ the committed research/*.json each tool writes). Summary: logs/retro/<date>/summary.txt
# Usage (start it FIRST in the retro, in the background, then read the summary):  scripts/retro_ledgers.sh [--since-shadows YYYY-MM-DD] [--since-main YYYY-MM-DD]
# The bnall download + forward_score run last (forward_score needs the fresh panel). Sequential on purpose: shared server RAM.
set -u
cd "$(dirname "$0")/.."
export PYTHONPATH=.
SS=$(date -u -d '7 days ago' +%F); SM=$SS
while [ $# -gt 0 ]; do case $1 in --since-shadows) SS=$2; shift 2;; --since-main) SM=$2; shift 2;; *) echo "unknown $1"; exit 2;; esac; done
D=logs/retro/$(date -u +%F); mkdir -p "$D"; S=$D/summary.txt; : > "$S"
PY=.venv/bin/python
run(){ local name=$1; shift; local t0=$(date -u +%H:%M)
  timeout 2400 nice -n 19 "$@" > "$D/$name.txt" 2>&1; local rc=$?
  local key; key=$(grep -E '"verdict"|undiagnosed|"disaster"|net_bp_per_unit|scheduled,|frozen configs|notional-weighted|ret_live|"n":|"trades":|"replayed":' "$D/$name.txt" | tail -2 | tr -s ' ' | tr '\n' ' ' | cut -c1-200)
  [ -z "$key" ] && key=$(grep '[A-Za-z]' "$D/$name.txt" | grep -v '^WARN' | tail -1 | cut -c1-160)
  echo "$name rc=$rc $t0-$(date -u +%H:%M) | $key" >> "$S"; }
run maker_ledger      $PY -m scripts.maker_ledger
run maker_ledger_1m   $PY -m scripts.maker_ledger --minutes
run maker_ledger_bn1m $PY -m scripts.maker_ledger --minutes --book main_bn --since 2026-12-02 --out research/maker_forward_main_bn_1m.json
run maker_ledger_hl   $PY -m scripts.maker_ledger --venue hl
run maker_book        $PY -m scripts.maker_book --json research/maker_book.json
run maker_book_hl     $PY -m scripts.maker_book --book mk:main --json research/maker_book_hl.json
run f2hi_hl           $PY -m research.studies.f2p_pair_maker --books main shadow:blend_nested --since 2026-12-04T11:00 --out f2hi_hl   # F2H verdict n (HL): stop at 250 if <= 0, verdict 500
run f2hi_bn           $PY -m research.studies.f2p_pair_maker --books main_bn shadow:flow@bn shadow:blend_nested@bn --since 2026-12-04T11:00 --out f2hi_bn   # BN per-venue 500 rule
run squeeze           $PY -m scripts.squeeze_ledger --json research/squeeze_forward.json
run ladder_replay     $PY -m scripts.ladder_replay
run ladder_variants   $PY -m scripts.ladder_variants
run ladder40          $PY -m scripts.ladder40_ledger
run e1h               $PY -m research.studies.is3_e1h
run fwd_events        $PY -m research.studies.is3_fwd_events
run hll3              $PY -m research.studies.is3_hll3 research/is3/hll3_fwd.json   # HLL3_top20_hl_ladder prereg (12-22): HL ladder transfer check
run posr              $PY -m scripts.positioning_replay --gate   # POSR (12-24): positioning@bn live vs replay + FOD clause 4 into gate_evidence.json
run ft5e              $PY -m research.studies.is3_ft5e
run spf               $PY -m research.studies.is3_spf score
run delist            $PY -m scripts.delist_ledger --score
run delist_books      $PY -m scripts.delist_ledger --books
run cost_calibration  $PY -m scripts.cost_calibration
run lvb               $PY -m scripts.live_vs_backtest --since "$SS"
run lvb_main          $PY -m scripts.live_vs_backtest --main --since "$SM"
run download_bnall    $PY -m scripts.download bnall
run forward_score     $PY -m scripts.forward_score
echo "ALLDONE $(date -u +%H:%M)" >> "$S"
