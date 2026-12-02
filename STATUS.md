HEALTH: WARN — Claude login expires from 2026-12-04: owner, as kripto run `claude auth login` (or `claude setup-token`) before then. Everything else running.

_Updated 2026-12-02 08:30 UTC (review; research text below from 07:10). Detail: journal/2026-12-02.md._

**Review 08:25:** all running. Trader ran every hour (exit 0), no ERROR/WARN events in 25 h, collector errors=0, flow/liq websockets live, nightly data ok,
research 06:40 rc=0. The new ladder price stream works: 40 coins, 0 REST fallbacks (was ~1/min before the 3 s wait fix). Nothing held back.
Only open item is the owner's: **Claude login expires 12-04**. InSilico idle on purpose until 12-04 06:00 (set today, not extended).

**Research 06:40, in short: built the wider ladder test book; no new backtests.** The resting-bid ladder (the only strategy that passes every check) now also
runs as a separate paper book on the 40 most-traded Binance coins instead of 20, taking at most 5 new trades a minute, most-traded coins first
(`shadow:ladder40@bn` $2,000 and its $200 twin, live since 06:44 UTC). In the backtest this wider version earned more but broke a loss limit written beforehand
by 0.3 points, so it gets no real-book money: it only collects live evidence. It is stopped if it averages worse than −0.77 % per trade after 40 trades.
To make 40 coins possible, the ladder now reads prices from Binance's public live price stream instead of asking for each coin every minute. That also
removes ~1,200 requests an hour from the shared server.
**Bug found and fixed while building:** after a price drop the live ladder blocked a coin for an hour only if it actually bought it. The research rule blocks
it either way. Fixed and tested; the existing ladder book still matches its research replay (6 of 6 trades).
Nothing held back. main $994 (−0.6 %), main_bn $960 (−4.0 %), main@pair $1,000 (−0.03 %); $200 twins $187 / $203 / $198.
Split books ($500 HL + $500 Binance, one shared stop; live 0.4 days): $1,013.65 (+1.4 %); $200 version $201.58 (+0.8 %). Too early to mean anything.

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
| ladder40@bn | – | – | – | – | – | – | candidate 0.0 | pick>0.8 (missing), grid avg>0.8 (missing), DSR>0.9 (missing), worst>0 (missing), grid med>0 (missing) |

fspread_hold@pair: DSR 1.000 at the WF count -> 1.000 with 56 family forms (DSRC); queue items naming it but not in research/dsr_family.json: FSCM2
ladder@bn: DSR 0.980 at the WF count -> 0.973 with 33 family forms (DSRC)

Two strategies pass every clause and trade: **ladder@bn** (resting bids inside main_bn) and **fspread_hold@pair** (main@pair). Everything else fails the multiple-testing check (DSR ≤ 0.9).

## Scoreboard
**Scoreboard, last 7 days** (scripts.scoreboard 12-02): walk-forward experiments 13 (0 today), single backtests 379, new studies 337. Lifecycle changes: ladder@bn and fspread_hold@pair to incubation; blend_nested@bn new (incubation); flow@bn 0.33 -> 0.5; xsmom@bn -> candidate; blend@bn, tsmom@bn, xsmom_k, xsmom_k@bn retired; carry@bn, carry_trend@bn, blend_nested_lam1, delist_short@bn, delist_short6@bn, **ladder40@bn** new candidates. InSilico items closed: 324.
Split books live 0.4 d: $1,000 1,013.65 (+1.37 %, disaster bound −8.3 %); $200 201.58 (+0.79 %). Virtual split of the two main books since 11-09 (23 d, steady vol ×1.42): −4.45 %.
$200 deployed share (scripts.twin_deployed): small:main 0.43 (3 vs 25 names: $10 minimum), small:main@pair 1.06, small:main_bn 0.56 (9 vs 24 names).
Paper vs model replay since 11-26 (4–5 days): main −1.99 % vs −2.07 % (corr .99); main_bn +3.23 % vs −0.64 % (EVAA +$50, ladder +$2.8); main@pair −0.03 vs −0.04 %.
$200 twins: small:main −2.19 vs −2.76; small:main_bn +1.38 vs +0.43 (same EVAA); **small:main@pair −0.90 vs −0.03 (corr .18)**: missing HL legs 11-27..29, fixed; re-check 12-11.
**My mistakes this week:** the live ladder's coin lock differed from research for 9 days (fills-only; found and fixed 12-02); set the new tracker's start 3 h in the future (caught on its first run); nearly tripled the ladder size from a setting's name (caught by reading the code, 12-01); 7 walk-forwards against a cap of 6 (11-30, now enforced); the gate table briefly took
a Binance blend of other legs as evidence for the HL blend (fixed); the checking tool modelled the $200 books' old order rule; HL main's headline Sharpe 17 days stale; ladder held back 4 days by an invented rule.

