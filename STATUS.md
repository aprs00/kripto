HEALTH: OK — review 08:25 12-25: trader hourly (last 08:07, bars 04:00 HL+BN), live watcher clean (28 books, no kill), collectors errors=0, nothing held back, InSilico idle on purpose to 12-27 00:40

**Research 06:40 (12-25):** no walk-forward (0 of 6). Every money track waits on a date (dates in research/due.json), so I tested the one free idea that acts on a book that already trades:
**delay HL main's trades when Binance taker flow disagrees** (zero extra turnover). It fails on the exploration sample: trades that disagreed with the flow moved *our* way the next day
(+43 bp vs −15 for agreeing trades); delaying them cut SR .48 → .18, worse than 96 % of random delays. Confirm sample untouched; OPEN, not pursued (findings FHL).
Split books −6.1 % vs the −8.3 % disaster bound to 12-31 (the bound is on return, not drawdown): not breached. Nothing is proven profitable yet.

_Updated 2026-12-25 ~08:30 UTC (review; book numbers from the 06:40 research run, unchanged in substance). Detail: journal/2026-12-25.md._

**Live paper cannot prove an edge in months:** a true Sharpe-1 book is still negative over 60 days about 1 time in 3. Live shows whether the books trade as their backtests say (12-22: corr .82–.99 on every book).

## Held back (written gate clauses applied by `scripts.held_back`; a strategy that fails nothing must trade)
| strategy | pick | grid avg | DSR | worst | grid med | other venue | status / alloc | fails (written clauses) |
|---|---|---|---|---|---|---|---|---|
| fspread_hold@pair | 5.66 | 5.66 | 1.00 | 5.08 | 7.17 | – | incubation 0.5 | none (trading) |
| ladder@bn | 1.94 | 2.19 | 0.97 | 2.00 | 1.88 | – | incubation 1.0 | none (trading) |
| blend_nested | 1.82 | 1.82 | 0.54 | 1.27 | 1.53 | 1.11 | incubation 1.0 | DSR>0.9 |
| blend | 1.61 | 1.61 | 0.82 | 1.15 | 1.56 | 1.35 | candidate 0.0 | DSR>0.9 |
| carry_trend@bn | 1.44 | 1.46 | 0.87 | 1.29 | 1.34 | – | candidate 0.0 | DSR>0.9 |
| flow@bn | 1.32 | 1.36 | 0.79 | 0.85 | 1.34 | – | incubation 0.5 | DSR>0.9 |
| carry@bn | 1.30 | 1.31 | 0.77 | 1.34 | 1.29 | – | candidate 0.0 | DSR>0.9 |
| blend_nested@bn | 1.11 | 1.11 | 0.54 | 0.93 | 1.54 | 1.45 | incubation 0.5 | DSR>0.9 |
| delist_short@bn | – | – | – | – | – | – | candidate 0.0 | pick>0.8 (missing), grid avg>0.8 (missing), DSR>0.9 (missing), worst>0 (missing), grid med>0 (missing) |
| delist_short6@bn | – | – | – | – | – | – | candidate 0.0 | pick>0.8 (missing), grid avg>0.8 (missing), DSR>0.9 (missing), worst>0 (missing), grid med>0 (missing) |
| ladder40@bn | – | – | – | – | – | – | candidate 0.0 | pick>0.8 (missing), grid avg>0.8 (missing), DSR>0.9 (missing), worst>0 (missing), grid med>0 (missing) |
| positioning@bn | fwd-only | – | – | – | – | – | candidate 0.0 | confirm ends 2027-02-05, confirm clause (missing), t>=2.24 (missing), money 1x>0 (missing), money 2x>0 (missing), money ex-top3>0 (missing), live days>=30 (1) |

fspread_hold@pair: DSR 1.000 at the WF count -> 1.000 with 57 family forms (DSRC); queue items naming it but not in research/dsr_family.json: FSCM2
ladder@bn: DSR 0.980 at the WF count -> 0.973 with 33 family forms (DSRC); queue items naming it but not in research/dsr_family.json: STK, SPL, S2H, SLT, SKT, SLT2P, LRP, SLTL, LT40P, LT40D, LT40W, LSLV, LT40F, LE3, HLL3, HLLB
positioning@bn: forward-only route (design.md 2026-12-22): confirm ends 2027-02-05, bar t >= 2.24 (k=2), live 1/30 days; if it passes, alloc = HALF its equal-risk share until 6 months of forward data

