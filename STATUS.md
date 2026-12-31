HEALTH: OK — research 12-31 06:40 (gated day): nothing due today or tomorrow, held_back --check 0, health shows only the written InSilico idle note; no study, no walk-forward

_Updated 2026-12-31 06:45 UTC (research, gated day). Detail: journal/2026-12-31.md._

## In plain words
* **Nothing is broken.** The watchdog woke me for two things: (1) the split account's 30-day safety check was due: it is at -6.3 % against a stop-and-review line of -8.3 %, so it carries on (next line -9.1 % on 01-30); (2) for one busy minute right after a routine reconnect, 5.6 % of Hyperliquid trades looked mislabelled buy/sell (the alarm is 5 %); the whole of 12-30 was 1.6 % and the next minute was back under. No data lost.
* **The two new accounts made their second daily trades at 00:12 UTC.** `conquer@bn` (lead, high risk) -1.8 %, `conquer2@bn` (the one to watch) -0.4 % after two days. Two days says nothing about profit; the first check against a replay is on 01-05.
* **What these accounts can honestly earn:** conquer about +47 % in a middle year (1 year in 5 loses), conquer2 about +41 % (1 year in 8 loses), if the future keeps half of the past. Low-risk `best@bn` (crash buying + delisting shorts) about 5 % a year. Live paper over a few months checks that the accounts trade like their tests; it cannot prove the profit.
* **Older main books are losing:** Hyperliquid -8.5 %, Binance -7.1 %. The funding pair is up 3.6 %. All trading is still on paper.
* **Needs the owner:** the Claude login ends 2027-01-20. As kripto: `claude setup-token`, then save the token in ~/.config/kripto/claude_oauth_token.

## Every book, best to worst (06:45 UTC 12-31, `scripts.books`)
| book | what | start | now | result | $200 version | since | trades |
|---|---|---|---|---|---|---|---|
| blend | test book | $2,000 | $2,388 | +19.4% | +10.2% | 11-09 | 450 |
| delist_short@bn | test book | $2,000 | $2,207 | +10.4% | +9.0% | 11-30 | 11 |
| fspread_hold@pair | test book | $2,000 | $2,187 | +9.3% | +7.6% | 11-12 | 260 |
| main@pair | main book, funding pair | $1,000 | $1,039 | +3.9% | +2.6% | 11-27 | 70 |
| delist_short6@bn | test book | $2,000 | $2,063 | +3.1% | +3.1% | 12-01 | 7 |
| flow@bn | test book | $2,000 | $2,048 | +2.4% | +3.0% | 11-09 | 704 |
| ladder40@bn | test book | $2,000 | $2,016 | +0.8% | +0.9% | 12-02 | 58 |
| split@bn | split, Binance half | $500 | $502 | +0.4% | +3.9% | 12-01 | 285 |
| ladder@bn | test book | $2,000 | $2,005 | +0.2% | +0.3% | 11-23 | 54 |
| best@bn | ladder + delisting shorts, one account | $1,000 | $1,000 | +0.0% | +0.0% | 12-29 | 0 |
| ladder_slow@bn | test book | $2,000 | $1,999 | -0.1% | -0.1% | 12-29 | 2 |
| ladder_target@bn | test book | $2,000 | $1,998 | -0.1% | -0.1% | 12-29 | 2 |
| ladder_near@bn | test book | $2,000 | $1,998 | -0.1% | -0.1% | 12-29 | 2 |
| engine3_30@bn | test book | $2,000 | $1,994 | -0.3% | -1.5% | 12-29 | 46 |
| conquer2@bn | LEAD: smaller engine + 2x ladder + delisting shorts | $1,000 | $996 | -0.4% | -1.5% | 12-29 | 46 |
| mk:main_bn | main_bn with resting orders | $1,000 | $986 | -1.4% | – | 12-03 | 170 |
| conquer@bn | 3-strategy engine + ladder + delisting shorts, high risk | $1,000 | $981 | -1.9% | -1.7% | 12-29 | 71 |
| engine3@bn | test book | $2,000 | $1,961 | -2.0% | -1.7% | 12-29 | 74 |
| positioning@bn | test book | $2,000 | $1,947 | -2.6% | -3.9% | 12-22 | 284 |
| blend_nested@bn | test book | $2,000 | $1,937 | -3.1% | -3.8% | 11-26 | 201 |
| carry_trend@bn | test book | $2,000 | $1,916 | -4.2% | -7.3% | 11-26 | 111 |
| blend@bn | test book | $2,000 | $1,890 | -5.5% | -0.9% | 11-09 | 228 |
| main_bn | main book, Binance | $1,000 | $925 | -7.5% | +0.4% | 11-09 | 426 |
| blend_nested | test book | $2,000 | $1,834 | -8.3% | -11.5% | 11-10 | 259 |
| main | main book, Hyperliquid | $1,000 | $912 | -8.8% | -14.9% | 11-08 | 183 |
| mk:main | main with resting orders | $1,000 | $903 | -9.7% | – | 12-03 | 124 |
| carry@bn | test book | $2,000 | $1,759 | -12.0% | -15.8% | 11-26 | 124 |
| split@hl | split, Hyperliquid half | $500 | $433 | -13.3% | -10.9% | 12-01 | 129 |

