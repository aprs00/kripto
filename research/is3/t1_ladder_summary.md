# InSilico T1 resting bids 30: full findings detail (moved from findings.md 2026-11-29 to keep entries <= 5 lines)

### InSilico T1 resting bids 30 σ below the last price, causal top-20 coins, exit 60 min (2026-11-22, is3_ladtop.py) → CONFIRMED; incubation 2026-11-27 (overlay sleeve of main_bn)
2026-11-27: incubation, alloc 1.0 as an overlay sleeve of main_bn + small:main_bn (design.md 'Overlay sleeves'; `sleeve` table); held back 11-23..27 by an unwritten clause (my error).
Explore 2021–23 +187 bp/fill (n 644, 215 d, every year +), pre-registered 2024–25 +259 (n 356, p .001, two lottery fills 35% of it), 2026 vault once +203 (n 142, p .006, ex-top3 +150).
Account 10% × 5 slots: SR 2.3 / 1.9 / 2.8, cagr 35–38%, worst booked day −8%; 5% size halves everything. Any-coin version refuted (60 fresh coins +13 bp), so the narrowing to liquid coins was post hoc before the vault.
Not yet real: entry at max(limit, minute close) +115 / +150 / +84 (2026 p .18), so the edge is the resting fill; 2025-10-10 marks −34% inside the hour at 10% size (booked −8%). Stops, calm filters and "don't quote when BTC falls" all make it worse
(the cascade is what pays). Needs: live resting-order paper with real queue and outage behaviour, walk-forward, costs ×2 (E2).
E2a 2026-11-23 (is3_e2.py, registered WF `ladder`/bntop20_1m): 18 configs k20–40 × hold 15–240 × slots 5/10, 5%/order, PERCENT_PRICE band: OOS SR 1.94, +14.7%/yr, booked mdd −6%, DSR .98, every year +; all 18 positive but the pick < grid avg 2.19, so trade the FROZEN k30 h60 (2.14; 2× cost 2.04; one bar late 2.14; $200 2.16). Incubation-eligible on Binance; the live resting-order book (E2b) is the missing proof.
E2b 2026-11-23: live paper book running (kripto/ladder.py, kripto-ladder.service): shadow:ladder@bn $2,000 + small $200, candidate, one-bar-late quotes, fills only 30 bp through on later minutes. Not in main_bn until live fills match the backtest (~5 fills/week, ~116 bp/fill gross one-bar-late).
E2c/d 2026-11-23 (is3_e2risk.py, is3_e2d.py): minute-low mark worst −17% of equity at 5%/order (2025-10-10, 2024-01-03) vs booked worst day −4.6%; daily loss caps change nothing (loss lands in one batch minute); exits 3 h late on cascade days do not hurt. Not short insurance: +11% in the main_bn mix's 20 worst weeks, weekly corr −0.12. Live size cut to 2.9% (pre-set: −50% on the largest batch, 17 fills, must stay above the 25% kill); BTC no longer fills in the $2,000 shadow.


## findings.md entry before FCMP compression (2026-11-30, verbatim)
### InSilico T1 resting bids 30 σ below the last price, causal top-20 coins, exit 60 min (2026-11-22, is3_ladtop.py) → CONFIRMED; incubation 2026-11-27 (overlay sleeve of main_bn)
- Rule: resting bids 30 σ below the last price on the causal top-20 Binance coins, exit 60 min. Explore 2021–23 +187 bp/fill (n 644), pre-registered 2024–25 +259 (p .001), 2026 vault once +203 (p .006).
- WF E2a (18 configs): OOS SR 1.94, +14.7 %/yr, booked mdd −6 %, DSR .98, every year +; trade the FROZEN k30 h60 (2.14; 2× cost 2.04; $200 2.16). Any-coin version refuted.
- The edge is the resting fill (market entry +84..150 bp, 2026 p .18); stops/calm filters hurt (the cascade pays). Minute-mark worst −17 % at 5 %/order (2025-10-10): live size 2.9 %.
- Live: kripto/ladder.py since 11-23; incubation 11-27 as an overlay sleeve of main_bn (held back 4 days by my unwritten clause). DSR depends on trial counting (DSP2: .895–.975).
- LDF (is3_ldf.py): per-fill sd ~1,180 bp → live fills cannot pass/fail it within 100 trips; disaster check at 40 trips (mean ≤ −142 bp → demote). Live 11-29: 5 trips +462 bp mean.
- Full detail: research/is3/t1_ladder_summary.md.
