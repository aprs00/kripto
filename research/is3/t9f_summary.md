# T9F post-only / rest-below: full findings detail (moved from findings.md 2026-11-29 to keep entries <= 5 lines)

### T9F post-only / rest-below execution for the Binance daily books (flow, carry_trend, carry, xsmom; 2026-11-28 insilico, research/studies/is3_t9f.py, not registered) → OPEN (fill-model-bound; backlog T9G)
bnall 1d explore 2021–23, fills from bn100 1h (strict trade-through within 24 h, sim = bt.run exactly): 98–99.7 % fill; filled orders not adversely selected; the unfilled 1–3 % run +4–7 %/24h.
flow (taker 34.5 %/yr, costs 11.4): post-only at the close +4.9 %/yr at q0 but −2.3 at 5 bp stress. Rest k bp below, filled there, + 3 bp stress: k10 flow +2.1 (.55/1.12/4.47), carry_trend +2.7, carry +3.0, xsmom ≈ 0.
Written bar (≥ +1 %/yr at 5 bp, every year) fails for every book; the passing k10 cells are post-hoc (16 per book): no confirm. The value is in the fill model; only live queue/trade-print fills decide (T9G).
T9K dose (is3_t9f k/kp, t9k_*.json): flow rest k 10/20/30/50/100 bp +2.1/+3.6/+5.7/+9.1/+10.6 %/yr (fill 97→80 %); matched random-fill placebo: maker fee alone +7.8–9.0, the level k is paid
back by selection ~1:1, k10 is 5.8 %/yr worse than random fills. HL slow legs +0.8–1.7 ≤ placebo. Frozen for T9G: flow k 50, carry_trend k 20 bp.
T9L live replay (is3_t9l.py): 370 shadow:flow@bn orders 11-10..27 as k50 rest-below: fill 88 % (backtest 90 %); filled −264 vs unfilled +543 bp at 24 h; live slip 1.1 bp → maker saving ≈ 4 bp/unit.
**T9C PRE-REGISTERED confirm 2024–26 (t9c_confirm.json): FAIL both.** flow k50 vs taker +11.3/+14.1/−1.0 %/yr, vs random fee-only fills +2.9/+4.7/−9.7 (pooled −0.16); carry_trend k20 +2.2/+4.2/+1.1 vs taker,
−0.95 vs placebo. Out of sample the gain over taker = the maker fee; the resting depth buys nothing. T9G → LOW-MEDIUM (plain maker fills, forward only).
