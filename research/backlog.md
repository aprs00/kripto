# Research backlog (open work only, highest expected value first)

Rewritten in the 2026-12-27 retro: the old file had grown to 86 KB of mostly finished or superseded prose. It is kept **verbatim** in
`research/backlog_archive_2026-12.md`: grep an item id there for its full history before working on it. Done items go to `research/backlog_done.md`.
Rules: one item = at most 3 lines here; a dated read goes in `research/due.json` (health WARNs); results go to findings.md, not here.
Read research/findings.md (Index) before picking anything.

**FOCUS (owner reset 2026-12-02, CLAUDE.md): only these three tracks, in this order.** Everything below "Parked" waits until a track result changes the order.

## Track 1: ladder (resting bids that buy forced selling), the only strategy that passes every check
00. [ ] **conquer2@bn and conquer@bn** (PRO2 / ONE3, live 2026-12-29): first rebalance 12-30 00:0x UTC; next review checks fills, gross about 1-2.5x, no ERROR from engine3, positions = one.weights. Weekly: live vs replay. No rule changes from its live results.
0. [ ] **best@bn** (BEST1 12-29): lead account, ladder + delist_short6. First new delisting after 12-29: check entry <= 15 min after first sight and cover at +6 h (paper.event_due), in best@bn too.
   LADV variations accrue (scripts.ladder_variants). Untried: the take-profit at ~2x size; write its full-book bound first, then judge forward only.
1. [ ] **LT40 after its WF (LT40R 12-27: gate FAIL on DSR only).** Registered ladder/bntop40_1m: pick 1.75, grid avg 2.60 (top-20 2.19), DSR .84 < .9 (top-20 .97 at the
   same N 99), worst 2.45. Cause: max-in-sample refit picks s10/h240 that under-deliver (pick-avg gap .86). No re-run (RULE 5). LT40S forward = disaster check. Open GENERAL question for
   a retro (not for ladder40 in that session): SELX 12-27 (selx.json) pick < grid avg in 9/9 good grids; weigh "DSR on the record of the rule live trades" in design.md only with a rule-free rationale.
2. [ ] **HLL3 HL top-20 ladder confirm** (prereg research/is3/hll3_a.json, due.json hll1_confirm 2027-01-15; build spec HLLB). Pass -> build the HL ladder sleeve for main, AND pre-register PLD-H: the HL ladder in main@pair's HL account
   (pair HL legs are short alts = a hedge in cascades; PLD 12-28 failed only because the BN account is long alts. Pair alone earns 0.8 %/yr in 2025-26.)
3. [ ] **LFL check** (form C sizes live since 12-22): each retro, ladder_replay undiagnosed 0 and live fill sizes = LFL_SCHED by fill index.
4. [ ] LDF-CLAUSE: live ladder fills are a disaster check, not a test (per-fill sd ~1,180 bp); keep the disaster wording in STATUS. Closed ideas: LAK (ask side) DEAD,
   LTN/LTNP/LTNB no filter, no surge priority, no coins beyond 40 except via LT40S (findings).

## Track 2: maker execution for the books that trade (a fee saved is certain money)
5. [ ] **F2 BN verdict at 500 distinct orders** (due.json f2_maker_bn_500 2027-01-02; retro f2hi_bn): adopt if saving > max(2, 1.3 se), stop if <= 0; adoption = maker
   becomes main_bn's default execution AND scripts/live_vs_backtest's replay changes in the same commit (standing lesson: a tracker changes with the rule).
   12-27: BN 392/500, −9.2 bp/unit (maker fills +5.8, 6.6 % taker residue −222 bp, day t −1.07): on course for STOP; HL 145 orders −2.0. No reading before the count.
6. [ ] **F2H HL**: early stop at 250 if <= 0 (due 2027-01-11), verdict at 500 (~02-17). F2s half-spread filter: BN 250 ~01-18, HL ~05-20 (research/is3/f2s_prereg.json).
7. [ ] If BN maker stops: the next certain BN cost lever is none on turnover (BTO dropped); record it and look at the fspread pair's own fees (it pays 9 $/2.2 k in 6 weeks).

## Track 3: data only we have
8. [ ] **T6C positioning confirm** (frozen T6D money form, window ends 2027-02-05, t >= 2.24; held_back forward-only route). positioning@bn live-30 check 2027-01-22
   (`scripts.positioning_replay --gate`, corr >= .7, cost <= 1.5x). If both pass: incubation at HALF its equal-risk share (design.md 2026-12-22).
9. [x] T3 funding spread as a signal: T3P 12-28 closed OPEN for focus (standalone no power; filter on HL main longs confirm t 1.81 < 2). Revisit only with a new angle.
   fspread pair itself: FSCR retire-review trigger (income/cost < 2.0 for 3 month-ends) runs in the scoreboard.
10. [ ] W2 / TSZ-HL (HL taker flow and trade sizes, our collection): underpowered (W2R 12-22, MDE .08); next look ~2027-06 as a flow@bn input, not before.

## Running, judged by dated or counted clauses (no work until the clause is due)
11. [ ] Split books: 12-31 read vs -8.3 % (due split_disaster_30d; SPDP decision rule in research/is3/spdp.json), then APPLY SPBR running-min bounds 01-02 (due).
12. [ ] main_scale refit due 2027-01-01 (`scripts.main_scale --write`); LDR (HL main in the listing drought) is read in that session.
13. [ ] Delisting shorts: delist_ledger judged once at 20 traded events (CONFIRMED if mean AND median > +5 %, t > 2); 6-h book on its own fills (DQSC n 30).
14. [ ] Event ledgers (E1H, V1E, L2_tail, FT5E): verdict only at their written n; E1 build trigger in research/is3/e1_decision.json.
15. [x] SMBH obsolete (12-28 S2HC hand check: small:main_bn holds 8 names, BTC 0 (target $11 < half its $52 effective minimum), deployed .67); S2HC/SMEF closed: live = step x price replica.
16. [ ] Dead-list audit, two per retro. L1 hourly lead-lag and the minute-bar battery audited 12-27 (hold, see findings). weekend_revert, range_retest, tsize_capit, mousetrap audited 12-27 (DLA2/DLA3, hold). + profile levels, spike_high_short (DLA4). + unit-price, US-session momentum (DLA5). + PL1, InSilico T3 (DLA6), funding_contra, fspread (DLA7), T8R, LV3 (DLA8) 01-01. Next: FSM (fspread maker legs), HFY.

## Parked (do not start without a written reason that beats tracks 1-3; full text in the archive)
F3 effective-N DSR (gate bookkeeping) · T13 new sleeves · T10 bnall re-runs of survivor-sensitive BN verdicts · T0b HL carry re-check ~2027-05 · L1p single-liquidation
spring-back (from 2027-02-17, 3 months of data/bn/liq) · DSVP HL delistings (verdict at >= 2) · SQF squeeze trim (re-prereg at >= 10 episodes) · CBS hourly stops (mixed sign)
· CTF main_bn's negative-funding longs · KS1b kill probability · HFX2 HL two-account main · X1H/X1c/X1f fspread exit band and robustness (forward data) · L6 ewm20 vol target
· T5b Binance positioning metrics · T7 top-account clusters · LBX HL-first BN launches (dormant) · XSH · Z1-INPUT · RLGW · MBD (automated) · DQT/DQW/DQV delist build notes
· L2/L2b/L3/L5/R3/R7/D1 library minute ideas (dead at taker costs; only via maker or as filters) · T2b listing_short follow-ups · PRB2-F (moot: lam1 retired 12-02).
