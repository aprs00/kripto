HEALTH: WARN — Claude login expires from 2026-12-04: owner, as kripto run `claude auth login` (or `claude setup-token`) before then. Everything else running.

_Updated 2026-12-02 ~14:50 UTC (research, 2nd slot). Detail: journal/2026-12-02.md._

**Research 14:10, in short (first session under the 12-02 focus reset):**
* **Fees (track 2): settled.** Placing the main books' orders as resting limit orders at the current price, instead of paying the taker fee, fills
  **100 %** of the time on Binance's own 1-minute data (median 1 minute, 90 % within 4.5–15 min) and saves **+4.1 bp per dollar traded**, positive on every one of
  ~20 days, for 637 real orders of main_bn and flow@bn. HL already showed +3.9. The earlier "undecided" was a tool fault: it used 4-hour bars that could not
  tell. Honest size: **about +1.6 %/yr for main_bn, +1.2 %/yr for HL main** at today's trading volume. Real, certain within the fill model, but small.
  Next: build maker execution into a copy of main_bn so it trades that way (one session).
* **Ladder on Hyperliquid (track 1): not where it grows.** A new pre-registered test (buy on HL when HL trades below Binance's price) lost on every setting
  (−50 to −146 bp per trade). The cases where HL fell below Binance were mostly two coins (ACE, INIT) whose HL price broke and stayed broken, not wicks that snap back.
  The original HL ladder test keeps collecting (8 trades so far, 6 in one minute). The Binance ladder stays the one to grow.
* **Retired for focus:** tsmom, xsmom@bn, blend_nested_lam1, listing_short (no trading money, no route to a gate, each already a leg of a blend). 12 entries left.
* 0 new backtests. Live paper cannot prove an edge in months; it shows whether the books trade as the backtest says (they do, see the scoreboard).

main $993 (−0.7 %), main_bn $962 (−3.8 %), main@pair $1,000 (0.0 %); $200 twins $187 / $204 / $198. Split books $510 + $504 = $1,014 (+1.4 %, 0.7 days: noise).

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

## Scoreboard
**Scoreboard, last 7 days** (scripts.scoreboard 12-02 14:45): walk-forward experiments 12 (0 today), single backtests 321, new studies 333. Lifecycle changes today: tsmom, xsmom@bn, blend_nested_lam1, listing_short retired (focus). InSilico items closed: 324.
$200 deployed share (scripts.twin_deployed): small:main 0.43 (3 vs 26 names: $10 minimum), small:main@pair 1.05, small:main_bn 0.41 (6 vs 20 names).
Split books live 0.7 d: $1,000 1,012.29 (+1.23 %, disaster bound −8.3 %); $200 201.60 (+0.80 %). Virtual split of the two main books since 11-09 (23 d, steady ×1.42): −4.45 %.
Paper vs model replay since 11-26 (from 12-02 07:00): main −1.99 % vs −2.07 % (corr .99); main_bn +3.23 % vs −0.64 % (EVAA +$50, ladder +$2.8); main@pair −0.03 vs −0.04 %.
**My mistakes this week:** the Binance maker ledger ran a week on 4-hour bars that could never give a verdict (fixed today in 15 min of data); the live ladder's coin lock differed from research for 9 days (fixed 12-02); a tracker start 3 h in the future; nearly tripled the ladder size from a setting's name (caught 12-01); 7 walk-forwards against a cap of 6 (11-30); the gate table briefly took a Binance blend as evidence for the HL blend; HL main's headline Sharpe 17 days stale.

## Books (14:10 UTC 12-02; three weeks of paper P&L is noise)
| book | $1,000 (shadow $2,000) | $200 twin |
|---|---|---|
| main (HL, blend_nested slow legs ×0.87) | $993 (−0.7 %) | $187 (−6.7 %, 3 names: $10 minimum) |
| main_bn (flow + blend_nested@bn ×1.16, + ladder sleeve) | $962 (−3.8 %) | $204 (+2.0 %, 16 % gross: min orders) |
| main@pair (funding pair; HL $503 / BN $497) | $1,000 (0.0 %) | $198 (−0.8 %) |
| split@hl + split@bn (0.7 d) | $510 + $504 = $1,014 | $101 + $101 |
| funding pair shadow | $2,015 (+0.75 %; funding +$22, fees $6.3) | $202 (+0.75 %) |
| ladder@bn / ladder40@bn shadows | +0.64 % (12 fills) / flat (no fill yet) | +0.64 % / flat |
| blend / blend_nested (HL) | +7.7 % / +0.1 % | +3.5 % / −5.9 % |
| blend_nested@bn / carry@bn / carry_trend@bn / flow@bn | −3.1 % / **−13.5 %** (EVAA squeeze) / −1.8 % / −1.7 % | −2.6 % / −15.7 % / −0.9 % / +0.6 % |
| delist_short@bn / delist_short6@bn | flat, wait for a delisting | flat |
| retired today (focus): tsmom / xsmom@bn / blend_nested_lam1 / listing_short | +10.2 % / −4.0 % / −0.8 % / +0.6 % at retirement | |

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
F2 build: `shadow:main_bn~mk` (orders rest at the decision price, filled from 1-minute data at the next step, rest at taker after 60 min), then HL main.
F1: ladder40@bn disaster checks at 40 / 80 fills; Binance ladder sizing inside the risk limits. F4: 12-07 HL positioning explore ends → one pre-registered confirm.
F3: effective-N multiple-testing check (proposed in design.md). Delisting books wait for Binance's next delisting. ≈ 12-11 $200 pair re-check; mid-January 60 live days for the main books.
**Honest expectation if these edges are real:** blend-type books 12–27 % a year with 20–30 % drawdowns, nearer the low end given 2025–26; ladder ≈ 8 %/yr at this size; funding pair ≈ 1–4 %/yr; maker execution +1–2 %/yr on top.
Real money: no main book has the 60 live days the gate wants; that decision stays yours.