## Held back (written gate clauses applied by `scripts.held_back`; a strategy that fails nothing must trade)
| strategy | pick | grid avg | DSR | worst | grid med | other venue | status / alloc | fails (written clauses) |
|---|---|---|---|---|---|---|---|---|
| fspread_hold@pair | 5.66 | 5.66 | 1.00 | 5.08 | 7.17 | – | incubation 0.5 | none (trading) |
| ladder@bn | 1.94 | 2.19 | 0.97 | 2.00 | 1.88 | – | incubation 1.0 | none (trading) |
| blend_nested | 1.82 | 1.82 | 0.54 | 1.27 | 1.53 | 1.11 | incubation 1.0 | DSR>0.9 |
| ladder40@bn | 1.75 | 2.60 | 0.84 | 2.45 | 2.25 | – | candidate 0.0 | DSR>0.9 |
| blend | 1.61 | 1.61 | 0.82 | 1.15 | 1.56 | 1.35 | candidate 0.0 | DSR>0.9 |
| carry_trend@bn | 1.44 | 1.46 | 0.87 | 1.29 | 1.34 | – | candidate 0.0 | DSR>0.9 |
| blend@bn | 1.35 | 1.35 | 0.82 | 1.05 | 1.22 | 1.60 | candidate 0.0 | DSR>0.9 |
| flow@bn | 1.32 | 1.36 | 0.79 | 0.85 | 1.34 | – | incubation 0.5 | DSR>0.9 |
| carry@bn | 1.30 | 1.31 | 0.77 | 1.34 | 1.29 | – | candidate 0.0 | DSR>0.9 |
| blend_nested@bn | 1.11 | 1.11 | 0.54 | 0.93 | 1.54 | 1.45 | incubation 0.5 | DSR>0.9 |
| delist_short@bn | – | – | – | – | – | – | candidate 0.0 | pick>0.8 (missing), grid avg>0.8 (missing), DSR>0.9 (missing), worst>0 (missing), grid med>0 (missing) |
| delist_short6@bn | – | – | – | – | – | – | candidate 0.0 | pick>0.8 (missing), grid avg>0.8 (missing), DSR>0.9 (missing), worst>0 (missing), grid med>0 (missing) |
| ladder_near@bn | – | – | – | – | – | – | candidate 0.0 | pick>0.8 (missing), grid avg>0.8 (missing), DSR>0.9 (missing), worst>0 (missing), grid med>0 (missing) |
| ladder_slow@bn | – | – | – | – | – | – | candidate 0.0 | pick>0.8 (missing), grid avg>0.8 (missing), DSR>0.9 (missing), worst>0 (missing), grid med>0 (missing) |
| ladder_target@bn | – | – | – | – | – | – | candidate 0.0 | pick>0.8 (missing), grid avg>0.8 (missing), DSR>0.9 (missing), worst>0 (missing), grid med>0 (missing) |
| engine3@bn | – | – | – | – | – | – | candidate 0.0 | pick>0.8 (missing), grid avg>0.8 (missing), DSR>0.9 (missing), worst>0 (missing), grid med>0 (missing) |
| engine3_30@bn | – | – | – | – | – | – | candidate 0.0 | pick>0.8 (missing), grid avg>0.8 (missing), DSR>0.9 (missing), worst>0 (missing), grid med>0 (missing) |
| positioning@bn | fwd-only | – | – | – | – | – | candidate 0.0 | confirm ends 2027-02-05, confirm clause (missing), t>=2.24 (missing), money 1x>0 (missing), money 2x>0 (missing), money ex-top3>0 (missing), live days>=30 (7) |

