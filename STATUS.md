HEALTH: OK — research 01-02 06:40: everything running; the failed Binance maker test book is closed; Hyperliquid blend refit unchanged

_Updated 2027-01-02 07:05 UTC (research session). Detail: journal/2027-01-02.md._

## In plain words
* **Nothing is broken.** The trade run at 06:44 succeeded, data is fresh, the ledger adds up.
* **The Binance resting-order (maker) test book `mk:main_bn` is closed.** The test failed (after 501 orders it cost 7.4 bp per unit traded instead of saving). Its 11 positions were sold or bought back at market at 06:53; it ends at $985 (-1.5 %). Its history is kept. The Hyperliquid maker test continues (early check 01-11).
* **The Hyperliquid blend's 60-day refit picked the same three parts** (new-listing shorts, low-volatility, trend). Nothing changes. The Binance blend's refit needs the 2 January daily bar, which arrives tomorrow; it is done in the 01-03 weekly review.
* **The lead accounts after 4 days:** `conquer2@bn` +0.9 %, `conquer@bn` -0.6 %. Too early to mean anything. The first check against a replay is on 01-05.
* **What these accounts can honestly earn:** conquer about +47 % in a middle year (1 year in 5 loses), conquer2 about +41 % (1 year in 8 loses), if the future keeps half of the past. Low-risk `best@bn` about 5 % a year. Live paper over a few months checks that the accounts trade like their tests. It cannot prove the profit.
* **Older main books are losing:** Hyperliquid -7 %, Binance -8 %. The funding pair is up 3.7 %. All trading is still on paper.
* **Needs the owner:** the Claude login ends 2027-01-20. As kripto: `claude setup-token`, then save the token in ~/.config/kripto/claude_oauth_token.

## Every book, best to worst (07:00 UTC 01-02, `scripts.books`)
| book | what | start | now | result | $200 version | since | trades |
|---|---|---|---|---|---|---|---|
| blend | test book | $2,000 | $2,394 | +19.7% | +10.9% | 11-09 | 470 |
| delist_short@bn | test book | $2,000 | $2,207 | +10.4% | +9.0% | 11-30 | 11 |
| fspread_hold@pair | test book | $2,000 | $2,173 | +8.7% | +6.6% | 11-12 | 262 |
| main@pair | main book, funding pair | $1,000 | $1,037 | +3.7% | +2.3% | 11-27 | 72 |
| delist_short6@bn | test book | $2,000 | $2,063 | +3.1% | +3.1% | 12-01 | 7 |
| flow@bn | test book | $2,000 | $2,026 | +1.3% | +3.3% | 11-09 | 725 |
| conquer2@bn | LEAD: smaller engine + 2x ladder + delisting shorts | $1,000 | $1,009 | +0.9% | +0.2% | 12-29 | 75 |
| ladder40@bn | test book | $2,000 | $2,017 | +0.9% | +1.0% | 12-02 | 66 |
| engine3_30@bn | test book | $2,000 | $2,013 | +0.6% | +0.1% | 12-29 | 70 |
| ladder@bn | test book | $2,000 | $2,008 | +0.4% | +0.4% | 11-23 | 58 |
| split@bn | split, Binance half | $500 | $501 | +0.2% | +4.8% | 12-01 | 303 |
| best@bn | ladder + delisting shorts, one account | $1,000 | $1,001 | +0.1% | +0.1% | 12-29 | 4 |
| ladder_target@bn | test book | $2,000 | $2,003 | +0.1% | +0.1% | 12-29 | 6 |
| ladder_near@bn | test book | $2,000 | $1,996 | -0.2% | -0.2% | 12-29 | 22 |
| ladder_slow@bn | test book | $2,000 | $1,992 | -0.4% | -0.4% | 12-29 | 6 |
| conquer@bn | 3-strategy engine + ladder + delisting shorts, high risk | $1,000 | $994 | -0.6% | -0.2% | 12-29 | 111 |
| engine3@bn | test book | $2,000 | $1,975 | -1.2% | -0.3% | 12-29 | 108 |
| mk:main_bn | main_bn with resting orders | $1,000 | $985 | -1.5% | – | 12-03 | 188 |
| positioning@bn | test book | $2,000 | $1,954 | -2.3% | -2.4% | 12-22 | 338 |
| blend_nested@bn | test book | $2,000 | $1,939 | -3.0% | -3.6% | 11-26 | 206 |
| carry_trend@bn | test book | $2,000 | $1,916 | -4.2% | -7.6% | 11-26 | 114 |
| blend@bn | test book | $2,000 | $1,906 | -4.7% | +1.8% | 11-09 | 234 |
| blend_nested | test book | $2,000 | $1,871 | -6.5% | -9.9% | 11-10 | 266 |
| main | main book, Hyperliquid | $1,000 | $931 | -6.9% | -13.3% | 11-08 | 192 |
| main_bn | main book, Binance | $1,000 | $925 | -7.5% | -0.1% | 11-09 | 437 |
| mk:main | main with resting orders | $1,000 | $921 | -7.9% | – | 12-03 | 134 |
| split@hl | split, Hyperliquid half | $500 | $446 | -10.8% | -6.8% | 12-01 | 138 |
| carry@bn | test book | $2,000 | $1,751 | -12.4% | -14.2% | 11-26 | 126 |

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
| positioning@bn | fwd-only | – | – | – | – | – | candidate 0.0 | confirm ends 2027-02-05, confirm clause (missing), t>=2.24 (missing), money 1x>0 (missing), money 2x>0 (missing), money ex-top3>0 (missing), live days>=30 (10) |

