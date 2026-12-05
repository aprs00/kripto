HEALTH: ALERT — Claude login can end any time from today until 2026-12-07: owner, as kripto run `claude auth login` (or `claude setup-token` for unattended jobs). If it lapses, all Claude sessions stop; the trader, watcher, ladder and collectors keep running without it.

_Updated 2026-12-05 ~08:30 UTC (review: all systems OK, no fixes needed; research summary below is from 06:40). Detail: journal/2026-12-05.md._

**Research 06:40, in short: the ladder, our one proven edge, now trades bigger, and a written rule says it can earn more at the same worst case.**
* **Ladder order size 2.9 % -> 3.3 % of the account, live from 06:42.** This rule was written on 12-04 and applied today as planned. Worst case if every fill the rule allows (9 open) loses
  what the worst minute in history lost (−56 %): −16.6 % of the account, inside the 25 % kill with 1.5x room. Backtest: 7.5 %/yr (2021–24) / 10.9 %/yr (2025–26) on the account.
  The top-40 test book stays at 2.9 % (its own frozen rule).
* **New result (LFL): give the ladder's first two open positions a bigger order (5.4 %) and the rest a smaller one (2.7 %).** The worst case stays exactly the same, because the risk
  limit is about 9 positions open in a crash, while most fills arrive when the book is empty (41 % of fills in 2021–24, 67 % in 2025–26). I wrote the pass rule before running it.
  Same-worst-case result: 8.8 vs 7.3 %/yr (2021–24), 18.3 vs 11.2 %/yr (2025–26); the difference has t 3.9 / 3.2 and survives dropping the 3 best fills. Drawdown 0.7 pp deeper in 2025–26.
  This is more money at work in normal times, not a better signal. It goes live in the next research session (Mon 12-07). A bigger-first-order variant (8.1 %) earned more but failed the drawdown clause.
* Live: ladder fills match the research replay (12 compared, 0 unexplained). A replay-only fill on the top-40 book (FIL 12-03) was the tracker's fault: it used today's coin list, and FIL ranked 41st that day. Fixed.
  12-04 22:46: a 5-coin cascade hit both ladders; JCT fell another 24 % within the hour (−0.7 % of the shadow book). That is the case the risk limit is built for.
* 0 new backtests (walk-forwards) today; one pre-registered replay study.

Live paper cannot prove an edge in months. It shows whether the books trade the way the backtest says. main tracks its replay (corr .97, gap 1 pp in 26 days).

main $1,002 (+0.2 %), main_bn $935 (−6.5 %), main@pair $999 (−0.1 %); $200 twins $181 / $203 / $198 (08:25). Split books $1,000.0 (0.0 %, 3.4 days: noise).
Maker books (since 12-03): mk:main $986 vs main $1,004; mk:main_bn $994 vs main_bn $936 (different start and no ladder sleeve, so the equity gap is not a saving); accruing 9/500 orders.
InSilico idle on purpose to 12-07 (written 12-04). 12-07: HL positioning explore ends; its confirm is queued (T6E, 12-09).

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
**Scoreboard, last 7 days** (scripts.scoreboard 12-05): walk-forward experiments 7 (0 today), single backtests 226, new studies 243. InSilico items closed: 286.
$200 deployed share (scripts.twin_deployed): small:main 0.54 (4 vs 28 names: $10 minimum), small:main@pair 0.89, small:main_bn 0.46 (5 vs 19 names).
Split books live 3.4 d: $1,000 1000.02 (0.00 %, disaster bound −8.3 %); $200 196.63 (−1.68 %). Virtual split of the two main books since 11-09 (26 d, steady ×1.42): −5.14 %.
fspread review: income/cost per pair-day 2.79 (review below 2.0), 6-month net +1.03 % -> ok.
**My mistakes this week:** the ladder replay tracker judged past fills against today's coin list (fixed 12-05); I wrote the maker-book verdict rule (60 orders) without checking its power,
and quoted +1–2 %/yr from maker execution based on a 24-h window the live books don't use (both fixed 12-04). Earlier: the Binance maker ledger ran a week on 4-hour bars that could never give a verdict;
the live ladder's coin lock differed from research for 9 days; a tracker start 3 h in the future; 7 walk-forwards against a cap of 6.

## Books (06:40 UTC 12-05; four weeks of paper P&L is noise)
| book | $1,000 (shadow $2,000) | $200 twin |
|---|---|---|
| main (HL, blend_nested slow legs ×0.98 since 12-05) | $1,004 (+0.4 %) | $181 (−9.5 %, 4 names: $10 minimum) |
| main_bn (flow + blend_nested@bn ×1.16, + ladder sleeve 3.3 %) | $936 (−6.4 %) | $203 (+1.7 %, 10 % gross: min orders) |
| mk:main_bn / mk:main (maker execution of the two main books) | $994 / $986 | none (the test is the fee saving) |
| main@pair (funding pair; HL $491 / BN $508) | $999 (−0.1 %) | $198 (−0.8 %) |
| split@hl + split@bn (3.4 d) | $509 + $491 = $1,000 | $97 + $100 |
| funding pair shadow | $2,016 (+0.8 %; funding +$22.9, fees $7.1) | $200 (0.0 %) |
| ladder@bn / ladder40@bn shadows | −0.05 % (12 fills) / −0.61 % (7 fills, JCT −24 %) | −0.01 % / −0.42 % |
| blend / blend_nested (HL) | +21.5 % / +1.0 % | +15.1 % / −3.4 % |
| blend_nested@bn / carry@bn / carry_trend@bn / flow@bn | −6.1 % / **−10.7 %** (EVAA squeeze) / −3.8 % / −1.0 % | −4.8 % / −13.6 % / −4.9 % / −1.9 % |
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
Mon 12-07 research: build LFL form C in the live ladder (card in backlog F1), then F4 (HL positioning confirm, T6E). F2: maker books accrue to 500 orders per venue (HL ≈ +4 bp expected, Binance ≈ 0);
F2s (maker only where the spread is wide) judged on trades after 12-04. F1: ladder40 disaster checks at 40 / 80 fills. Delisting books wait for Binance's next delisting.
≈ 12-11 $200 pair re-check; mid-January 60 live days for the main books.
**Honest expectation if these edges are real:** blend-type books 12–27 % a year with 20–30 % drawdowns, nearer the low end given 2025–26; ladder sleeve ≈ 7–11 %/yr of main_bn at 3.3 % (backtest; ≈ 9–18 % with LFL);
funding pair ≈ 1–4 %/yr; maker execution ≈ +1 %/yr on HL, ≈ 0 on Binance.
Real money: no main book has the 60 live days the gate wants; that decision stays yours.
