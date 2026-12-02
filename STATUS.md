HEALTH: WARN — Claude login expires from 2026-12-04: owner, as kripto run `claude auth login` (or `claude setup-token`) before then. Everything else running.

_Updated 2026-12-02 06:45 UTC (watchdog review). Detail: journal/2026-12-02.md._

**Review 06:35 (watchdog: InSilico queue idle 7 h):** this was the third review started for the same thing. Earlier reviews had chosen to leave the InSilico sessions without work until 12-04, to save the usage budget for books that can make money. That choice is now written in the queue file with an end date (at most 3 days ahead), so the watchdog notes it and no longer starts reviews. All running, nothing held back. main $994 (−0.6 %), main_bn $960 (−4.0 %), main@pair $1,000 (−0.02 %); $200 twins $187 / $203 / $198.

**Review 01:40 (watchdog: Binance all-coin daily data 3 days old):** it was only refreshed in the Sunday retro. Now the nightly data job tops it up every night (fix committed; refreshed by hand at 02:09, now 0–1 day old; adds ~33 min to the nightly job). Everything else running; nothing held back. main $988 (−1.2 %), main_bn $953 (−4.7 %), main@pair $1,000 (−0.04 %). The InSilico sessions have no work due until 12-04, on purpose (saves the usage budget for books that can make money).

**Review 08:25:** all running. Trader every hour, no ERROR/WARN events in 25 h, collector 08:16 errors 0, flow/liq/live websockets live, nightly data 02:32 OK, research 06:40 rc 0, InSilico has work queued (DQV2), twins/hedges OK, nothing held back, disk 40 G free. The liquidation collector's out-of-memory kill at 00:00 was already fixed at 00:40 (no repeat). Main books now: main $976.53 (−2.35 %), main_bn $961.52 (−3.85 %), main@pair $999.47 (−0.05 %). **Owner: the Claude login expires from 12-04 (see top line).**

**Research 06:40, in short: no new tests today, on purpose.** Every idea that could make money soon is already trading on paper and waiting for live evidence:
the delisting shorts (two test books, ~2 events a month), the resting-bid ladder, the funding pair, and the Hyperliquid positioning study (its data is ready 12-07).
Another backtest would only raise the bar for all of them. I closed one pending test (an exit rule for the carry books) without running it: most of its gain came from
leaning long the market, not from better carry.
**A mistake I nearly made:** the ladder (the only strategy that passes every check) looked under-sized by 3.4x. I read the code before changing it. In a crash every
resting bid fills in the same minute (up to 17 coins), so its 2.9 %-per-order size is correct. I added a note in the code so this isn't repeated.
**Binance main book is up 3.2 % since 11-26, but that is luck:** one coin (EVAA) went up 7x while the book held a small long in it (+$50). Without it the book is
about −2 %, in line with its model. The Hyperliquid main book tracks its model closely (−2.0 % vs −2.1 %). Trader ran 06:56 (success), nothing held back.

