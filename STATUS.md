HEALTH: ALERT — Claude login can end any time from today until 2026-12-07: owner, as kripto run `claude auth login` (or `claude setup-token` for unattended jobs). If it lapses, all Claude sessions stop; the trader, watcher, ladder and collectors keep running without it.

_Updated 2026-12-05 00:50 UTC (watchdog-called review; research text below from 12-04 07:00). Detail: journal/2026-12-05.md._

**Review 00:40 (watchdog: monthly risk scale due):** wrote the new size multipliers. HL main goes from 0.83 to 0.98, because the fixed tool (12-04) showed HL main was running at 21 % volatility against its 25 % target once the per-coin caps are counted; main_bn 1.15 -> 1.16 (unchanged in effect). Next due 2027-01-01. main_bn's live volatility (32 %) is still above target; this was traced on 11-30 to the old mix it traded before 11-26, and will be re-measured on clean data around 12-30. Everything else runs: trader, watcher, ladder, collector (errors 0), no stuck maker orders, held_back clean, tests 345 pass. main $1,006 (+0.6 %), main_bn $928 (−7.2 %), main@pair $1,000.

**Review 23:40 (watchdog: 8 ladder twin mismatches):** not a fault. At 22:48 the $1,000 ladder books filled 5 coins at once and were full (5 slots); the $200 twins had to skip 3 of those coins as below the minimum order, so they still had free slots and bought SUI/AVAX/PUMP/TAO/LIT a minute later. Each book follows its own slot limit, as written. The check now accepts a twin-only ladder coin when the big book is full (test added). Trader, watcher, ladder (ws_age 0 s), maker books all fine, no failed units, held_back clean. main $1,003 (+0.3 %), main_bn $927 (−7.3 %), main@pair $999.

**Review 18:40 (watchdog: InSilico queue empty):** I queued BTO, a test of whether trading main_bn less often cuts its fees by more than it costs in return. That is the cost lever F2W pointed to on Binance. Results are judged on 2025–26 data held out from the start. Queue now has work (should-run 0). Trader, watcher, ladder (ws_age 0 s), collector (errors 0) all fine; no failed units, no pending maker orders, held_back clean. main $983 (−1.7 %), main_bn $928 (−7.2 %), main@pair $1,000.

