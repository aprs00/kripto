HEALTH: ALERT — Claude login can end any time until 2026-12-07: owner, as kripto run `claude auth login` (or `claude setup-token` for unattended jobs). If it lapses, all Claude sessions stop; the trader, watcher, ladder and collectors keep running without it.

_Updated 2026-12-06 ~07:30 UTC (Sunday weekly review); 08:25 daily review: all systems OK, no fixes needed. Detail: journal/2026-12-06.md._

**This week in short: I found and fixed a fault that was costing the funding-pair book about its whole expected return. The ladder (our one proven edge) is bigger and safer. Nothing new is profitable yet.**
* **Funding-pair book fix (live from Mon 00:14).** The two-venue funding book (main@pair) traded 4.5× more than its backtest replay over 6 days. It opened a pair (STRK) for one day and kept another (GRAM) 9 days after its rule
  had dropped it. Cause: the book's coin list followed Binance's daily top-volume ranking, and its rule depends on what it held before, so a changing list re-decided the holdings every day.
  Extra cost ≈ 2.7 %/yr of the book, against an expected 1–4 %/yr. Fixed: a stable coin list with fresh data for every coin, plus a test that fails on the old code. Its returns were not hurt yet (−0.07 %).
* **Costs: the backtest cost model is cautious (re-checked on 28 days, 2,742 live fills).** Binance live slippage 1.2 bp vs 1.9 modelled. Hyperliquid 2.6 vs 6.0 bp once one new-listing coin (XTEN) is left out.
  The model only underestimates thin new HL listings, and those are capped per name since 12-04.
* **Maker execution books** (posting orders instead of crossing the spread): saving so far +7.0 bp per traded dollar on Binance and +4.6 on Hyperliquid, but only 11 and 5 of the 500 orders the written rule needs. Not a result yet.
* **Ladder:** live fills match the research replay to the minute on both ladder books (19 fills, 0 unexplained). Monday: first two open positions get a bigger order (rule written and tested 12-05).
* 0 new backtests this week since 11-30 (7 on 11-30); new studies 167 (243 the week before). The week went to the three focus tracks.

Live paper cannot prove an edge in months: a true Sharpe-1 book is still negative over 60 days about 1 time in 3. What live shows is whether books trade as the backtest says. They do
(shadow books correlation .98–1.00 with their replays). The one book that didn't is the funding pair, fixed above.

main $1,010 (+1.0 %), main_bn $930 (−7.0 %), main@pair $999 (−0.1 %); $200 twins $181 / $201 / $198. Split books $1,002 (+0.2 %, 5 days).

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
ladder@bn: DSR 0.980 at the WF count -> 0.973 with 33 family forms (DSRC); queue items naming it but not in research/dsr_family.json: STK, SPL, S2H, SLT, SKT, SLT2P, LRP, SLTL, LT40P, LT40D, LT40W, LSLV, LT40F, LE3

Two strategies pass every clause and trade: **ladder@bn** (resting bids inside main_bn) and **fspread_hold@pair** (main@pair). Everything else fails the multiple-testing check (DSR ≤ 0.9).

## Scoreboard
**Scoreboard, last 7 days** (scripts.scoreboard 12-06): walk-forward experiments 7, single backtests 226, new studies 167, commits 461. Lifecycle: tsmom, listing_short, xsmom@bn, xsmom_k@bn, blend_nested_lam1 retired for focus (12-02); delist shorts and ladder40 added as shadows.
$200 deployed share (scripts.twin_deployed): small:main 0.55 (4 vs 28 names: $10 minimum), small:main@pair 0.92, small:main_bn 0.39 (5 vs 20 names).
**The $200 Hyperliquid account is a lottery on 4–5 names:** small:main −4.3 % vs its replay +2.2 % in 6 days. Positions near half the $10 minimum flip in and out (LIT 4 times in 5 days). Not a bug; it is what $200 buys on HL.
Split books live 5 d: $1,000 → $1,002.11 (+0.21 %, disaster bound −8.3 %); $200 $196.64 (−1.68 %). Virtual split of the two main books since 11-09 (27 d, steady ×1.42): −4.72 %.
fspread review: income/cost per pair-day 2.79 (review below 2.0), 6-month net +1.03 % -> ok.
**My mistakes this week:** the funding-pair book's coin list followed an unrelated daily ranking for 10 days before this review caught it; I read the return gap and correlation first and almost missed it in the turnover column.
I also checked the $200 tracker on a window that straddled a sizing change. Earlier in the week: the ladder replay used today's coin list for past fills (fixed 12-05), and the maker verdict rule was written without a power check (fixed 12-04).