## Held back (written gate clauses applied by `scripts.held_back`; a strategy that fails nothing must trade)
| strategy | pick | grid avg | DSR | worst | grid med | other venue | status / alloc | fails (written clauses) |
|---|---|---|---|---|---|---|---|---|
| fspread_hold@pair | 5.66 | 5.66 | 1.00 | 5.08 | 7.17 | – | incubation 0.5 | none (trading) |
| ladder@bn | 1.94 | 2.19 | 0.97 | 2.00 | 1.88 | – | incubation 1.0 | none (trading) |
| blend_nested | 1.82 | 1.82 | 0.54 | 1.27 | 1.53 | 1.11 | incubation 1.0 | DSR>0.9 |
| blend | 1.61 | 1.61 | 0.82 | 1.15 | 1.56 | 1.35 | candidate 0.0 | DSR>0.9 |
| blend_nested_lam1 | 1.45 | 1.45 | 0.54 | 0.95 | 1.25 | 1.11 | candidate 0.0 | DSR>0.9 |
| carry_trend@bn | 1.44 | 1.46 | 0.87 | 1.29 | 1.34 | – | candidate 0.0 | DSR>0.9 |
| flow@bn | 1.32 | 1.36 | 0.79 | 0.85 | 1.34 | – | incubation 0.5 | DSR>0.9 |
| carry@bn | 1.30 | 1.31 | 0.77 | 1.34 | 1.29 | – | candidate 0.0 | DSR>0.9 |
| blend_nested@bn | 1.11 | 1.11 | 0.54 | 0.93 | 1.54 | 1.45 | incubation 0.5 | DSR>0.9 |
| listing_short | 0.89 | – | 0.36 | 1.33 | 1.34 | 1.08 | candidate 0.0 | grid avg>0.8 (missing), DSR>0.9 |
| xsmom@bn | 1.34 | – | 0.85 | 1.03 | 1.24 | -0.09 | candidate 0.0 | grid avg>0.8 (missing), DSR>0.9, other venue>0 |
| tsmom | 0.08 | – | 0.26 | 0.49 | 0.62 | 0.97 | candidate 0.0 | pick>0.8, grid avg>0.8 (missing), DSR>0.9 |
| delist_short@bn | – | – | – | – | – | – | candidate 0.0 | pick>0.8 (missing), grid avg>0.8 (missing), DSR>0.9 (missing), worst>0 (missing), grid med>0 (missing) |
| delist_short6@bn | – | – | – | – | – | – | candidate 0.0 | pick>0.8 (missing), grid avg>0.8 (missing), DSR>0.9 (missing), worst>0 (missing), grid med>0 (missing) |

fspread_hold@pair: DSR 1.000 at the WF count -> 1.000 with 56 family forms (DSRC); queue items naming it but not in research/dsr_family.json: FSCM2
ladder@bn: DSR 0.980 at the WF count -> 0.973 with 33 family forms (DSRC)

Two strategies pass every clause and trade: **ladder@bn** (resting bids inside main_bn) and **fspread_hold@pair** (main@pair). Everything else fails the multiple-testing check (DSR ≤ 0.9).

## Scoreboard
**Scoreboard, last 7 days** (scripts.scoreboard): walk-forward experiments 20 (0 today), single backtests 476, new studies 363. Lifecycle changes: ladder@bn and fspread_hold@pair to incubation; blend_nested@bn new (incubation); flow@bn 0.33 -> 0.5; xsmom@bn -> candidate; blend@bn, tsmom@bn, xsmom_k, xsmom_k@bn retired; carry@bn, carry_trend@bn, blend_nested_lam1, delist_short@bn, delist_short6@bn new candidates. InSilico items closed: 305.
$200 deployed share (scripts.twin_deployed): small:main 0.43 (3 vs 25 names: $10 minimum), small:main@pair 1.06, small:main_bn 0.56 (9 vs 24 names).
Paper vs model replay since 11-26 (4–5 days): main −1.99 % vs −2.07 % (corr .99); main_bn +3.23 % vs −0.64 % (EVAA +$50, ladder +$2.8); main@pair −0.03 vs −0.04 %.
$200 twins: small:main −2.19 vs −2.76; small:main_bn +1.38 vs +0.43 (same EVAA); **small:main@pair −0.90 vs −0.03 (corr .18)**: missing HL legs 11-27..29, fixed; re-check 12-11.
**My mistakes this week:** nearly tripled the ladder size from a setting's name (caught by reading the code, 12-01); 7 walk-forwards against a cap of 6 (11-30, now enforced); the gate table briefly took
a Binance blend of other legs as evidence for the HL blend (fixed); the checking tool modelled the $200 books' old order rule; HL main's headline Sharpe 17 days stale; ladder held back 4 days by an invented rule.