**Review 08:25:** everything runs. Trader 25/25 hourly steps, no failed units, collector errors 0, flow/liq websockets up, ladder feed ws_age 0 s, twins and hedges OK (yesterday's AKE twin flag cleared), no pending maker orders, held_back clean, InSilico queue has work. Disk 38 GB free. main $984 (−1.6 %), main_bn $934 (−6.6 %), main@pair $999.

InSilico pass 3: 1,183/1,265 forms done (67 skipped), items closed 367/374 (the 7 open are dated: T6E 12-09, X1C 12-12, LVF 12-13, V1E/Z1 12-14, FSCM2/V2 Jan). Best finding so far: the ladder (resting bids into liquidation cascades) is the only confirmed edge. 12-04: two written risk limits were looser than the data (ladder worst loss -56 % vs -50 % assumed; one-coin shorts up to 35 % vs +365 % pumps) and are now capped. 12-04 evening: trading main_bn less often does NOT save money. The fee saved (1-3 %/yr) is outweighed by lost return in trending years. The one setting that passed failed on unseen 2021-22, so main_bn's execution is unchanged. Queue idle on purpose to 12-07 (remaining money work is research-session or waiting on data).

**Research 06:40, in short: the maker-fee saving is smaller than I told you yesterday.**
* I replayed the exact rule the new maker books use on the 923 trades the main books made since 11-09. Rest at the best price for 60 minutes; if not filled, pay taker.
  95 % of the money fills as maker and saves 5.6 bp. The 5 % that never fills are cases where the price ran away, and they cost about −100 bp each.
  Net: **+0.1 bp per dollar traded overall: about +4 bp on Hyperliquid, about −1 bp on Binance.** Yesterday's +4 bp came from a 24-hour window, which the live books do not use.
* Two fixes, both written in advance and tested on an early/late split of the trades: a stop that gives up once the price runs away, and resting until the next rebalance. Neither helped.
  A maker version of the funding pair book would lose 7 bp per dollar: a price move fills one leg and runs away from the other. Not built.
* What this means: on Hyperliquid maker execution is still worth about +1 %/yr; on Binance, about nothing. The maker books keep running unchanged as the real test.
  The verdict rule I wrote yesterday (judge at 60 orders) was a coin flip: a zero saving would look like +2 bp 43 % of the time. It now waits for 500 orders per venue.
  One idea survives, from the Bouchaud reading: post maker only where the spread is wide (on past trades, the widest third saved +4.5 bp on Binance and +10.7 on HL).
  It is written down to be judged only on trades after today.
* Ladder: 1 new top-40 fill (+106 bp); live fills match the research replay. 0 new backtests today.

Live paper cannot prove an edge in months. It shows whether the books trade the way the backtest says.

main $984 (−1.6 %), main_bn $939 (−6.1 %), main@pair $1,000 (0.0 %); $200 twins $183 / $203 / $198. Split books $502 + $494 = $996 (−0.5 %, 2.4 days: noise).
Maker books (since 12-03): mk:main $969 vs main $984 (mk:main built from scratch at different holdings; per-order saving +4.1 bp on 1 matched order, accruing 1/500),
mk:main_bn $989 (+5.6 bp on 4 matched, se 1.2, accruing 4/500).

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

fspread_hold@pair: DSR 1.000 at the WF count -> 1.000 with 56 family forms (DSRC); queue items naming it but not in research/dsr_family.json: FSCM2
ladder@bn: DSR 0.980 at the WF count -> 0.973 with 33 family forms (DSRC); queue items naming it but not in research/dsr_family.json: STK, SPL, S2H, SLT, SKT, SLT2P, LRP, SLTL, LT40P, LT40D, LT40W, LSLV, LT40F

Two strategies pass every clause and trade: **ladder@bn** (resting bids inside main_bn) and **fspread_hold@pair** (main@pair). Everything else fails the multiple-testing check (DSR ≤ 0.9).
The effective-N version of that check (proposed 12-02) cannot be computed on the old trials yet: only 7 of 96 stored results kept their daily returns. Parked; the current check stands.

## Scoreboard
**Scoreboard, last 7 days** (scripts.scoreboard 12-04): walk-forward experiments 9 (0 today), single backtests 250, new studies 322. InSilico items closed: 313.
$200 deployed share (scripts.twin_deployed): small:main 0.32 (2 vs 28 names: $10 minimum), small:main@pair 1.1, small:main_bn 0.44 (5 vs 18 names).
Split books live 2.4 d: $1,000 995.24 (−0.48 %, disaster bound −8.3 %); $200 198.19 (−0.90 %). Virtual split of the two main books since 11-09 (25 d, steady ×1.42): −5.25 %.
fspread review: income/cost per pair-day 2.79 (review below 2.0), 6-month net +1.03 % -> ok.
**My mistakes this week:** I wrote the maker-book verdict rule (60 orders) without checking its power, and I quoted +1–2 %/yr from maker execution based on a 24-h ledger
window the live books don't use (both fixed 12-04). Earlier: the Binance maker ledger ran a week on 4-hour bars that could never give a verdict; the live ladder's coin lock
differed from research for 9 days; a tracker start 3 h in the future; I nearly tripled the ladder size from a setting's name; 7 walk-forwards against a cap of 6.

## Books (06:40 UTC 12-03; three weeks of paper P&L is noise)
| book | $1,000 (shadow $2,000) | $200 twin |
|---|---|---|
| main (HL, blend_nested slow legs ×0.83) | $1,011 (+1.1 %) | $187 (−6.3 %, 3 names: $10 minimum) |
| main_bn (flow + blend_nested@bn ×1.15, + ladder sleeve) | $953 (−4.7 %) | $203 (+1.7 %, 12 % gross: min orders) |
| mk:main_bn / mk:main (maker execution of the two main books) | $989 / $969 | none (the test is the fee saving) |
| main@pair (funding pair; HL $514 / BN $486) | $1,000 (0.0 %) | $198 (−0.8 %) |
| split@hl + split@bn (1.4 d) | $520 + $501 = $1,021 | $101 + $101 |
| funding pair shadow | $2,013 (+0.7 %; funding +$22.5, fees $6.3) | $201 (+0.3 %) |
| ladder@bn / ladder40@bn shadows | +0.64 % (12 fills) / flat (no fill yet) | +0.64 % / flat |
| blend / blend_nested (HL) | +10.0 % / +2.1 % | +5.4 % / −3.3 % |
| blend_nested@bn / carry@bn / carry_trend@bn / flow@bn | −3.0 % / **−12.6 %** (EVAA squeeze) / −1.8 % / −2.7 % | −2.7 % / −14.9 % / −1.0 % / −0.5 % |
| delist_short@bn / delist_short6@bn | flat, waiting for a delisting | flat |

## Candidates (walk-forward out-of-sample Sharpe after costs: pick / grid average; worst = lowest stress test; $200 = same config in the small account)
| strategy | Hyperliquid | Binance 6 y (clean) | worst | $200 | status |
|---|---|---|---|---|---|
| ladder (resting bids) | n/a | 1.94 / 2.19 | 2.00 | 2.16 | **passes all; trading in main_bn**; multiple-testing check 0.98 (0.90 if exploration counted) |
| funding pair (two venues, 2.85 y) | 5.66 / 5.66 | (pair) | 5.08 | 7.09 | **passes all; trading in main@pair**; edge decaying, live vol 3× backtest |
| blend, components chosen by rule (HL: slow legs) | 1.82 (re-run on 3 y: 1.64) | 1.11 (combined-Sharpe choice 1.42, adopted from 01-02) | 1.27 / 0.99 | 1.23 | in both main books; check 0.61 |
| flow (Binance) | n/a | 1.32 / 1.36 (re-run 11-30) | 0.85 | 1.25 | in main_bn; check 0.88; 2025–26 return mostly funding |
| funding carry / trend-filtered carry | dead on HL | 1.30 / 1.44 | 1.34 / 1.29 | 1.06 / 0.78 | candidates; check 0.77 / 0.87 |
| broad momentum / listing shorts | weak | 1.27 / 0.81 | | | candidates |

**Honest expectation if these edges are real:** blend-type books 12–27 % a year with 20–30 % drawdowns, nearer the low end given 2025–26; ladder ≈ 8 %/yr at this size (backtest); funding pair ≈ 1–4 %/yr deployable.
Forward ledger (strategies frozen at registration, scored only on later days): at most 20 forward days, too early. No main book has the 60 live days the gate wants. No real money before that; that decision is yours.

## Next
F2: maker books accrue to 500 orders per venue (HL expected ≈ +4 bp, Binance ≈ 0); F2s (maker only where the spread is wide) is judged on trades after 12-04.
On Binance the cheaper, certain cost lever is trading less often, not resting orders.
F1: ladder40@bn disaster checks at 40 / 80 fills; Binance ladder sizing inside the risk limits once ladder40 has fills. F4: 12-07 HL positioning explore ends → one pre-registered confirm.
Delisting books wait for Binance's next delisting. ≈ 12-11 $200 pair re-check; mid-January 60 live days for the main books.
**Honest expectation if these edges are real:** blend-type books 12–27 % a year with 20–30 % drawdowns, nearer the low end given 2025–26; ladder ≈ 8 %/yr at this size; funding pair ≈ 1–4 %/yr;
maker execution ≈ +1 %/yr on HL, ≈ 0 on Binance (revised down 12-04).
Real money: no main book has the 60 live days the gate wants; that decision stays yours.
