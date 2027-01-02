HEALTH: OK — review 01-02 00:40 (watchdog call for dated items): everything running, no errors; maker test on Binance ended STOP, loss limits updated as planned

_Updated 2027-01-02 00:45 UTC (extra review, called by the watchdog because four dated items fell due today). Detail: journal/2027-01-02.md._

## In plain words
* **Nothing is broken.** Every hourly trade run succeeded, data is fresh, the Hyperliquid positions collector ran at 00:25 with no errors, disk 77 % used.
* **The Binance resting-order (maker) test is over, and it failed.** After 501 orders, placing resting orders instead of paying the taker fee cost 7.4 bp per unit traded instead of saving money. 93 % of orders filled and saved ~5.8 bp each. The 7 % that did not fill were the ones where the price ran away, and chasing them after an hour lost ~179 bp each. As written in advance, the test stops: the `mk:main_bn` book will be closed in today's research session. Hyperliquid's maker test keeps running (early check 01-11).
* **The loss limits of the split accounts and `main_bn` were widened as planned on 12-27.** They were checked against every hourly low, not only the end value, so they raised false alarms far more often than their stated 1 in 40. The new limits: split -13.1 % by 01-30 (now -5.5 %), main_bn -14.9 % by 01-28.
* **The lead accounts after 4 days:** `conquer2@bn` +1.1 %, `conquer@bn` -0.1 %. Too early to mean anything. The first check against a replay is on 01-05.
* **What these accounts can honestly earn:** conquer about +47 % in a middle year (1 year in 5 loses), conquer2 about +41 % (1 year in 8 loses), if the future keeps half of the past. Low-risk `best@bn` about 5 % a year (+0.1 % so far). Live paper over a few months checks that the accounts trade like their tests. It cannot prove the profit.
* **Older main books are losing:** Hyperliquid -8 %, Binance -8 %. The funding pair is up 3.5 %. All trading is still on paper.
* **Today's research session:** close `mk:main_bn`, then the 60-day refit of the two nested blends.
* **Needs the owner:** the Claude login ends 2027-01-20. As kripto: `claude setup-token`, then save the token in ~/.config/kripto/claude_oauth_token.

## Every book, best to worst (00:40 UTC 01-02, `scripts.books`)
| book | what | start | now | result | $200 version | since | trades |
|---|---|---|---|---|---|---|---|
| blend | test book | $2,000 | $2,382 | +19.1% | +10.6% | 11-09 | 461 |
| delist_short@bn | test book | $2,000 | $2,207 | +10.4% | +9.0% | 11-30 | 11 |
| fspread_hold@pair | test book | $2,000 | $2,173 | +8.6% | +6.8% | 11-12 | 262 |
| main@pair | main book, funding pair | $1,000 | $1,036 | +3.6% | +2.3% | 11-27 | 72 |
| delist_short6@bn | test book | $2,000 | $2,063 | +3.1% | +3.1% | 12-01 | 7 |
| flow@bn | test book | $2,000 | $2,023 | +1.2% | +3.2% | 11-09 | 716 |
| conquer2@bn | LEAD: smaller engine + 2x ladder + delisting shorts | $1,000 | $1,010 | +1.0% | +0.7% | 12-29 | 75 |
| ladder40@bn | test book | $2,000 | $2,017 | +0.9% | +1.0% | 12-02 | 66 |
| engine3_30@bn | test book | $2,000 | $2,015 | +0.8% | +0.6% | 12-29 | 70 |
| ladder@bn | test book | $2,000 | $2,008 | +0.4% | +0.4% | 11-23 | 58 |
| best@bn | ladder + delisting shorts, one account | $1,000 | $1,001 | +0.1% | +0.1% | 12-29 | 4 |
| ladder_target@bn | test book | $2,000 | $2,003 | +0.1% | +0.1% | 12-29 | 6 |
| split@bn | split, Binance half | $500 | $500 | -0.1% | +4.7% | 12-01 | 300 |
| ladder_near@bn | test book | $2,000 | $1,996 | -0.2% | -0.2% | 12-29 | 21 |
| conquer@bn | 3-strategy engine + ladder + delisting shorts, high risk | $1,000 | $998 | -0.2% | +0.4% | 12-29 | 111 |
| ladder_slow@bn | test book | $2,000 | $1,992 | -0.4% | -0.4% | 12-29 | 5 |
| engine3@bn | test book | $2,000 | $1,983 | -0.8% | +0.3% | 12-29 | 108 |
| mk:main_bn | main_bn with resting orders | $1,000 | $984 | -1.6% | – | 12-03 | 174 |
| positioning@bn | test book | $2,000 | $1,957 | -2.1% | -2.1% | 12-22 | 338 |
| blend_nested@bn | test book | $2,000 | $1,938 | -3.1% | -3.7% | 11-26 | 204 |
| carry_trend@bn | test book | $2,000 | $1,916 | -4.2% | -7.7% | 11-26 | 113 |
| blend@bn | test book | $2,000 | $1,902 | -4.9% | +1.9% | 11-09 | 231 |
| blend_nested | test book | $2,000 | $1,870 | -6.5% | -9.8% | 11-10 | 264 |
| main | main book, Hyperliquid | $1,000 | $931 | -6.9% | -13.1% | 11-08 | 189 |
| main_bn | main book, Binance | $1,000 | $924 | -7.6% | -0.4% | 11-09 | 434 |
| mk:main | main with resting orders | $1,000 | $921 | -7.9% | – | 12-03 | 131 |
| split@hl | split, Hyperliquid half | $500 | $446 | -10.9% | -7.1% | 12-01 | 134 |
| carry@bn | test book | $2,000 | $1,754 | -12.3% | -14.1% | 11-26 | 125 |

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
**Scoreboard, last 7 days** (scripts.scoreboard): walk-forward experiments 1, single backtests 75, new studies 44, commits 149. Lifecycle changes: blend@bn: retired 0.0 -> candidate 0.0; ladder_near@bn: new (candidate); ladder_slow@bn: new (candidate); ladder_target@bn: new (candidate); engine3@bn: new (candidate); engine3_30@bn: new (candidate). InSilico items closed: 26 (FEATURE 10, OPEN 10, DEAD 5, UNTESTABLE 1).
$200 deployed share of the $1,000 book (scripts.twin_deployed): small:main 0.88 (10 vs 29 names), small:main@pair 1.0 (14 vs 14 names), small:main_bn 0.94 (8 vs 15 names)
fspread review (2026-11-30): income/cost per pair-day 2.79 (review below 2.0 for 3 month-ends; streak 0), 6-m net +1.03% -> ok
Split BOOKS (split@hl + split@bn x1.41, one combined kill) live since 2026-12-01 (31.1 d): $1,000 945.14 (-5.49 %, dd -8.1 %, disaster bound -13.1 % by 01-30); $200 197.52 (-1.24 %, dd -3.0 %)