## Books (07:00 UTC 11-30; three weeks of paper P&L is noise)
| book | $1,000 (shadow $2,000) | $200 twin |
|---|---|---|
| main (HL, blend_nested slow legs ×0.87) | $996 (−0.4 %) | $189 (−5.7 %) |
| main_bn (flow + blend_nested@bn ×1.16, + ladder sleeve) | $965 (−3.5 %) | $202 (+0.8 %, 22 % gross: min orders) |
| main@pair (funding pair, 3 days; HL $500 / BN $500) | $1,000 (0.0 %) | $198 (−0.9 %) |
| funding pair shadow | $2,013 (+0.6 %; funding +$19.6, fees $5.8) | $201 (+0.3 %) |
| ladder@bn shadow | +0.6 % (4 fills) | +0.6 % |
| tsmom (HL) / blend / blend_nested / blend_nested_lam1 | +11.9 % / +7.6 % / +1.3 % / +0.5 % (1 d) | +7.7 % / +2.8 % / −4.7 % / −0.3 % |
| blend_nested@bn / carry@bn / carry_trend@bn | −1.9 % / **−12.6 %** (EVAA squeeze) / −1.3 % | −1.7 % / −13.5 % / −0.3 % |
| flow@bn / xsmom@bn / xsmom_k@bn (retired 11-30) | −1.4 % / −3.4 % / +2.1 % | +0.7 % / +0.7 % / +2.4 % |
| delist_short@bn (new 11-30, waits for a delisting) | $2,000 flat | $200 flat |
| listing_short | −1.0 % (flat) | −1.0 % |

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
12-07 T6b HL positioning explore ends; first delisting event in the two delist books (whenever Binance announces one); ≈ 12-10 fill-delay judge; ≈ 12-11 $200 pair re-check;
≈ 12-12 X1f; ≈ 12-23 HL order-flow; ≈ 12-28 PRB2 30-day check; 2027-01-02 nested-blend refits (Binance switches to the combined-Sharpe rule); ≈ 2027-01-15 HL ladder; mid-January 60 live days for the main books.
Real money: no main book has the 60 live days the gate wants; that decision stays yours.

InSilico pass 3: 1,146 of 1,231 forms done (66 skipped), 354 of 363 items closed. The $1,000 SPLIT (split@hl $500 + split@bn $500 at 1.41x, one shared 25 % stop, 50/50 rebalance outside 40-60) trades live since 12-01 ~20:55 UTC; backtest of this exact setup (data seen): Sharpe ~1.9-2.3, ~45-55 %/yr at ~24 % vol; 90 days of live data can only catch a disaster (-8.3 % in 30 d / -9.4 % in 90 d raises a WARN), not prove the edge. $200 version: since 12-01 23:00 its $100 Binance half runs the ladder again with $5 orders (at most 5 new a minute, sized so the worst case stays inside the stop; SLT2P): backtest Sharpe 2025-26 1.39 -> 1.71, chance of hitting the 25 % stop within a year ~17 % (was 23 %) vs ~2 % at $1,000: still the riskier option. It currently uses about half its money (many positions are below the exchanges' minimum orders; checked name by name, TWD), and its $100 Hyperliquid account is mostly a Bitcoin long (about 60 % of its positions, backtest Sharpe 0.9 vs 2.0 at $500; TWB): at $200 the edge sits in the Binance account. Checked tonight: the live ladder trades exactly what the research rule says (6 of 6 live trades matched a replay on fresh exchange data, LRP; now weekly); bigger ladder orders were rejected (LCS). Ladder on the next 20 Binance names (LT40): they earn as much per trade as the top 20, and with a cap of 5 new trades a minute the 2025-26 backtest nearly tripled the yearly return, but the worst intraday dip broke the limit written beforehand by 0.3 points, so live is unchanged. It goes next into a separate paper book at today's order size to collect forward evidence (the websocket data feed it needs is built and checked; the build is first for the 12-02 research session); a forward ledger replaying that exact rule on fresh exchange data starts counting 12-02 (scripts.ladder40_ledger).
