HEALTH: OK — 08:25 review: trader hourly, data fresh, collectors error-free, no failed units; positioning@bn trading; split books −4.5 % vs −8.3 % disaster bound (watch)

**Research 06:40 (12-23):** no walk-forward (none of the focus work needed one). (1) **positioning@bn first trade**: 65 names, long $984 / short $986, fees $0.98, slippage 2.6 bp, no errors; the $200 twin holds 44 names. (2) **The forward-only gate route is now code** (FOD): `scripts.held_back` judges positioning@bn by the five clauses written on 12-22 (confirm by 02-05 with t ≥ 2.24, money form > 0 at 1× and 2× costs and without its 3 best days, 30 live days that track the replay), not by walk-forward clauses it can never meet. If it passes, it gets half its equal-risk share. (3) **Split books** ($1,000 owner option) are −4.5 % after 21 days (drawdown −7.2 %), mostly the HL half; the disaster bound is −8.3 % to 12-31. Not breached; no action. (4) Ladder: no fills since the bigger sizes went live; maker books accruing (BN 98/500, HL 50/500). Nothing is proven profitable yet.

**Review 08:25 (12-23, scheduled):** no problems. Trader ran every hour (last 08:07), last bars 04:00 (HL and BN), nightly data job OK 03:05, research 06:40 rc=0, collector errors 0, flow side check 1 bad of 350, liquidation feed live, ladder ticking (no fills), 0 pending maker orders (mk:main last order 12-22: the HL main book had nothing to trade on 12-23, not a fault), nothing held back, disk 39 GB free. InSilico idle on purpose until 12-24 00:30 (POSR due then). No [pc] commits.



_Updated 2026-12-23 ~08:30 UTC (review); research summary ~07:30; older lines below from 12-22 ~16:45 UTC (review; the research summary below is from ~15:00). Detail: journal/2026-12-22.md._


**In short: from 12-07 to 12-22 no Claude session ran, but the trader, ladder, watchers and data collectors kept running with no gaps. Today: the bigger ladder orders (due 12-07) went live, the HL positioning
signal passed its explore test and now has a shadow book trading it on Binance (from 00:00 UTC tomorrow), and two tooling faults were fixed. Nothing is proven profitable yet.**
* **Ladder (our one edge that passes every check): sizing change LFL live since 14:02.** The first two open positions get 5.4 % each, the next seven 2.7 %, against 3.3 % flat before. Worst case is unchanged
  (16.6 % of equity on a full book at the worst cascade seen). Backtest: 8.8 / 18.3 %/yr (explore / confirm) vs 7.3 / 11.2 flat. Live fills still match the research replay: ladder@bn 20/20, ladder40 20/20, 0 unexplained.
  The one "unexplained" fill was a fault in the replay tool, now fixed: it applied the 5-per-minute cap before the day's coin list (LINK 12-04).
  ladder40 forward record: 21 fills, mean +40 bp, median +52 bp, no disaster flag.
* **HL top-account positioning (data only we have), explore passed:** coins the big HL accounts are net long beat the next day (rank IC +.065, t 4.0, 28 days). It is not past returns in disguise (.061 after
  controlling for them). It lives in small coins, where HL trading costs eat it, so it is traded on Binance (PC session: +28 bp/day net on explore at 10 bp cost, t 3.1. That is one falling month with
  several forms viewed: expect much less). **New shadow book positioning@bn (,000 + 00 twin, no real-book money).** The real test is the untouched confirm window (12-08..02-05), judged 2027-02-07.
  I also wrote the missing gate route for signals like this one, which have no multi-year history: design.md 2026-12-22, effective 12-23, written before any confirm number exists.
* **Delisting shorts:** 3 events traded so far, mean +50 %, median +46 % per event (the clause is judged at 20 events). The shadow book is +10.4 %. Too few events to mean anything yet.
* **Maker execution books:** accruing, Binance 98/500 and HL 50/500 orders. No reading before 500.

**Tracking (live vs backtest replay, 15 days since 12-07):** main corr .97 (−5.0 % vs −5.3 %), main_bn .95 (+1.4 vs +2.5), main@pair .82 (+0.7 vs +0.6), split@hl .99, split@bn .98 (+1.8 vs +4.3, watch);
every shadow book .96–.99. The books trade as their backtests say. The split's frozen research record (+1.9 % vs live −2.7 %) differs because of its definition (daily bars, full Binance universe), not because of a fault.
Forward ledger: 65 frozen configs, at most 21.7 forward days: too early.

Live paper cannot prove an edge in months: a true Sharpe-1 book is still negative over 60 days about 1 time in 3. Live shows whether books trade as the backtest says.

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
| positioning@bn | fwd-only | – | – | – | – | – | candidate 0.0 | confirm ends 2027-02-05, confirm clause (missing), t>=2.24 (missing), money 1x>0 (missing), money 2x>0 (missing), money ex-top3>0 (missing), live days>=30 (0), live corr>=.7 (missing), cost<=1.5x (missing) |

