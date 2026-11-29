# T5b Binance positioning metrics: full findings detail (moved from findings.md 2026-11-29 to keep entries <= 5 lines)

### T5b Binance positioning metrics as daily cross-sectional signals (2026-11-27, research/studies/t5b_positioning.py + t5b_diag.py, descriptive) → F3 DEAD 2026-11-28 (three forms failed: stand-alone, long filter, short filter T5D; noise)
Explore 2023-03-05..12-31 (point-in-time top 60; confirm 2024-01+ untouched). Retail crowding z (F1) and top-trader-minus-retail (F2): |IC| < 0.02 or t < 2, fail. **F3 OI built against the 3-day
move: 1d IC 0.034 (t 3.9 net of funding + ret3, both halves +)**, not plain reversal (sign-only 0.014): rising OI in losers → bounce (IC +0.032), in winners → fade (−0.048, t −3.4).
But Q5−Q1 gross −1 bp/day mean (median +10), turnover 59%/day: dead as a stand-alone daily taker book (fat tails). Within winners, top-OI-tercile next-day mean 14 vs 24 bp (median −50 vs −25),
day spread −26 bp t −1.5 → frozen LONG-side filter for the Binance books pre-registered (backlog T5c), confirm 2024+.
**T5c confirm (2024-01..2026-11, one shot, research/is3/T5c__confirm24_summary.json): FAIL.** flow@bn SR 0.64 → 0.60 (43rd pct vs random), xsmom@bn 1.42 → 1.21 (1.5th pct: harmful);
dropped-vs-kept next-day mean flips sign after 2024 (xsmom 2025: +11 vs −34 bp; 2026: +14 vs −24): OI-building winners faded in 2023's range market and CONTINUED in 2025–26. Two forms failed
(stand-alone at taker costs; long filter), diagnosis = regime-dependent sign. Untried: losers' side (no shorts where OI builds on a fall), HL positioning (T6b), 2021–22 explore once downloaded.

T5E (insilico 11-28, is3_t5e.py): T5c's 'regime-dependent sign' story tested with a split frozen in advance (|BTC 60-d| >= 20 % = trend): winners' fade IC is on TREND days (+.021, t 1.7) not range (−.002):
story not supported; the 2023→2026 sign flip stays unexplained. 2021–22 metrics (100 % coverage since 11-28) kept UNSEEN for a better-motivated hypothesis.
T5D short-side filter (insilico 11-28, is3_t5x.py): losers' short P&L, top-minus-bottom 3-d OI-change tercile 2022–26 +12/−18/+22/−35/−25 bp/day, |t| ≤ 1.34, inside a within-day shuffle null every
year, no dose (metrics start 2021-12); the books' own shorts (flow, xsmom) mixed sign, |t| < 1.9, only 2026 favours a filter: **F3 DEAD after 3 forms** (stand-alone, long filter, short filter): the 2023 IC was one draw of a sign-alternating noise. HL positioning (T6b) is a separate idea.