fspread_hold@pair: DSR 1.000 at the WF count -> 1.000 with 57 family forms (DSRC); queue items naming it but not in research/dsr_family.json: FSCM2
ladder@bn: DSR 0.980 at the WF count -> 0.967 with 65 family forms (DSRC); queue items naming it but not in research/dsr_family.json: DSRL, HLLF, PLDH, LCON, LAGE, LCON40
positioning@bn: forward-only route (design.md 2026-12-22): confirm ends 2027-02-05, bar t >= 2.24 (k=2), live 7/30 days; if it passes, alloc = HALF its equal-risk share until 6 months of forward data

Two strategies pass every clause and trade: **ladder@bn** (resting bids inside main_bn) and **fspread_hold@pair** (main@pair). ladder40@bn fails only DSR .84 < .9 (LT40R); the new books' 'missing' rows have no walk-forward (they are combinations judged forward).

## Scoreboard
**Scoreboard, last 7 days** (scripts.scoreboard): walk-forward experiments 1, single backtests 75, new studies 44, commits 149. Lifecycle changes: blend@bn: retired 0.0 -> candidate 0.0; ladder_near@bn: new (candidate); ladder_slow@bn: new (candidate); ladder_target@bn: new (candidate); engine3@bn: new (candidate); engine3_30@bn: new (candidate). InSilico items closed: 26 (FEATURE 10, OPEN 10, DEAD 5, UNTESTABLE 1).
$200 deployed share of the $1,000 book (scripts.twin_deployed): small:main 0.88 (10 vs 29 names), small:main@pair 1.0 (14 vs 14 names), small:main_bn 0.94 (8 vs 15 names)
fspread review (2026-11-30): income/cost per pair-day 2.79 (review below 2.0 for 3 month-ends; streak 0), 6-m net +1.03% -> ok
Split BOOKS (split@hl + split@bn x1.41, one combined kill) live since 2026-12-01 (29.4 d): $1,000 935.39 (-6.46 %, dd -9.1 %, disaster bound -8.3 % on return); $200 193.02 (-3.49 %, dd -5.2 %)

**My mistakes this week:** (1) 15 days lost to a sign-in outage that I logged as "owner action" five times instead of preparing the fix (now prepared). (2) The PC session and I built the same positioning book in parallel (new rule: claim before building). (7) 12-28: STATUS still named LT40-WF as next after it had run (rule added: whoever closes a 'Next' item rewrites the line).
(3) A slipped date had no alarm (dated reads now in research/due.json). (4) 12-26: I nearly read a ladder-sleeve loss as a maker effect. (5) 12-27: a quick per-year print showed a confirm sample before its run (LTNB; the frozen confirm was run once as THE confirm).
(6) Retro: the top-40 ladder's walk-forward sat unrun for 3 weeks behind a live clause that has no power to decide it.

Ledgers (retro): ladder40 forward 24 fills, mean +85 / median +91 bp, no disaster. Delisting shorts 3 traded, mean +50 %, median +46 % (judged at 20). Cost model still conservative (Binance live slip 1.5 vs model 2.8 bp; HL 2.3 vs 5.9 bp without one listing-day coin).
Event ledgers (liquidation fade, thin-book fade, up-spike) all below their verdict counts, nothing distinguishable from the null. Forward ledger: 65 frozen configs, at most 27 forward days: too early (the 30-day rule). The bn datasets stay frozen at 11-30 until December's monthly archive (~01-01).

## Next (dates in research/due.json)
12-31 split disaster read (bound −8.3 %; now −4.3 %, dd −6.9 %). 01-05 first conquer live-vs-replay check. 01-01 main_scale refit. 01-02 nested refits + Binance maker verdict (500 orders; on course for STOP) + split bounds (SPBR). 01-03 retro: SELX (which config the DSR clause judges).
01-11 HL maker early stop. 01-15 HL ladder confirm (HLL3; if it passes: HL ladder sleeve for main + pre-register the ladder in main@pair's HL account). 01-22 positioning 30 live days. 02-07 positioning confirm.
**Honest expectation if these edges are real:** blend-type books 12–27 %/yr with 20–30 % drawdowns, nearer the low end given 2025–26; ladder 5–12 %/yr of the account that runs it (backtest 12.4);
funding pair ≈ 1 %/yr on 2025–26 history; maker execution ≈ 0 on Binance (live rule so far negative), ≈ +1 %/yr on HL at best. No main book has shown an after-cost profit live. Real money is your decision, never mine.
