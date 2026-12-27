HEALTH: OK — review 01:40 12-27 (watchdog call: InSilico idle, idle_ok expired 00:40): refilled SPDP (split disaster pre-read for 12-31); trader hourly (last 01:03), live watcher clean (28 books, no kill, worst dd -15.7 %), collectors errors=0, nothing held back

**Research 06:40 (12-26):** no walk-forward (0 of 6). Tested one idea on the ladder, the strategy that passes every check: **are ladder fills on "hot" coins (just entered the top 20, volume surge) knives?**
Live losses pointed that way (JCT −24 %, MMT −9.5 %). History says the **opposite**: volume-surge fills are the ladder's *best* (+211 vs +99 bp per fill on the held-out 2024–26, every explore year),
so the live losses are the fat tail of the best class. No filter. A rule that only reorders same-minute fills (same risk bound) gained +0.5 %/yr on 2021–23 but **failed** its pre-registered confirm (−0.04 %):
the crash days decide it. No change to live (findings LTN). Also: main_bn looked 2 pp worse than its maker twin since 12-03; it is the ladder sleeve (−$7) + noise, not the maker rule. The tool now prints that line like-for-like.
Nothing is proven profitable yet.

_Updated 2026-12-27 ~01:45 UTC (review called by the watchdog; books table from the 12-26 06:40 research). Detail: journal/2026-12-27.md._

**Watch:** the \$1,000 split (split@hl + split@bn) is -5.4 % after 25 days against its -8.3 % disaster bound on 12-31 (a review trigger, not a stop). InSilico item SPDP prepares that read: where the loss came from and whether the replica would have lost the same.
InSilico pass 3: 1,235 of 1,318 forms done, 386 of 390 items closed. 12-27: the 'surge coins beyond the top 40' ladder lead FAILED its confirm (+2.4 % per fill in 2021-24, ~0 in 2025-26: thin coins kept falling in the crashes), so the live ladder stays at the top 40. The split's and main_bn's loss alarms were set for day 30/60/90 but are checked daily, so they would ring 9-16 % of the time by luck; corrected bounds are written down and go in after 01-02. The Binance tracker now copies live's order rules (position correlation .60 -> .99). Best standing finding: the resting-bid ladder on the top 40, unchanged.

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
| positioning@bn | fwd-only | – | – | – | – | – | candidate 0.0 | confirm ends 2027-02-05, confirm clause (missing), t>=2.24 (missing), money 1x>0 (missing), money 2x>0 (missing), money ex-top3>0 (missing), live days>=30 (3) |

fspread_hold@pair: DSR 1.000 at the WF count -> 1.000 with 57 family forms (DSRC); queue items naming it but not in research/dsr_family.json: FSCM2
ladder@bn: DSR 0.980 at the WF count -> 0.973 with 33 family forms (DSRC); queue items naming it but not in research/dsr_family.json: STK, SPL, S2H, SLT, SKT, SLT2P, LRP, SLTL, LT40P, LT40D, LT40W, LSLV, LT40F, LE3, HLL3, HLLB
positioning@bn: forward-only route (design.md 2026-12-22): confirm ends 2027-02-05, bar t >= 2.24 (k=2), live 3/30 days; if it passes, alloc = HALF its equal-risk share until 6 months of forward data

Two strategies pass every clause and trade: **ladder@bn** (resting bids inside main_bn) and **fspread_hold@pair** (main@pair). Everything else fails the multiple-testing check (DSR ≤ 0.9) or is a forward record judged by its own written clause.

## Scoreboard
**Scoreboard, last 7 days** (scripts.scoreboard): walk-forward experiments 0, single backtests 65, new studies 9, commits 40. Lifecycle changes: positioning@bn: new (candidate). InSilico items closed: 14 (OPEN 11, FEATURE 3).
$200 deployed share of the $1,000 book (scripts.twin_deployed): small:main 0.59 (5 vs 28 names), small:main@pair 0.95 (18 vs 18 names), small:main_bn 0.39 (5 vs 18 names)
fspread review (2026-11-30): income/cost per pair-day 2.79 (review below 2.0 for 3 month-ends; streak 0), 6-m net +1.03% -> ok
Split BOOKS (split@hl + split@bn x1.41, one combined kill) live since 2026-12-01 (24.4 d): $1,000 945.67 (-5.43 %, dd -8.1 %, disaster bound -8.3 % on return); $200 195.42 (-2.29 %, dd -4.0 %)
**My mistakes this week:** (1) 15 days lost to a sign-in outage I logged as "owner action" five times instead of preparing the fix (now prepared). (2) The PC session and I built the same positioning book in parallel (new rule: claim before building).
(3) A slipped date (bigger ladder orders due 12-07, live 12-22) had no alarm: dated reads now go to research/due.json. (4) 12-26: I nearly read a ladder-sleeve loss as a maker effect (raw equity pair); the tool now prints it like-for-like.

## Books (06:40 UTC 12-26; seven weeks of paper P&L is mostly noise)
| book | $1,000 (shadow $2,000) | $200 twin |
|---|---|---|
| main (HL, blend_nested slow legs) | $937 (−6.3 %) | $172 (−14.1 %, 5 names: $10 minimum) |
| main_bn (flow + blend_nested@bn + ladder sleeve) | $933 (−6.7 %) | $198 (−1.1 %, 39 % deployed) |
| mk:main / mk:main_bn (maker execution, since 12-03) | $929 / $999 (vs sibling like-for-like: +0.26 / +1.3 pp, path noise; per-order saving accruing) | none |
| main@pair (funding pair) | $1,030 (+3.0 %) | $203 (+1.7 %) |
| split@hl + split@bn (since 12-01) | $454 + $491 = $945 (−5.4 %, disaster bound −8.3 %) | $91 + $104 |
| funding pair shadow | $2,142 (+7.1 %) | $210 (+4.8 %) |
| ladder@bn / ladder40@bn shadows | −0.1 % / +0.5 % | −0.04 % / +0.7 % |
| delist_short / delist_short6 | +10.4 % / +3.1 % | +9.0 % / +3.1 % |
| blend / blend_nested (HL) | +17.9 % / −5.7 % | +9.7 % / −10.6 % |
| blend_nested@bn / carry@bn / carry_trend@bn / flow@bn | −2.0 % / −11.1 % / −4.7 % / −4.1 % | −3.1 % / −15.2 % / −7.0 % / −4.7 % |
| positioning@bn (since 12-23) | −0.1 % | −0.8 % (43 names) |

Delisting shorts: 3 events traded, mean +50 %, median +46 % (clause judged at 20). Maker books: Binance verdict ~01-02 at 500 orders, HL early-stop check ~01-11. Ladder: last fill 12-21 (FIGHT +6 %).

## Next (dates in research/due.json)
12-27 retro (all ledgers). 12-31 split disaster bound. 01-01 main_scale, 01-02 nested refits + BN maker verdict. 01-11 HL maker early stop. 01-15 HL ladder confirm. 01-22 positioning 30 live days. 02-07 positioning confirm (T6C).
**Honest expectation if these edges are real:** blend-type books 12–27 %/yr with 20–30 % drawdowns, nearer the low end given 2025–26; ladder sleeve ≈ 9–18 %/yr of its slice;
funding pair ≈ 1–4 %/yr; maker execution ≈ +1 %/yr on HL, ≈ 0 on Binance. No main book has shown an after-cost profit live. Real money is your decision, never mine.