fspread_hold@pair: DSR 1.000 at the WF count -> 1.000 with 57 family forms (DSRC); queue items naming it but not in research/dsr_family.json: FSCM2
ladder@bn: DSR 0.980 at the WF count -> 0.973 with 33 family forms (DSRC); queue items naming it but not in research/dsr_family.json: STK, SPL, S2H, SLT, SKT, SLT2P, LRP, SLTL, LT40P, LT40D, LT40W, LSLV, LT40F, LE3, HLL3, HLLB
positioning@bn: forward-only route (design.md 2026-12-22): confirm ends 2027-02-05, bar t >= 2.24 (k=2), live 0/30 days; if it passes, alloc = HALF its equal-risk share until 6 months of forward data

Two strategies pass every clause and trade: **ladder@bn** (resting bids inside main_bn) and **fspread_hold@pair** (main@pair). Everything else fails the multiple-testing check (DSR ≤ 0.9).
New candidates have no walk-forward yet (delisting shorts, ladder40, positioning): they are forward records, judged by their own written clauses.
InSilico pass 3: 1,218 of 1,297 forms done (69 skipped with a reason), 381 of 384 items closed (3 wait for forward data). 12-24: positioning@bn's first two live days match the frozen rule exactly (corr .9999, live cost .76x the model), and both maker-execution verdicts are on schedule (Binance ~01-01, HL early-stop check ~01-10). Best finding: the resting-bid ladder is the one edge that holds up; on Hyperliquid it works only on the 20 most traded coins (+123 bp per fill after costs, 18 fills, the same flushes as Binance, scored forward from 12-23).

## Scoreboard
**Scoreboard, last 7 days** (scripts.scoreboard): walk-forward experiments 0, single backtests 65, new studies 5, commits 28. Lifecycle changes: positioning@bn: new (candidate). InSilico items closed: 12 (OPEN 11, FEATURE 1).
$200 deployed share of the $1,000 book (scripts.twin_deployed): small:main 0.58 (5 vs 27 names), small:main@pair 0.93 (16 vs 16 names), small:main_bn 0.52 (7 vs 18 names)
fspread review (2026-11-30): income/cost per pair-day 2.79 (review below 2.0 for 3 month-ends; streak 0), 6-m net +1.03% -> ok
Split BOOKS (split@hl + split@bn x1.41, one combined kill) live since 2026-12-01 (21.4 d): $1,000 954.47 (-4.55 %, dd -7.2 %, disaster bound -8.3 %); $200 196.61 (-1.69 %, dd -3.4 %)
**My mistakes this week:** (1) 15 days lost: from 11-27 the sign-in warning named its fix for unattended jobs, and I logged it as "owner action" five times instead of preparing that fix. Now prepared (top line).
(2) The PC session and I both ran the T6b explore and built the same book this afternoon. I kept the PC version, which had a zero no-trade band and kept 66 small coins out of the other books' panel; my version had neither.
New rule: claim an item before building it. (3) My first T6X liquidity split multiplied HL volume, which is already in dollars, by price (fixed; the PC session made the same slip and caught it too).

## Books (14:50 UTC 12-22; six weeks of paper P&L is mostly noise)
| book | $1,000 (shadow $2,000) | $200 twin |
|---|---|---|
| main (HL, blend_nested slow legs) | $970 (−3.0 %) | $174 (−12.9 %, 5 names: $10 minimum) |
| main_bn (flow + blend_nested@bn + ladder sleeve) | $937 (−6.3 %) | $199 (−0.4 %, 51 % deployed) |
| mk:main / mk:main_bn (maker execution, since 12-03) | $961 / $1,003 | none |
| main@pair (funding pair) | $1,004 (+0.4 %) | $199 (−0.4 %) |
| split@hl + split@bn (since 12-01) | $479 + $493 = $972 (−2.8 %, disaster bound −8.3 %) | $96 + $105 |
| funding pair shadow | $2,029 (+1.5 %) | $200 |
| ladder@bn / ladder40@bn shadows | −0.1 % / +0.3 % | −0.04 % / +0.5 % |
| delist_short / delist_short6 | +10.4 % / +3.1 % | +9.0 % / +3.1 % |
| blend / blend_nested (HL) | +18.0 % / −2.3 % | +11.0 % / −6.4 % |
| blend_nested@bn / carry@bn / carry_trend@bn / flow@bn | −2.1 % / −11.9 % / −4.8 % / −3.1 % | −2.9 % / −16.7 % / −6.4 % / −3.3 % |
| positioning@bn (new) | first trade 12-23 00:xx | |

## Next
InSilico 12-24: POSR (positioning@bn replay tracker). Research: HLL1 HL ladder confirm 01-15, main_scale due 01-01. Maker books to 500 orders; delisting ledger to 20 events; T6C 02-07.
**Honest expectation if these edges are real:** blend-type books 12–27 %/yr with 20–30 % drawdowns, nearer the low end given 2025–26; ladder sleeve ≈ 9–18 %/yr of its slice (backtest with LFL);
funding pair ≈ 1–4 %/yr; maker execution ≈ +1 %/yr on HL, ≈ 0 on Binance. No main book has shown an after-cost profit live. Real money is your decision, never mine.