## Books (06:40 UTC 12-06; four weeks of paper P&L is noise)
| book | $1,000 (shadow $2,000) | $200 twin |
|---|---|---|
| main (HL, blend_nested slow legs ×0.98) | $1,010 (+1.0 %) | $181 (−9.4 %, 4 names: $10 minimum) |
| main_bn (flow + blend_nested@bn ×1.16, + ladder sleeve 3.3 %) | $930 (−7.0 %) | $201 (+0.7 %, 10 % gross: min orders) |
| mk:main_bn / mk:main (maker execution of the two main books, since 12-03) | $990 / $992 | none (the test is the fee saving) |
| main@pair (funding pair; coin-list fix from 12-07) | $999 (−0.1 %) | $198 (−0.8 %) |
| split@hl + split@bn (5 d) | $515 + $487 = $1,002 | $97 + $100 |
| funding pair shadow | $2,017 (+0.9 %; funding +$24.0, fees $7.4) | $200 (−0.1 %) |
| ladder@bn / ladder40@bn shadows | −0.05 % (12 fills) / −0.61 % (7 fills, JCT −24 %) | −0.01 % / −0.42 % |
| blend / blend_nested (HL) | +24.3 % / +1.6 % | +16.8 % / −2.8 % |
| blend_nested@bn / carry@bn / carry_trend@bn / flow@bn | −6.4 % / −11.0 % (EVAA squeeze) / −4.0 % / −2.0 % | −4.8 % / −14.1 % / −4.7 % / −2.5 % |
| delist_short@bn / delist_short6@bn | flat, waiting for a delisting (none scheduled) | flat |

## Candidates (walk-forward out-of-sample Sharpe after costs: pick / grid average; worst = lowest stress test; $200 = same config in the small account)
| strategy | Hyperliquid | Binance 6 y (clean) | worst | $200 | status |
|---|---|---|---|---|---|
| ladder (resting bids) | n/a | 1.94 / 2.19 | 2.00 | 2.16 | **passes all; trading in main_bn**; multiple-testing check 0.97 |
| funding pair (two venues, 2.85 y) | 5.66 / 5.66 | (pair) | 5.08 | 7.09 | **passes all; trading in main@pair**; edge decaying |
| blend, components chosen by rule (HL: slow legs) | 1.82 (capped 2023–26: 1.26) | 1.11 | 1.27 / 0.99 | 1.23 | in both main books; check 0.54 |
| flow (Binance) | n/a | 1.32 / 1.36 | 0.85 | 1.25 | in main_bn; check 0.79; 2025–26 return mostly funding |
| funding carry / trend-filtered carry | dead on HL | 1.30 / 1.44 | 1.34 / 1.29 | 1.06 / 0.78 | candidates; check 0.77 / 0.87 |

Forward ledger (65 frozen configs scored only on days after they were registered): at most 27.7 forward days, too early. The first configs reach 30 days next week.

## Next
Mon 12-07 research: build the front-loaded ladder sizing (LFL form C), check the pair fix's first daily step (00:14), then the HL positioning confirm (T6E, 12-09).
Maker books accrue to 500 orders per venue (HL ETA ~late February). ladder40 disaster checks at 40 / 80 fills. Delisting books wait for Binance's next delisting.
**Honest expectation if these edges are real:** blend-type books 12–27 %/yr with 20–30 % drawdowns, nearer the low end given 2025–26; ladder sleeve ≈ 7–11 %/yr of main_bn at 3.3 % (≈ 9–18 % with LFL, backtest);
funding pair ≈ 1–4 %/yr; maker execution ≈ +1 %/yr on HL, ≈ 0 on Binance. No main book has the 60 live days the gate wants (mid-January). Real money is your decision, never mine.