## Books (07:00 UTC 11-30; three weeks of paper P&L is noise)
| book | $1,000 (shadow $2,000) | $200 twin |
|---|---|---|
| main (HL, blend_nested slow legs ×0.87) | $996 (−0.4 %) | $189 (−5.7 %) |
| main_bn (flow + blend_nested@bn ×1.16, + ladder sleeve) | $965 (−3.5 %) | $202 (+0.8 %, 22 % gross: min orders) |
| main@pair (funding pair, 3 days; HL $500 / BN $500) | $1,000 (0.0 %) | $198 (−0.9 %) |
| funding pair shadow | $2,013 (+0.6 %; funding +$19.6, fees $5.8) | $201 (+0.3 %) |
| ladder@bn shadow | +0.6 % (6 fills) | +0.6 % |
| ladder40@bn shadow (new 12-02, top 40, ≤ 5 new/min) | $2,000 flat | $200 flat |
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
ladder40@bn: disaster check at 40 fills (mean < −77 bp/trade → retire) and 80 fills (< −5 bp); weekly `scripts.ladder_replay` must show 0 undiagnosed.
12-07 T6b HL positioning explore ends; first delisting event in the two delist books (whenever Binance announces one); ≈ 12-10 fill-delay judge; ≈ 12-11 $200 pair re-check;
≈ 12-12 X1f; ≈ 12-23 HL order-flow; ≈ 12-28 PRB2 30-day check; 2027-01-02 nested-blend refits (Binance switches to the combined-Sharpe rule); ≈ 2027-01-15 HL ladder; mid-January 60 live days for the main books.
Real money: no main book has the 60 live days the gate wants; that decision stays yours.

InSilico pass 3: 1,146 of 1,231 forms done (66 skipped), 354 of 363 items closed. The $1,000 SPLIT (split@hl $500 + split@bn $500 at 1.41x, one shared 25 % stop, 50/50 rebalance outside 40-60) trades live since 12-01 ~20:55 UTC; backtest of this exact setup (data seen): Sharpe ~1.9-2.3, ~45-55 %/yr at ~24 % vol; 90 days of live data can only catch a disaster (-8.3 % in 30 d / -9.4 % in 90 d raises a WARN), not prove the edge. $200 version: since 12-01 23:00 its $100 Binance half runs the ladder again with $5 orders (at most 5 new a minute, sized so the worst case stays inside the stop; SLT2P): backtest Sharpe 2025-26 1.39 -> 1.71, chance of hitting the 25 % stop within a year ~17 % (was 23 %) vs ~2 % at $1,000: still the riskier option. It currently uses about half its money (many positions are below the exchanges' minimum orders; checked name by name, TWD), and its $100 Hyperliquid account is mostly a Bitcoin long (about 60 % of its positions, backtest Sharpe 0.9 vs 2.0 at $500; TWB): at $200 the edge sits in the Binance account. Checked tonight: the live ladder trades exactly what the research rule says (6 of 6 live trades matched a replay on fresh exchange data, LRP; now weekly); bigger ladder orders were rejected (LCS). Ladder on the next 20 Binance names (LT40): they earn as much per trade as the top 20, and with a cap of 5 new trades a minute the 2025-26 backtest nearly tripled the yearly return, but the worst intraday dip broke the limit written beforehand by 0.3 points, so live is unchanged. It goes next into a separate paper book at today's order size to collect forward evidence (the websocket data feed it needs is built and checked; the build is first for the 12-02 research session); a forward ledger replaying that exact rule on fresh exchange data starts counting 12-02 (scripts.ladder40_ledger).
