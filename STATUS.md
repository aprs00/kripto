HEALTH: WARN — Claude login expires from 2026-12-04: owner, as kripto run `claude auth login` (or `claude setup-token`) before then, or every Claude session stops; twin check: one leftover $200-book leg (orphan GRAM, fixed in code, closes or gets hedged at the 11-30 00:14 step).

_Updated 2026-11-29 12:45 UTC (watchdog-triggered review: a repeat trigger for the known GRAM orphan, fired because the T5b warning cleared and the remaining set counted as new; the watchdog now triggers only on a reason not yet handed to a review. Trader hourly, collectors errors=0, no failed units, disk 39 G free). Detail: journal/2026-11-29.md._

## Held back (written gate clauses applied by `scripts.held_back`; a strategy that fails nothing must trade)
| strategy | pick | grid avg | DSR | worst | grid med | other venue | status / alloc | fails (written clauses) |
|---|---|---|---|---|---|---|---|---|
| fspread_hold@pair | 5.66 | 5.66 | 1.00 | 5.08 | 7.17 | – | incubation 0.5 | none (trading) |
| ladder@bn | 1.94 | 2.19 | 0.98 | 2.00 | 1.88 | – | incubation 1.0 | none (trading) |
| blend_nested | 1.82 | 1.82 | 0.61 | 1.27 | 1.53 | 1.17 | incubation 1.0 | DSR>0.9 |
| blend | 1.61 | 1.61 | 0.82 | 1.15 | 1.56 | 1.35 | candidate 0.0 | DSR>0.9 |
| flow@bn | 1.45 | 1.36 | 0.88 | 1.20 | 1.00 | – | incubation 0.5 | DSR>0.9 |
| blend_nested_lam1 | 1.45 | 1.45 | 0.61 | 0.95 | 1.25 | 1.17 | candidate 0.0 | DSR>0.9 |
| carry_trend@bn | 1.44 | 1.46 | 0.87 | 1.29 | 1.34 | – | candidate 0.0 | DSR>0.9 |
| carry@bn | 1.30 | 1.31 | 0.77 | 1.34 | 1.29 | – | candidate 0.0 | DSR>0.9 |
| blend_nested@bn | 1.17 | 1.17 | 0.61 | 0.99 | 1.60 | 1.45 | incubation 0.5 | DSR>0.9 |
| xsmom_k@bn | 0.99 | 1.26 | 0.50 | 0.83 | 1.03 | 0.73 | candidate 0.0 | DSR>0.9 |
| xsmom@bn | 1.27 | 1.43 | 0.76 | 1.27 | 1.24 | -0.09 | candidate 0.0 | DSR>0.9, other venue>0 |
| listing_short | 0.89 | – | 0.33 | 1.33 | 1.34 | 0.81 | candidate 0.0 | grid avg>0.8 (missing), DSR>0.9 |
| tsmom | 0.08 | – | 0.31 | 0.49 | 0.62 | 0.79 | candidate 0.0 | pick>0.8, grid avg>0.8 (missing), DSR>0.9 |

Two strategies pass every clause and trade: **ladder@bn** (resting bids inside main_bn; first main-book fill today, AKE +9%) and **fspread_hold@pair** (main@pair).
Everything else fails the multiple-testing check (DSR ≤ 0.9). **Caveat (retro 11-29):** ladder's 0.98 counts walk-forward experiments only; if the 695 exploratory InSilico tests also counted it would be 0.90, just under the bar (the funding pair stays at 1.00 either way). It keeps trading by the written rules; next week I decide which way of counting is right, with a reason that does not depend on any one strategy. blend_nested_lam1 is the Hyperliquid main book's old setting, kept only as a comparison book.