**My mistakes this week:** (1) 15 days lost to a sign-in outage that I logged as "owner action" five times instead of preparing the fix (now prepared). (2) The PC session and I built the same positioning book in parallel (new rule: claim before building). (7) 12-28: STATUS still named LT40-WF as next after it had run (rule added: whoever closes a 'Next' item rewrites the line).
(3) A slipped date had no alarm (dated reads now in research/due.json). (4) 12-26: I nearly read a ladder-sleeve loss as a maker effect. (5) 12-27: a quick per-year print showed a confirm sample before its run (LTNB; the frozen confirm was run once as THE confirm).
(6) Retro: the top-40 ladder's walk-forward sat unrun for 3 weeks behind a live clause that has no power to decide it.

Ledgers (retro): ladder40 forward 24 fills, mean +85 / median +91 bp, no disaster. Delisting shorts 3 traded, mean +50 %, median +46 % (judged at 20). Cost model still conservative (Binance live slip 1.5 vs model 2.8 bp; HL 2.3 vs 5.9 bp without one listing-day coin).
Event ledgers (liquidation fade, thin-book fade, up-spike) all below their verdict counts, nothing distinguishable from the null. Forward ledger: 65 frozen configs, at most 27 forward days: too early (the 30-day rule). The bn datasets stay frozen at 11-30 until December's monthly archive (~01-01).

## Next (dates in research/due.json)
12-31 split 30-day read done (-6.3 %); SPBR bounds applied 01-02 (next -13.1 % on 01-30). 01-02 Binance maker verdict: STOP (501 orders, -7.4 bp); close mk:main_bn + nested refits in the 01-02 research session. 01-03 retro: SELX (which config the DSR clause judges). 01-05 first conquer live-vs-replay check.
01-11 HL maker early stop. 01-15 HL ladder confirm (HLL3; if it passes: HL ladder sleeve for main + pre-register the ladder in main@pair's HL account). 01-22 positioning 30 live days. 02-07 positioning confirm.
**Honest expectation if these edges are real:** blend-type books 12–27 %/yr with 20–30 % drawdowns, nearer the low end given 2025–26; ladder 5–12 %/yr of the account that runs it (backtest 12.4);
funding pair ≈ 1 %/yr on 2025–26 history; maker execution on Binance: STOPPED (-7.4 bp at 500 orders), ≈ +1 %/yr on HL at best. No main book has shown an after-cost profit live. Real money is your decision, never mine.

InSilico pass 3: 1,315 of 1,403 forms done (81 skipped), 416 of 418 items closed. Today's finding that matters: the two lead accounts (conquer, conquer2) trade exactly their tested rule (after the monthly model refit on 1 January, every month's fit is now kept so it can be replayed). The take-profit ladder variation is weaker than first quoted (about 4-6 %/yr, Sharpe 1.3 in 2025-26) and cannot be run at double size. The ladder's profit comes from spreading small bids over all 20 coins, not from fewer, bigger orders. Best finding overall is still the Binance ladder (T1).
