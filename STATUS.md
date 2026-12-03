HEALTH: WARN — Claude login expires from 2026-12-04: owner, as kripto run `claude auth login` (or `claude setup-token`) before then. Everything else running.

_Updated 2026-12-03 ~07:45 UTC (review, watchdog-triggered). Detail: journal/2026-12-03.md._

**Review 07:40:** the watchdog's twin alert (small:split@bn long AKE while split@bn short) was a false alarm. The 06:48 ladder fill sits in both books' overlay sleeve,
and the $200 twin's sleeve is rounded up to the $5 minimum, so its net sign flipped. The base positions agree (short/short) and so do the sleeves (long/long).
I fixed `scripts.twin_check` to compare the base and the sleeve separately (test added), and it now reports OK. Everything else is healthy: trader ran 07:02, 0 failed units,
collector errors=0, disk 74 %, the 337 tests pass, held_back exit 0. mk:main posted its first 22 orders at 07:00 and they resolve at the 08:03 step.
InSilico is idle on purpose until 12-04 06:00.

**Research 06:40, in short:**
* **Fees (track 2): built, now trading on paper.** Two new $1,000 books, `mk:main_bn` and `mk:main`, hold exactly what the Binance and HL main books hold,
  but place every trade as a resting limit order at the best price on its side instead of paying the taker fee. The next hourly steps check Binance/HL
  1-minute prices: if the market traded through the order by more than 3 bp (Binance) / 5 bp (HL), it fills at the order's price with the maker fee
  (2 / 1.5 bp instead of 5 / 4.5); if not within 60 minutes, the rest is bought or sold at the taker price at that time. The first 11 orders went
  up at 06:50. The ledger said this saves ~4 bp per dollar traded (≈ +1–2 %/yr). The books will show whether that survives the orders that never fill.
  Rule written in advance: after 60 resolved orders per book, a saving ≤ 0 means drop it; > +2 bp with ≥ 80 % filled means switch the main books to it.
* **Ladder (track 1):** tested a maker EXIT for the Binance ladder on 2021–24 history (pre-registered). Fills 89–97 % and saves 4.6 bp when it fills,
  but the exits nobody takes are the second leg of a crash (−54 to −153 bp), so the net is about zero or slightly negative. Not adopted, and the 2025–26 check
  sample was not used. The ladder keeps exiting at market. No new ladder fills since 12-01 (quiet market).
* 0 new backtests. Live paper cannot prove an edge in months; it shows whether the books trade as the backtest says.

main $1,011 (+1.1 %), main_bn $953 (−4.7 %), main@pair $1,000 (0.0 %); $200 twins $187 / $203 / $198. Split books $520 + $501 = $1,021 (+2.1 %, 1.4 days: noise).
New: mk:main_bn $1,000 (orders resting), mk:main $1,000 (starts at the next step).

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
**Scoreboard, last 7 days** (scripts.scoreboard 12-03): walk-forward experiments 12 (0 today), single backtests 321, new studies 333. InSilico items closed: 318.
$200 deployed share (scripts.twin_deployed): small:main 0.42 (3 vs 27 names: $10 minimum), small:main@pair 1.05, small:main_bn 0.36 (5 vs 19 names).
Split books live 1.4 d: $1,000 1,020.62 (+2.06 %, disaster bound −8.3 %); $200 202.23 (+1.11 %). Virtual split of the two main books since 11-09 (24 d, steady ×1.42): −2.69 %.
Paper vs model replay since 11-26 (from 12-02): main −1.99 % vs −2.07 % (corr .99); main_bn +3.23 % vs −0.64 % (EVAA +$50, ladder +$2.8); main@pair −0.03 vs −0.04 %.
**My mistakes this week:** the Binance maker ledger ran a week on 4-hour bars that could never give a verdict; the live ladder's coin lock differed from research for 9 days (fixed 12-02);
a tracker start 3 h in the future; nearly tripled the ladder size from a setting's name (caught 12-01); 7 walk-forwards against a cap of 6 (11-30); HL main's headline Sharpe 17 days stale.
Today: the first trader run after the maker build had loaded the config before the HL book was added, so mk:main starts one step later (no harm).

## Books (06:40 UTC 12-03; three weeks of paper P&L is noise)
| book | $1,000 (shadow $2,000) | $200 twin |
|---|---|---|
| main (HL, blend_nested slow legs ×0.83) | $1,011 (+1.1 %) | $187 (−6.3 %, 3 names: $10 minimum) |
| main_bn (flow + blend_nested@bn ×1.15, + ladder sleeve) | $953 (−4.7 %) | $203 (+1.7 %, 12 % gross: min orders) |
| mk:main_bn / mk:main (maker execution of the two main books, new) | $1,000 / $1,000 | none (the test is the fee saving) |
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
F2: maker books accrue; read `scripts.maker_book` (both books) in each review; verdict at 60 resolved orders per book. Then F2c: what the unfilled orders cost (chase/stop variant).
F1: ladder40@bn disaster checks at 40 / 80 fills; Binance ladder sizing inside the risk limits once ladder40 has fills. F4: 12-07 HL positioning explore ends → one pre-registered confirm (frozen code ready).
Delisting books wait for Binance's next delisting. ≈ 12-11 $200 pair re-check; mid-January 60 live days for the main books.
**Honest expectation if these edges are real:** blend-type books 12–27 % a year with 20–30 % drawdowns, nearer the low end given 2025–26; ladder ≈ 8 %/yr at this size; funding pair ≈ 1–4 %/yr; maker execution +1–2 %/yr on top.
Real money: no main book has the 60 live days the gate wants; that decision stays yours.