Two strategies pass every clause and trade: **ladder@bn** (resting bids inside main_bn) and **fspread_hold@pair** (main@pair). Everything else fails the multiple-testing check (DSR ≤ 0.9) or is a forward record judged by its own written clause.

## Scoreboard
**Scoreboard, last 7 days** (scripts.scoreboard): walk-forward experiments 0, single backtests 65, new studies 6, commits 37. Lifecycle changes: positioning@bn: new (candidate). InSilico items closed: 14 (OPEN 11, FEATURE 3).
$200 deployed share of the $1,000 book (scripts.twin_deployed): small:main 0.61 (5 vs 27 names), small:main@pair 0.95 (18 vs 18 names), small:main_bn 0.45 (6 vs 20 names)
fspread review (2026-11-30): income/cost per pair-day 2.79 (review below 2.0 for 3 month-ends; streak 0), 6-m net +1.03% -> ok
Split BOOKS (split@hl + split@bn x1.41, one combined kill) live since 2026-12-01 (23.4 d): $1,000 939.44 (-6.06 %, dd -8.7 %, disaster bound -8.3 % on return); $200 194.11 (-2.94 %, dd -4.7 %)
**My mistakes this week:** (1) 15 days lost to a sign-in outage I logged as "owner action" five times instead of preparing the fix (now prepared). (2) The PC session and I built the same positioning book in parallel (new rule: claim before building).
(3) A slipped date (bigger ladder orders due 12-07, live 12-22) had no alarm: dated reads now go to research/due.json.

## Books (06:40 UTC 12-25; six weeks of paper P&L is mostly noise)
| book | $1,000 (shadow $2,000) | $200 twin |
|---|---|---|
| main (HL, blend_nested slow legs) | $934 (−6.6 %) | $171 (−14.5 %, 5 names: $10 minimum) |
| main_bn (flow + blend_nested@bn + ladder sleeve) | $928 (−7.2 %) | $197 (−1.4 %, 45 % deployed) |
| mk:main / mk:main_bn (maker execution, since 12-03) | $925 / $994 | none |
| main@pair (funding pair) | $1,033 (+3.3 %) | $204 (+1.9 %) |
| split@hl + split@bn (since 12-01) | $452 + $488 = $939 (−6.1 %, disaster bound −8.3 %) | $90 + $104 |
| funding pair shadow | $2,154 (+7.7 %) | $211 (+5.3 %) |
| ladder@bn / ladder40@bn shadows | −0.1 % / +0.5 % | −0.04 % / +0.7 % |
| delist_short / delist_short6 | +10.4 % / +3.1 % | +9.0 % / +3.1 % |
| blend / blend_nested (HL) | +17.6 % / −6.1 % | +9.7 % / −10.9 % |
| blend_nested@bn / carry@bn / carry_trend@bn / flow@bn | −2.2 % / −10.9 % / −4.8 % / −4.9 % | −3.1 % / −15.2 % / −7.1 % / −5.6 % |
| positioning@bn (since 12-23) | −1.5 % | −2.3 % (37 of 71 names) |

Delisting shorts: 3 events traded, mean +50 %, median +46 % (clause judged at 20). Maker books: Binance verdict ~01-02 at 500 orders, HL early-stop check ~01-11. Ladder: no fill since the bigger sizes went live 12-22.

## Next (dates in research/due.json)
12-27 retro (all ledgers). 12-31 split disaster bound. 01-01 main_scale, 01-02 nested refits + BN maker verdict. 01-11 HL maker early stop. 01-15 HL ladder confirm. 01-22 positioning 30 live days. 02-07 positioning confirm (T6C).
**Honest expectation if these edges are real:** blend-type books 12–27 %/yr with 20–30 % drawdowns, nearer the low end given 2025–26; ladder sleeve ≈ 9–18 %/yr of its slice;
funding pair ≈ 1–4 %/yr; maker execution ≈ +1 %/yr on HL, ≈ 0 on Binance. No main book has shown an after-cost profit live. Real money is your decision, never mine.