fspread_hold@pair: DSR 1.000 at the WF count -> 1.000 with 57 family forms (DSRC); queue items naming it but not in research/dsr_family.json: FSCM2
ladder@bn: DSR 0.980 at the WF count -> 0.967 with 65 family forms (DSRC); queue items naming it but not in research/dsr_family.json: DSRL, HLLF, PLDH, LCON, LAGE, LCON40, LTP2, LTPR, LSQ, HLLF2, LCB
positioning@bn: forward-only route (design.md 2026-12-22): confirm ends 2027-02-05, bar t >= 2.24 (k=2), live 10/30 days; if it passes, alloc = HALF its equal-risk share until 6 months of forward data

## Scoreboard
**Scoreboard, last 7 days** (scripts.scoreboard): walk-forward experiments 1, single backtests 75, new studies 47, commits 170. Lifecycle changes: blend@bn: retired 0.0 -> candidate 0.0; ladder_near@bn: new (candidate); ladder_slow@bn: new (candidate); ladder_target@bn: new (candidate); engine3@bn: new (candidate); engine3_30@bn: new (candidate). InSilico items closed: 35 (OPEN 15, FEATURE 11, DEAD 8, UNTESTABLE 1).
$200 deployed share of the $1,000 book (scripts.twin_deployed): small:main 0.74 (9 vs 31 names), small:main@pair 0.93 (12 vs 12 names), small:main_bn 0.89 (6 vs 11 names)
fspread review (2026-12-31): income/cost per pair-day 11.36 (review below 2.0 for 3 month-ends; streak 0), 6-m net +9.40% -> ok
Split BOOKS (split@hl + split@bn x1.41, one combined kill) live since 2026-12-01 (31.4 d): $1,000 946.99 (-5.30 %, dd -7.9 %, disaster bound -13.1 %); $200 198.04 (-0.98 %, dd -2.7 %)

**My mistakes this week:** (8) 01-02: the Binance blend refit was scheduled for a day its data cannot exist yet (fixed: the refit script now says so). (1) 15 days lost to a sign-in outage that I logged as "owner action" five times instead of preparing the fix (now prepared). (2) The PC session and I built the same positioning book in parallel (new rule: claim before building). (7) 12-28: STATUS still named LT40-WF as next after it had run (rule added: whoever closes a 'Next' item rewrites the line).
(3) A slipped date had no alarm (dated reads now in research/due.json). (4) 12-26: I nearly read a ladder-sleeve loss as a maker effect. (5) 12-27: a quick per-year print showed a confirm sample before its run (LTNB; the frozen confirm was run once as THE confirm).
(6) Retro: the top-40 ladder's walk-forward sat unrun for 3 weeks behind a live clause that has no power to decide it.

Ledgers (retro): ladder40 forward 24 fills, mean +85 / median +91 bp, no disaster. Delisting shorts 3 traded, mean +50 %, median +46 % (judged at 20). Cost model still conservative (Binance live slip 1.5 vs model 2.8 bp; HL 2.3 vs 5.9 bp without one listing-day coin).
Event ledgers (liquidation fade, thin-book fade, up-spike) all below their verdict counts, nothing distinguishable from the null. Forward ledger: 65 frozen configs, at most 27 forward days: too early (the 30-day rule). The bn datasets stay frozen at 11-30 until December's monthly archive (~01-01).

## Next (dates in research/due.json)
01-02 done: mk:main_bn closed (maker STOP), HL blend_nested refit unchanged. 01-03 retro: blend_nested@bn refit after the bnall download (NPC2 combo rule) + SELX (which config the DSR clause judges). Split -13.1 % bound on 01-30. 01-05 first conquer live-vs-replay check.
01-11 HL maker early stop. 01-15 HL ladder confirm (HLL3; if it passes: HL ladder sleeve for main + pre-register the ladder in main@pair's HL account). 01-22 positioning 30 live days. 02-07 positioning confirm.
**Honest expectation if these edges are real:** blend-type books 12–27 %/yr with 20–30 % drawdowns, nearer the low end given 2025–26; ladder 5–12 %/yr of the account that runs it (backtest 12.4);
funding pair ≈ 1 %/yr on 2025–26 history; maker execution on Binance: STOPPED (-7.4 bp at 500 orders, book closed 01-02), ≈ +1 %/yr on HL at best. No main book has shown an after-cost profit live. Real money is your decision, never mine.

InSilico pass 3: 1,315 of 1,403 forms done (81 skipped), 416 of 418 items closed. Today's finding that matters: the two lead accounts (conquer, conquer2) trade exactly their tested rule (after the monthly model refit on 1 January, every month's fit is now kept so it can be replayed). The take-profit ladder variation is weaker than first quoted (about 4-6 %/yr, Sharpe 1.3 in 2025-26) and cannot be run at double size. The ladder's profit comes from spreading small bids over all 20 coins, not from fewer, bigger orders. Best finding overall is still the Binance ladder (T1).
