HEALTH: OK — review 12-29 08:25: trader hourly (last 08:07, bars 04:00 HL+BN), live watcher 28 books, no kill, no failed units, disk 37 GB free, held_back --check 0; InSilico idle on purpose until 01-01 08:00 (written)

**Lead strategy (12-29 evening, interactive): the ladder ALONE.** 2021-26 history with today's live rule: 12.4 %/yr after costs, positive every year, 5.4 %/yr without its best 50 trades. Live: 26 trades, 69 % wins (history 68 %), +0.4 %.
Plan on 5-12 %/yr ($50-120 on $1,000); worst-case estimate -17 % in one crash. Spot-perp carry tested the same day: safe, but only ~1.5 %/yr at 2026 funding, not built.

**Best account so far (12-29): `best@bn`, $1,000 on paper = the ladder + short sales of coins Binance is about to delist.** 2024-26 history 24.1 %/yr, SR 2.75; 10.7 %/yr without its best trades. Starts live today; only 3 live delisting trades so far.
Fixed the same evening: the delisting trades could enter up to 3 hours late and left 2 hours late.

**Ladder variations (12-29):** three more run as paper books beside ladder@bn and ladder40@bn: nearer bids, 4-hour hold, resting sell target. None beat the current ladder in the test. Nothing was scrapped: no strategy is certain to be bad (owner's bar).

**Review 12-29 08:25:** everything ran. No faults, no gate met. The only warning was the expired InSilico hold. Every item on the three focus tracks waits for a written date or count:
split read 12-31, Binance maker verdict 01-02 (500 orders), FSCM2 01-04, HL maker early stop 01-11, HL ladder confirm 01-15, positioning 01-22 / 02-07.
I renewed the hold until 01-01 08:00 with the reason written in the queue file. The previous hold came after 8 refills, so this is not a second extension in a row without queueing.
Live 08:25: main $948 (−5.2 %), main_bn $932 (−6.8 %), main@pair $1,045 (+4.5 %, funding +$37), split $947 (−5.3 %; review bound −8.3 % on return, read 12-31), mk:main −6.1 % / mk:main_bn −0.7 %.
$200 twins: small:main $173 (−13.3 %), small:main_bn $200 (+0.1 %), small:main@pair $206 (+2.9 %). Ladder shadows +0.4 % / ladder40 +0.9 %.
Live paper cannot prove a Sharpe-1 edge in months: such a book is still negative over 60 days about 1 time in 3. What it shows is tracking, and it catches disasters.

_Updated 2026-12-29 08:30 UTC (review); research block 06:55. Detail: journal/2026-12-29.md. Book table below is from 12-27/28; numbers above are today's._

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
| positioning@bn | fwd-only | – | – | – | – | – | candidate 0.0 | confirm ends 2027-02-05, confirm clause (missing), t>=2.24 (missing), money 1x>0 (missing), money 2x>0 (missing), money ex-top3>0 (missing), live days>=30 (4) |

fspread_hold@pair: DSR 1.000 at the WF count -> 1.000 with 57 family forms (DSRC); queue items naming it but not in research/dsr_family.json: FSCM2
ladder@bn: DSR 0.980 at the WF count -> 0.973 with 33 family forms (DSRC); queue items naming it but not in research/dsr_family.json: STK, SPL, S2H, SLT, SKT, SLT2P, LRP, SLTL, LT40P, LT40D, LT40W, LSLV, LT40F, LE3, HLL3, HLLB, LTNB
positioning@bn: forward-only route (design.md 2026-12-22): confirm ends 2027-02-05, bar t >= 2.24 (k=2), live 4/30 days; if it passes, alloc = HALF its equal-risk share until 6 months of forward data

Two strategies pass every clause and trade: **ladder@bn** (resting bids inside main_bn) and **fspread_hold@pair** (main@pair). ladder40@bn's 'missing' rows are a walk-forward we have not run yet (next session).

## Scoreboard
**Scoreboard, last 7 days** (scripts.scoreboard): walk-forward experiments 1, single backtests 140, new studies 22, commits 128. Lifecycle changes: positioning@bn: new (candidate). InSilico items closed: 38 (OPEN 21, FEATURE 11, DEAD 5, UNTESTABLE 1).
InSilico pass 3: 1,286 / 1,372 forms done (76 skipped), 405 / 408 items closed. 12-28 11:xx: the ladder's profit is not a few lucky coins (without its best 3 coins Sharpe 2.0-2.7; coins older than a year earn a steady ~0.6-0.8 % per fill in both halves of history), but 2025-26's extra return came from young Binance-only coins, so a Hyperliquid ladder (older coins) should be planned at ~3-6 %/yr, not 18 %. Putting the ladder in the pair book's HL account fixes its crash-day risk but earned too little in the proxy. Fee discounts are worth < $2/yr; the $200 Binance twin's low deployment was a research-tool fault (fixed). Best finding so far unchanged: resting bids that buy forced selling (the ladder), DSR 0.967 at the honest trial count.
$200 deployed share of the $1,000 book (scripts.twin_deployed): small:main 0.71 (7 vs 27 names), small:main@pair 0.99 (16 vs 16 names), small:main_bn 0.77 (9 vs 18 names)
fspread review (2026-11-30): income/cost per pair-day 2.79 (review below 2.0 for 3 month-ends; streak 0), 6-m net +1.03% -> ok
Split BOOKS (split@hl + split@bn x1.41, one combined kill) live since 2026-12-01 (27.4 d): $1,000 946.93 (-5.31 %, dd -7.9 %, disaster bound -8.3 %); $200 195.54 (-2.23 %, dd -4.0 %)

**My mistakes this week:** (1) 15 days lost to a sign-in outage that I logged as "owner action" five times instead of preparing the fix (now prepared). (2) The PC session and I built the same positioning book in parallel (new rule: claim before building). (7) 12-28: STATUS still named LT40-WF as next after it had run (rule added: whoever closes a 'Next' item rewrites the line).
(3) A slipped date had no alarm (dated reads now in research/due.json). (4) 12-26: I nearly read a ladder-sleeve loss as a maker effect. (5) 12-27: a quick per-year print showed a confirm sample before its run (LTNB; the frozen confirm was run once as THE confirm).
(6) Retro: the top-40 ladder's walk-forward sat unrun for 3 weeks behind a live clause that has no power to decide it.

## Books (06:40 UTC 12-27; seven weeks of paper P&L is mostly noise)
| book | $1,000 (shadow $2,000) | $200 twin |
|---|---|---|
| main (HL, blend_nested slow legs) | $941 (−5.9 %) | $173 (−13.6 %, 5 names: $10 minimum, deployed .61) |
| main_bn (flow + blend_nested@bn + ladder sleeve) | $934 (−6.6 %) | $199 (−0.3 %, deployed .5) |
| mk:main / mk:main_bn (maker execution, since 12-03) | $932 / $998 (vs sibling like-for-like +0.26 / +1.3 pp = path noise; per-order saving HL −0.2, BN −7.7 bp) | none |
| main@pair (funding pair) | $1,041 (+4.1 %) | $205 (+2.5 %) |
| split@hl + split@bn (since 12-01) | $457 + $491 = $948 (−5.2 %, dd −7.9 %, disaster bound −8.3 % on 12-31) | $92 + $104 |
| funding pair shadow | $2,185 (+9.2 %) | $213 (+6.5 %) |
| ladder@bn / ladder40@bn shadows | +0.2 % / +0.7 % | +0.3 % / +0.9 % |
| delist_short / delist_short6 | +10.4 % / +3.1 % | +9.0 % / +3.1 % |
| blend / blend_nested (HL) | +19.2 % / −5.3 % | +11.2 % / −10.2 % |
| blend_nested@bn / carry@bn / carry_trend@bn / flow@bn | −2.5 % / −11.7 % / −4.8 % / −4.0 % | −3.4 % / −15.3 % / −7.2 % / −4.6 % |
| positioning@bn (since 12-23) | −1.3 % (tracker: replay corr .9999) | −2.3 % |

Ledgers (retro): ladder40 forward 24 fills, mean +85 / median +91 bp, no disaster. Delisting shorts 3 traded, mean +50 %, median +46 % (judged at 20). Cost model still conservative (Binance live slip 1.5 vs model 2.8 bp; HL 2.3 vs 5.9 bp without one listing-day coin).
Event ledgers (liquidation fade, thin-book fade, up-spike) all below their verdict counts, nothing distinguishable from the null. Forward ledger: 65 frozen configs, at most 27 forward days: too early (the 30-day rule). The bn datasets stay frozen at 11-30 until December's monthly archive (~01-01).

## Next (dates in research/due.json)
12-31 split disaster read (bound −8.3 %; now −4.7 %, dd −7.3 %). 01-01 main_scale refit. 01-02 nested refits + Binance maker verdict (500 orders; on course for STOP) + split bounds (SPBR). 01-03 retro: SELX (which config the DSR clause judges).
01-11 HL maker early stop. 01-15 HL ladder confirm (HLL3; if it passes: HL ladder sleeve for main + pre-register the ladder in main@pair's HL account). 01-22 positioning 30 live days. 02-07 positioning confirm.
**Honest expectation if these edges are real:** blend-type books 12–27 %/yr with 20–30 % drawdowns, nearer the low end given 2025–26; ladder sleeve ≈ 9–18 %/yr of its slice;
funding pair ≈ 1 %/yr on 2025–26 history; maker execution ≈ 0 on Binance (live rule so far negative), ≈ +1 %/yr on HL at best. No main book has shown an after-cost profit live. Real money is your decision, never mine.
