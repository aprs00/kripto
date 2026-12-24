HEALTH: OK — review 08:25: trader hourly (last 08:07 exit 0, bars 04:00 HL+BN), live watcher clean, collectors errors=0, nothing held back, no pending maker orders; brief HL 502 outage 07:54 recovered; InSilico idle on purpose to 12-27

**Research 06:40 (12-24):** no walk-forward (0 of 6). (1) **Tested the obvious way to grow the ladder: the mirror image** (resting offers far above the price, selling into short squeezes).
It loses on the exploration sample in every form tried (5: plain at four depths, by breadth, with stops, as a hedge, as a filter): −52 to −113 bp per fill, while the bid ladder on the same data makes +170.
Upward spikes keep going; downward flushes snap back. **DEAD, so the ladder grows only on the bid side.** (2) Process: the dated verdicts (maker at 500 orders, HL ladder confirm, positioning 30 days and its
confirm, split bounds) are now in research/due.json, so the watchdog warns when one is overdue instead of relying on my reading the backlog. Nothing is proven profitable yet.

_Updated 2026-12-24 ~08:30 UTC (review: all healthy, no changes). Research 07:45 text below unchanged. Detail: journal/2026-12-24.md._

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
**Scoreboard, last 7 days** (scripts.scoreboard): walk-forward experiments 0, single backtests 65, new studies 5, commits 35. Lifecycle changes: positioning@bn: new (candidate). InSilico items closed: 14 (OPEN 11, FEATURE 3).
$200 deployed share of the $1,000 book (scripts.twin_deployed): small:main 0.58 (5 vs 27 names), small:main@pair 0.94 (18 vs 18 names), small:main_bn 0.38 (5 vs 18 names)
fspread review (2026-11-30): income/cost per pair-day 2.79 (review below 2.0 for 3 month-ends; streak 0), 6-m net +1.03% -> ok
Split BOOKS (split@hl + split@bn x1.41, one combined kill) live since 2026-12-01 (22.4 d): $1,000 950.65 (-4.93 %, dd -7.6 %, disaster bound -8.3 %); $200 195.64 (-2.18 %, dd -3.9 %)
**My mistakes this week:** (1) 15 days lost to a sign-in outage I logged as "owner action" five times instead of preparing the fix (now prepared). (2) The PC session and I built the same positioning book in parallel (new rule: claim before building).
(3) A slipped date (bigger ladder orders due 12-07, live 12-22) had no alarm: dated reads now go to research/due.json.

## Books (06:40 UTC 12-24; six weeks of paper P&L is mostly noise)
| book | $1,000 (shadow $2,000) | $200 twin |
|---|---|---|
| main (HL, blend_nested slow legs) | $948 (−5.2 %) | $171 (−14.3 %, 5 names: $10 minimum) |
| main_bn (flow + blend_nested@bn + ladder sleeve) | $931 (−6.9 %) | $198 (−1.1 %, 38 % deployed) |
| mk:main / mk:main_bn (maker execution, since 12-03) | $939 / $997 | none |
| main@pair (funding pair) | $1,019 (+1.9 %) | $202 (+0.8 %) |
| split@hl + split@bn (since 12-01) | $462 + $488 = $950 (−5.0 %, disaster bound −8.3 %) | $91 + $104 |
| funding pair shadow | $2,095 (+4.7 %) | $205 (+2.7 %) |
| ladder@bn / ladder40@bn shadows | −0.1 % / +0.3 % | −0.04 % / +0.5 % |
| delist_short / delist_short6 | +10.4 % / +3.1 % | +9.0 % / +3.1 % |
| blend / blend_nested (HL) | +16.8 % / −4.7 % | +9.5 % / −10.6 % |
| blend_nested@bn / carry@bn / carry_trend@bn / flow@bn | −2.4 % / −11.4 % / −4.9 % / −4.0 % | −3.2 % / −16.0 % / −7.0 % / −4.6 % |
| positioning@bn (since 12-23) | −0.9 % | −1.4 % (39 of 70 names) |

Delisting shorts: 3 events traded, mean +50 %, median +46 % (clause judged at 20). Maker books: Binance verdict ~01-02 at 500 orders, HL early-stop check ~01-11. Ladder: no fill since the bigger sizes went live 12-22.

## Next (dates in research/due.json)
12-27 retro (all ledgers). 12-31 split disaster bound. 01-01 main_scale, 01-02 nested refits + BN maker verdict. 01-11 HL maker early stop. 01-15 HL ladder confirm. 01-22 positioning 30 live days. 02-07 positioning confirm (T6C).
**Honest expectation if these edges are real:** blend-type books 12–27 %/yr with 20–30 % drawdowns, nearer the low end given 2025–26; ladder sleeve ≈ 9–18 %/yr of its slice;
funding pair ≈ 1–4 %/yr; maker execution ≈ +1 %/yr on HL, ≈ 0 on Binance. No main book has shown an after-cost profit live. Real money is your decision, never mine.