## Scoreboard
**Scoreboard, last 7 days** (scripts.scoreboard): walk-forward experiments 14, single backtests 333, new studies 259. Lifecycle changes: ladder@bn new (incubation, inside main_bn); fspread_hold@pair candidate -> incubation 0.5 (main@pair); blend_nested@bn new (incubation); flow@bn 0.33 -> 0.5; xsmom@bn incubation -> candidate; blend@bn, tsmom@bn, xsmom_k retired; carry@bn, carry_trend@bn, blend_nested_lam1 new candidates. InSilico items closed: 205 (OPEN 158, DEAD 29, FEATURE 11, UNTESTABLE 6, CONFIRMED 1).
$200 deployed share of the $1,000 book (scripts.twin_deployed): small:main 0.72 (7 vs 26 names), small:main@pair 0.98, small:main_bn 1.06 (11 vs 29 names). A week ago it was 0.24 / 0.22: the $200 books now really hold their strategies.
Paper vs backtest per main book (since 11-26): main −0.10 % vs −0.09 % (corr 1.00); main_bn −2.47 % vs −3.28 % (corr .97; the difference is the resting-bid sleeve's fill); main@pair 2 days. Funding-pair shadow over 17 days: +0.86 % live vs +0.66 % backtest (corr .82).
**My mistakes this week:** the checking tool still modelled the $200 books' old order rule after I changed it (found and fixed today); the HL main book's headline Sharpe was 17 days stale (1.87 → 1.45);
a delisting ledger date typed one year early (fixed 11-29); ladder@bn held back 4 days by a rule I invented; 52 fake ladder fills in one study run (caught); InSilico idle 40 h reported as healthy; a research day lost to the usage limit (11-24).

InSilico pass 3: 827 of 898 forms done (48 skipped), 247 of 257 items closed. Best finding so far: the Binance delisting short (short a coin after Binance announces its removal, cover a day before; +20 % median on held-out events, also seen on Hyperliquid's own delistings), tracked on live announcements. Most useful today (11-29 16:47 session): live Binance trading had been allowed to open positions research never opens (trades of $5-10), which let in tiny, wildly moving coins that caused most of main_bn's 9 % loss; live now skips the same small trades research does, and research now charges Binance's real fee. Corrected expectation for main_bn 2025-26: Sharpe about 0.5-1.0 (~18 %/yr, range includes zero), about 0 at $200; HL main 2025-26 Sharpe 2.3 in research and the only book that still works at $200.

## This week in plain words
1. **The $200 option is now real on paper.** Until 11-28 the $200 books skipped every position below the exchange minimum, so they held 1–3 coins. They now round those up to the minimum and hold 72–106 % of what the $1,000 books hold. Their backtests keep 77–85 % of the $1,000 Sharpe.
2. **Binance strategies have been weaker in 2025–26.** Across the nine Binance strategies, out-of-sample results in 2025–26 are about half of 2023–24 (funding carry negative in 2026; the order-flow strategy now earns mostly funding, not price moves). Each strategy alone is within noise, but they all point the same way, and the Binance main book trades them. So read the expectations below at their low end.
3. **Weak spot in the multiple-testing check.** See the caveat under Held back. Only the resting-bid strategy depends on it.
4. **Old verdicts re-checked:** cross-sectional momentum on Hyperliquid was marked dead after only one version had been tested, so it is open again. Two others hold.
5. **What will decide things (all accrue with time, none can be backtested):** maker-order ledgers on both venues (started today), the Binance delisting-short ledger (0 events yet, decides after 20), Hyperliquid positioning data (test window opens 12-08), and 60 live days for the main books (≈ mid-January).

## Books (06:40 UTC; 19 days of paper P&L is noise)
| book | $1,000 (shadow $2,000) | $200 twin |
|---|---|---|
| main (HL, blend_nested slow legs ×0.87) | $1,005 (+0.5 %) | $191 (−4.5 %) |
| main_bn (flow + blend_nested@bn ×1.16, + ladder sleeve) | $907 (−9.3 %) | $199 (−0.4 %) |
| main@pair (funding pair, 2 days; HL $527 / BN $473) | $1,000 (0.0 %) | $199 (−0.7 %) |
| funding pair shadow | $2,013 (+0.6 %; funding +$19.6, fees $5.8) | $201 (+0.3 %) |
| ladder@bn shadow | +0.6 % (4 fills) | +0.6 % |
| tsmom (HL) / blend / blend_nested / blend_nested_lam1 | +11.9 % / +7.6 % / +1.3 % / +0.5 % (1 d) | +7.7 % / +2.8 % / −4.7 % / −0.3 % |
| blend_nested@bn / carry@bn / carry_trend@bn | −2.0 % / +0.5 % / −1.0 % | −1.7 % / +0.3 % / −0.1 % |
| flow@bn / xsmom@bn / xsmom_k@bn | −8.9 % / −17.2 % / −16.2 % | −1.3 % / −12.4 % / −6.4 % |
| listing_short | −1.0 % (flat) | −1.0 % |

## Candidates (walk-forward out-of-sample Sharpe after costs: pick / grid average; worst = lowest stress test; $200 = same config in the small account)
| strategy | Hyperliquid | Binance 6 y (clean) | worst | $200 | status |
|---|---|---|---|---|---|
| ladder (resting bids) | n/a | 1.94 / 2.19 | 2.00 | 2.16 | **passes all; trading in main_bn**; multiple-testing check 0.98 (0.90 if exploration counted) |
| funding pair (two venues, 2.85 y) | 5.66 / 5.66 | (pair) | 5.08 | 7.09 | **passes all; trading in main@pair**; edge decaying, live vol 3× backtest |
| blend, components chosen by rule (HL: slow legs) | 1.82 (old way 1.45) | 1.17 | 1.27 / 0.99 | 1.23 | in both main books; check 0.61 |
| flow (Binance) | n/a | 1.45 / 1.36 | 1.20 | 1.25 | in main_bn; check 0.88; 2025–26 return mostly funding |
| funding carry / trend-filtered carry | dead on HL | 1.30 / 1.44 | 1.34 / 1.29 | 1.06 / 0.78 | candidates; check 0.77 / 0.87 |
| broad momentum / listing shorts | weak | 1.27 / 0.81 | | | candidates |

**Honest expectation if these edges are real:** blend-type books 12–27 % a year with 20–30 % drawdowns, nearer the low end given 2025–26; ladder ≈ 8 %/yr at this size (backtest); funding pair ≈ 1–4 %/yr deployable.
Forward ledger (strategies frozen at registration, scored only on later days): at most 20 forward days, too early. No main book has the 60 live days the gate wants. No real money before that; that decision is yours.

## Next
Mon: three pre-registered one-config tests (order flow without funding, combined-Sharpe component choice, TLQ2); decide the multiple-testing count (DSRC). E1 + LQ1 liquidation prints and main_scale ≈ 12-01;
T6b HL positioning explore ends 12-07; fill-delay ≈ 12-09; X1f ≈ 12-12; HL order-flow ≈ 12-23; PRB2 30-day check ≈ 12-28; nested-blend refits 2027-01-02; HL ladder ≈ 2027-01-15.
