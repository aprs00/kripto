# InSilico third pass: running notes (newest last; think-through per item before its first run)

## M0 (2026-11-22, laptop)
Builder checked on 2021-05-19: 169k micro bars, 24.6k range bars of 0.43%. Not a bug: 8.27M trades, ids and times in order, but 12:00–14:00 UTC the book was torn and trades
bounce 30–40 bp between bid and ask in the same millisecond (realized vol 0.22 on 1-min closes, 0.32 on 1-s). TRAP for M1–M6: in torn minutes range bars are bid-ask bounce.
Every M-form must report results with and without bars that complete in < 1 s (t1 − t0), and entries at the NEXT trade's far side (+spread), not at the bar close.
RAM 1.15 GB peak per worker (busiest day), 3–15 s a day → `--workers 1`, 45-min chunks:
  systemd-run --user --unit is3-m0 -p Nice=19 -p MemoryMax=1800M -p RuntimeMaxSec=2700 --working-directory=$HOME/kripto .venv/bin/python -m scripts.mbars_build BTCUSDT ETHUSDT SOLUSDT --start 2021-01-01 --end 2023-12-31 --workers 1
Progress = number of files in data/bn/mbars/<SYM>/ (1095 each for the explore years).

## L1 liquidation fade (think-through 2026-11-22, before any run)
Source (tg:165–167, 173–174; wa 18.10.18, .25(1), .35(3)): 1-min chart, liquidation candle(s) on the highest volume, then an opposite candle "relatively big yet on low volume" that
"swallowed back the price to levels from which red one pushed"; enter at its close; targets: two intermediate levels, "brave ones" the origin; "do a round quickly unless impressive
cascade, in which case we sit at the end of liquidations... consolidate". Says once it is symmetric (tg:166), later "not so much for bearish pivots" (wa 18.10.18).
Who pays: liquidated longs sold at any price into a book makers have pulled. Why it may not be tradable: in those seconds spread and latency are worst; pass 1–2 filled at the close.
Gap noticed on re-reading: he marks the TWO largest red bars and the reversal need not be the very next minute. The old code demanded climax at t−1, reversal at t. → form h.
Kill: with entry 1–2 min late and +30 bp per side the edge is ≤ 0 outside the top 3 days (a). Keep: cascade-only / wait-for-end / hedged form positive ex-top-3 with dose-response.
Honest limit: z=8 base form has been seen on all 83 coins and all years, so confirm cards of unconditional forms are not clean; only new conditions and live fills are.

## W1 weekend / CME (think-through 2026-11-22, before any run)
Source: tg:70 "winkdex BTC collar, can pretty much safely target it as ask/bid on sunday evening as we will gravitate towards it in monday"; tg:69 between opens = low activity, the next open
"returns to high volume collar"; wa 18.10.59 "routine pre fut open bait pump and then stop run ... return to collar price of Friday"; wa 18.10.23(3) Saturday bounce after Friday's down push.
"Collar" = the WINKDEX blended volume-weighted price, not the CME close the first pass used. Proxies fixed now: vwap 14–16 NY Friday; fattest 10-bp volume node of Friday 09:30–17:00 NY; 16:00
print; 17:00 (old). It is a resting TARGET on Sunday evening (18:00 NY), so exit at touch, else Monday 17:00 NY. Who pays: weekend traders moving price in a book makers have left.
Placebo: the same construction Tue → Thu 18:00 → Fri 17:00 (same clock distance, makers present). If weekend ≈ placebo, "gravity" is just that nearby levels get touched.
Change my mind: touch trade beats placebo with dose in gap size, in 2021–23 and held out. Era caveat: makers-off weekends (2021) vs CME 24/7 trading since 2026 (the mechanism may be gone).

L1 closed OPEN (2026-11-22). Key surprises: (1) the reversal bar is everything (same drops without it: +4 bp); (2) the bounce grows with the size of the fall and lasts hours, not minutes;
(3) liquid coins bounce more; (4) perp discount adds nothing beyond fall size. New forms d=2..5 are as good as d=1 (so ×2 events). Confirm: L1h, L1f not passed.

## T1 resting ladders (think-through, before any run)
What he does not say: in 2021 BitMEX paid makers 2.5 bp and he calls his scalps "rebate harvest": he is the resting order. In a cascade "contrarians slip thru an empty book": the only fill one can
KNOW on paper is a resting bid that price trades far through. That is also the honest fill model: a limit k sigma below, filled only if the low is ≥ 10 bp beyond it. It removes the taker-after-close
problem that killed L1h. Adverse selection is in the data by construction (every fill counts, also the ones that keep falling). Danger: most fills are not cascades but slow news dumps;
quotes are re-set each minute, so a slow grind never fills (distance from the LAST close), only fast minutes do. Kill: mean after the fill ≤ costs in explore on all k, or no dose-response in k.

CORRECTION to L1 (review of my own claim, same evening): "equal drops without the pattern earn +4 bp" used the author's tight stop for both. Without a stop the plain drops DO bounce: z≥8 'any' +20 (x0), +41 (15 min),
+77 (60), +102 (240 min). The reversal bar still shows more (+396 at 60 min) but those are far more violent moments. The stop under the low is what hurts. → T4 must test stop vs no stop.

T1 state (2026-11-22 laptop): explore / confirm / survivorship done, see forms. FROZEN rule T1k30 = bid 30 σ (24-h std of 1-min log returns) below the last minute close, re-quoted each minute,
fill only if the low is ≥ 30 bp through, exit at market 60 min later, one position per coin. explore +184, confirmT +106 (n 164, p .038), confirmC +155 (n 2580, 361 days, p .005), delisted +148. Both
confirm cards pass; T1k20 fails confirmT (p .086). Account sim (5 slots × 10%): confirmC SR 2.1, cagr +32%, mdd −8.7%, every year + (2025 +7%); original coins 2024–25 SR 1.45, +7%/yr.
WEAK POINTS, do not hide: (1) entry at max(limit, minute close) is positive but not significant (confirmT +41 p .44, confirmC +70 p .18): the edge needs the resting fill; (2) 2025 events on the 73 coins
−57 bp (10-10: −30..−46% in 60 min on several alts); slot cap saves the account; (3) which 5 of 20 simultaneous fills you get is first-come in the sim; (4) the 2024–25 alt data were seen by lshock
tests (same crash days); (5) exit at market an hour later, slippage model not a crash model; (6) orders during venue overload.
Mechanism: σ is 24-h, so slow deaths never fill (LUNA 05-2022: 0 fills); only sudden dumps from calm; market-wide ones pay (breadth ≥ 20: +59 at k 8), lone ones do not.
NEXT: g (other coins on the server), h, d (sizing rules: slots, $200, HL fees), then vault 2026 ONCE for T1k30, close, then E2.
Data: data/is3/*.parquet is rebuilt by `is3_lshock build`, `is3_ladder build|frozen|dead`, `is3_weekend build` (copied to the server 11-22). DEAD24 minute bars: `is3_ladder dead` downloads them.
T1 d/h done (laptop). THE risk is simultaneous fills: 2024-02-28 17:31 hit 80 coins in one minute, 2025-10-10 similar. Any book must (1) quote ≤ 10–20 liquid coins, size so that ALL of them filling = ≤ 1–2x gross,
(2) stop quoting when full, (3) choose the universe causally (E2: 30-d volume rank at the previous day's close, not the in-quarter median used in account_batch). The universe cut was picked after seeing
2021–25, so its evidence is only the 2026 vault, the fresh coins' account and live paper. E2 pre-registers: k=30, top 10 and top 20, 10% each, hold 60.
T1 g running on the laptop (`is3_ladder fresh`, downloads 60 coins to data/is3/k1m). If no card T1g_k30__confirmC exists when you read this, run it on the server: systemd-run unit, ~1–2 GB download.
After g: vault for T1k30 (needs an is3_ladder `confirm(("vault",))` call: data to 2026-10), then close T1, then E2.
T1 g FAILED (fresh 60 coins, k30 +13 bp p .93). Do not talk it away: removing 2025-10-10 is hindsight and that day is exactly the risk this trade is paid for (it sells crash insurance: +150 bp often, −13..−16% per
fill in the one crash that does not bounce within the hour, on every coin set: fresh −1567, old 83 −1260). Two facts that are NOT hindsight-only: the liquidity dose is monotone in both independent sets (< 20M negative,
> 20M +119..+200), and excluding that day the fresh coins look like the others (+147). So: T1 as "any coin" is refuted; T1 as "liquid coins, hard cap on total exposure" is open → forms i, j. The vault
must NOT be opened for T1k30 on all coins; it is spent once on form i after j has fixed the exit rules on 2021–23. `account_batch(top=...)` has in-quarter ranking: build the causal universe first.

T1 g detail: 60 coins were drawn, 56 have minute data before 2026 (CFG, CHIP, LEND, MEGA have no 2021-25 minute data in the archive), 53 had k30 fills. All copied to the server (data/is3/k1m; ETH + SOL micro bars 2021-23 complete, BTC 626/1095).

## T1 j + i (think-through 2026-11-22 20:30 UTC session, before any run)
What the source does not say: the ladder-catcher he describes is watching. He knows whether it is "impressive cascade, in which case we sit" (tg:167) and "unless abnormal pressure delivered" (tg:228): he stays
out / keeps out when the move is market-wide and unfinished. A blind re-quoting bid does the opposite: its fills bunch in exactly those minutes. So the missing condition is about WHOSE flow it is and whether
it is over: (1) how many other coins of the quoted set fell with it (known only after the fill: can govern the EXIT, not the entry), (2) BTC's own move over 4 h before (known before: can govern quoting),
(3) was it calm before (σ ratio; k·σ does that), (4) he is out "quickly" → short holds cap the tail, not a stop placed where others' stops are. Fixed now, tried on 2021–23 only:
 exits  : hold 15 / 60 / 240 / 1440; stop −3/−5/−10% below the fill (touched in the minute AFTER the fill; filled at min(stop, that minute's close) = taker in a falling market); stop + reload forbidden (1 per coin-hour)
 quoting: cancel all when BTC 4-h return < −2 / −3 / −5% at t−1; cancel after the first batch of the day (24 h pause); both pre-fill knowable
 size   : all same-minute fills taken, 10% each, stop quoting at 5 open (as in account_batch) → judge the ACCOUNT (worst day, mdd, SR), not only bp per fill
Universe: top-20 and top-10 by 30-d mean Binance volume up to the previous day's close, clean bnall, age ≥ 30 d and ≥ 365 d. 20% of those coin-days had no minute data here (1000SHIB, APE, GMT, TRUMP...): the
earlier top-20 numbers were survivor-ranked. Missing coin-months (plus the month before) go to data/is3/k1m_top. Kill: in causal universe 2021–23 the account with the best-motivated rule is not better than plain T1k30,
or the edge is in coins I already had only. The vault is opened once, for one frozen (universe, k30, exit, quoting) and only if its 2024–25 card (already partly seen) is not negative.
T1 j done (2021–23, causal top-20, 644 fills / 215 days / 92 coins, includes the 20% of coin-days missing before; is3_ladtop.py; checks: equals is3_ladder.fills on the same coins, null −34 bp (se 18), causal ok).
 Plain T1k30: h15 +135, h60 +187 (p .002, ex-top3 +136), h240 +211, h1440 +228 gross; pessimistic entry max(limit, close) h60 +115 (p .002), every year + (2021 +616, 2022 +69, 2023 +118). top-10: +195, age ≥ 365: +150.
 STOPS HURT: 3/5/10% stops at 60 min: +14 / +44 / +70 instead of +187 (p .68/.25/.12): the trade is paid for sitting through the overshoot. STAYING OUT WHEN BTC FALLS HURTS: dose is the opposite, BTC 4-h < −5%:
 +1248 (n 30, 11 days), −5..−3%: +531, −3..−1%: +135, ±1%: +78 → he is right that the cascade is where it pays, and a "wait for calm" filter removes it. Pause-a-day: SR 2.3 → 1.4. Account (5 open max, batch fills, 10% each): h60 SR 2.28 / mdd −5.7% / worst day −4.3%; h15 SR 2.19 (half the profit of h240, tail similar).
 So no rule of mine improved on the plain 60-min exit. 2021-09-07 +, 2021-05-19 + are a third of the profit; 2022-09-13 −, 2023-06-10 −, 2023-08-17 − are the bad days (11–18 coins in one minute, all −): market-wide NEWS dumps.
 Frozen for form i: top-20 causal, all ages, k=30, 30 bp through, taker exit after 60 min, no stop, no quoting filter; account: 10% each, no new quotes when 5 open, all same-minute fills taken.
T1 i confirmT (2024–25, causal top-20, pre-registered in fb57ce3; first push was rejected by a concurrent queue commit, the local commit is older than the run): n 356, 110 d, 85 coins, +259 bp (p .001, ex-top3 +191), pessimistic entry +150 (p .02), 2024 +189 / 2025 +356. Account SR 1.9, worst day −8.4%.
 But: two fills (LIGHT 2025-12-31 +180%, AIA 2025-10-10 +139%; bars printed, prices real, tiny books 0.1–9M USD a minute) are 35% of the sum; top-10 (no such coins) +145 (p .004), age ≥ 365 +145 (p .01), pessimistic +56 / +54 (p .25). Intraday mark: 2025-10-10 sum of each position's worst point
 = −34% of equity inside the hour (booked −8.4%), 2024-01-03 −29%; a 10% × 5 book would have hit any kill switch. Pass per the card, so the vault opens once (T1i, frozen rule, ladtop build 2026-01-01 2026-11-01).
T1 CLOSED CONFIRMED (2026-11-22). E2 inputs: universe = top-20 by 30-d volume at previous close (is3_ladtop.universe; minute data for past coins in data/is3/k1m_top, rebuild: `is3_ladtop universe`, `fetch`, then `build`).
 Size ≤ 5% per order (3% × 10 slots: cagr +10%, mdd −3.6% in 2024–25), all same-minute fills taken; intraday mark matters more than the booked worst day (bounds: 2023-11-09 −16%, 2024-01-03 −29%, 2025-10-10 −34% at 10% size); the fill must be proven live (max(limit, close) entries: 2026 p .18, SR 1.1).
 Not to try again: stops, BTC-fall or calm filters on this rule (they remove the cascade that pays). Vault for T1i is spent.

## S1 re-reading the sources (think-through, 2026-11-22 session)
Nothing to compute here; the risk is a lazy reading that "finds" only what the catalogue already has. Rule for a new form: a claim with a mechanism (who pays), data we hold, and a placebo/baseline I can name now.
Not a form: anything needing news / tweets / options / equities, jokes, psychology (kept only if it changes how a trade is managed → T4). What he does not say: where the picture contradicts the caption, believe the picture.
Order: a (uncited records) → b (indicator guides) → c (PDFs) → d (templates) → e (cited records against the rule as coded). Forms are ADDED only, never removed; each carries its source id.
S1 a done: 14 forms added. Biggest miss of passes 1–2: the second example in the "Issa fade" picture (wa 18.10.24(2)) is a volume spike with almost no body, then a small green bar on no volume = absorption, not a dump. L1 only ever tested dumps (z ≥ 6). → T5f.
 Also new: OI falling vs rising during a dump (wa 18.10.51: "almost all selling was closing") → T5g (5-min OI of 10 coins is on the server, 2021-12..2023); time-POC vs volume-POC disagreement (tg:49) → P2i. Trade-count lag proxy needs no micro bars (M2e, minute klines).
S1 b done: the guides give mechanics, not formulas. What passes 1–2 missed: (1) FSVZO entry is the first bar WITHOUT an alert (O2e), (2) Crayons p22: a signal whose candle is invalidated by a close beyond its open may be traded the OTHER way ("as impressive if not more") → O2k,
 (3) p15 yellow/aqua climax in a strong trend = pause, not reversal, (4) p24 stops go beyond the prior swing, never at the signal candle ("illiquid wicking"): same finding as T1/L1 (tight stops hurt). Any proxy that fails says nothing about his proprietary code; say so in the O2 verdict.
S1 d done. DISCOVERY: every drawing in the templates has an id that is a ms timestamp, so 107 unique levels (Jun–Oct 2020, BTC ETH LINK LTC) are dated, real-time human levels → T2e (data/ needs 1-min klines of 2020-06..2020-12 for 4 coins: data.binance.vision monthly, small). Levels are in research/is3/S1d__notes.json.
 Settings that differ from mine: his session single prints start at ~8–12 bp (3 rows of 4 bp), mine needed 30 bp (P2l); net longs/shorts panels (T5h); stacked imbalance 250/400% (M7d); weekly/monthly naked levels (P3d).
S1 c done. Usable: Almanac first-of-month / turn-of-month windows, down Friday + down Monday, Dec-15 lows (C1g–i). HOFM + Artemis have no rule but name T1's real risk (overbetting on one scenario; short convexity) → E2d: ladder P&L in the 20 worst weeks next to the other books, size from a worst case of −50% on every simultaneous fill.
S1 e done, S1 closed (reading item). Biggest corrections, all from pictures: (1) R3's demand bar is THIN and FAST (18M volume = lowest of the run, delta 78% of it, 24.98 buys/s vs 1–5, 137 sell trades vs 1,000–12,000): I coded only the sign of 7 groups → M1e.
 (2) R14's gap is the valley between two humps of yesterday's profile, not "the least-traded third" → P1f. (3) mousetrap = two tests, the second with many times the volume → M3e. (4) R1's examples are big negative shares on −2.6k..−5.6k days → M4e. (5) R7 at pdVAH → M2b. (6) the retest bid has a second target (A) → M5e.
 NEXT: E2a (walk-forward of the ladder), or T2 with the new form e (dated 2020 levels, needs 1-min klines 2020-06..12 of BTC ETH LINK LTC; ~24 small monthly files).

## E2 a (think-through 2026-11-23 01:50 UTC, before any run; T1i_audit read)
Source (tg:167/228, T1 records) adds nothing new for E2: E2 is the engineering of the T1 book. What a walk-forward must answer that T1 did not: does a CAUSAL choice among
k 20/30/40 × hold 15/60/240 × slots 5/10 (18 configs, refit every 60 d on all prior days like kripto.research.walk_forward, first 240 d burn-in) keep the edge, and does
the in-sample pick beat the grid average (assumptions row 9)? Fixed before the run, from the audit: 5% per order for every config (slots 5 = 25% gross cap, 10 = 50%);
fills with depth k·σ beyond the coin's Binance PERCENT_PRICE band (live_exchange_info.json multiplierDown; delisted coins 15%) are dropped; all same-minute fills taken;
costs 7 bp + volume slip per round trip, stress 2×; $200 twin = same with BTC/ETH fills dropped (5% = $10 < their $50/$20 min). 2021-01..2026-10 incl. the vault year
(already opened for T1k30 h60 only; k20/k40 and other holds in 2026 are new). Not modelled: a 1-min delay of a resting quote (needs a rebuild; next form if a passes).
Registered as one walk_forward line (strategy `ladder`, dataset `bntop20_1m`). Kill: OOS SR < 0.8 net, or < grid average, or 2× cost SR < 0.5.
What he does NOT say: the bid is a small resting order he forgets about; capacity is the slot cap, not the signal. So the account, not bp per fill, is judged.
E2 b gate (02:20 UTC). Frozen T1k30 h60 slots 5, 5%/order, band rule: base 2.14, 2× cost 2.04, ONE BAR LATE (quote from close t−2, exit +1 min; `is3_e2 build -30`) 2.14 (1,597 fills, 116 bp/fill vs 1,005 at 161:
 a stale bid is hit more often in the 2nd minute of a dump, worse per fill, same SR), first 6 / 12 months dropped 2.11 / 2.00, $200 2.16 → robust.worst 2.00 > 0. WF min(pick 1.94, grid 2.19) = 1.94 > 0.8, DSR .98 > .9,
 grid median 1.88 > 0. HL leg: not testable (no HL minute history); live paper is the test. → INCUBATION-ELIGIBLE on Binance. Form b stays open: the live book is code (next session, tests first, rule 6):
 spec: kripto/ladder.py run by a 1-min user timer or inside kripto/live.py; per minute for causal top-20 (30-d vol rank at previous close): σ = 24-h std of 1-min log returns from public 1-min klines, bid = close·(1−30σ),
 skip if 30σ > PERCENT_PRICE (1−multiplierDown); fill only if a LATER minute's low ≤ bid·(1−30 bp) (no same-minute look-back), 5% per fill, all fills of a minute taken while < 5 open, exit at the close 60 min later
 + taker fee + slip; books shadow:ladder@bn $2,000 + small twin; mark every 20 s via live.py marks. Binance request budget: 20 klines calls/min = too much at ≤ 1 req/s shared? → use one ticker/24hr + per-coin 1m klines limit 2 = 20 req/min, OK (≤ 1 req/s).
E2 b done (13:47 UTC session): live book running. kripto/ladder.py (kripto-ladder.service, 1.5 s client, 20 klines calls/min, weight ~20/min), books shadow:ladder@bn $2,000 + small:ladder@bn $200, marked and kill-switched by kripto.live, funding by venue_bn.
 Quote valid only for minutes opening after it was computed = the one-bar-late backtest (2.14). Universe rebuilt daily in a child process from bnall (0.42 GB, 14 s); matches is3 top_universe exactly on 2026-10-31 / 06-15 / 2025-03-02.
 First tick: 20 coins, 18 quoted (2 outside PERCENT_PRICE). Kept out of main_bn: promote only when live fills (count, bp/fill vs backtest 116 bp one-bar-late) say the fill model holds. Next: E2 c (risk: margin, 2025-10-10 minute replay, daily loss cap), d (crash-insurance view).
 What to check weekly: fills/week (backtest ~1,600 / 5.8 y ≈ 5/week at one-bar-late across 20 coins), mean bp/fill net, worst intraday mark.

## E2 c (think-through 2026-11-23 22:20 UTC, before any run)
No new source text: c is the engineering risk of the live book (shadow:ladder@bn, one-bar-late rule, 5%/order, < 5 open, all same-minute fills taken, kill switch at −25% from peak in kripto.live).
What the booked-daily numbers hide and this form measures on the one-bar-late fills (e2_k-30, band rule), minute by minute (fill → exit at t+61):
 (1) intraday MARK of the account (each open position at the minute low = worst case, and at the close): worst mark drawdown from the running peak vs the booked worst day; would the 25% kill have fired?
 (2) gross when a cascade fills many coins in one minute (rule takes them all): max simultaneous gross, and the margin resting bids lock (Binance reserves initial margin for open orders: 18 coins × 5% = 90% notional).
 (3) outage during a cascade: exits delayed to 240 min on days with ≥ 5 same-minute fills (proxy: cannot close for 3 h).
 (4) a daily loss cap (stop taking fills for the rest of the UTC day once the day's marked P&L < −2/−3/−5%), judged on SR, mdd, worst day; the T1 lesson says filters that skip cascades hurt, so expected: cap costs SR.
What he does NOT say: he sizes so that a cascade of fills is survivable ("overbetting kills"); the size rule, not the signal, is the risk control. Kill/keep: if the minute-mark mdd at 5% would breach 25%, the live size is wrong → cut it (rule = largest size whose worst minute mark ≥ −15%).
E2 c done (is3_e2risk.py, data/is3/e2c_risk.json): worst minute-LOW mark −17.4% of starting equity (2025-10-10), −16.9% (2024-01-03), vs booked worst day −4.6% → under the 25% kill; 5%/order kept (10% would be −35% = killed).
 Gross reaches 95% when a cascade fills 19 coins in one minute; resting bids lock up to 100% notional → a real account needs cross margin ≥ 2×. Exits 3 h late on cascade days do not hurt (SR 2.05, h240 > h60 there).
 Daily loss caps do nothing (the loss arrives in one batch minute). Size is the only risk lever; the 25% kill is reachable only at ≥ 8%/order.

## E2 d (think-through 22:50 UTC, before any run)
Claim (S1 c: Artemis "short convexity", HOFM "overbetting kills"): a resting bid under a crash is SHORT a put: small steady gains, rare big losses, and the losses land exactly when
the other books also lose. Test: the ladder's booked daily P&L (one-bar-late, band, 5%, 5 slots) next to the main_bn mix (flow@bn, xsmom@bn, blend@bn, 1/3 each, bnall 1d, research.evaluate, tag E2d)
and BTC in the 20 worst weeks of each; weekly correlation. Insurance-seller verdict if ladder sum in the mix's 20 worst weeks < 0 and corr > 0.3. Size: (i) worst case −50% on every fill of the largest same-minute
batch (19) must stay above the 25% kill → f; (ii) half-Kelly from daily returns. If (i) or (ii) < 5%, the live size is too large and must be cut (decided now).
E2 d done (is3_e2d.py, E2d__insurance.json): NOT short insurance at the booked level: +11.3% over the main_bn mix's 20 worst weeks (18/20 ≥ 0), +3.9% over BTC's; weekly corr −0.12 / +0.08.
 Pre-set worst case (−50% on all 17 fills of the largest batch must stay above the 25% kill) → f ≤ 2.94%: live SIZE 0.05 → 0.029 (kripto/ladder.py; BTC can no longer fill in the $2,000 shadow, step 0.001 ≈ $60 > $58).
E2 CLOSED OPEN: everything left is live evidence (fills/week ≈ 5, bp/fill vs 116 one-bar-late; at 2.9% expect ≈ +8%/yr simple). Next item per queue.

## S2 b1 (think-through 2026-11-23 22:40 UTC, before opening anything)
Reading item: the risk is confirming the stored vision descriptions instead of looking. Per image: what is drawn, the visible entry/exit/level/timing, and a flag
contradict yes/no vs the description (descriptions printed by /tmp-style helper from items.jsonl image.vision). b1 = the 2021-03 profile thread (tg:15–59), tweet-overlay
"sentiment" pictures (tg:136–154), the 1-min fade pictures (tg:165/173 = L1/T5f sources) and the range-500 footprint momentum sequence (tg:199–222 = R3 / M1e source).
What he does NOT say but must be doing, to look for: where the entry is relative to the profile (edge vs POC), whether the fade examples have a resting order visible (DOM/limit
heatmap), and what invalidates the footprint "rotation" (the frame where he would be out). A new form only if a picture shows a mechanism with data we hold and a nameable baseline.
S2 b1 done (40/40 opened by eye, 0 contradictions: the stored descriptions of this batch are accurate). New: M4f pitstop-then-continuation (tg:206 'demand momentum is no mo, PITSTOP ... and breakout' at the all-red bar on the high,
 then 8 h rotation with big all-red bars that make no new low at wVAL = absorption, go = first bar whose buckets flip green, outcome +0.4% breakout). tg:165 dated 15 Feb 2021 02:21 UTC and hand-checked (fixture for L1/T5f).
 tg:52: the session with POC at its own extreme (time+volume at the low) is his reversal picture; P2 family. Next: b2.
S2 b2 done (40/40, 0 contradictions). No new form: the pictures map to M5 (range-high retest; tg:229 hand-checked: ETHUSDT perp 8 Apr 2021, range high 2074.96 22:26 UTC, breakout 23:03, retest wick 2071.37 ~23:35, 2085.6 at 23:44),
 M4e (20 Jul 2021 all-bucket negative day = bottom), M2e (capitulation bar = most trades), P2g ('issa fart': thin-volume wick low), P2h (R/F 0 'perfection'), O1d (RSI out of band = trend), W1, B0. Next: b3.
S2 b3 done (8/8, 0 contradictions): M4e's three capitulation pictures confirmed by eye; the Jan 2022 one retested its low 2 days later (−2.4%) before rallying → M4e must look 2–5 days out, not only next day. Next: b4.

## S2 b4 (think-through 2026-11-24 04:55 UTC, before opening anything)
b4 = tg:17–205 (Mar–Apr 2021) + tg:296: mostly tweet/text screenshots, book pages (HOFM, Wilmott, Almanac, PTJ clipping), memes, two Exocharts settings dialogs and the
oscillator template. Expected: few trading rules; the risk is the opposite of b1 (assuming "just a meme" without looking). Look for: (1) any number in the settings
dialogs that differs from what M1e / T5 use (TSize levels in tg:205, row set in tg:204, Tick*47 in tg:17), (2) the oscillator template (tg:86) = his trend/range regime
rule for O1, (3) the 'X is dead' sentiment tweets = B0 (no lawful tweet data) unless a date + price can be checked by hand (tg:135 VIX 22 Mar 2021).
What he does NOT say: the sentiment fade needs a price location too ("double bottom + laser eyes" tg:141), i.e. the tweet is a filter on a level, not a signal.
S2 b4 done (40/40 opened, 0 contradictions). Mostly tweets/book pages/memes. Useful: tg:205 his TSize groups are 'AI levels' from the PREVIOUS DAY only (31k/57k/111k/155k/250k
 on XBTUSD; our fixed EDGES match that snapshot) → M4a primary changed to 1-d quantiles (30 d = variant); tg:204 colour grades capped at the 90th pct → M1c should clip z there; tg:78 he calls
 his lines 'meme lines, reactive' (placebo levels stay mandatory). Cross-cutting idea from Wilmott p.17 (tg:158): 'avoid the hands just a little worse' = check the 2nd-best bucket of every dose-response. Next: b5.

## S2 b5 (think-through 2026-11-24 ~05:00 UTC, before opening anything)
b5 = tg:118–289 (Mar–Sep 2021) + wa 18.10.18–18.10.21 (tweets 2021–2025). Contains rule-bearing pictures: tg:210 'anomaly = one-voiced bias through all 7 groups ... ends in reversion
or serious puke if faded' (M1/M4 source), tg:230 'bid at previous high, ask at average size of that timeframe's candle' + Wyckoff range→impulse (M5 source), tg:231 'anatomy of a price surge'
(thin weak base leg), tg:261 the FPBS Excel export (which columns he actually studies), tg:279/290 per-day TSize cells, tg:288 '10 laws of market dynamics' (balance areas = P family),
wa 18.10.19 'real alpha is price reaction to pulls and lifts of limit orders' (needs L2 deltas: we collect HL L2 hourly only). Check each picture's numbers against the stored text;
what he does NOT say: in tg:230 the ask size is a TARGET distance (avg candle range), not an order size, i.e. a fixed-R target after a range break-retest; check the picture says so.
S2 b5 done (40/40 opened, 39 legible: wa 18.10.19(2) is a 119-px-wide scroll, unverifiable; 0 contradictions). Rule pictures all map to queued forms (M1, N3k overlap, N3a swing speed, P2 balance laws, N1 round
 numbers). Only gap: wa 18.10.19 'real alpha is price reaction to pulls and lifts of limit orders' needs book deltas we do not collect → backlog W2 (HL websocket l2Book collector). Next: b6.

## S2 b6 (think-through 2026-11-24 ~04:52 UTC, before opening anything)
b6 = 40 WhatsApp screenshots (wa 18.10.21–18.10.35, tweets 2021–2025): mostly attitude/psychology. Rule-bearing ones to read closely: 18.10.24(1) Sep 2021 'mechanical reaction to 40,000,
bottoms need time/volume, V-reversals rare' (N1/M4), 18.10.28(1) 'change of character = stable negative deltas start to pour rotations of high positive deltas' (M4f/M1), 18.10.29(1) 'mean rev
course ... just needs order velocity' (X1f), 18.10.35(3) 'liquidations pull orders that don't come back ... spring-back to origin' (L1), 18.10.32(3) faucet withdrawals (R20 small-size edge),
18.10.23(3) 'Saturday after Friday's downpush' (W1), 18.10.24 Chinese New Year, 18.10.23 sell in May, 18.10.28(3) September (C-family calendar), 18.10.34 venue choice for flow (Bybit inverse).
What he does NOT say: in CHoCH the threshold is relative to the coin's OWN routine (z vs its recent distribution), not an absolute delta; check the picture for numbers that fix the scale.
S2 b6 done (40/40 opened, 38 legible; 0 contradictions). Attitude tweets mostly; every rule claim is already a queued form (C1, V1a, M3b, N3f, X1f, W1). New angle: wa 18.10.35(3) the spring-back
 needs ONE big position liquidated FULLY → needs liq prints (data/bn/liq from 2026-11-17) → backlog L1p, testable from 2027-02-17. CHoCH (wa 18.10.28(1)) = break of the coin's own routine: z-score, no fixed threshold. Next: b7.

## S2 b7 (think-through 2026-11-24 ~04:55 UTC, before opening anything)
b7 = wa 18.10.35–18.11.01 (tweets 2021–2023), denser in rules than b6. Read closely: 18.10.42(2) Nov 2020 'relative change in trade count by 10 times for rotation = change of order velocity =
change of character' (X1f/M2e: is the 10x per range bar, i.e. per fixed distance? check the chart), 18.10.41(1) 'need extremes, x10 of normal, never fade during the extreme', 18.10.41 exchange
latency/overload as a momentum flag (no data: B0), 18.10.38(3) size cohorts with x20 leverage get liquidated before TP (tsize: mid-size clip cohort), 18.10.49 illiquid coins move first (lead-lag:
testable on bnall: does a thin-coin basket lead BTC at 1h?), 18.10.55 daily all-buckets-negative = local bottom, not symmetric (M4e, already), 18.11.00(1) volume spike into highs = top, 18.11.00
Sep 24 / Santa Dec 18–23 (C1e), 18.11.01 anchored VWAP from macro lows (anchor at a nearby volume cluster if the extreme is thin), 18.10.59 Monday collar (W1, closed).
What he does NOT say in the 10x rule: the comparison base (previous rotation? median of last N?) — check the picture's numbers.
S2 b7 done (40/40 opened, 39 legible; 0 contradictions). New form M2f: the 4th row of his tape table (wa 18.10.54(3)) 'market orders becoming smaller & less frequent as price moves -> exhaustion'
 had no test. wa 18.10.42(2): his 10x trade-count rule promises 'reversal, or at least consolidation' → M2a scores 'trend ends', not reversal only. Rest maps to queued forms. Next: b8 (5), then v, p.
S2 b8 done (5/5, 0 contradictions). His clock is EET (wa 18.11.01(2): regular 16:30–23:15 = 09:30–16:15 NY) → every time he writes = NY + 7 h. New form C2g: Friday post-US-cash-close pump
 (wa 18.11.03 'most fridays have nice pump post cash'), not the same as friday_follow (UTC Friday → Saturday). All 8 image batches done: 253 images opened (88 on 11-23, 165 today; 4 unverifiable low-res scrolls), 0 contradictions. Next: S2 v (videos), p (PDF/truncated records).

## S2 v (think-through 2026-11-24 ~04:57 UTC, before opening anything)
22 videos (out/av: 22 contact sheets, 544 keyframes, transcripts, stored descriptions). Most are memes/audio. Tape videos to watch frame by frame: Mousetrap 3 (2:03), Mousetrap2 (24 s),
MousetrapTwitter (59 s) = M3 mousetrap source (S1e said: two tests of a level, the second with many times the volume; check that holds in every clip and WHERE the entry is: trap bar close,
next bar, or a resting bid at the level), 2022-07-16 DOM ladders (what moves in the book before the move: pulls/lifts = backlog W2), WhatsApp 18.10.20 cat 'Insilico casual fading routine'
(tape-table sequence, M2f), 18.10.20(1) quote stuffing. Plan: every contact sheet opened (22), keyframes of the 6 tape videos opened in full, transcripts read for audio-only ones.
What he does NOT say: in a mousetrap, the stop — below the trap bar's low? Look for it in the frames.
S2 v done (21 sheets + 4 full keyframes + 13 transcripts; 0 contradictions). The mousetrap clips are static ES footprints with narration: entry 'as soon as those buyers take over, right at
 that spot' after a high-volume test that cannot move price → M3e entry = first bar with positive delta at the level (was: close back above). The '18.10.20' cat video carries his tape table (M2f). Next: S2 p.

## S2 p (think-through 2026-11-24 ~05:00 UTC, before reading)
S1e read the 163 cited records only to ~500–900 chars. Rebuilt the cited set from insilico_rules.md + queue + pass3 (/tmp script, regex on tg:/wa ids): 189 records (superset), 140 longer than 500 chars,
91k chars unread past char 500. Read all of it; then the PDF remainder: HOFM case histories (p6–59), Artemis remaining 42 pages, Almanac calendar pages (skim for rules with a crypto analogue only).
Looking for: conditions/exits/stays-out stated late in long messages (the tail of a post is where he qualifies the rule), and numbers that fix a threshold.

## T2 (think-through 2026-11-24 05:05 UTC, before any run)
Source: owner 11-22 "he won't give everything on the platter". His examples are the only labelled data we have: each is a moment HE chose. What he does NOT say but must be doing:
he picks moments where something is EXTREME relative to the coin's own recent routine (volume, trade count, delta share, speed), at a LOCATION (prior low/high, POC, range edge, round number),
and he only posts winners (selection bias: an analog test (c) on unseen moments is the only honest use; the examples themselves can never be the test set).
a = the table (from S1/S2 per-image notes, dates hand-resolved; 2020 ones need T2e data), 1-min Binance path after each anchor: +15/60/240 min, 1/3/5 d, MFE/MAE, vs the same horizons from
every minute of the same coin-month (placebo distribution, percentile). No verdict from a: n ≈ 10–15, it is a description. Bias warning written now: exits he describes are partial
(TP1/TP2/origin), so the path, not a single return, is the fair description.
T2 a done (research/studies/is3_t2a.py, T2a__table.json): 10 examples, 8 tradable with minute data. His winners are good but not freakish: +1 d +3.5% mean, median 79th pct of their month's
 minutes (60 min: 87th). Counterexample: his 'Issa fart, not a bottom' stay-out (2021-09-21) rallied +6.9% next day. The 4 daily M4e days (all buckets negative) +1 d +3.6% mean, 4/4 > 0 at 3 d.
 Next: T2b feature vector (needs taker share / trade count / location per example; 1-min klines have n and tbqv → enough for a first pass on the 4 minute-level examples).
T2 b done (is3_t2b.py, T2b__daily.json): nothing distinguishes his 4 capitulation days from other >= -3% down days. 'All buckets negative' happens on 54% of such days and adds nothing
 (next 3 d +0.51% vs +0.55%). M4a reworded: dose = magnitude of the negative bucket shares, not the sign. Minute examples not pooled (3 families, 1–2 each). Next: T2c analogs (daily family: nearest
 neighbours in feature space on 2021–23 down days excluding his 4, forward 1–5 d vs random down days of the same size).
T2 c think-through (05:06 UTC, before running): explore only (2021–23), BTC/ETH/SOL (the coins with TSize). Pool = every coin-day with ret <= -3%. Features (standardised per coin over its 2021–23 down days):
 ret_z, range_atr, qv_z, n_z, taker, avg_trade, dd5, dd20, dd90, clv, peak_min, tsz_min, tsz_large. Events = the 15 nearest pool days (Euclidean) to each of his 4 BTC days, excluding +-5 d of
 any example; long at the day close, gross = simple 3-d return (his 2–5 d window, fixed now). Baseline = 5 matched pool days per event (same coin, same ret decile). Expected from T2b: ≈ baseline.
 Checks: causality = features on data cut at 2022-06-30 equal to full for earlier days; null = 20 coin-toss sign flips of the forward return per day, diff ≈ 0.
T2 e think-through (05:10 UTC, before downloading or running): 107 levels with creation ms (S1d), 85 BTC (BitMEX/Bybit inverse + Binance), 13 ETH, 6 LINK, 3 LTC; proxy prices = Binance USDT perps
 (inverse/perp basis a few $: noted, not corrected). Fixed now: side = support if level < close of the creation minute, else resistance; first touch within 30 d after creation (low <= level for
 support, high >= for resistance); reaction = simple return from the level at +15/60/240 min in the bounce direction; placebo levels = the mirror (same distance on the other side of the creation
 price, side flipped) and the same side at 0.63x / 1.37x the distance. Diff vs placebo by day-block bootstrap (is3_lib.stats). Dose: none available (labels instead: naked POC/VAH, single print,
 HVN, plain level). Duplicates (same price within 0.1% on the same symbol) counted once. Data: data.binance.vision monthly 1m zips 2020-06..2021-01 (+ existing 2021 file), separate dir data/is3/k1m_2020.
 What he does NOT say: the level is a resting order area, so the reaction should appear within minutes of the first touch; later touches are weaker (count first touch only).
T2 c: analogs = matched down days (diff +6 bp, MDE 353). d: one stay-out example; analogs better, n.s. e: 85 dated levels: price goes through them (−28 bp vs same-side placebo at 60 min, p .03), touch rate = mirror.
 First null run with 20 coin-toss copies read +67 bp: small-sample noise (400 copies: +15/+2/−2 bp over 3 seeds); is3_t2c now uses 400. T2 CLOSED OPEN (MDE rule). Next per queue.

## T3 b (think-through 05:14 UTC, before any run)
tg:167: "can determine how strong the bounce or dive will be from initial mechanical spring after liqs". Spring = share of the climax move (10-min origin -> extreme) taken back by the close of
climax+3; decision at that close, simple returns 15/60/240 min in the fade direction, explore coins/dates only. Expect monotone: strong spring -> bounce continues (book empty, contrarians slip
through), weak spring -> dive continues. Failure mode to watch: mean reversion of the 3-min move itself (bid-ask bounce on a torn book, the M0 trap) would show as NEGATIVE slope at 15 min.
What he does NOT say: the spring is relative to the fall, and he waits for it (no entry at the extreme). Form a (model) after b, only if b shows a curve.
T3 a/c/d done (is3_t3a.py): ridge on 22 context features has real OOS IC (+0.075, t 3.2; shuffle −0.003) but it is the side rule (fade dumps, ride pumps; 78% agreement, −7.5 bp vs the rule on matched
 climaxes). Sizing by the prediction = sizing by volatility (same risk-adjusted t). Spring (b) is not a dose-response; a strong spring means the bounce is used up. Trees untried (not installed).

## T4 (think-through 05:17 UTC, before any run)
Applied to the LIVE trade, not L1: the ladder (T1k30, one-bar-late fills, e2_k-30, explore 2021–23), live exit = market 61 min after the fill. His words: "do a round quickly unless impressive
cascade", "they give u money u take it and run". Rules (fixed in is3_t4.py docstring): a stall (2 closes no new high + up-volume < down-volume over 5 min, from fill+2), a2 same not before 15 min,
b first new down-climax, c hindsight bounds. All decisions one bar late. T1j/E2c already showed: stops hurt, 3-h exits on cascade days do not hurt (h240 > h60) → prior: early exits LOSE,
because the bounce lasts hours. Kill/keep: an exit is kept only if > base with p < .05 in explore; otherwise the timer stays.
T4 done/closed OPEN (is3_t4.py, data/is3/t4_exits.parquet): on the live ladder fills every decision exit loses to the 61-min timer (stall −94, stall≥15 min −63, first climax −85 bp, lone-fill quick exit −3).
 Hindsight best close +385 vs +148: timing matters, but not his 'take it and run'. The live book keeps the timer. Untested idea worth a form later: LONGER holds on cascade fills (h240 > h60 in E2c).

## T5 a (think-through 05:19 UTC, before any run)
tg:226–234 / 103–107: he trades 1-min bounces anywhere, not only after liquidations: bid the previous range high, fade at reactive levels. Question: of all |1-min move| >= 3 sigma (24-h sigma,
no volume filter), which CONTEXT decides bounce vs continuation? Explore = COINS10 2021–23. Decision one bar late (close of move minute +1); outcome = 15/60-min simple return in the FADE
direction. Features (all known at decision): z, vm, taker share of the move minute (signed toward the move), trades per bp of move, distance to prior-UTC-day high/low and 7-d high/low in sigma units
(is the move INTO a level?), distance to the nearest round number (1/2/5 x 10^k), hour, 24-h trend (signed), breadth (other COINS10 with >= 3 sigma same sign in the same minute). Output: fade return
by decile of each feature with day-block CIs; a feature 'works' only if its curve is monotone and its extreme decile differs from the middle by more than the 13-bp taker cost.
What he does NOT say: the level matters (into prior high/low), size of the crowd matters (breadth), and he stays out of news minutes (breadth ≥ 5 ≈ macro).
T5 a/b/c done (is3_t5a.py, data/is3/t5a.parquet): 116k ordinary 1-min >= 3 sigma moves fade +2 bp over 60 min; 11 context features (level, round number, trend, breadth, taker share, trade size, hour)
 move it by < 5 bp in their middle deciles; two extreme cells (+17 trend, +12 beyond prior-day extreme) are 2 of 110 and not dose-responses. Ordinary shocks are noise; only the deep resting fill (T1) pays.
T5 d done: BTC-hedged residual does not bounce more (top idio decile +1.3 bp, diff −2.3, MDE 5.6).
T5 e: up-spikes continue, down-spikes bounce (= the side rule seen in T3). Dose in z (+10/+18/+21 bp at z 5/8/12) and breadth (lone +2.5, 2–3 coins +45, 4+ +22). Pre-registered T5e_upspike_z8_b2_h60
 (breadth cut chosen after seeing it: said in the prereg). Explore +27.2 vs −2.2 (p .002), hand-checked (ETH 2023-11-09 14:51, +3.1%). confirmT +39.2 vs +2.5, diff +36.7, p .075, both years +, MDE 59: FAILS p.
T5 e recorded (10:50 UTC): confirmC passes (p .009), confirmT does not (p .075, MDE 59; top-3 days = 74% of its sum, ex-top-3 +11 bp < 13-bp taker). Not CONFIRMED, vault untouched.
 Diagnosis: the payoff is a fat right tail (pumps that keep running); a 2-year time sample has too few such days. The idea is not dead; what would settle it is the forward ledger
 (a shadow book only after Z1). Candidate FEATURE for the ladder: do not offer (resting asks) against an up-spike with breadth >= 2.

## T5 f (think-through 10:55 UTC, before any run)
Source wa 18.10.24(2) = tg:173 (23 Mar 21, BTC 1m): "Much efforts... getting GTFO by lil efforts. Issa fade!" Two examples: biggest red volume bar then a green bar on low volume engulfing it;
the second red bar had a volume spike with a SMALL body. Mechanism (Wyckoff effort vs result): aggressive sellers hit a passive buyer (iceberg/absorption); price does not give way; when
sellers stop, a little buying lifts it. What he does NOT say: it must be at a low after a decline (where trapped shorts sit), the absorber is a resting limit (so the edge belongs to the
passive side = our ladder, not a taker chasing the green bar), and he would skip it when the decline is broad (macro selling: breadth). State view, not trigger: among minutes with
volume >= 10x the 24-h median at a 60-min low after a 60-min decline, the long return (one bar late) as a function of rr = range / 24-h median range (effort without result = small rr).
Expect: small rr bounces MORE than large rr (his claim). Prior from T1/T5a: large-range dumps (climaxes) bounce; ordinary shocks do not. So the claim is a NEGATIVE slope in rr.
Variants fixed now: (1) rr deciles, no confirmation, entry c[q+1]; (2) + his confirmation (next bar green, volume < 0.5x the effort bar), entry c[q+2]; (3) mirror at 60-min highs (short).
Horizons 15/60/240 min. Baseline = same coin, same vm decile, rr in the top half (the stated comparator). Kill: low-rr decile not > baseline, or < 13 bp taker.
T5 f done (is3_t5f.py, T5f__curves): effort WITHOUT result does not bounce (+1.8 bp at 60 min, well powered, MDE 5); effort WITH result does (+17, the climax fade T1 already trades). His confirmation bar
 makes it worse. Slope opposite to his claim. Unstated condition I could imagine (absorption at a level) was already flat in T5a (levels do not move ordinary fades). Not added.

## T5 g/h (think-through 11:00 UTC, before any run)
Sources: wa 18.10.51 (Jan 21 2022 dump: "almost all selling was closing of positions ... everyone thinks it's too late to short", OI -5.5/-7.7%, "positions placed at the fattest side ...
puked down for repricing"); tg:199–203 + 12 Exocharts templates with an NL/NS panel (net longs / net shorts = OI change split by taker side); tg:203 "wait for it to rotate ... trapped tards puke
and u ride the momentum". Mechanism: a fall on FALLING OI = longs leaving (puke: forced sellers done when it stops -> bounce, no fuel left for more); a fall on RISING OI = new shorts (fuel for a
squeeze later) OR longs adding into the fall (trapped: OI up while takers BUY and price still falls = passive sellers absorb them -> they puke later -> continuation). What he does NOT say:
which horizon; that the split matters only for LARGE moves; that the trapped side's stops sit just beyond the move (so continuation should show within hours, not days).
Design fixed now: clock-hour bars from 1-min klines, 10 coins, explore 2021-12..2023 (BTC from 2021-01). Event = |1-h return| >= 2 sigma (30-d hourly sigma, shift 1), both directions, side
in the FADE direction. Decision 5 min after the hour (OI snapshot lag), simple returns 1/4/24 h. g: curve of the fade by d(OI) over the hour in its own 30-d sigma (dose), plus size dose.
h: four cells by sign(dOI) x sign(taker delta relative to the move): "trapped" = OI up and takers leaning AGAINST the move (buying a fall); claim: trapped -> continuation (fade loses).
Baseline: same coin, same move-size bin, other cells (matched). Kill: no monotone dOI curve and no cell differing from its matched baseline by > 13 bp at 4 h.
T5 g/h done (is3_t5g.py, T5g__curves; explore card T5g_fall_oiup_short_4h, not pre-registered): puke falls (OI down) bounce like any fall. Falls on rising OI continue (-39 bp top decile at 4 h)
 but only in 2022 and ex-top-3 ≈ 0. Trapped cells (OI up, takers against the move) have 99–339 events at the 1-h scale: MDE > 200 bp. What would make NL/NS work: minute-scale OI (we only have 5-min
 snapshots) and range bars as on his footprint; the 24-h continuation of 'OI up + takers pushing' is the flow-momentum effect already known.

## M0 (2026-11-24 10:56 UTC)
a/b done (is3_m0b.py): micro bars match 1-min klines to 1e-7 on volume; 24 bad coin-days listed in research/is3/mbars_bad_days.json (duplicated archive trades ETH/SOL 2022-09-11..13, a +47% bad print
BTC 2022-09-06 17:12, partial archives). M-forms: load that file and drop those days. Rerun is3_m0b after c to extend the list. c: unit is3-m0 started 10:53 (2024-01..2026-10, ~20 days/min
-> 3-4 chunks of 45 min; restart with the M0 command, --start 2024-01-01 --end 2026-10-31).

## P1 gap fill (think-through 11:00 UTC, before any run)
Sources: tg:29–38 (Jan 2021 thread on profiles: "U see gap u fill gap, price wants to be normally distributed"; tg:33 "We slip thru areas composed with high volume. We consolidate in areas of low
volume", boxes where a later day's bulge sits in an earlier day's thin section "key to hole"); wa 18.10.31(2) salad profile thread ("flow clustering ... location where price sticks / is skipped").
Earlier: single-print bands fill like placebo bands (is2_profile), so the LEVEL as a target is dead; the open question is the DISTRIBUTION claim: does the next day's volume go to yesterday's thin zone
more than to an equally distant zone? What he does NOT say: thin zones at the range TAILS are just far away (distance confound) -> placebo = the same bins mirrored around today's open (same distances);
the thin zone he draws is INSIDE the range between two humps (form f), and he expects it on the days after a trend day (two balance areas), so dose = valley depth and hump separation.
Fixed now: 1-min klines, volume spread evenly over each bar's range in 10-bp log bins, UTC days, COINS10 2021–23. a: share of today's volume in yesterday's least-traded third of its range bins
vs mirror; same for the most-traded third (his "slip thru high volume" predicts LV > mirror and HV < mirror). f: bimodal days (two humps each >= 30% of POC, valley <= 50% of the smaller hump,
>= 15 bins apart): next-day volume share in the valley band vs its mirror band; dose by valley depth. b: nearest interior LVN from the open reached before the same distance the other way
(random walk 50%) vs a placebo node set 8 days earlier at the same distance. Verdict needs effect beyond the mirror with day-block CIs; trade forms (d) only if a/f show something.
P1 done (is3_p1.py, is3_p1cg.py): the opposite of gap fill at both scales. Next day / next hour put LESS volume into the prior period's thin third (-0.86 / -0.43 pp vs the same bins mirrored around
 the open) and MORE into its busy third (+2.5 / +1.2 pp); thinnest bins most avoided (dose runs the wrong way). Valleys of bimodal days, LVN first passage (49–50%), delta gaps (= volume once volume
 is controlled) and 'approached but not filled' (n 198, toward not away, p .3) add nothing. Unstated condition tried: valley between humps (his picture), hourly salad (his thread). Closed DEAD.

## P2 balance laws / session profiles (think-through 11:05 UTC, before any run)
Sources: tg:288 (his "10 laws of market dynamics" table: accept into balance -> other side; edges reject until proven; imbalance seeks an older POC; what doesn't happen matters), tg:52–57
(Mar 12 2021: "lot of time? lot of volume? leggo" — fat TPO+volume at the lows -> up, at the highs -> down; "always buyers at the top, sellers at bottom, mostly stops blew" = trapped), tg:49–50
(time and volume POCs disagree -> "fuckery brewing"), tg:15 (session TPOs with IB, R/F), tg:133–134 (tails vs single prints differ), tg:253–254 (R/F 0 = symmetric normal profile).
What he does NOT say but must be doing: he reads a balance as a multi-day composite (days whose value overlaps), so an "edge" is the composite's extreme, not yesterday's VAH (pass 2 already
killed yesterday's VAH/VAL/POC as levels); an edge holds while the trapped side's stops are not yet run, so the claim is conditional on how much time built up there (law: time at the edge ->
break). Distance confound again: compare every level with the same construction from 8 days earlier moved to today's price (pass-2 placebo), and report first-passage odds vs random walk.
Order (budget): a + b in one harness (3-day overlapping-value composites, first touch of its high/low from inside, reject = back 0.25 width inside before 0.25 beyond, and the build count of
the 6 prior half-hours near that edge as b's dose), then g (poor vs tailed lows, retest within 5 d, matched by distance), f (close through the 20-d composite POC vs through the 20-d median close),
j (session IB first touch vs 37% offset), i (TPO POC vs volume POC gap -> next-day range). Explore COINS10 2021–23 only.
P2 done (is3_p2.py, P2{ab,gfi,jh,del,ck}__explore): 12/12 forms. Every profile level is, if anything, broken/avoided MORE than its placebo: 3-day balance edges reject 43 vs 47%, IB edges 48 vs 52%,
 4-bp single prints fill 48 vs 51%, naked POCs reached 48.5 vs 53%. No dose anywhere (build-up, fatness, R/F, poor lows). 80% rule = random walk once unresolved trades are not counted as misses
 (bug in pass 2, corrected in findings). Unstated conditions tried: multi-day balance instead of yesterday, his 4-bp resolution, OI falling at the break, time vs volume disagreement. Closed DEAD.

## C1 calendar (think-through 11:16 UTC, before any run)
Sources: tg:98, 181–182 (lunar / equinox remarks), wa 18.10.24(1) ("Moon at fall equinox is not really normal ... check charts for historical data"), 18.10.24 (Chinese New Year effect), 18.10.28(3),
18.11.00, 18.10.40(1), 18.11.02(1); the Almanac PDF he shared (down Friday / down Monday p120, tax-loss free lunch p175, first day of month p139/p226, triple witching).
Mechanisms worth a prior: turn of month (salary/DCA inflows, fund rebalancing), option expiry (dealer hedging pins price before, releases after; Deribit monthly = last Friday 08:00 UTC),
FOMC (risk premium drift before macro announcements, documented in equities). Lunar / September / Santa / CNY: no mechanism I believe; few observations -> effect + MDE only.
What he does NOT say: calendar effects are filters, not trades (he uses them to stay out or to size). So every result reports the effect on the EW top-30 and BTC, daily returns, explore 2021–23
then confirmT 2024–25 only for a form whose explore effect beats costs AND has an MDE below it. One table for c with BH-FDR inside it, decided before looking.
Data: bnall 1d (clean universe), EW top-30 by trailing 30-d quote volume (shift 1); BTC hourly from 1-min klines for the hour-of-week table.
C1 done (is3_c1.py, C1{a..i}__explore, dates in C1_dates.json): ~25 calendar tags + 168 hour cells; 0 FDR survivors; no tag's explore effect exceeds its own MDE, so no confirm card was run.
 Largest, all p .05–.07 and underpowered: FOMC day before/day (+122/+218 bp EW30), first day of month (+127), turn of month (+62). Lunar sign flips between eras. Process slip: my print
 functions showed the 2024–25 column for a and g before I had decided they qualified; noted in the form results; neither qualified anyway. Next time print explore only.

## C2 time of day (think-through 11:21 UTC, before any run)
Sources: tg:66–69 (kill zones = liquidity events; "all jump in ... few hours of action ... low testosterone time until next open, on which we return to high volume collar to continue action of
previous session; all in between main killzones ... is noise filler that gets filled back before next session"), wa 18.11.01(2) (legacy CME break times: break 23:15–23:30, full stop 00:00–01:00, pre-market
16:15–16:30 in his EET zone = 16:15–16:30 / 17:00–18:00 NY), wa 18.10.35 (Monday US-open TWAPs; "lose consistency"), wa 18.11.03 ("most fridays have nice pump post cash", Fri 23:00 EET = 16:00 NY),
wa 18.10.26(4) (moves "during illiquid hrs ... seen this game before"). (wa 18.11.03 (1)/(2) also advocate exploiting weak contracts: ignored, not research.)
What he does NOT say: the filler move is filled back TOWARD the previous session's busiest price, i.e. the target is a level, not a return sign; kill-zone continuation should depend on the zone's
volume (a zone without participation is not an event); illiquid-hour pumps are faded only when the book refills (the next liquid hour), so the horizon is "until the next zone".
Fixed now (explore COINS10 2021–23, NY time with DST): zones London 02:00–05:00 NY, NY 07:00–10:00 NY; filler = 05:00–07:00 NY. a: sign(London zone) x NY-zone return vs every 3-h window x the 3-h window
starting 2 h after it (placebo, same geometry). b: filler return sign x NY-zone return, and NY zone reaching the London zone's volume POC before the mirror distance. c: 17–18 NY and 16:15–16:30 NY
(to 2021-06) per coin per year vs other hours. d: 1-h moves >= 2 sigma in the coin's least-liquid quartile of week-hours, fade until the next liquid hour, vs same-size moves in liquid hours.
e: taker imbalance and return in half-hour h vs the same half-hour yesterday (lag 48) and vs lags 47/49 (placebo). f: Mon 13:30–17:00 UTC drift and imbalance vs Tue–Fri. g: Fri 16–20 NY vs Mon–Thu 16–20 NY.
C2 done (is3_c2.py, C2__explore): kill zones do not continue (NY reverses London -6 bp, n.s.), filler is not given back, the London collar is not a NY-zone target (49%), illiquid-hour moves fade LESS,
 same-clock half-hours reverse by 1 bp (opposite of Heston), no Monday TWAP footprint. Two positive but underpowered drifts: CME break hour +4.6 bp (decays after 2021) and Friday 16–20 NY +21 bp
 (MDE 38) -> belongs to FF1 (friday_follow). Closed OPEN for g only; the kill-zone story itself is dead.

## P3 naked / composite POCs (think-through 11:25 UTC, before any run)
Sources tg:29, 38, 44–47 (Mar 12 2021: a single-print window failed to fill "because it's harder to break down, sp was left by stops triggering on composite poc"; "slid thru huge volume area ... automatic
reaction and mechanical longs after price hit the POC of this consolidation area"; "all profile levels very reactive"). Already known: yesterday's POC reacts like a fake level (pass 2), naked POCs are NOT
destinations after imbalance days (P2c 48.5 vs 53%). What he does NOT say: the reaction should come from resting orders of the people who built the volume (they defend their average price), so it
should be strongest for OLD, FAT, untouched levels on higher timeframes (weekly / monthly), and at the FIRST touch only. So the fair test is first touch of naked weekly/monthly POCs (d) with a mirror
placebo, plus the daily ones (a, c) and the 20-day composite as a magnet vs plain mean reversion (b).
Fixed: a level is evaluated once, at the close of the first day after its period, if untouched that day (naked); forward window 5 d (daily), 10 d (weekly), 20 d (monthly). Touch prob vs mirror level
(same distance, other side). Reaction at the first touch: 60-min return one bar late signed away from the approach, and +-30 bp first passage; vs the mirror level's first touch and vs the daily open.
P3 done (is3_p3.py, P3__explore, P3_sidematched__explore): naked POCs are touched less than mirror levels (daily −2.7 pp, monthly −9); not magnets after 2–5 σ either. First touch of a daily naked POC bounces
 +15 bp (mirror matched on side and distance −1, p .09); the dose runs with distance travelled and AGAINST node fatness, so it is the generic bounce after a long move. Weekly/monthly VAH/VAL 'reactions'
 were an approach-side artifact (lesson: any level-touch reaction must be compared within the same approach side; touches from above and below have different drifts). Closed DEAD.

## O1 oscillators (think-through 11:30 UTC, before any run)
Sources tg:86, 91–92 (5-panel template: uptrend = buy oscillator dips that turn up, sell above +40; "if indicator reaches 100 it doesn't mean it has to reverse, it means stupidly bullish ... red flag it
won't reverse is multiple tools signalling down and price still rising ... 3–4 signals to reverse in close proximity -> it's full of shit and we keep tanking"), wa 18.10.36/37 ("Quick guide ... How TA
guys fucked up": RSI out of its mean = turbo bull; full-retard mode, standard behaviour not expected). Mechanism: an oscillator is a transform of past returns; pinned = strong recent trend; his claim is
time-series momentum dressed as RSI. What he does NOT say: whether RSI adds anything beyond the past return itself. So the baseline for every form is the same coin at the same trailing-14-bar return
decile without the RSI condition. Failed-signal count (c) is the only part that is not a plain return transform. e = filter: does the live ladder's dump-fade do worse when the coin's daily RSI is pinned
(he says 'do not fade' in that state)? Explore COINS10 1h/4h 2021–23 and bnall top-100 daily 2021–23.
O1 done (is3_o1.py, is3_o1_card.py): RSI is a transform of past returns and adds nothing stable to them (a, b). His 'reversal signal' (RSI back to 50) is followed by the trend resuming at 1h/4h/1d
 (d; long card p .18, not pre-registered); 3 failed sell signals at 1h precede a drop, not continuation (c). Filter e (ladder fills by daily RSI) passed explore (+243 vs +68) and FAILED confirmT (+183 vs
 +137, p .60): a 2021 bull-year artifact. Lesson: a filter on a book that already works must be compared within years before pre-registering (2021 carried the whole gap).

## O2 his own indicators (think-through 11:35 UTC, before any run)
Sources tg:90, 98–100 (Hull Suite = one HMA(55) vs its value 2 bars ago; VZO vs RSI: "RSI at an extreme while VZO barely moves = sham pump"; camarilla = his mentor's tool), Crayons V3.4 / FSVZO V2.8 guides
(climax, invalidation 'hit rate as impressive if not more', H/W failed extensions, VZO alerts and midline). Mechanism candidates: VZO is signed volume / volume = taker-flow proxy (flow persistence is real on
Binance); exhaustion / failed-extension bars = stop runs at extremes; the rest are price transforms (expect nothing beyond the past return). What he does NOT say: his tools are filters he reads together
(confluence, X1), and a label is only acted on at a location; so each form here is a single-tool screen, and failure means 'not alone', not 'useless in confluence'.
Fixed now: explore COINS10 1h/4h + bnall top-100 1d, 2021–23; baseline = same coin, same trailing-14-bar return decile (as O1); horizons 6/24 bars (1h), 6/18 (4h), 5/10 (1d). VZO = 100·EMA14(sign(dc)·v)/EMA14(v);
FSVZO proxy = WMA4 of VZO (causal), alerts |VZO| > 40/60/80 (dose; VZO is bounded at 100 so his 60/85/105 scale is mapped down). Leledc: count of close > close[4] (and <) > 6, then an opposite-colour
bar at the 30-bar extreme. Camarilla from the prior UTC day (H3/L3 fade, H4/L4 break) vs levels at 0.63x/1.37x the distance. Deferred: f (Crayons climax labels), g (1-min Fisher), h (regression channel).
O2 9/13 forms done (is3_o2.py, O2__explore; peak RSS 1.94 GB - at the limit, run alone): none of his indicators beats 'same coin, same past return'. Wrong-way signals: end of an abnormal-selling VZO alert
 is followed by more selling (flow persistence), invalidated exhaustion bars lose at 1h, daily bearish Leledc bars precede rises. Only Hull55 turns at 1h show +9..+20 bp gross (p .03-.11), absent at 4h/1d.
 Bug caught before recording: mixed-side forms with one-sided matched baselines (now asserted in the script). Left: f (Crayons climax labels), g (1-min Fisher), h (regression channel), j (H/W failed extension).
O2 j done (is3_o2.py j): an H (failed new high in an uptrend) is followed by less upside than ordinary uptrend bars (+28 bp at 6 h, +71 at 24 h on 4h, p .003) but not by a fall: shorts still lose.
 Feature idea for F2 (trim trend longs after an H), not a trade. O2 left: f, g, h.
O2 g done (is3_o2g.py): 1-min Fisher turns are worth 0–3 bp gross (MDE ~1 bp), −10..−16 net. O2 left: f (Crayons climax labels, vague), h (regression channel vs hand-drawn placebo).
O2 h done (regression channel = placebo channels), f skipped (no formula in the guide; d and k are its public analogues). O2 closed DEAD: ~70 cells, 3-4 at p < .05 as chance predicts, several wrong-way.

## N1 round numbers (think-through 11:46 UTC, before any run)
Source tg:119 (Flood's 'hundy roll' thread he reposted: buy at 97–98 expecting a run through 100 to 106; "human beings are dumb enough to shoot for round numbers"), wa 18.10.24(1) ("current action is mechanical
reaction to 40,000"). Mechanism: limit orders and stops cluster at round prices (documented in FX/equities: Osler); targets attract, then stops beyond them extend the move (overshoot). What he does NOT say:
'round' depends on the coin's own price scale -> use one-significant-digit levels (d x 10^k); the placebo must have the same geometry, so placebo = the level 37% of the way to the next round level.
Lesson from P3: compare touches within the same approach side. a: daily bnall half-0 coins 2021–23, close entering 2–3% below a level from below while close > close 20 d ago: +6% before -3%
(daily first passage, 30 d; random walk ~33%) real vs placebo. b: COINS10 1-min, first touch after >= 2% away, 60-min return one bar late away from the approach, side-matched real vs placebo.
c: first daily close 1–2% beyond a level after crossing: back to the level within 5 days, real vs placebo.
N1 done (is3_n1.py): round numbers behave like placebo levels: hundy roll 35 vs 32% (RW 33), overshoot-return 93 vs 92%, first-touch bounce weaker than placebo (−21 bp, p .06 = runs through). Closed DEAD.

## N2 spot vs perp delta (think-through 11:50 UTC, before any run)
Sources wa 18.11.00(2), 18.11.02(2): a rally led by spot buying (with perp delta negative = perps shorting into it) is the strong kind; perp-led rallies are leverage and fade. Mechanism: spot buyers are
unlevered and do not get liquidated; perp-led moves are paid back by funding and liquidations. Not on the server: spot taker flow. Data = Binance spot 1h klines (taker-buy quote volume) from
data.binance.vision/data/spot (same public archive host as the futures files; flagged in STATUS). Unit is3-n2 started 11:49 (30 top coins 2021-01..2025-12, 1 req/s). Forms once it lands:
a share of the 24-h up move's taker imbalance from spot vs perp -> next 24/72 h; b his exact case (spot-led rally with negative perp delta); c cross-sectional daily spot-minus-perp delta, and as a flow feature.

## N3 tape behaviour (think-through 11:53 UTC, before any run)
Sources tg:93, 163, 239, 289; wa 18.10.28(1) (change of character picture), 18.10.44(2), 18.10.54(3) ("in control: the one that absorbs"), 18.10.50(1) (last minutes painted), 18.11.01(1) (his AVWAP).
Mechanism worth a prior: absorption (f) = aggressive sellers met by a passive buyer; if price does not fall under heavy selling, the passive side is bigger -> up next. Known context: Binance taker flow
PERSISTS (flow book), and T5f found effort-without-result does not bounce at 1 min; f is the multi-day version (residual of price on delta). b/e are exhaustion stories (a persistent buyer tiring,
a record-volume reclaim of a broken low). What he does NOT say: absorption only means something when the delta is large relative to the coin's own normal, so the dose is the delta's z-score and
the price residual; and it should hold cross-sectionally (coin vs coin the same day), not just in time. This session: daily forms b, e, f on bnall half-0 top-100 coins 2021–23, baseline = same coin at the
same trailing-14-day return decile (O1 harness). Remaining forms (a, c, d, g–k) next session.
N3 b/e/f done (is3_n3d.py, is3_n3d_card.py): absorption passed explore (+146 bp vs matched over 5 d, dose monotone, 2 of 3 years) and failed both confirms (2024-25 -72, unseen coins +47 p .27).
 Second filter-like idea today that lived on 2021-22 only. Pattern worth keeping in mind: daily explore cards dominated by 2021 rarely survive; ask for every explore year to be positive vs matched before
 pre-registering a daily form (O1e and N3f both had one null/negative explore year). Remaining N3 forms: a, c, d, g, h, i, j, k.
N3 c/i/j done (is3_n3m.py): delta-flip change of character too rare (48 at 1h); HTF trend filter makes no significant difference to 1-h momentum (+5 bp, MDE 10), as he claims; painted last
 minutes are not faded (the push continues, same as at minutes 25-30). N3 left: a, d, g, h, k.
N3 k/g done (is3_n3kg.py): non-overlapping impulses carry a little at 1h (+29 bp vs matched, p .06) with an anti-dose in efficiency; his overlap exit adds nothing; the change-of-character bar does not
 reverse. N3 left for next session: a (successive swings), d (weekly/monthly AVWAP distance), h (his AVWAP anchors). Then N4, N5, the M-items (need M0c), F, X, L2 (due 12-05).
N3 a done (is3_n3a.py): shrinking swings mark a weaker trend (counter-trade +4 vs -10 bp after a strong swing, p .002) but never pay a counter-trade. Same shape as O2 j (failed new high): both are
 'trend is tiring' features for F2 (trim trend exposure), neither is a reversal signal. N3 left: d, h.
N3 d/h done (is3_n3dh.py): weekly/monthly AVWAP distance has no significant curve (regime shapes as he implies, n.s.); his 90-day-extreme AVWAPs react like random-anchor AVWAPs. N3 closed OPEN
 (absorption failed both confirms; shrinking swings and failed new highs are 'trend tiring' features for F2, unconfirmed).

## N4 lead-lag (think-through 11:56 UTC, before any run)
Sources wa 18.10.49, tg:114–116: illiquid coins move first (insiders / thin books show the move before BTC), and alts decoupling from BTC is a canary for a BTC move. Prior from the literature
(Lo–MacKinlay; crypto studies): large, liquid assets LEAD small ones (information arrives where liquidity is), so his claim runs against the prior; it could hold for idiosyncratic pumps but those
do not lead BTC. What he does NOT say: lead at which horizon; any lead must survive asynchronous trading (thin coins' stale prices make them look like they LAG). Fixed: 5-min bars, all coins with
1-min klines, static volume terciles (mean quote volume 2021–23, descriptive), explore 2021–23. a: cross-correlations thin->BTC vs BTC->thin at 5–60 min, plus a sign trade. b: daily alt-BTC
correlation drop (vs its 30-day mean) and thin-minus-BTC divergence -> next-day BTC |move| and direction. c: 1-min tail asymmetry (down vs up >= 5/8/12 sigma counts) per year.
N4 done (is3_n4.py): no lead-lag (thin coins do not lead BTC; nothing beyond a 1-bar bounce), correlation drops are no canary, thin-coin divergence points the wrong way (-22 bp, p .03).
 Dumps are sharper than pumps at >= 8 sigma (down/up 1.2-2.0, growing each year) — true, and already what the ladder trades. Closed DEAD for lead-lag.

## N5 empty moves / volume on rallies (think-through 11:58 UTC, before any run)
Sources wa 18.10.58, 18.11.00(1), 18.10.35(1) ("not much of a squeeze, too little volume, squeeze would be sharp volume candle"), tg:231, 286–287; R6 "a low on thin volume is not a bottom". Pass 2: empty
5-min moves (low volume) faded +66 bp in 2021–23 but +4 in 2024–26 (unstable). What he does NOT say: 'thin' should be measured by participation (trade count) not notional, because one whale fill
looks like volume; a drift on falling volume = no sellers (continuation) only if it is a drift (many small bars), not a jump. Fixed: COINS10 1h/4h (and 5-min for a), explore 2021–23, baseline = matched
(same coin, same move-size bin or same trailing-return decile). d (HL L2 thin-book) waits for L2 history (>= 2026-12-10).
N5 a/b/c done (is3_n5.py): empty-by-trade-count moves are not refilled; volume on rallies says nothing at 1h/4h; thin-volume lows ARE undercut more (84 vs 75%) but price is higher 24 bars later
 (+230 vs -3 bp at 4h): the undercut is a stop-run, not a continuation. Candidate idea (not a form yet): buy thin-volume 4h lows with a stop BELOW the likely undercut. N5 d waits for HL L2 history.
N5 e (added, tested once): thin-volume 4h lows passed explore even under the per-year rule (all 3 years positive) and failed both confirms (-24, -9.5 bp). Third 2021-heavy explore that died in confirm today:
 the per-year rule is necessary but not sufficient when one year carries most of the magnitude. Next session: N5 d waits (HL L2 >= 2026-12-10); M-items need M0c; then F0/F1/F2 (two 'trend tiring' features to test as filters), X1, L2 (due 12-05), N2 (spot data landing).
Units at session end (12:00 UTC): is3-m0 (M0c: BTC 2024-01..2026-10 done 1035/1035, ETH 103, SOL 0; ends ~12:24, restart with the M0 command, --start 2024-01-01 --end 2026-10-31; then rerun
 is3_m0b to extend mbars_bad_days.json), is3-n2 (spot 1h, 7/30 symbols so far; ends <= 12:33; restart: systemctl --user reset-failed is3-n2; systemd-run --user --unit is3-n2 -p Nice=19 -p MemoryMax=800M
 -p RuntimeMaxSec=2700 --working-directory=$HOME/kripto .venv/bin/python -m research.studies.is3_n2_download — resumable).

## M1 rotation momentum on range bars (think-through 13:00 UTC, before any run)
Sources tg:199–223 (range-500 footprint sequence on XBTUSD, 7 size groups; tg:203 "wait for it to rotate ... trapped tards puke and u ride the momentum"; tg:216 "price go up, ts green, ts
becomes bright red? its over", sometimes an 8 h bleed, sometimes quick fade), S1e/S2 picture notes (the boxed green bar is THIN and FAST). Mechanism: when every size group lifts offers at once the
buying is not one actor but a crowd, shorts are being forced out (trapped) and the move feeds on itself until a bar where every group sells. Prior: Binance taker flow persists (flow book), T5f found
effort-without-result does not bounce at 1 min, so continuation after one-voiced flow is plausible but tiny per range bar. What he does NOT say: he is not paying 13 bp on 10-bp bars: at 0.1% bars any
edge must beat costs over the whole ride, so the hold (green run -> first all-red) must be many bars; he exits into strength on the red bar = a passive exit is possible; the colour only means something
relative to price (green with price not rising = absorption, M3). Data: BTC ETH SOL micro bars 2021–23 (explore), groups = tsize author7, a bar is all-green when every non-empty group has delta > 0
and >= 4 groups are non-empty. Baseline for a = the same exit rule entered after the same number of consecutive UP bars that are NOT all-green (isolates the colour from the price run), m = (width, run, side).
Change my mind: all-green rides beat plain-up-run rides by > costs with a dose in run length, every explore year. Sub-1-s bars reported separately (M0 trap); entry one micro bar late as the delay stress.
M1 null check (13:25): colour labels shuffled within day, 2022, 0.43% bars. First baseline (up-run bars not green) FAILED the null (+12 bp): range bars mean-revert, so events must be up bars
 and the baseline must match the prior price-run length; then still +4 from day composition (green-heavy days are up days). Final baseline = same coin, same DAY, same side, same prior
 up-run length (L.matched m = day_side_pl): null +1.2 / -0.4 / +5 bp (r = 1/2/3). Lesson: on range bars a colour test needs within-day, same-price-path matching.
 Hand-check BTC 2022-03-10 05:52: ride exits at the next all-red bar -50 bp, correct; four 0.43% bars inside one millisecond at 05:54:03.586 (torn book).
M1 a/b/c/e done (is3_m1.py, is3_m1c.py; data/is3/m1_explore.txt, m1c_explore.txt): riding all-green runs earns ~0 (+1.9 bp vs within-day matched, MDE 1.8, anti-dose in run length), the
 first all-red bar at a 24h/7d high is no better a short than any bar at the high, his thin-fast boxed bar goes the WRONG way (-6 vs matched). The one strong-looking curve (top |delta share| decile
 reverses -22 bp/1h) is the torn-book trap: 94-100% sub-1-s bars, gone at 5-min late entry outside 2021/SOL. RAM: is3_m1 explore peaked 3.1 GB (over the 2 GB rule; ran in-session, finished in 2 min);
 is3_m1c keeps float32 features, 0.83 GB. Next M1 form: d (adaptive size groups) as a variant of a.
N2 think-through, part 2 (16:58 UTC, before any run). Source re-read and image opened (1 of 2 images; the other, 18.11.02(2), is the CT longs/shorts framework, not about delta): Dec 2021,
 "huge negative volume deltas in the parabolic leg during the main run to 50k, derivatives red as f ... it's just spot hedges. Seen many bears perish". Claim: in a rally, negative PERP taker delta is
 hedging by spot holders (or carry), not bearish conviction; bears who read it as bearish are the trapped side. What he does NOT say but must be doing: (1) judging delta relative to normal (perp
 taker ratio sits near 0.5, spot's has its own level), so each coin's spot and perp imbalance is z-scored vs its own trailing 30 days; (2) the hedge story needs SPOT buying at the same time (else
 negative perp delta in a rally is just short covering ending); (3) multi-day horizon (a "leg"), so hold 1 and 3 days, decision at the UTC day close, perp prices. Data: perp daily tbqv (bnall files,
 30 coins), spot daily = sum of spot 1h; days where spot and perp closes differ > 2% are dropped (LUNA after May 2022 etc.). Only daily resolution exists for perp taker flow on these coins.
 Samples: explore 2021-23 (30 coins), confirmT 2024-25; confirmC would need spot for coins 31-60, downloaded only after a prereg. Change my mind: spot-led rallies (D = zspot - zperp high)
 beat same-coin same-rally-size days by > costs over 3 d with a dose in D, every explore year.
N2 a/b done (is3_n2.py explore|checks): spot-led rallies earn exactly what same-size rallies earn (-17 bp vs matched at 3 d, curve flips by year); his exact case (rally + negative perp delta + spot
 buying, n=221) = matched (-1 bp), +98 vs negative-perp-without-spot (p .27, MDE 230): too few events. Null: raw sign-flip null is +57 bp for ANY long-only daily rule (simple-return convexity);
 run the null on event minus matched instead (clean here). Next: c (cross-sectional D rank; D as filter on flow).
N2 c done: XS spot-minus-perp rank -6 bp/1d (MDE 19); spot agreement adds +1 bp to perp flow momentum. Spot delta has no information beyond perp delta at daily resolution.
N2 d added (17:2x, before run): his "spot hedges" are cash-and-carry shorts, which only exist when funding/basis pays them. So the unstated condition is funding: rally + perp selling + rich funding
 (above the coin's own 30-day median) should continue; rally + perp selling + poor funding = real bears. Tested once, h1/h3, matched same coin same rally bin, and rich-vs-poor as a direct contrast.
N2 d done, N2 closed OPEN (17:35): carry condition (rich funding) + spot buying + perp selling in a rally +62 bp/1 d vs matched (all explore years +, p .22, n=179, MDE 132), 3 d flips; not pre-registered
 (fails "beats baseline", and a 2024-25 confirm of ~120 events could not see 60 bp). Path to reopen: spot for coins 31-100 (unseen = explore + confirm with 3x the events).

## M2 order velocity x10 (think-through, before any run)
Sources opened (3 images): wa 18.10.42 and 18.10.41(2) (BTC Nov 2020, ~16-point = 0.1% range footprint, 'Trades count' row: 826 -> 80 on consecutive up rotations at the top next to pdVAH,
 then a 40-point pullback and a range; 701 vs 100-250 neighbours on the capitulation bar at the low, then a 250-point rally), 18.10.42(2) (Discord 11/13/2020: "relative changes in trade count by 10
 times for rotation = change in order velocity = change in character ... if not reversal it signals consolidation start at least"). 18.10.29(1) (cat meme, "just needs order velocity") by description only.
Mechanism: trades per fixed-distance bar = aggressive orders needed to move price one rotation. A 10x jump = a crowd hitting into liquidity (capitulation / chase: effort); a 10x drop = the same
 distance covered by a handful of orders (vacuum, nobody left on the other side) or the crowd vanished. Either way the regime of the last bars ended: he predicts reversal OR lower volatility.
What he does NOT say but must be doing: (1) he only looks at it at a reference (pdVAH, day extreme, after a long run): b tests that; (2) the count is relative to the bar's own neighbours, so
 the dose is the log ratio, both directions; (3) on 2021+ Binance, sub-1-s torn-book bars give fake count drops (one sweep = few aggTrades over 0.1%), so report >= 1-s bars separately and enter
 one bar / 5 min late; (4) he would fade with a limit order, not chase: test the reversal outcome AND the consolidation outcome (next-hour range vs matched), the latter as a feature for F-items.
Fixed: BTC ETH SOL micro bars 2021-23 (explore), widths 0.1% (= micro bars, his size), 0.2%, 0.43%; n = aggTrades count (taker orders, closer to 'orders' than raw fills). Event bar = the one AFTER
 the ratio jump/drop is known (decision at its close). Outcomes: 'reversal' = return against the event bar's direction over 15 min / 1 h / 4 h; 'calm' = next-1h high/low range / previous-1h range.
Baseline = M1 harness: same coin, same UTC day, same bar side, same prior same-direction run length (m = day_side_pl), non-event bars. Null = trade counts shuffled within each day.
Change my mind: |log ratio| >= log 10 bars reverse by > 13 bp vs matched at 1 h with a dose in the ratio (5/10/20x), on >= 1-s bars, every explore year.
M2 a/c/d done (is3_m2.py; data/is3/m2_explore.txt, m2_null.txt): 5-20x count changes are the NORM at 0.1% bars on 2021+ Binance (63% of SOL 2021 bars); no reversal vs within-day matched from
 5 min late at any width or dose; drops look like +10-15 bp reversals from the close but are 82-100% sub-1-s torn-book bars. Next-hour range 2-5% lower after events (null 0): real, tiny (F-feature).
M2 b explore: at a 24 h extreme, >=1-s 0.43% bars, LONG side only (down burst at the low = his 701 example): +50 bp vs matched (p .001, n=600, 2021/22/23 +82/+19/+63, BTC/ETH/SOL +17/+15/+85,
 dose 27/50/42); raw +96, +16 at crash costs; the same on sub-1-s bars -6; short side (burst at the high) -14. ~36 cells searched; overlaps L1. Pre-registered M2b_long10_w43 (+_raw); confirmT
 2024-25 after M0c SOL lands. pdVAH/VAL proximity: nothing (n.s., mixed signs).
M2 e/f think-through (17:0x, before run). e source opened (wa 18.10.41, Dec 2021 tweets): "orders pile in as lag increases in the trade engine; as long as it's clogged assume the same direction; when
 it unclogs ..." (he leaves the punchline open: the push is over). Proxy without latency data: trades/min vs the coin's trailing-24h median (x). Clogged = x >= K and above the previous minute; unclogged
 = a burst (max x of the last 15 min >= K) now below half its peak. Side = direction of the last 15 min. f: his tape table "market orders smaller and less frequent as price moves -> exhaustion".
 Both on COINS10 1-min klines 2021-23, enter at the close of the next minute (1 min late), 15/60/240 min; baseline = same coin, same year, same move-size decile (|15 min| or |60 min| return / sigma).
 What he does not say: the engine-lag edge was an FTX/BitMEX phenomenon (overload = mark price stale); on Binance 2021+ the matching engine rarely clogs, so I expect at most the generic
 flow-continuation inside bursts, and the dose must be in x.
M2 e/f done (is3_m2m.py; data/is3/m2m_explore.txt): engine-lag proxy backwards (clogged bursts reverse -5 bp/60 min, 2021 only; unclogging nothing, MDE 3); exhaustion row backwards and tiny
 (falling count+size +1 bp vs matched, rising count -5). Binance minute data has no 'clog' to read; the FTX-era mechanism is not in this venue's data. Only M2b_long10_w43 remains (confirmT pending SOL).

## M3 mousetrap / absorption / trapped cohorts (think-through 17:05 UTC, before any run)
Sources re-read (records, video descriptions + transcripts as stored; videos not re-watched this session): tg:168 (tape table: absorption = frequent large market orders failing to overwhelm limits),
 tg:169-171 (three ES footprint 'Mousetrap' videos: price bases on a level, a bar undercuts it with very heavy volume and small-trade selling, cannot progress, closes back up; enter "as soon as
 buyers take over right at that spot"; trapped shorts' stops print 1600/1000/683/1013 lots), tg:206 ("simpler version of mousetrap = basics of momentum trading").
Mechanism: stops and breakout sellers cluster just under an obvious level; a large passive buyer absorbs them; once sellers are exhausted the trapped shorts' stops fuel a fast rally.
 Prior evidence in this programme: N5 (thin-volume lows ARE undercut, the undercut is a stop-run, price higher later; failed confirms), N3f absorption (daily, failed confirms), M2b (a >= 10x
 trade-count burst on a slow down bar at the 24 h low rebounds +50 bp vs matched in explore; confirm pending) = the closest thing yet to his mousetrap.
What he does NOT say: (1) the level must be one that many see (prior-day low, weekly low, a multi-touch base), not any low; (2) entry is AFTER the failed test, on the first bar with positive
 delta near the level (a confirmation entry, not a resting bid), stop below the trap bar's low (risk known, small); (3) the second test's volume relative to the first is the dose (e).
Plan: e first (his narrated version, dose = 2nd/1st test volume), then a (level type + small-sell/large-buy split), b (absorption bar on range bars), c, d. Baseline = within-day matched
 (M1/M2 harness) and undercuts of the same level WITHOUT the volume burst. >= 1-s bars only; entry 1 bar / 5 min late.
M3 e done (is3_m3.py explore): prev-day-low mousetrap with a volume surge on the second test = placebo near-level entries (-13 bp/240 min, MDE 43), anti-dose. M3 b done (is3_m3.py b): absorption bars
 (takers against the bar) follow-through = matched (MDE 11); the one +71 bp tail cell is crash-day/thin-SOL wicks (188/597 on 2021-05-19). Next M3: a (level types + size split), c, d.
M2 b confirmT (17:1x): +65 bp vs matched (p .047, n=202, both years, every coin +) but ex-top-3 +12 < taker -> fails; 85% of the sum from 2025-10-10, 2025-02-03, 2024-04-13. It is the crash-day
 liquidation fade (L1/E1). M2 closed OPEN. Bad-day list extended to 2026-10 by rerunning is3_m0b (13 new BTC, 13 ETH, 4 SOL days; SOL 2026 still building). Lesson: on intraday long-the-dump forms,
 print the top-3-day share in explore too (explore had ex-top3 +31 of +50; confirm +12 of +65): crash days dominate every capitulation test.
M3 c/d done, M3 closed DEAD (17:1x): trapped small sellers no dose (MDE 51), large sellers below the level were right; volume at the bar's extreme = slight continuation (MDE 11). Pattern across
 N5, M1, M2, M3: on Binance 2021+ every 'trap / exhaustion / capitulation' footprint read either equals its baseline or reduces to the crash-day liquidation fade. Remaining M-items (M4-M7) should
 be judged with that prior: test the crash-day share FIRST (top-3-day share and the result with 2021-05-19, 2022-05/06, 2022-11, 2024-04-13, 2024-08-05, 2025-02-03, 2025-10-10 removed).

## F0 filter harness (17:2x)
Built research/studies/is3_filter.py + tests/test_is3_filter.py (4 known-answer tests pass). Usage: w, panel, slip = F.book(strategy, dataset, params); F.judge(name, w, panel, slip, mask, sample, side=None|+1|-1).
 One judge = 201 backtests (~4.5 min, 0.56 GB on bnall 1d flow): run F1/F2 judges in a unit if more than two. Real-book check: a random 80% mask cut flow's mdd -23.5% -> -16.4% at the 87th percentile
 of random masks (not a pass): every 'it cut the drawdown' claim must be read against that. Random masks' median dSR -0.24: cutting names costs Sharpe, so the bar is relative, not 0.

## F1 filters for the Binance books (think-through 17:2x, before any run)
Books: flow (lookback 3, cap .05) and xsmom (lookback 28, daily, cap .05) on bnall 1d (clean, survivorship-free), explore <= 2023; harness F0 (200 same-share same-persistence random masks).
b (L5 / liquidation-fade lesson): after a cascade day the market bounces (liquidation fade, E1/L1, M2b confirm: 85% of a capitulation edge sat on crash days), so a long/short book's SHORTS
 are what gets squeezed. Cascade day (fixed now): cross-sectional median daily return of the coins with a price that day <= -7%; block shorts for the next 2 days (dose: -5/-10%, 1/3 days).
 The harness zeroes the blocked shorts (exits them), stronger than 'no new shorts': stated.
c (R8 "a volume spike into highs = ran into sellers"): block longs in a coin whose close is its 20-day high on volume >= 3x its 20-day median (dose 2x/5x).
What he does not say: both are about WHO is trapped (late shorts after a flush, breakout chasers at a high); the filters only help if the book actually holds those positions on those days, so
 report how much weight the mask touches. Pass = dSR > 0 at >= 95th percentile of random masks, and the same sign in each explore year.
M0 closed (17:2x): c done, all three coins 2130 days to 2026-10-31; bad days now BTC 18 / ETH 20 / SOL 32, most new ones 2026-05-09..06-08 (archive volume mismatch) -> the vault loses about a month.
F1 b/c/d done (is3_f1.py; data/is3/f1_explore.txt, f1d_explore.txt): c backwards (blocking longs at volume-spike 20-day highs costs 0.5-0.7 SR, 0th pct: breakouts on volume are the best longs);
 d nothing (RSI-pin filters touch < 2% of weight, main variants fail); b's pre-set 2-day block fails but a 1-day block wins in both books -> g: thresholds -5/-7/-10% all + in flow, -7% every
 year + in both books (flow +0.86/+0.78/+0.34, xsmom +0.46/+0.49/+0.46; xsmom 99.5th pct of 200, p .009). Pre-registered F1g_{flow,xsmom}_casc7_1d; confirmT 2024-25 running (is3-f1c).
 F.judge now refuses confirm samples without a committed prereg (it had no such guard; test added).
F1 g confirmT (17:5x): FAILED both books (flow dSR -0.25, xsmom -0.32, every 2024-25 year negative). Next-day bounce after -7% cascade days: 2020-23 mean +61..+291 bp, 2024 -28, 2025 -150 (43% up).
 Third 2021-23 'bounce after a flush' result that dies in 2024-25 (O1 ladder-by-RSI, N5 thin lows, now F1g); the intraday version (M2b, 60 min) replicated in direction but only on 3 crash days.
 Honesty note: my diagnosis table printed 2026 too (7 cascade days, next day +228 bp); seen, not used, F1g is failed by its pre-registered confirm. F1 left: a (tsize breadth in flow), e (POC), f (round/poor low).
F1 a done (17:58): tsize breadth on BTC/ETH/SOL inside flow = random masks (dSR -0.05, 58th pct). F1 left: e (prior POC / value area) and f (poor lows) need intraday profiles for the
 whole flow/xsmom universe -> build from bn100 1h (hourly profile per coin-day; RAM: probe first) next session.
F1 e/f think-through (18:5x UTC, before any run). Sources: P5 (pass2 plan: "do the slow books' entries do better at a prior POC / inside vs outside value?"), R26 tg:119 (Flood's
 "hundy roll", seen via its stored description, image not re-opened: price trending into a round number is pulled through it and overshoots ~6%), P2g poor lows (unfinished extremes).
Mechanism: (e) Dalton: a close outside yesterday's value = initiative activity, inside = balance; a momentum book should earn more when it sides with initiative and less in balance.
 (f) round numbers attract resting orders/stops; R26 says momentum carries THROUGH, so the book's shorts just below a round level are the trapped side; poor (single-print-free)
 extremes are 'unfinished', so a long whose prior-day low is poor should face a retest.
What he does not say: the location only matters for NEW entries near the level and when the level is fresh (one day old); the harness masks positions per day (exits them), stated.
Build: per-coin day profiles from bn100 1h (klines_1h_all, 698 coins, per-coin reads, no wide panel): 30 log bins over the day's range, hour qv spread uniformly over the bins
 it covers; TPO = hours touching a bin; POC, VA(frac). Day d's profile ends at day d's close = the bar the book trades at: causal. Coins without hourly data: unfiltered (report coverage).
Forms: e1 block positions against location (long & close<VAL, short & close>VAH), e2 block positions while close inside VA, e3 (Dalton's responsive reading, the opposite) block
 longs above VAH / shorts below VAL; dose VA 50/70/85%. f1 R26: block shorts within 1/2/3% below the next round level (1,2,5 x 10^k); f2 block longs whose prior-day low is poor
 (bottom bin touched by >= 2 hours) and shorts whose high is poor. Pass = F0 rule (dSR > 0, >= 95th pct of random masks) + every explore year + in both books (flow, xsmom).
Prior: P1-P3 found profile levels = placebo levels on COINS10 minute data, so I expect nothing; the filter question is still separate (does location change the BOOK's P&L).

## M4 capitulation with adaptive buckets (think-through 19:0x UTC, before any run)
Sources re-read (tg:274-279, 283-284 as stored text/vision descriptions, not re-opened; wa 18.10.55-57 have no stored text, their content is known from S2 b3 which opened them):
 TSize = 7 size groups, each day's delta per group; "it fixes on close ... trend trading systems is close only"; "each size has its own function ... sometimes it's just stops"; tg:279 participation
 grew then got "kicked off by size players". His capitulation days = every bucket deeply negative (-3..-21% of its volume) on a day that fell hard, then bottom (S2 b3: retest within 2 d, then rally).
Prior: T2b (all-negative = 54% of >= -3% days, nothing), pass 2 (abnormal one-voiced selling on big down days CONTINUES -235 bp/3 d vs +26), Bybit literal rule +77 bp n.s. So the
 sign rule is dead on Binance; the open question is the MAGNITUDE with buckets that ADAPT to the coin's own trade-size distribution (tg:205 'days back for AI levels = 1').
What he does not say: (1) the buckets are relative (his ladder moved 31k->12k between 2021 and 2022), so a fixed ladder puts most of 2024 BTC flow in one bucket; (2) the signal is
 'even the big size sold', i.e. the LARGE groups' negative share is the capitulation, small groups selling is just retail; (3) he enters on a later confirmation (2-5 d window), not the close.
Build (a): 12 fixed notional bins -> 7 adaptive groups = cut points at the previous day's cumulative-volume septiles (coarse: 12 bins, say so); variant: previous 30 days. Dose = min group
 delta share and the two largest groups' delta share (continuous, quintiles among >= -3% down days). Long at the day close, 1/3/5 d simple returns; baseline = same coin, same day-return
 decile down days. BTC/ETH/SOL 2021-23 only (tsize coverage). Change my mind: the most negative quintile beats matched by > 100 bp at 3 d, rising with the dose, every year.
 Expected from pass 2: the opposite sign (continuation).
M4 a/e done (is3_m4.py; data/is3/m4a_explore.txt): adaptive 7 groups from 12 bins (prev-day / 30-d septiles). Most negative quintile of min group delta share +130 bp vs matched (p .34, MDE 314),
 no dose (least-selling quintile best), 2022 negative; his literal picture (all buckets -3..-21%, day <= -7%) -151 vs matched. Null +64 bp on all surrogate down days = simple-return convexity (baseline handles it).
 Next M4: b (4-h / session bars), c (R2 largest one-sided delta of a trend's life on a pullback), d (one-voiced buying breadth), f (pitstop in a strong move).
M4 b done: 4-h bars, flat quintile curves, Q1 -48 bp vs matched (MDE 133). Shorter bars do not help.
M4 c done (is3_m4c.py, bnall half 0, 12 cells): most one-sided selling day of an uptrend's life on a pullback = matched pullbacks or worse, anti-dose in N. Same sign as pass 2 (one-voiced selling continues).
M4 d done: breadth of one-voiced buying (bnall) = matched market days (+5..+53 bp n.s., not monotone).
M4 f think-through (19:0x): tg:206, 216-222 (stored descriptions; BTC range bars Apr 5-6 2021): strong rally, a bright-red (all buckets selling) bar at the high = "demand momentum no mo, pitstop";
 8 h of red-ish rotation that holds above wVAL; first bar whose buckets turn green -> breakout to a new high. Not said: the rotation must HOLD (no new low below the move's midpoint), the entry is
 the first all-green bar (a confirmation, taker entry), the stop is the rotation low. Build on 1-h bars (12 x 5-min tsize, adaptive groups from the previous day; his were ~300-pt range bars: coarser,
 say so), BTC/ETH/SOL 2021-23. Strong = 24-h return >= z sd (z 1.5/2/3); pitstop = all-negative bar making a 24-h high; entry = first all-positive bar within 12 h with the low since the
 pitstop above the 24-h move's midpoint; forward 4/12/24 h. Baselines: (1) same sequence outside strong moves (z < 1), (2) all-positive bars in strong moves without the pitstop sequence, same coin, z decile.
M4 f/g done (is3_m4f.py 1-h, is3_m4g.py range bars): pitstop -> first green bar = worse than any green bar in the same strong move (4 h -20/-38/-45 bp at >= 3/5/8% moves, MDE 45-98), null -8+-10.
M4 CLOSED OPEN (MDE rule missed narrowly, every form <= baseline, strongest cells opposite sign). Lesson: across M1-M4, N5 and pass 2, Binance size-bucket footprints consistently read as continuation.
F1 h done (is3_f1loc.py h): value-location reversal = plain 1-day return reversal (below VAL +4 bp vs return-decile matched, MDE 90). Explains e1's cost (mechanical, not value).

## M5 range -> impulse -> range (think-through 19:0x UTC, before any run)
Sources re-read (tg:226-234 stored text + vision descriptions, images not re-opened): ETH 1m Apr 2021, range high 2073.9 broken, run to 2082.7, pullback to the old high, bounce "at least one candle";
 "bid at previous high, ask at average size of that timeframe's candle ... capture spread almost every time"; "1 life, 1 trade"; "works across all rotations, especially range-based ones (tr), from
 profile levels"; "unless abnormal pressure"; tg:228 the second test wicked THROUGH the level (stop run) before bouncing.
Mechanism: breakout buyers and stopped shorts leave resting interest at the old range edge; the first retest meets it; the maker earns the bounce + 2 maker fills instead of paying spread.
What he does NOT say: (1) queue: his bid sits from the breakout on, so he is early in the queue; a fill on a mere touch is plausible only if volume at the level exceeds the queue ahead of him;
 (2) when the level breaks (tg:228) he holds or stops: unstated -> stop one bar width under, taker; (3) "one attempt" = first touch only; (4) he skips 'abnormal pressure' (crash days).
Prior: range_retest DEAD on 1-min klines (trade-through fills lose; touch followed by +-1 bp; profile levels = placebo). New here: range bars (his bar type), a queue-volume fill ladder, placebo levels.
Build (a): micro bars BTC/ETH/SOL 2021-23 -> range bars w = 0.1 / 0.2%. Range = 10 bars inside 3w; breakout close > range high; bid placed when price first reaches range high + 3w (impulse
 confirmed), lives 2 h, first touch only. Fill ladder: touch / touch + Q notional traded at or below the level (Q = $50k, $250k; pro-rata of each micro bar under the level) / trade-through 1 bp.
 Exit: maker ask at +1w (one bar), stop at -2w taker, timeout 60 min taker. Fees maker 2 bp, taker 5 bp + 1 bp. Mirror for breakdowns. Placebo levels at 0.63x and 1.37x the distance (same
 placement time, same fill/exit rules). Change my mind: real - placebo > 0 under the queue fill (Q = $50k) after fees, every year, both sides.
M5 a run note (22:4x): first unit died at once (EMFILE: mbars.load kept ~1000 lazy NpzFiles open under the unit's fd limit), fixed in kripto/mbars.py (eager read). Range-bar
 widths in the code are 0.2% / 0.43%, not the planned 0.1/0.2%: micro bars step 10 bp, so a 0.1% range bar would be ~1 micro bar (stated deviation, decided before results).
M5 e plan (before any run): target A = lowest low between the breakout close and placement (the post-breakout consolidation, always above B by construction), order rests 6 h,
 position up to 6 h, stop -2w; same fill ladder and placebo levels (placebo target keeps A's distance above its own level). Require A - B >= 1w so the trade can pay 2 maker fees.
M5 b/d plan (before runs): b = level is the 10-bar range's approx. value-area high (top-volume 5-bp bins to 70%) or its POC instead of the range high; placebo at 0.63x/1.37x of the
 placement-to-level distance; skipped when the level is < 2w below placement. d = the same order on thin coins' 1-min klines (h/l/qv stand in for micro bars; fill minute cannot also exit),
 thin = explore median daily quote volume $0.5-50M (44 coins, data/is3/m5d_coins.csv, chosen before any run), range bars 0.5% / 1% so +1w >> 4 bp maker round trip.
M5 c plan (before run): his literal target = the average 1-min candle (mean ln(h/l) of the 1440 finished klines before placement), first touch only, same queue ladder / stop / 60 min;
 c = maker exit (1 bp trade-through, 2x2 bp), ctk = taker exit on the first touch (2+6 bp). OOM fix: one year at a time (SOL 2021 alone = 1.3 GB RSS) -> micro-bar forms run serially.
M5 d done (23:2x): thin coins = placebo levels at every fill rung (MDE 2-9 bp); the more volume trades through our level before we count a fill, the worse (q250k -40 bp gross,
 same for placebos): queue-position fills on thin coins are pure adverse selection. Touch fills ~0 gross. No level effect to sell, before or after costs.
M5 a done (23:2x): BTC/ETH/SOL range bars 0.2/0.43%: real old range high = placebo levels (diff -1.5..+0.6 bp, MDE 1-3), touch ~0 gross, queue fills worse with Q. Same as d, same as 11-11 range_retest.
M5 a dose by wait (placement -> fill, 5/15/40/80/120 min): real = placebo in every bucket (his >40-min retest is not special). Added f (before run): impulse taker-delta share
 (side-signed, breakout bar -> placement; always > 0, median .25) as the 'abnormal pressure' dose; real - placebo by quintile; pass needs a monotone dose and top quintile > costs.
M5 e done (23:3x): his A-target, resting 6 h: 0.2% = placebo (-3.7 vs -3.1); 0.43% n138 +7.6 vs -3.0 (p .07, MDE 15) with placebos straddling it and queue fills negative -> no confirm.
M5 c done (00:0x): mean-1-min-candle target, maker vs taker exit: real = placebo; taker exit +0.5 bp gross, -2.5 bp net vs maker; all rungs net negative. b (VAH) = placebo too (POC pending).
M5 b done (00:1x): VAH = placebo, POC slightly worse than placebo; all net negative.
M5 f done: impulse-delta dose flat at 0.2%; strongest quintile -6 bp vs placebo at 0.43% (his skip rule is real as an avoid). M5 CLOSED DEAD (6 forms, MDE 1-9 bp, every level = placebo,
 queue fills adversely selected). Sceptic check: tested on his bar type, with his two targets and a queue model, on liquid and thin coins: the idea, not just my translation. Next: M6.

## M6 trend systems on move bars (think-through 00:5x UTC 11-25, before any run)
Sources re-read (tg:103-107 text + stored vision descriptions of the two menu screenshots, images not re-opened; tg:195 is a forwarded quote, no rule): range / rangeUS (TR = trend-reverse)
 / P&F / volume / delta bars are "the real noise suppression ... real edge", "time is noise for me ... I care about levels, price points". Menu: TR 44-26 ... 700-420 (reverse ~0.6x trend).
Mechanism claimed: sampling in price instead of time removes quiet-time noise, so a trend rule sees cleaner swings. Sceptic: a deterministic resampling cannot create drift; any gain must come from
 (1) volatility-adaptive lookback (a range-bar lookback spans long time when quiet, short when busy) or (2) intrabar reaction (signals fire the moment a distance is covered, not at an hour mark).
What he does NOT say: he never trades a mechanical trend system on these bars; they are his CHART for levels / footprints, entries are discretionary at levels (M5 = placebo). A TR bar
 "follow until the reversal bar" is a stop-and-reverse with a fixed retrace = zigzag / Kagi; on a random walk it earns -costs. Turnover: small bars flip often, taker 6 bp/side kills it, so widths >= 0.5%.
Build (a): BTC/ETH/SOL micro bars 2021-23 -> range bars w 0.5/1/2%; tsmom sign(c_t/c_{t-N}-1), N 5/10/20; P&L on the micro-bar grid (position from the next micro bar), 6 bp per side.
 Baseline: hourly-bar tsmom with lookback L chosen ONLY to match the range version's flips per year (same coin). Compare daily Sharpe (gross, net) and the day-block bootstrap of the daily
 difference; trade card (per-trade simple gross) vs time-bar trades. Null: sign-flipped micro bars (gross must be ~0). (b): ATAS-like TR bars, trend X 0.5/1/2/4%, reverse R = 0.6X, always in
 the last bar's direction; variant: plain zigzag (retrace R from the running extreme). Change my mind: move-bar net Sharpe > matched time-bar net Sharpe in every explore year for most cells.
Prior: trend on liquid perps is crowded (CLAUDE.md); bar type rarely matters in the literature (Lopez de Prado's bars help statistics, not drift). Expect range = time within noise.
M6 run note (01:1x): first m6a explore run filled at the deciding trade itself; 2021-02-22 14:17 BTC printed +-2 % ms ping-pong trades and the rule "flipped" 2,070 times that day
 (cards m6a_* of 01:0x are that bug; rerun overwrites them). Fix decided before any result was read as evidence: every fill (move AND time bars) at the price as of decision + 1 s, stress 5 s.

## M7 delta at price and exact volume profiles (think-through 01:1x UTC 11-25, before any run)
Sources re-read (tg:59-61 text + stored vision of the Exocharts TPO/delta screenshot, image not re-opened; R10, R14-R16 rows): per-price delta column beside each session profile (-37M at the prior
 POC, -14M at the London POC ...); "we don't look at every number, only anomalies that stand out". So: the outlier delta-at-price cell, and WHERE it sits (extreme / POC), is his read.
Mechanism: a big negative delta at a price that then holds = passive buyers absorbed aggressive sellers there (support); the same at a price that breaks = sellers won. He reads it with location.
What he does NOT say: (1) the sign of the follow-through (absorption vs initiative) depends on whether the price later held, which is known only after; the tradable part is the location
 at the close (an outlier sell cell at the day's low that the close is well above = absorbed); (2) "anomaly" is relative to the day's own cells, so scale by day volume; (3) next session, not
 next minute: he trades the reaction when price returns to that cell.
Prior: P1-P3 (1-min kline profiles) = placebo levels; M3 absorption = matched; Binance footprints read as continuation (M1, M4). New here: exact 10-bp profiles from aggTrades (micro bars).
Build (a): BTC/ETH/SOL 2021-23 daily profiles from micro bars (10-bp bins, mbars.vap). Features: the bin with the most negative and most positive delta, its |delta| / day volume (dose), its
 location in the day's range (bottom / middle / top third) and whether it is the POC bin. Outcome: next-day simple return (close->close, and the first touch of that bin within 3 d: bounce
 60 min). Baseline: matched days, same coin, same day-return decile and same close-location tercile. (b): P3's best form (first touch of a naked daily POC, +15 bp/60 min vs mirror, p .09)
 with the exact POC, mirror placebo, approach side matched. Change my mind: a cell with |delta| share in the top quintile and a monotone dose beating matched by > MDE in every year.
M7 a done (is3_m7.py, research/is3/m7a_explore.txt): outlier delta-at-price cell: next day = matched (+7 bp, MDE 62), no dose in a 30-cell grid; first retest of the cell = a low-delta
 placebo bin on the same side (+8.4 vs +8.5 bp/60 min, MDE 7), the largest cells worse (anti-dose). The generic +8 bp is the dip-touch long drift of 2021-23 (long side +16, short +1).
M7 b done (is3_m7.py b, m7b_explore.txt): exact POC first touch beats its mirror by ~+10 bp/60 min (long +7.9 p .19, short +12 p .023), as P3 found with kline profiles; below a taker round trip.
 Two independent profile builds now agree on a small real POC touch effect: a FEATURE-sized timing input at most (entry location for a book already trading that direction).
M7 c plan (before run): at the exact-POC first touch, the next 5 min: taker delta against the trade (sellers into a long) as a share of that window's volume, and 'held' = price never
 > 1 bin through the POC. Entry at touch + 5 min + 1 s, 60 min. Absorption = top-tercile opposing delta AND held; compare with held + low delta, and with mirrors under the same condition.
M7 c done (m7c_explore.txt): absorption at the POC touch (held 5 min vs top-tercile opposing delta) +0.9 bp/60 min = mirrors (+5.6) = low-delta touches; the b bounce is over within 5 min.
M7 d done: stacked imbalance zones = neutral zones (X7.5 +17 bp n 61, MDE 37, 2021 negative: no prereg). M7 CLOSED DEAD. Sceptic: his rows are ticks, mine 10 bp; the POC result agrees across two builds, so the profile is not the bottleneck.

## X1 confluence (think-through 01:2x UTC 11-25, before any run)
Sources re-read (tg:59-61, tg:168 text; wa 18.10.42 (1)/(2)/plain as OCR + stored vision, images not re-opened): "climax points when we just sweep it on low liquidity ... doesn't really work as
 reversals alone, need bit more stuff as confluences"; tg:168 conviction / momentum / absorption / exhaustion vocabulary; "anomalies that stand out".
Mechanism: a climax sweep is forced flow (stops, liquidations) into a thin book; it reverses more when it runs into resting interest at a level many watch (prior-day / weekly low),
 because the sweep there also triggers the stops parked under that level and then finds the passive bids that defend it.
What he does NOT say: (1) which way the level works: a sweep THROUGH yesterday's low (stops taken, then reclaim) vs a bid that fills just ABOVE it; (2) the confluence is a filter on an
 entry he already has, so the right test conditions the CONFIRMED ladder (T1k30) fills on location, not a new trigger; (3) distance matters only within ~a day's range.
Build (a): T1k30 one-bar-late fills (data/is3/e2_k-30.parquet, causal top-20 universe), explore 2021-23; fill price = close two minutes back x (1 - depth). Location: log(p / prior UTC
 day's low) and log(p / prior 7 days' low), in units of the coin's 24-h sigma-based depth too. Outcome h60 (and h240). Bins: through the level by > 2%, 0-2% through, 0-2% above, > 2% above.
 Baseline: the other fills matched on depth quintile (is3_lib.matched). Change my mind: fills through or at the level beat the rest by > MDE with a monotone dose, every year.
Prior: P-series levels = placebo; T1 is driven by the depth / violence of the move, not by location. Expect nothing, but the filter use is untested.
X1 a done (is3_x1a.py, x1a_explore.txt): ladder fills at/through prior-day or weekly lows = depth-matched other fills (+38 p .47 / -9); the distance curve is the depth curve. 91% of fills are fresh lows of the day anyway.
X1 b done (is3_x1b.py): selling-climax hours at the prior exact POC = the same hours away from levels (-11 bp/4 h, -3/24 h), mirrors similar.
X1 c done (is3_x1c.py): single-print fill + absorption -0.3 bp/60 min vs mirrors +20 / no-absorption +18 (n.s.): wrong way if anything.
X1 d done (is3_x1d.py): Sunday move away from the collar on falling volume CONTINUES (toward-collar -130 bp vs placebo +10, p .21, MDE 200, every year -, median +6). Lead for N5 f/e (due 12-10), not a prereg.
X1 e done (is3_x1e.py): pinned RSI + fat-node cross = 22 events (2021 alt rallies); all pinned-up days already +552 bp/3 d, so the card's 'pass' (baseline n 1) is void; node adds n.s. on top of the pin.
M8 closed UNTESTABLE (01:2x): no M1-M6 survivor (M2b failed confirmT); six unseen coins not downloaded, sample kept for a future survivor.
X1 f done (is3_x1f.py, x1f_explore.txt): velocity climax at a round number = placebo grid = no level (deduped, 5-min-late entry, MDE 13). CAVEAT for M2 (closed OPEN, confirm failed anyway):
 its g15/g60/g240 start at the range bar's exact closing print and its events cluster in ms whipsaw (123 in one second on 2022-01-05 19:45:21); raw medians of +30-160 bp/h by year were that
 artifact. late60 + 1 per coin per 30 min gives ~0. X1 CLOSED DEAD. Sceptic: each confluence was built from his own words and the confirmed ladder where possible; the idea, not a translation.

## F2 filters for tsmom / blend / listing shorts / funding pair (think-through 04:5x UTC 11-25, before any run)
Sources: same rules as F1 (L5 cascade delay, R8 tg:286 "demand up, volume down, price keeps shooting up" / volume spike into highs = sellers, P5 value location, E2 clock tilt, C1 dates).
Books (bnall 1d, clean, explore <= 2023, F0 harness, 200/100 same-share same-persistence random masks): tsmom@bn (lookbacks 14/28/56, top 12, tv .3), blend@bn (BLEND_COMPONENTS),
 listing_short (bnall); fspread_hold@pair only where the form makes sense (its history on pair is short: say so).
Prior from F1: every daily filter on flow/xsmom was random-mask or worse; the one explore pass (1-day short block after cascades) failed 2024-25. Location blocks were mechanical reversal costs.
What he does NOT say: (1) L5 is a DELAY, not an exit: existing shorts stay, only shorts that would be opened/increased the day after a cascade wait one day (F1 exited them, so a) tests the
 real delay, with the random comparison using the same delay on random days); (2) trend books hold for weeks, so a 1-day delay costs little if wrong and the trapped side is the NEW short;
 (3) R8 is about the rally's volume trend, not one spike: c1 = block new longs at a 20-d high on a >=3x spike (F1c's form, backwards there), c2 = keep longs only where the 14-d rally came on
 FALLING volume (his positive statement) vs rising; (4) macro days: he stays out around news, i.e. flat the book (or halve) on the FOMC/CPI day itself, d; (5) e: the trend entry's location
 vs yesterday's value (initiative close above VAH for a long = Dalton's go-with), new positions only.
Change my mind: dSR > 0 at >= 95th pct of random masks, every explore year, in >= 2 of the 3 books. b (execution hour) is a cost question: measure the book's trade-weighted drift from
 00 UTC to hour H on bn100 1h (delay cost per hour, weekday vs weekend); a tilt counts only if some H beats 00 by > 2 bp per traded unit in every year.
F2 b done (is3_f2b.py, f2b_explore.txt): delaying a daily book's trades by 1-23 h forgoes +1..+13 bp per unit traded (blend positive in 4-5 of 5 years at every H >= 8 h); no clock tilt, weekend
 executions no better. Agrees with fill_delay (11-22): execute at the close. Units is3-f2ad / is3-f2ce running forms a,d / c,e (04:54).
F2 a done: cascade short-delay passes in blend only (dSR +0.23, every year), tsmom 2022 -, listing_short nothing. Not preregistered: fails my 2-of-3 rule, and F1g's confirm already showed the bounce gone in 2024-25.
F2 c done: R8 backwards again (spike blocks 0th pct, falling-volume-only adds cost blend 0.45 SR); rising-volume mirror = random masks.
F2 fspread_hold@pair: 0 invested days in explore (HL funding history starts 2024), so no filter can be explored without spending its confirm sample; left out of F2 (stated).
F2 d confirmT (05:2x): FAILED both pre-registered books (blend +0.08 at 66th pct, listing_short -0.14 at 38th). Fourth 2021-23 macro/bounce pattern that does not carry into 2024-25.
F2 e done: value location of trend entries = random masks or the mechanical reversal cost; e3 blend shorts +0.18 pooled but 2021 negative (1 of 20 cells).
F2 f done: failed-new-high trim costs (his side); failed-new-low short block passes blend 5 d only (dose reversed at 1 d). F2 CLOSED OPEN: nothing usable; the recurring blend-only 'no new shorts after a flush' lead is the F1g family whose 2024-25 confirm failed. Sceptic: the books tested are the ones that trade; the delay form was his L5, not my exit.

## LD2 ladder flush-batch control (think-through 21:2x UTC 11-26, before any run)
Source: backlog LD1/LD2, library N13 (Gueant §11), findings LD1 (PC, ~80% coverage). No chat records (not an InSilico rule; a ladder control queued here).
Mechanism: the ladder's tail is one flush minute where up to 17 bids fill at once (E2c: minute-low mark -17% at 5%/order). The 6th+ fill of a batch is the same bet as the first five on a
 correlated market; a cap bounds the batch so the per-order size can be re-derived (E2d rule: -50% on every fill of the largest possible batch must stay above the 25% kill -> size = 25%/(0.5 cap)).
What is not said / must be true: (1) a cap is only worth it if the truncated fills earn LESS per unit risk than the kept ones; SR is scale-free, so a size-matched base (same ret/yr) is the
 comparison for the worst day / worst 5 days; (2) truncation is in volume-rank order, so a second control is RANDOM thinning to the same fill count (200 draws): does WHICH fills are dropped matter?
 (3) LD1's confirm (2024-26/10) was spent once on cap 3 with 80% coverage: the server's 2024+ is not fresh for this ladder family; any confirm here is a second look, stated as such.
Pre-registered (a): explore 2021-23 on the server's full top-20; PASS = cap5 SR >= base - 0.1 AND worst5 at matched ret/yr better than scaled base by >= 25% AND cap5 worst5 above the 95th pct
 of random thinning. Only then one confirm 2024-01..2026-10. (b) size re-derivation reported, no new test. (c) skew A_0.5 alone and with cap 5, same rule.
LD2 a/b/c done (is3_ld2.py, research/is3/ld2_explore.json; server full top-20, 1852 cand / 107 coins, base SR 2.33 vs PC 2.46): cap 5 = size effect (worst5 only +8% better than a ret-matched
 scaled base, 74th pct of random thinning; cap3 +14%, cap8 +9%): FAIL, no confirm. b: E2d-rule size under cap5 = 10%/order -> +20% /yr, worst day -4.7% (explore), reported only.
 c: skew A_0.5 fails the TAIL rule (+15%, 94th) but is better in SR every year (2.72 vs 2.33; 3.47/0.86/3.56 vs 2.97/0.43/3.00), SR 100th pct of thinning: it picks better-priced fills.
LD2 d pre-registered (before any 2024+ look at A): confirm 2024-01..2026-10, PASS = A_0.5 SR >= base + 0.2 AND SR >= 90th pct of random thinning. 2024+ already seen for base/cap3 in LD1.
LD2 d done: confirm A_0.5 SR 2.16 vs 2.04 (FAIL, +0.2 needed); 2024 +0.9, 2025 -0.1, 2026 +0.05; tail +26%/99th pct (not the criterion). LD2 CLOSED OPEN. Sceptic: the cap and skew are the controls the backlog named, on the full universe; the skew's small gain is real-looking but under the bar.

## FC1C HL-BN funding gap (21:3x UTC 11-26)
Form a needs HL funding before 2024-07: the server has none either (136 coins start 2024-07-01, the download default). Backfill 2023-05..2024-06 from the public /info
fundingHistory (research/studies/is3_fc1c_fetch.py, 4 s interval, resumable, unit is3-fc1cfetch, oldest HL listings first, 139 coins). Deferred to 22:25; LV2 meanwhile.

## LV2 lowvol minus carry (think-through 21:4x UTC 11-26, before any run)
Source: LV1 diagnosis (findings lowvol): price-only spread positive (explore 0.17-0.31) but the high-vol short leg pays it back in funding (crowded shorts, RIVER/LAB squeezes). Not an InSilico rule.
Mechanism: the lottery story says the overpayers are LONGS of high-vol names. Where funding is negative, the crowd is already short: the short leg is not taking the lottery buyer's
 money, it is joining a crowded short that pays carry and gets squeezed. So the short leg should be the high-vol names where longs pay (funding >= 0), i.e. where the lottery buyer is visible.
What is not said / must be true: (1) excluding negative-funding shorts must beat RANDOM exclusion of the same share (otherwise it is just a smaller short leg); (2) dose: Q5's hedged
 return should rise monotonically with trailing funding tercile; (3) funding is persistent day to day, so trailing 7-d funding predicts the next day's funding mechanically: the test
 must also report price-only, so a 'win' that is only funding carry is named as carry (corr with the carry book).
Forms: a = rank weights, short candidates with trailing 7-d mean funding < 0 dropped, short leg re-scaled to dollar neutral; placebo = same count dropped at random (100 draws).
 b = rank on vol of (r - funding) instead of r. Explore bnall 1d 2020-01..2023-12, gross of trading costs, net of funding, BTC-beta hedged, top-30 and top-100.
 PASS (written now): pooled SR >= 0.5 AND >= 3 of 4 years > 0 AND above the 95th pct of the random-drop placebo (a). Confirm: bnall 2024+ was seen by LV1 (the diagnosis came from it),
 so a pass goes to HL (funding backfilled to 2023-05 by FC1C's fetch) as confirm, stated. Prior low: LV1 2021 -0.9 every form.
LV2 a done (is3_lv2.py, lv2_explore.txt): dropping f7<0 shorts = random drops (top30 29th pct, top100 76th), FAIL. Surprise, checked sign (w*f1 subtracted, longs pay +funding): in 2020-23 the
 negative-funding high-vol shorts are the best shorts on PRICE (mirror price-only 0.83/0.88, net 0.26); the crowded-short squeeze of LV1 is a 2024+ phenomenon (memecoin era), so the filter would be shaped on it.
LV2 b done: funding-adjusted vol ranks = price vol ranks (SR identical): no effect. c (HL) waits for the HL funding backfill (FC1C fetch).

## E2B execution clock at the CME break (21:4x UTC 11-26)
Think-through: E2 (PC) found a 1-h net-long drift in the CME break (17-18 NY = 22-23 UTC winter / 21-22 summer), small and fading (7.2 -> 2.1 -> 1.1 bp/unit). To use it a daily book must decide
 before the break (16/20 UTC anchor) and defer its sells past it. Unstated: (1) the anchor move may cost more signal than the tilt earns (anchor = start-day lottery on one clock),
 (2) the tilt is a 1-h long of half the turnover, so it is beta, judged against the same 3-h deferral at other hours; (3) the 2026 rate is the honest number, the trend is down.
E2B a done (is3_e2b.py, e2b_anchor.json): anchors 00..20 UTC SR 1.57-1.87 (16: 1.87, 20: 1.72, 00: 1.68): anchor moves cost nothing beyond +-0.15 SR phase noise. First run was a bug
 (resample offset ignored on tz-aware index: same prices, shifted funding, 5 junk registry lines tagged anchor @04..@20, ~21:45 UTC); fixed by shifting the index, known-answer assert on BTC.
E2B b done (e2b_defer.json): sells deferred 3 h from the 20 UTC anchor +5.3 bp/unit (t 1.05; 2025 -25, 2026 +5) = placebo deferrals at 08 (+6.5) / 04 (+4.3); deferring buys loses ~-6 (signal decay).
E2B c: HL 1h starts 2026-04-14 -> testable 2027-04-14. E2B CLOSED OPEN. Sceptic: tested on the book's own trades with the clock that a live book could use; flow@bn (the leg E2 liked most) could not be replayed.
FC1C think-through (21:5x UTC, before any number on the new window): gap = HL 3-d funding minus Binance 3-d funding on the same coin. Mechanism: HL is the venue where
 retail levers up without KYC; a coin whose HL longs pay much more than Binance longs is crowded on HL specifically (late, levered retail), and arbitrage capacity between the
 venues is limited (two margin accounts, X1c), so the gap persists while the crowd is wrong. Unstated: (1) the gap may be mechanical (HL premium sampling, interest floor), so it
 must beat the BN-funding-rank control cX; (2) the trapped side is HL longs: price should fall over days, not hours (7-d entry); (3) listing-age overlap: young coins carry big gaps
 (corr listing_short 0.49) -> form b uses it as a listing_short filter.
 PRE-REGISTERED (a, explore 2023-05-15..2024-07-01): PASS = c3s [entry] net > 0 AND t_price >= 2 AND short price leg higher in deciles 9-10 than in 1-5 (dose) AND c3s entry net
 > cX entry net. Only then ONE confirm 2025-07..2026-10 (never seen by any FC1 form). Prior low (PC: t 1.1-1.5 over 12 months).

## FF2 friday_follow market-relative / shorts only (think-through 21:5x UTC 11-26, before any run)
Source: findings friday_follow + FF1(a): Friday's >= 2-4% 24-h move continues into Saturday on the 82 survivors; on bn100 (survivorship-free) the WF fell to 0.78/avg 0.61 and the P&L
 was the long leg of the 82 (+1.11 of +1.55); outside the 82: +14 bp/week 2020-23, +0.8 bp 2024-26. Opposite of InSilico R21 (weekend fade).
Mechanism (if any): Friday-afternoon NY flow is the last institutional session before a thin weekend; a coin that moved on its own news (idiosyncratic) is not fully priced when
 desks go home, and weekend liquidity is too thin to finish the move until Saturday. That is about the coin's OWN move, not the market's: the absolute-move rule mixes it with
 market beta (on a +5% BTC Friday, every alt "moved"). So the excess move over the universe is the purer form; shorts only removes the survivor-long channel entirely.
Unstated: (1) who is trapped: weekend shorts against a Friday breakout; (2) hold relative to the universe (hedged), else it is a weekend beta bet; (3) Thursday/Saturday cuts must not show it.
Build: bn100 1h per-coin closes at cut T (hour ending Fri 12/15/17/20 NY, tranches), m = c(T)/c(T-24h)-1, U = mean m over the point-in-time top-30 (and top-100), x = m - U;
 follow sign(x) if |x| >= thr (2/3/4%), outcome = side * (r(T->T+24h) - U_fwd). Placebo cuts: Thu and Sat same hours. Week-clustered t (mean per cut-week). Simple returns.
PRE-REGISTERED (a, b; explore 2020-01..2023-12): PASS = thr 2% form gross >= +20 bp/event AND week-clustered t >= 2 AND every explore year > 0 AND above both placebo weekdays
 AND gross - 14 bp (FF1 cost/event) > 0. Prior low.
FF2 a done (is3_ff2.py, ff2_explore.json): excess-move follow on Friday = -3 bp (top30, t .6), dose flat; the same pipeline gives FF1's absolute +54/+73 bp, so Friday follow is the
 universe's weekend continuation, not idiosyncratic news. Thursday excess-follow +30 bp (t 2.1) is a placebo-day surprise, 2022 negative: noted, not chased (not his claim, would be a fresh hypothesis).
FF2 b done: shorts only hedged -5..-10 bp; unhedged + only via 2022. Unstated condition that would make it work -> d: trade the MARKET's Friday move (index-level timing).
FF2 d done (ff2d_explore.json): the MARKET's Friday move continues: universe follow +65 bp/24 h, t 3.06 (MDE 59), Thu +10, Sat -27; mostly up-Fridays (+111). 2020 -3 bp misses my item rule
 (every year > 0) but beats both placebo days every year (pass3 s3). Preregistered FF2d_market_friday_follow (rule + caveats: 2024-26 partly seen by FF1's decomposition) -> one confirm.
FF2 c/close: confirm (ff2d_confirm.json) +32 bp t 1.2, 2026 +0.6: FAIL. FF2 CLOSED OPEN. Sceptic: tested his weekend-continuation claim in the form that removes the survivor long; the market-level form was found by asking what the excess form left out.

## W3B Sunday fade, BTC+ETH only (think-through 21:5x UTC 11-26, before any run)
Source: W3 (R21 second pass): fading the Sunday 12->18 NY move for 24 h replicated on unseen coins but the WF was weak (pick 0.44) and ~all market-wide, a 2024+ effect; costs 5.1%/yr at 69x
 turnover on 100 coins. Mechanism: Sunday afternoon moves happen in the thinnest book of the week (no CME, Asia asleep); Monday's real liquidity reprices them. If it is market-wide,
 trading it on the two deepest coins keeps the effect and drops most of the cost. Unstated: (1) he fades only moves that look forced (thin volume), so dose by |move|; (2) Monday
 Asia open is when it reverts: 24 h holds through it; (3) placebo: the same clock on the other six days must not do it.
PRE-REGISTERED (a, explore 2020-02..2023-12): PASS = Sunday fade, |move| >= 1%, mean per Sunday (BTC+ETH, tranches 17/18/19 averaged) >= +15 bp AND t (per Sunday) >= 2 AND
 above the median of the six placebo weekdays in >= 3 of 4 years AND mean - 12 bp > 0. Prior low (W3 explore market bet t 0.6).
W3B a done (w3b_explore.json): Sunday fade on BTC+ETH <= 2023 = 0 or negative at every size; Saturday 12->18 NY fade +43 bp t 1.9 is a placebo-day surprise (with FF2: Fri up, Sat afternoon reverts?), not chased. W3B CLOSED OPEN.
W3S (data-mined, stated): Saturday 12->18 NY fade on BTC+ETH, +43 bp t 1.9 in W3B explore as a placebo cell (1 of 18, expected max t ~2 by chance). Mechanism = W3's thin-book weekend reversal on another thin afternoon. Pre-registered one confirm (W3S_sat_fade_btceth), frozen cell.
W3S done: confirm +1.8 bp t 0.07: chance cell. CLOSED OPEN (one form by construction).
FC1C data note (22:2x): HL paid funding 8-hourly until ~2023-06 (3 prints/day, per-print ~5-8x the hourly-era size = 8-h rates), hourly after; the panel's daily SUM of prints is right in both eras. 34/134 coins after chunk 1 (oldest listings, ~19 pages each); chunk 2 to ~22:58; files checked: monotone, no duplicate times.
FC1C fetch after chunk 2 (22:57): 77/134 coins. Remaining coins are 2023-Q4..2024-Q2 listings (short histories, est. ~40 min): one more chunk, same unit command as above
 (systemd-run --user --unit is3-fc1cfetch ... -m research.studies.is3_fc1c_fetch 42; reset-failed first), then FC1C a (is3_fc1c.py) and LV2 c (is3_lv2 --hlc).

## 00:4x UTC 11-27 insilico
FC1C fetch chunk 3 started 00:47 (deadline 24 min, to finish before the 01:15 nightly window). bnall 1d snapshot -> data/is3/fc1c_bnall_1d.pkl (00:48, last bar 11-21) so FC1C a
 can run inside the window without loading bnall. is3_lv2.py: the --hlc main block ran before form_c was defined (NameError); moved to the end.
LV2 c pre-stated (before the run): lowvol defaults on HL 1d through research.evaluate. FRAGILE if SR without the best 10 days < 0.3 OR SR before 2024-07 (the backfilled-funding
 window, unseen by the HL WF which started 2024-07) < 0; otherwise the HL blend leg stands. Insilico does not change lifecycle: a FRAGILE verdict goes to findings + backlog for research.
FC1C a done (01:12, is3_fc1c.py, fc1c_explore.json; 115/134 coins backfilled, the 19 missing are 2024-02+ listings): c3s top-10% gap short 7-d entry +39 bp net vs cX control +10, t_price 1.4,
 2023 -175 / 2024 +189, dose U-shaped (d1 +61, d4 +66, d5-7 < 0, d10 +76): FAIL (t, dose, one regime). With the PC window (t 1.1-1.5, 2024-07..2025-06) it is a weak 2024+ effect, not a crowding gradient.
FC1C b think-through: as a FILTER, the gap only has to separate GOOD from BAD shorts inside a book that already works (listing_short on HL, shorts of young perps). Mechanism: a young
 coin whose HL longs pay more than Binance longs is being bought by levered HL retail -> the short is against the trapped side; gap <= 0 means HL is not crowded -> the short is plain
 beta to new-listing decay. Unstated: (1) many young HL coins are not on Binance yet: gap undefined, the filter keeps them (report touched share); (2) a filter must beat random masks
 of the same share/persistence (F0), cutting names alone costs SR; (3) exit vs delay: use exit (apply) first. Explore = 2023-05-15..2024-07-01 (F0 'explore' re-pointed, stated),
 book listing_short HL 1d defaults. PASS = dSR > 0 at >= 95th pct of 200 random masks AND dSR > 0 in 2023 and 2024 halves. Prior low (a failed; filter is a weaker claim).
FC1C b done (is3_fc1c_b.py, fc1c_b_explore.json): exiting gap<=0 shorts in listing_short HL: dSR -0.13 (28th pct of random masks), FAIL. Dose REVERSED: shorts in the top gap tercile
 lose 106 bp next day (median +5) vs ~0 (median +27/+32) in low/mid: the HL-crowded young coin keeps rising short-term (the levered crowd is right for a while, or the gap marks a squeeze in progress).
FC1C d (added, data-mined from b's dose, stated): block shorts in the TOP gap tercile (edge fixed from the explore short-day gaps); F0 on explore first; confirm 2025-07..2026-10 only if explore passes.
FC1C d explore (fc1c_d_explore.json): SR 0.26 -> 1.00, dSR +0.74 at 99.5th pct of random masks, mdd -27.9% -> -15.6%, 2023 -0.18 -> 0.84, 2024 0.81 -> 1.19. Bug check: gap lagged 1 / 2 days
 still 0.88 / 0.82 (not look-ahead; funding day D = prints during D, weight at D pays D+1). Data-mined on the same sample -> pre-registered FC1Cd_block_high_gap_shorts, one confirm 2025-07..2026-10.
FC1C d confirm (fc1c_d_confirm.json): SR 1.34 -> 1.42, dSR +0.08 at 92nd pct (needs 95), mdd unchanged: FAIL. Same sign, a fraction of the explore effect (explore was the sample it was mined on).
LV2 c done (lv2_hlc.json): HL lowvol SR 0.70 (2023-03..), 2023 -0.01 / 2024 0.50 / 2025 2.36 / 2026 -0.11, w/o best 10 days 0.23 (69% of P&L), pre-2024-07 -0.04, pays funding 4-5%/yr: FRAGILE (both
 pre-stated clauses). Note 2023 funding coverage median 28 coins (partial). LV2 CLOSED OPEN; backlog line for research (nested selection with the longer funding history).
FC1C c (fspread tilt) needs the pair panel (loads Binance files) -> deferred to 03:35 (nightly window).
Next session (FC1C c, due 03:35): first one fetch chunk for the 19 remaining coins (reset-failed is3-fc1cfetch; same unit, deadline 15), then form c: 7-d gap rank as an entry/size tilt in fspread_hold@pair (pair panel, 1d).

## 04:5x UTC 11-27 insilico: FC1C c think-through (before any run)
Source: FC1 (findings funding_contra) form c = the HL-vs-BN gap is the only FC1 form with the right price sign; a/b/d failed as a standalone short and as a listing_short filter.
Here the gap is the SAME quantity fspread_hold@pair trades (14-d mean HL-BN funding spread, open at |s| > 0.1 ann., hold until it flips), so the only new information a 7-d gap can add
 is the SLOPE: is crowding building (|7d| >= |14d|, same sign) or fading (|7d| < |14d|) when a pair opens. Mechanism: a widening spread = HL longs still piling in -> funding keeps
 paying for the hold, and the premium convergence (~1/3 of fspread P&L) has not started; a fading spread = we arrive late, the pair flips soon, we pay 4 legs of costs for little carry.
Unstated: (1) entries only (exits stay the sign-flip rule, else it is a different book); (2) the gate must beat random entry gates of the same share/persistence (cutting entries alone
 changes the book); (3) a late entry may still earn the convergence leg, so the price and funding legs per trip are reported separately.
Explore = 2023-05-15..2024-07-01 (pair panel with the backfilled HL funding; fspread's WF never saw it). Book = fspread_hold@pair config params (lookback 14, enter 0.1), local copy
 with a gate hook, checked identical to the registered function. PRE-REGISTERED (c1 widening gate): PASS = dSR > 0 at >= 95th pct of 200 circular-shift random gates AND dSR > 0
 in 2023 and in 2024 AND trips opened in the top tercile of |7d|/|14d| earn more per trip than the bottom tercile. Then ONE confirm 2025-07..2026-10. Prior low (gap ~ s, slope noisy).
FC1C c done (is3_fc1c_c.py, fc1c_c_explore.json; local fsh copy asserted identical to the registered fspread_hold): widening gate SR 14.20 -> 14.65 (dSR +0.45, 97th pct of random gates)
 but ann 26.6 -> 25.0%, 2024 half down (11.49 -> 11.01), per-trip dose reversed (mid tercile best): FAIL. Surprise check: base SR 14 on 2023-05..2024-06 is real carry, the WF's in-sample folds were 7-10 too
 (OOS 1.26 = one -2.55 fold, 2025-10 crash); slots are full (9.7/10), trips 62-73 days, price legs cancel, so the slope cannot add carry, only shuffle slots. FC1C closing OPEN.
 Side fact for research: fspread_hold on the never-seen 2023-05..2024-06 window = 26.6%/yr net at gross 2.0, mdd -0.6% (replication of the X1b edge on unseen history, one-account margin).

## LD3 ladder fills: liquidity holes vs heavy-volume flushes (think-through 10:5x UTC 11-27, before any run)
Source: library N14 (Bouchaud-Farmer-Lillo 2008 §8.1-8.2), backlog LD3; no chat records (not an InSilico rule). Fill set = LD1 candidate table (k30 one-bar-late crossings, server top-20).
Mechanism: a jump is set by the gap next to the best quote, not by order size; a deep wick on LITTLE volume is a hole (transient), a deep move on HEAVY one-sided volume is a metaorder
 or forced flow (more permanent). Who pays: in a hole, whoever's market order walked an empty book; in a flush, the liquidated side keeps selling for longer -> our bid is early.
What is not said / must be true: (1) Amihud rises with |move| by construction and deeper fills bounce more (they are bought cheaper): split WITHIN move-depth (kreach) terciles,
 and also by relative volume alone (qv / coin's trailing 30-d median), else the "hole" effect is just depth. (2) The fill minute's volume is known only AFTER the fill: a skip rule is
 not live-implementable; the live form is an EXIT rule (flush fill -> sell at close of t+1, taker) or a second taker entry on holes at c[t+1]; so the decisive number is the
 return from c[t+1] to the exit, not from our quote. Form c re-stated accordingly (early exit vs random early exits of the same share). (3) Flushes are market-wide (many coins
 at once), holes idiosyncratic: report per-day clustering and the share of fills in multi-coin minutes. (4) Thin coins have more holes: control rank tercile.
Change my mind: hole half beats flush half from c[t+1] to t+61 by > 13 bp within each kreach tercile and every explore year, with a monotone quintile dose; else depth or nothing.
PRE-REGISTERED (a, explore 2021-01..2023-12, events = LD1 candidates with a 60-min per-coin lock, no slot rule; also the base-simulated taken fills reported):
 split by illiq = Amihud(fill minute, |ln(l/c_prev)|/qv) / coin's trailing 30-d median minute Amihud (daily medians, lagged 1 d). PASS = hole half minus flush half, simple return
 c[t+1] -> c[t+61], >= +13 bp AND day-clustered bootstrap p < 0.05 AND > 0 in 2021, 2022, 2023 AND > 0 in >= 2 of 3 kreach terciles AND quintile means rank-corr >= 0.6. Also
 reported: from the quote to t+61/241/1441, mean AND median, worst day. Prior medium-low (T1: the cascade is what pays the ladder, flushes may be exactly the good fills).
LD3 a done (is3_ld3.py, ld3_explore.json; 1047 events <=2023): hole half c[t+1]->t+61 +150 vs flush +66 bp (diff +84, p .002, dose rank-corr .9, every year +): PRE-REG PASS. Not entry depth (OLS illiq +166 bp se 49
 with d1/kreach). But from our QUOTE no gap (q61 +8): holes sit 72 bp lower at t+1 and return to the same level -> the resting ladder gains nothing; live form = a taker add-on at c[t+1]. Delay t+2 +73, t+5 +36.
LD3 b done: relvol/trade count/trade size weaker same sign (p .27-.56, 2023 <0); taker-sell share reversed (one-sided selling bounces MORE: the forced sellers pay, T1). FAIL.
LD3 c restated (form c "skip fills" is not live-implementable: the fill minute's volume is known after the fill): d = taker add-on at c[t+1] on hole fills (frozen threshold 0.9077), confirmT 2024-25, base = flush fills' add-on.
LD3 d confirm (ld3_d_confirm.json): hole add-on 2024-25 +46 vs flush +73 bp (diff -27, p .78, MDE 180; 2024 +95, 2025 -210): FAIL. LD3 CLOSED OPEN. Sceptic: tested N14 on the ladder's own fills, by
 Amihud and by volume alone, from the quote AND from t+1; the claim holds descriptively in 2021-23 but adds nothing to the resting ladder and the add-on did not replicate.

## T9B alpha-decay of the live books' trades (think-through 11:0x UTC 11-27, before any run)
Source: backlog T9b, library N8 (maxdama §7: plot each strategy's signed return from decision to +h; the curve says how much a late fill costs and whether a signal is
 crowded). No chat records. Books: main = blend(listing_short, lowvol, tsmom) on HL 4h; main_bn = blend(carry_trend, carry, xsmom)@bn + flow@bn(lb 3, cap .05) on BN 4h (the 82-coin
 bn set, survivor-biased: stated). Daily rebalances on a 4h grid; live fills land 4-10 min after the 04:00 close (fills table).
Who pays / mechanism: a daily signal built on multi-day features should have a FLAT early curve (alpha spread over days); flow (3-d taker imbalance, metaorder continuation)
 and anything with a reversal leg should front-load. If a curve is steep in the first hours, the 4-10 min live delay and a skipped hourly run cost real bp, and maker execution
 (T9) loses most there (adverse selection). Unstated: (1) part of every target change is vol-rescaling noise with no alpha: report bp per unit of |dw| AND the share of |dw|
 from sign changes / entries vs resizes; (2) funding over hours is tiny, price only, stated; (3) decision time = the 4h bar's CLOSE (index is open time, + 4h), price at D from the
 1h bar ending at D; known-answer check: h = 0 must give exactly 0 and the +4 h point must equal the 4h panel's next-bar return on the same Δw.
Change my mind: delay cost of 1 h >= 3 bp per unit turnover (≈ HL taker fee) in any book -> execution timing is worth a research item; < 1 bp everywhere -> late runs are harmless (close T9-timing).
T9B a/b done (is3_t9b.py, t9b_a.json): BN 2020-26 decay curves FLAT: 1 h late costs -0.5..+1.3 bp per unit turnover (xsmom the only CI>0), 4 h <= 1.2, alpha accrues over 24-48 h
 (tsmom +7/+10, xsmom +5/+10). HL and live-BN windows (7 months) too short (CI +-6 bp at +1h). xsmom first-hour alpha 2.4 (2021) -> 0.1 (2026). Late runs are harmless; T9-timing closed.
 Bug caught by the 4h known-answer check: fillna(0) on hold-NaN targets made fake changes (first run, numbers discarded).
T9B c done (t9b_c.json): live fills 11-13 min after the close; notional drift BN -3 / HL +11 bp but by side it is market direction (side-balanced -0.3 / +2.1 bp). T9B CLOSED DEAD (late runs cost ~nothing).

## X1C fspread_hold@pair robustness (think-through 11:0x UTC 11-27, before any run)
Source: backlog X1c + X1f; findings fspread_hold (X1b/X1c/X1d/X1e). No chat records. Book: lb 14, enter 0.1, max_pair .1, gross 2 (paper) / main@pair alloc 0.5 (gross 1.0, two accounts).
Mechanism: HL longs pay more funding than BN longs for the same coin; short HL / long BN collects the gap, plus ~1/3 from premium convergence. Who pays: levered HL retail longs.
Risks the backtest hides: (1) two accounts: each venue holds one direction, so a squeeze on a held alt drains the HL account while BN gains (11-12: -37% 1 d at gross 2);
 (2) basis excursions (HL mark vs BN mark) are small on average but a single listing/squeeze day can be large; (3) the edge is decaying (21 -> 1.9 %/yr net 2023 -> 2026):
 where is what is left? If it is only in BN 8h-interval coins (where BN funding is sticky and HL's hourly funding diverges) or in a few names, the book is a shrinking niche.
Unstated: margin need = the worst k-day adverse move of one account's legs before a transfer; at alloc 0.5 everything scales by 0.5 of the 11-12 numbers at gross 2 only if the
 book is the same; the 2023-05..2024-06 history (backfilled) adds the worst alt squeezes of 2024-Q1. Change my mind (b): if 2025-26 net is positive only in one interval bucket,
 the live book should be restricted to it (a research decision, written as a backlog line, not done here). Form c needs >= 30 live days (live since 11-12: 15) -> defer to 12-12.
X1C a done (is3_x1cp.py, x1cp_ab.json): at alloc 0.5 (1x per account) worst account HL -18/-27/-46% (1/3/7 d, 2024-11), BN -27/-39/-42% (2025-10-10); basis p99 32 bp, max 527 (TON). Daily re-split needed, weekly is not safe.
X1C b done: 2026 YTD the edge is in BN 8h-interval coins (+2.3% vs 4h +0.25%: 4h churns 2x and loses on price), but 2025 the 4h bucket was better (+3.5 vs +2.4): no restriction. Form c deferred to 12-12 (30 live days, X1f).

## T8R market regime -> live BN books (think-through 11:1x UTC 11-27, before any run)
Source: backlog T8 (trend/carry vs BTC vol regime or funding level); no chat records. Books: flow@bn (lb3 cap .05), blend@bn (carry_trend, carry, xsmom), xsmom; bnall 1d, explore 2021-23.
Mechanism: cross-sectional books earn from dispersion and persistent flows; in high-vol, one-factor markets (BTC crash/squeeze) correlations go to 1, dispersion is noise and the
 books pay costs for nothing; hot aggregate funding = crowded longs -> momentum longs are the crowd (crash risk), carry pays. Who pays: late momentum chasers / levered longs.
Unstated / must be true: (1) the state must be known at the close before trading (lag 1 d); (2) a state that only cuts exposure must beat random masks of the same share and
 persistence (F0), regime masks are very persistent, so the random masks are too; (3) the books are vol-targeted already: high-vol days get smaller weights, so the state view must
 be per unit of risk (SR per state), not raw return; (4) 2021-23 has 3 regimes only (bull, bear, chop): a state rule is close to a year dummy, so every year must agree.
Change my mind: SR in the worst state tercile <= 0 in all 3 explore years for a book with a dose (middle state between) -> one filter; anything else -> regimes are noise for these books.
T8R a/b done (is3_t8r.py, t8r_ab.json): pooled terciles are year dummies; within-year, flow weakens in high BTC vol (2.58/1.76/0.33, top tercile yrs 1.1/1.3/-2.1) and after strong BTC
 rallies (vs MA50 0.43, ret30 0.67); hot market funding is GOOD for blend (carry). No book x state has a bad state <= 0 every year: pre-stated bar not met.
PRE-REGISTERED (c, written before the run): the strongest dose = flow@bn x BTC 30-d vol. Causal rule: HALVE flow@bn (k 0.5) on days when BTC 30-d realized vol (lagged 1 d) is above the
 2/3 quantile of its own trailing 365 days. F0 judge, explore 2021-23, 200 random same-share same-persistence masks with the same halving. PASS = dSR > 0 at >= 95th pct AND dSR > 0 in
 2021, 2022 and 2023. Only then ONE confirmT. Prior low (a/b missed the bar; this is the closest cell, so selection is acknowledged).

## L6V range/HAR vol forecasts for vol targeting (think-through 11:0x UTC 11-27, before any run)
Source: library N6 (bencik-2014: Parkinson/GK ~5x more efficient than close-to-close; HAR on realized range forecasts best), backlog L6. No chat records. Not alpha: risk.
Mechanism: the books size by trailing close-to-close covariance (vol_target, 60 d) and per-coin ewm std; a noisy or slow vol estimate makes the book over-levered right after
 calm spells (when vol jumps) and under-levered after spikes. A better forecast = realized vol closer to the 25% target, smaller worst months, same SR.
Unstated / must be true: (1) Parkinson needs clean highs/lows: Binance wicks (one-tick liquidation spikes) inflate it on thin coins: report by liquidity tercile;
 (2) Parkinson is biased low vs close-to-close with drift/jumps: compare with and without a constant scale fitted on 2021-22; (3) the portfolio error in crashes is mostly the
 CORRELATION jump, which no per-coin variance fixes: form b measures exactly that (realized vs target); (4) HAR fitted pooled on 2021-22, scored on 2023 only (no in-sample scoring).
Change my mind: range/HAR beat cc60 QLIKE by >= 10% out-of-sample on the liquid two-thirds of coins -> form b; else the estimator is not the problem.
L6V a done (is3_l6v.py, l6v_a.json): 2023 OOS QLIKE HAR-Parkinson .524 / ewm20 .539 / cc60 .603 (what vol_target uses); HAR over-forecasts (log error .495 vs .459), ewm20 wins both metrics every year.
 Pass the pre-stated 10% bar (QLIKE) -> b: vol_target with ewm20 (and HAR) variances, correlations from 60 d.
L6V b done (l6v_b_explore.json): ewm20 variances cut quarterly vol tracking error vs cc60 by 23% (xsmom), 18% (tsmom), 9% (blend), SR same or better; HAR over-forecasts. Bar met by xsmom only ->
 PRE-REGISTERED L6V_ewm20_vt_xsmom (confirmT one run, TE cut >= 20% and SR loss <= .1); blend/tsmom reported descriptively on the same run.
L6V c confirm (l6v_b_confirmT.json): xsmom TE -12% (needed -20), SR 1.31 -> 1.10: FAIL. Same run: blend TE -22% (SR +.08), tsmom -12% (SR +.04). ewm20 tracks better in 6/6 cells, SR mixed. L6V CLOSED OPEN.
 Sceptic: tested the estimator where it is used (vol_target diagonal), on 3 books, out-of-sample; HAR as N6 says forecasts better by QLIKE but over-forecasts, which hurts a vol target.
T8R c done (t8r_c.json): halving flow in high BTC vol = random masks (dSR 0.00, 66th pct; 2022 -0.27). T8R CLOSED DEAD (6 states x 3 books; year dummies; vol targeting already does the job).

## LS1 listing_short on HL with the backfilled funding (think-through 11:1x UTC 11-27, before any run)
Source: backlog T2b(a), findings listing_short (HL OOS 0.89, "funding known for only 28% of HL short exposure"). No chat records. Book = HL main blend leg (listing_short defaults, HL 1d).
Mechanism: new perps are over-priced at listing (airdrop/unlock supply, retail hype) and decay ~linearly to d120 (T2b b). Who pays: the late long buyers. Risk: the SHORTS of a hyped
 new coin are the crowded side early on: if HL longs are short-squeezed and funding turns negative, the short PAYS funding, possibly as much as the decay earns in the first weeks.
Unstated: (1) the 2023-05..2024-06 window is new to HL funding (backfilled 11-26): the old WF counted zero funding there, so the comparison 'masked vs full funding' on the same
 weights isolates the funding hole exactly; (2) 8-hourly vs hourly funding era (pre/post 2023-06) is handled by the daily sums (FC1C note); (3) coins listed after 2024-07 always had funding.
PRE-STATED (a): FRAGILE if, with full funding, SR without the best 10 days < 0.3 OR SR before 2024-07 < 0 (the LV2c rule). Report funding paid %/yr by year next to price P&L.
Form c (fetch the missing coins): the fetch is already complete (134/134 coins with HL candles before 2024-06); c is a coverage check only.
LS1 a/b/c done (is3_ls1.py, ls1_a/b.json): listing_short HL with full funding SR 1.36 (masked 1.44), shorts pay 7-10%/yr in 2023/25/26, not FRAGILE (.82 w/o best 10, .78 pre-2024-07). Per event median
 listing pays the short (+2.2% by d90), mean -2.0% (squeezed tail); 2026 cohort -15% funding by d90 (n 8). Uncovered 5% = DOGE/INJ 2023-04 (old tokens new on HL). LS1 CLOSED OPEN (passes).

## LV3 lowvol by idiosyncratic vol (think-through 11:1x UTC 11-27, before any run)
Source: backlog LV1 (b); findings lowvol (LV1: 4 forms fail net of funding; price-only spread positive .17-.31 explore; LV2: excluding negative-funding shorts = random). No chat records.
Mechanism: the low-vol anomaly in equities is mostly an IDIOSYNCRATIC-vol effect (lottery demand for coins with big own-moves); total vol in crypto is mostly BTC beta x BTC vol,
 which the hedge removes anyway, so ranking on total vol mixes the lottery signal with beta. Who pays: lottery buyers of coins with big idiosyncratic swings.
Unstated: (1) idio vol is ~80-90% correlated with total vol cross-sectionally in alts: the double sort (idio within total-vol terciles) is the test of 'adds anything'; (2) high idio-vol
 names are also new listings / squeezes: funding matters (LV1's failure), report price-only AND net; (3) the beta estimate is noisy for young coins (min 20 d), they get beta 1.
PRE-STATED (a, explore 2021-01..2023-12, bnall 1d, top-30 and top-100, rank weights, legs 0.5/0.5, beta-hedged, next-day simple, net of funding, gross of costs): PASS = net SR >= 0.5
 AND 3/3 years > 0 AND > total-vol ranking's SR on the same universe, in at least one universe. Prior low (LV1: 2021 -0.9 every form).
LV3 a/b/c done (is3_lv3.py, lv3_ab.json): idio vol = total vol (rho .93); idio ranking SR -.32/-.04, double sort -.81/-.32, low-idio long leg = average coin. High-vol coins lose in the MEDIAN (-90 bp/d) not
 the MEAN (+11): pops pay the short back. LV3 CLOSED DEAD (7 forms with LV1).

## LSF listing_short squeezed-tail exit (think-through 11:2x UTC 11-27, before any run)
Source: LS1 b (HL: median listing pays the short +2.2% by d90, mean -2.0%: a squeezed minority; 2026 cohort -15%). No chat records. Book: listing_short (HL main blend leg).
Mechanism: a new coin whose perp funding goes deeply negative has a crowded short side (everyone shorts the new listing); spot holders/market makers squeeze it and funding
 transfers money to longs every 8 h / 1 h. Two readings: (1) squeeze in progress -> the short keeps losing price AND paying funding: exit; (2) funding extreme = capitulation of
 the longs is over, the crowd short is the peak -> holding pays the decay later. The state -> distribution view decides between them.
Unstated: (1) state at the close (trailing 3-d funding received by the short, known), outcome = next 7-d short P&L (price vs BTC + funding); (2) control for the past 3-d price move
 (a squeeze shows in both); (3) exits cost a round trip and the short may be re-entered later: the filter (b) is judged with the DELAY/exit transform vs random masks;
 (4) form a uses bnall 2021-23 ONLY: HL is kept clean as the held-out venue for c (I have seen only LS1's per-cohort means on HL, not this state view).
Change my mind: the lowest-funding quintile's next-7-d short P&L is below the others by > 100 bp with a monotone dose in every explore year -> exit rule; else hold everything.
LSF a done (is3_lsf.py, lsf_a.json, bnall 2021-23): REVERSED. Shorts paying heavy funding do fine afterwards (q0 +157 bp/7d); shorts RECEIVING high funding (crowded longs, pump in progress)
 lose on price (q3/q4 -328/-157 bp/7d, -1069/-2425 /30d) but in the MEAN only (medians +371/+415): a few pumps, mostly 2021 (2022 opposite). Same as FC1C b on HL (high-gap shorts lose next day).
PRE-REGISTERED (b, written before the run; data-mined from a, stated): EXIT listing_short shorts on days when the coin's trailing 3-d funding sum (known at the close) >= 0.0035 (explore
 80th pct, rounded), F0 'apply' transform side -1, bnall 1d explore 2021-23 vs 200 random masks. PASS = dSR > 0 at >= 95th pct AND dSR > 0 in 2021, 2022, 2023. Then c = ONE frozen run on HL
 listing_short (2023-05..2026-11, the live venue, never used to choose). FC1C d (block HL high-gap shorts) passed explore and failed confirm: prior low.

## FSM fspread_hold@pair with maker legs (think-through 11:2x UTC 11-27, before any run)
Source: findings T9 (maker DEAD for directional daily books: unfilled orders chase drift; "revisit for non-directional books (fspread)"), X1C b (2026: costs ~1.9% vs gross ~4%).
Mechanism: fspread's legs are opened for carry, not for direction: a pair entered a few hours later earns almost the same carry (trips last ~60-70 days), so the adverse selection
 that killed T9 (a resting order fills when price moves against the signal) should be small: the pair's price legs cancel. Who pays: nobody new; it is a cost cut.
Unstated: (1) fills are judged per leg on its own venue's hourly OHLC (5 bp trade-through, kripto.execution.maker_fills, the T9 model), maker fee 2 bp (BN; HL 1.5) vs taker 4.5;
 (2) a leg that fills while the other does not leaves a one-venue position for up to k hours: its drift is charged by the T9 fallback (drift to +k h + taker), so the unhedged
 interval is in the cost; (3) only 2026-04-15..2026-10-31 has hourly data on both venues (HL 1h since 04-14, bn100 1h to 10-31): ~6.5 months, few trips: descriptive, state n.
Change my mind: maker+fallback cuts fspread's 2026 cost by >= 30% at k = 4 h without a drift cost eating it -> backlog line for research (execution change for the pair venue).
LSF b done: exit shorts with hot funding (>= .0035/3d) = random masks (dSR +.02, 53rd pct; 2022 -.11). c skipped (HL held-out kept clean). LSF CLOSED OPEN (MDE 149 bp/7d).
FSM a/b/c done (is3_fsm.py, fsm_abc.json, fsm_b.json; 2026-04..10, ~35 events): maker legs for fspread lose: both-maker+fallback cost 3.4-3.6 vs taker 2.5 %/yr (unfilled legs drift 130-340 bp),
 maker-one-leg + hedge on fill -9..-11 bp per event: the move that fills one leg is against the other (same asset). FSM CLOSED DEAD.

## X1H fspread_hold churn / exit band (think-through 11:2x UTC 11-27, before any run)
Source: X1C b (2026: 4h-interval coins +0.25% net after 1.3% costs, churn 2x 8h coins), findings fspread_hold (trips ~60-70 d). No chat records.
Mechanism: the exit is 'the 14-d mean spread changes sign'. When the spread hovers near 0 (gap closing, 2025-26), a pair flips in and out: every flip = 4 taker legs (~35 bp of leg
 notional) for little carry. A wider exit band (hold until the spread is clearly the other way, -x) cuts flips, at the price of holding pairs that pay a small negative carry.
Unstated: (1) entry stays at |s| > .1; (2) the band changes WHEN slots free up, so it can block better new pairs: report slots used; (3) the costs are taker + volume-scaled slip on both venues.
PRE-STATED (b): variants x in {0.05, 0.10} (exit when s crosses -x in the trade's direction), explore 2023-05-15..2024-12-31; pick = higher net %/yr if it beats the live rule by >= 0.5 %/yr at
 gross 2 with SR not lower; then c = ONE run 2025-01..2026-11 (seen by the X1e WF: a second look, stated). Prior medium (cost arithmetic), but 2023-24 had a wide gap and little churn.
X1H a done (is3_x1h.py, x1h_a.json): trips < 14 d grew 7/6 -> 22/14 (2025/26) and lose .65/.76 %; median trip 90 -> 37 d; 4h-interval coins churn (median 16 d in 2025).
X1H b done (x1h_b.json): exit band on 2023-05..2024-12: cost 3.6 -> 2.9 %/yr but net 22.3 -> 21.0/21.7 (carry lost): FAIL; that window had no churn. d added: ONE second-look run of x .05/.10 on 2025-01..2026-11 (stated).
X1H d done (x1h_d.json): 2025-26 band x .05 +0.34 %/yr (SR 3.6 -> 4.3, costs 3.35 -> 1.95) < +0.5 bar: FAIL narrowly. X1H CLOSED OPEN; forward re-run of frozen x .05 on 2026-12..2027-05 noted.

## LVH lowvol: HL vs bnall (think-through 11:2x UTC 11-27, before any run)
Source: LV2c (HL lowvol SR .70 2023-03.., 2025 2.36, w/o best 10 days .23: FRAGILE), LV1/LV3 (bnall dead, 7 forms), the HL main book holds lowvol via the nested choice.
Question: the same rule (top-30 by volume, 30-d vol rank, beta-hedged, weekly tranches, 20% vol) works on HL and not on bnall. Either (i) the PERIOD (2023-26 vs bnall's 2020-23 explore),
 (ii) the UNIVERSE (HL's top-30 = HL-listed coins incl. HL-only memecoins/k-prefix, a different cross-section), or (iii) the VENUE's prices/funding (HL funding on the short leg).
Unstated: the strategy function itself (weekly tranches, vol target), not LV1's daily rank proxy, must be what is compared; the HL universe at each date = coins with an HL close that day.
Plan: a = HL decomposition (legs, price vs funding, coins, years); b = the SAME function on bnall 2023-03..2026-11 (full) and on bnall restricted point-in-time to HL-listed coins;
 c = if universe: which names; if period: the regime state reading. Descriptive (not registered); nothing changes the live book from here (the nested refit decides).
LVH a/b/c done (is3_lvh.py, lvh_ab.json, lvh_c.json): it is the UNIVERSE: same function same dates bnall SR .05, bnall restricted to HL-listed coins .90, HL .73. BN-only coins (17% of exposure,
 mostly shorts) lose -12.4 %/yr and pay -92 %/yr funding per unit as shorts (vs -6 % HL-listed). LVH CLOSED OPEN (explained); backlog: HL-listed universe filter for BN books' shorts.

## HLU1 HL-listed universe filter for BN books' shorts (think-through 11:3x UTC 11-27, before any run)
Source: LVH c. Mechanism: Binance lists many small caps HL does not; their perps are where crowded shorts get squeezed (thin float, -92 %/yr funding to shorts). HL's listing choice is a
 point-in-time quality screen. Who pays: the short side of BN-only names pays the longs (funding) and the squeezes. The BN books (flow, xsmom, blend) short the weakest names, which are
 disproportionately these. Unstated: (1) the filter must beat random masks blocking the same share of short exposure (F0); (2) HL listings are known that day (HL panel close notna);
 (3) HL panel starts 2023-03 -> explore 2023-04..2024-12, confirm 2025-01..2026-11 (new samples hlu_* in is3_lib); (4) flow and xsmom on bnall are survivor-free.
PRE-STATED (b): PASS = dSR > 0 at >= 95th pct of 200 random masks AND dSR > 0 in 2023 and 2024 (explore halves). At most 2 books to one confirm (c).
HLU1 a done (is3_hlu1.py, hlu1_a.json): REVERSED for the momentum/flow books: BN-only coins (16-20% of short exposure) are their BEST shorts in 2023-24 (+83..+135 %/unit-yr price, funding received);
 the lowvol tail (LVH) is a lowvol-specific selection (high-vol BN-only names, 2025-26). b/d run for the record in unit is3-hlu1 (expected to fail).
HLU1 b/d done (hlu1b.json, hlu1d.json): blocking BN-only shorts costs SR (-.31..-.69, = random), funding-extreme block (f7 < -.5) random (-.02..+.05). c skipped. HLU1 CLOSED DEAD (lowvol-specific tail).

## X1V fspread_hold@pair live vol vs backtest (think-through 18:4x UTC 11-27, before any run)
Source: backlog X1f, strategies.json note (live 4.2%/yr equity vol in 15 d vs backtest 1.4%). No chat records.
Three explanations: (i) mark noise (HL markPx vs BN markPrice: no economic risk), (ii) leg timing (legs traded at different times, basis moves between), (iii) real: the live days
 were volatile for the hedged book OR live holds different pairs. Test: replay the LIVE positions on research 00:00 closes (trade prices, both venues same instant): if replay vol ~ live,
 (i)/(ii) are out; then compare with the backtest's own returns on the same days and its 10-d vol distribution. Change my mind: replay vol < half live -> marks/timing.
X1V a/b/c done (is3_x1v.py, x1v_a.json, 10 days to panel end 11-21): live 3.14%/yr, replay of live positions 2.84 (corr .88), backtest's own 3.1 on the same days = 98th pct of its 10-d vol
 (median 1.0). Legs filled 2 s apart; residual live-replay $1.6/d. EXPLAINED by regime; no DSR recompute. Side fact: only 4.2 of 7.4 live pairs are the backtest's (live universe/path).

## BNH HL main book (blend_nested = listing_short + lowvol + tsmom) dependence on lowvol (think-through 18:5x UTC 11-27, before any run)
Source: LV2c (HL lowvol SR .70 from 2023-03; 2025 2.36, other years ~0; w/o best 10 days .23: FRAGILE), LVH (it works on HL because of the HL-listed universe). No chat records.
Question: is the HL main book's backtest (1.87 nested) carried by one lucky lowvol year, and did the nested selection pick lowvol only because of 2025?
Mechanism if real: low-vol anomaly = lottery demand; high-vol alts are overpriced by retail and bleed (short pays) except in pops. On HL the shorts are HL-listed (less squeezable).
Unstated: (1) the blend vol-targets the SUM, so a leg's contribution is not its stand-alone P&L: attribute with the blend's own scale k_t (stated approximation); (2) leave-one-out
 blends are new configs: logged via research.evaluate tag bnh (raises N by 3; descriptive, no promotion); (3) the nested choice is from an expanding window: truncate the panel at 2024-12-31
 to see what it would pick without 2025. Nothing changes live before the 2027-01-02 refit (M1 rule); the verdict is a flag for that refit.
Change my mind: lowvol share of blend P&L <= its 1/3 risk share outside 2025 AND the blend without it loses >= .3 SR in >= 2 years -> keep, not luck. Otherwise flag luck-driven.
BNH a/b/c done (is3_bnh.py, bnh_a/b/c.json): HL blend 1.34 with lowvol vs 1.30 without (listing_short carries: +102% of +178% P&L, tsmom +50, lowvol +26 of which +24 in 2025).
 lowvol = long majors / short alts (2023-24 longs pay, 2025 shorts pay, diffuse: top-5 coins 41%). Picked at the 2025-01-12 refit on prior-data SR .43 -> 2025 was OOS. KEEP; no dependence.

## L3S backtest slippage model vs live paper book walks (think-through 19:0x UTC 11-27, before any run)
Source: backlog L3 (library N3: impact ~ sqrt(size/ADV)). No chat records. kripto/backtest.slippage_model = 3*sqrt(50e6/ADV7) bp, clip 1.5..25, SIZE-INDEPENDENT, + taker fee.
Live paper fills walk the venue's live L2 (top 20 levels) at fill time: slip_bps = |px - mid|/mid (half-spread + depth). ~2,360 taker fills 11-09..11-27, $5-$400 orders.
Who pays: nobody; this is measurement. Unstated: (1) the walk is itself a model (snapshot, no latency, no queue), but at $10-400 the half-spread dominates and the snapshot is real;
 (2) the model's ADV is the panel's trailing 7-d USD volume at D-1 (what a backtest would use for day D); (3) ladder/maker fills and 'retired' liquidations are excluded/split.
Change my mind: median ratio model/walk within 0.5..2 in every venue x liquidity tier -> model OK; a tier where the model is > 2x off -> c quantifies the cost-line error.
L3S a/b/c done (is3_l3s.py, l3s_a/b/c.json, data/is3/l3s_fills.parquet): 2,363 live taker fills, walk median .7-.75 bp vs model 1.6 (BN) / 4.8 (HL). Shape matches (ADV slope -.58/-.46 vs -.5),
 level ~2x high; HL size slope +.2. Re-costed 2025-26: costs drop .65-2.2 %/yr (HL blend most, SR +.08). Model kept (conservative, never under-states). CLOSED OPEN (measured).

## X1U fspread_hold@pair on the live universe and a cold start (think-through 19:0x UTC 11-27, before any run)
Source: X1V side fact (4.2 of 7.4 live pairs = the backtest's). Live (kripto/venue_pair.py): universe = HL top-60 by 24-h notional AND BN top-60 (+ held), Binance funding from a cache
 that started 2026-09-13 (60 d before the first fetch, then grows), so the hysteresis path started ~09-27 and new coins start later. Research: every coin with funding on both, path since 2023.
Two differences: (i) UNIVERSE: live cannot see mid-cap pairs outside either top-60 (e.g. VVV: research's longest holding, not in live); research's top-20-by-volume filter is computed within
 the eligible set, so the live set is a stricter, more liquid subset; (ii) PATH: a cold start picks the |s| leaders of the day; the continuous run still holds older pairs whose spread is smaller
 but same-signed (hysteresis). Unstated: the carry of the pairs only research holds is the question; costs of the restart; whether holdings converge.
Change my mind: live-universe net %/yr within 1 %/yr of research in 2025-26 and paths converge in < 60 d -> no action; else the live book's expectation in STATUS/notes is the live-universe number.
X1U a/b/c done (is3_x1u.py, x1u_a/b/c.json): live-universe proxy (held legs kept) = research (4.2 vs 4.1 %/yr 2025-26, overlap 92-99 %); forcing exits on list drops would cost 1.8 %/yr (live doesn't).
 20 cold starts: overlap 50 % d0 -> 90 % d60, -0.3 % net once. Live replay from the 09-27 cache start matches 70 % of live pairs (continuous 54 %); funding inputs identical to the bp. CLOSED OPEN (explained).

## LSV listing_short sizing: new-coin vol under-estimated (think-through 19:0x UTC 11-27, before any run)
Source: backlog T2b (c); BNH (listing_short = the HL main book's edge). No chat records. Code fact: vol_target uses returns(panel).fillna(0) over 60 d, so a coin listed a days ago
 has 60-a zero returns in its window: its vol is estimated at ~sqrt(a/60) of the truth; listing_short holds only coins aged 2..61 d, so the ex-ante book vol is biased low and the scale
 goes UP until max_gross 1.5 binds. beta_to needs 20 d (young coins: NaN beta). Who pays: nobody; this is risk. A short in a 3-day-old coin is the riskiest position the book has (squeezes).
Unstated: (1) if max_gross binds nearly always, the vol target is inert and the 'fix' is a gross choice (then it is a sizing parameter, judged by realised vol, not SR); (2) a floor changes
 WHICH days are big (more gross when names are older), which could cut the squeeze tail; (3) explore bnall 2021-23 only; HL is the held-out venue.
Change my mind: realised book vol >= 1.5x target or gross at the cap > 50 % of days -> the estimate is broken and b's floors are worth testing; else the bias is harmless.
LSV a/b done (is3_lsv.py, lsv_a/b.json): zero-filled vol under-estimates new coins 4x (age 1-7 d) -> 0.9x (31-61); book vol 25-27 % vs 20 target, cap never binds. Floors on bnall 2021-23:
 fixed 150 % vol on target, worst-10 -4.7 -> -3.6 % but SR .18 -> -.01; own-days SR .35 but worse worst days: both FAIL. c skipped. CLOSED OPEN (harmless: main_scale fixes book vol).

## FST Binance 8-h funding settlement drift (think-through 19:1x UTC 11-27, before any run)
Source: backlog T13 (funding settlement seasonality); E2/E2B (execution clock of the BN daily books). No chat records.
Mechanism: funding is paid only by positions open AT 00/08/16 UTC. When the rate is large, the paying side (longs if positive) can close just before and reopen just after: price pressure
 against the payer in the last hour(s), reversal after. Arbitrageurs (basis traders) do the opposite, so any effect should scale with |rate| and shrink over the years.
Unstated: (1) the rate is mostly known before settlement (premium average): use the PREVIOUS print as the causal signal, the current print only as a check; (2) market-relative returns
 (minus the 82-coin equal-weight hour return) to remove clock effects; (3) placebo = the same coin's hour 4 h earlier (no settlement for 8-h coins); (4) only 0/8/16 settlements, coins on 4-h
 intervals that day excluded; (5) explore = 2021-23, coin half 0; at 1 h holding no taker trade survives (26 bp ladder): the only use is an execution tilt (c) or a maker timing rule.
Change my mind: pre-settlement return against the payer > placebo with a dose in |rate| in every explore year -> b/c; else DEAD/FEATURE with MDE.
FST a/b/c done (is3_fst.py, fst_a/b/c.json): no settlement drift (pre/post hour vs 4-h-earlier placebo diff -0.2/+0.0 bp, MDE 0.5; no dose; xs extremes 2-4 h = placebo, MDE 2-3.6).
 Mechanical deferral of payer-side opens past 08:00: flow@bn +0.23 %/yr (2026 .09), blend .11: 0.8 bp/moved unit vs ~5 bp drift noise. CLOSED DEAD.

## KSW kill switch -25 % from peak: false alarms vs power (think-through 19:1x UTC 11-27, before any run)
Source: config/risk.json kill_drawdown .25 (every book), design.md (flatten + halt until a review). No chat records. Not a signal: a risk-rule audit with a general criterion.
Question: at each main book's live sizing, how often does -25 % fire if the backtest edge is real (false alarm: it halts a good book, and in a real account a halt locks in the loss),
 and how fast does it stop a dead or broken book (power)? A stop that fires on a good book about as often as on a dead one is noise. The other stop is design §4's demotion (live 60-d SR < 0).
Unstated: (1) daily closes under-state intraday troughs (the live watcher marks every 20 s): report daily and add the worst intraday/close gap where the bn 1h panel allows; (2) block bootstrap
 (30-d blocks) keeps vol clustering; (3) main_bn = 0.5 flow@bn + 0.5 blend_nested@bn x main_scale 1.156, main = blend x .871, main@pair = fspread_hold x .5; the ladder sleeve is ignored.
Change my mind: P(kill | real edge, 2 y) > 10 % or P(kill | zero edge, 2 y) < 30 % -> the threshold is mis-set for its job -> backlog proposal (vol-scaled). Else keep and write the numbers.
KSW a/b/c done (is3_ksw.py, ksw_ab/c.json): -25 % kill: 2-y P(kill) real edge 11-13 %, zero edge 72-81 %, -0.5 SR 90-92 %; k x vol: 1.0 15/75-84, 1.25 4/50-65. Pair book: never (vol .8 %),
 its risk is per account. Backlog KS1 (vol-scaled kill 1.25 x target + per-account guard for main@pair), design change for a research session. CLOSED OPEN (measured).

## PBT fspread_hold@pair entry timing by the HL-BN basis (think-through 19:1x UTC 11-27, before any run)
Source: X1C a (|basis| on held pair-days p50 5 bp, p99 32). No chat records. A pair short HL / long BN (O = +1) gains price P&L if HL is rich at entry and the basis closes: P&L ~ -O x d(basis).
Who pays: whoever pushed one venue's price away (HL retail longs chasing, paying the funding that made s > 0): the same crowd that creates the carry may also make HL rich.
Unstated: (1) signed basis relative to the coin's own 30-d median (structural offsets: index definitions, kPEPE units); (2) daily closes at 00:00 vs live fills at 00:13: a basis that closes within
 minutes is not capturable: report d+1 and d+3 separately; (3) waiting costs carry (~1.6 bp/day per pair in 2026) and slots; (4) explore = entries 2023-05-15..2024-12-31.
Change my mind: trip price P&L rises monotonically with signed entry basis and the top-vs-bottom quintile gap > 20 bp per trip -> b; else DEAD-ish (basis too small vs carry).
PBT a done (pbt_a.json): 89 explore trips, signed entry basis quintiles -> trip price P&L -19.6 .. +11.0 bp/leg unit (Spearman .53; q4-q0 +36/+29 by year); half of it reverts on day 1.
 Reality check on 40 live pair trades: fill-minute basis vs the 00:00 close basis Spearman .57, median |diff| 4.0 bp = the median |basis| (4.5): the daily signal is only partly capturable.
PRE-STATED (b, unchanged from the queue): open an eligible pair only when sb >= 0 (signed basis >= its 30-d median) or after waiting k in {2, 5} days; explore 2023-05-15..2024-12-31;
 PASS = net >= live + 0.5 %/yr at gross 2, SR not lower, better in 2023 AND 2024. Upper bound (fills at the close basis).
PBT b/c done (pbt_b.json): wait <= 2 d -0.4 %/yr, <= 5 d +0.46 (2024 worse): FAIL. Diagnosis: ~1-1.5 bp of equity per improved trip, eaten by carry/slot changes, partly invisible at 00:13. CLOSED OPEN.

## HLI HL main book when listing_short is idle (think-through 19:2x UTC 11-27, before any run)
Source: BNH; 11-27 check (research and live listing_short both hold nothing; live = research, so not a pipeline fault). No chat records.
Mechanism: listing_short needs a stream of new HL perps with >= $1M 7-d volume; HL lists in waves (meme/airdrop seasons). When none qualify, the blend's sum is lowvol + tsmom only and
 the book-level vol target scales them UP to the full 25 %: the book becomes a different, weaker strategy (no_listing_short SR 1.06 in BNH) at full risk.
Unstated: (1) whether the full rescale is right (equal-risk would leave listing_short's share in cash); (2) the idle share is the forward-looking fact: if HL listings dry up, the headline
 SR is the wrong expectation; (3) the $1M floor may cut events in quiet months, but changing it is a research-session WF, not this item.
Change my mind: idle-day SR of the blend < 0.5 AND idle share rising in 2026 -> STATUS must quote the idle-spell expectation; cash-on-idle better than rescale -> backlog proposal.
HLI a/b/c done (is3_hli.py, hli_a/b.json): listing_short idle 21 % of 2026 days; qualifying HL listings 69/64/57/10 per year (2026 to Sep); $1M floor drops only 21 weaker events.
 Idle-day blend SR -1.8 (n.s.); cash-on-idle 1.39 vs 1.34 -> backlog HLI2. CLOSED OPEN (explained).

## TSH tsmom leg of the HL main book (think-through 19:2x UTC 11-27, before any run)
Source: BNH (tsmom +50 % of the HL blend's P&L, yearly .21/.05/.00/.24 attributed), nested log (tsmom kept at expanding SR .39, the 3rd pick). No chat records.
What it is: per-coin trend (7-56 d blend), top-20 by volume, NOT market-neutral: net exposure = the sum of the coins' trend signs, i.e. mostly a market-timing bet with alt beta.
Who pays: late trend-followers / forced sellers in crashes (crisis alpha) - if real it should pay in BTC's worst weeks (convexity) and hedge listing_short's squeeze days (alt rallies).
Unstated: (1) since HL listing flow fell (HLI), tsmom is half the HL book in idle spells; (2) a refit could drop it (3rd pick at .39): which strategy is 4th matters for the 2027-01-02 refit.
Change my mind: tsmom earns its P&L in BTC's worst/best weeks (convex) and is negatively correlated with listing_short on its worst days -> keep is well-motivated; if its P&L is net-long beta
 in bull months only, it is an alt-beta leg the book could get cheaper.
TSH a/b/c done (is3_tsh.py, tsh_ab/c.json): tsmom HL = convex alt-trend (BTC worst-20 weeks +3.1 %/wk, best +1.9, others -0.3), alts carry it, net exposure ~0, hedges listing_short's
 worst days (+0.5 vs -4.7 %). Nested pool 11-27: ls 1.36, lowvol .71, tsmom .50, xsmom_k .30. CLOSED OPEN (kept).

## F0C cash-on-idle vs random day masks (think-through 19:2x UTC 11-27, before any run)
Source: HLI a. Mechanism: when listing_short is empty, the vol target re-inflates lowvol + tsmom; leaving the third in cash keeps their risk constant. Any exposure cut on a book with a positive
 drift lowers return; on a book whose idle days are bad it helps: the F0 question is whether THOSE days are worse than random days. Idle days are clustered (spells), so circular shifts keep runs.
Unstated: on explore 2023-24 only ~48 idle days (low power: say so); the full-sample number was seen in HLI a.
PRE-STATED: PASS = dSR > 0 at >= 95th pct of 200 random masks (explore), then one confirm run on hlu_confirm after L.prereg.
F0C a done (F0C__hlu_explore.json): cash-on-idle dSR +.06 = 54th pct of random day masks: exposure effect. b skipped, HLI2 closed. CLOSED OPEN.

## BNB main_bn legs (think-through 19:2x UTC 11-27, before any run)
Source: L3S c (flow@bn 2025-26 SR .49, blend_nested@bn .73), KSW (mix SR 2.02 in-sample). No chat records. main_bn = 0.5 flow@bn + 0.5 blend_nested@bn (x main_scale 1.156), not re-vol-targeted:
 a leg's contribution is linear (0.5 x 1.156 x its weights). Question as BNH: which leg carries the alternative home of the $1,000, in which years; is flow's fade costs, funding or price?
Unstated: bnall 2021-23 is also where both legs were chosen (in-sample; flow params = WF fold choice): the by-year view is descriptive only; the 2025-26 numbers are the closest to forward.
Change my mind: if one leg carries > 80 % of 2024-26 P&L and the other is ~0 net of costs, STATUS should say main_bn is effectively one strategy.
BNB a/b/c done (is3_bnb.py, bnb_ab/c.json): main_bn mix SR 1.83 (2025 .59, 2026 1.16); legs 45/55 % of 2024-26 P&L; 2025-26 price ~0 (flow) / -10..-16 % (blend), funding +9..+23 % carries both.
 Nested bnall pool 11-21: carry_trend 1.33, carry 1.31, xsmom 1.25, tsmom 1.17. CLOSED OPEN. (bnall is refreshed weekly: ends 11-21, not a fault.)

## CRB carry legs of blend_nested@bn: funding received vs price lost (think-through 19:2x UTC 11-27, before any run)
Source: BNB b. Mechanism: carry shorts names whose longs pay most and longs names whose shorts pay; the payers are crowded for a reason (trend, squeeze, listing hype), so price moves
 against the carry book: it is paid to warehouse crowding risk. At the extremes (deeply negative funding = a crowded short being squeezed, or a runaway long) the price risk may exceed the carry.
Unstated: (1) funding is known (7-d trailing); the price loss is the cost; dose by |funding| decile per side; (2) the extreme decile may be where most funding comes from (removing it costs carry);
 (3) explore 2021-23 only for the filter (c), pre-stated now: drop coin-days in the top |7-d funding| decile of the top-30 universe, F0 'apply', 200 masks, dSR > 0 >= 95th pct and per year.
Change my mind: a clear dose (price loss/funding ratio > 1 in the top decile, < 1 elsewhere) in every year -> c is motivated; flat -> carry's price cost is uniform, no filter.

## FLD flow@bn signal decay (think-through 19:3x UTC 11-27, before any run)
Source: BNB b (flow's price P&L ~0 in 2025-26, +19..+38 %/unit-yr in 2021-24). No chat records. Signal: 3-d taker imbalance (2 x taker buy - volume)/volume, cross-sectional rank, top-30.
Mechanism claimed: split metaorders keep coming (continuation). Decay candidates: (i) more market makers/algos read the same public taker split (crowded), (ii) the edge moved to faster
 horizons (priced within the day), (iii) regime: 2025-26 alt bear + chop. Unstated: IC is the pre-cost test; long vs short leg; by liquidity tercile (the thin third may still work).
Change my mind: IC (next-day, market-relative) ~0 in 2025 AND 2026 in all terciles -> flag for the §4 retirement check; IC alive but P&L ~0 -> costs/sizing; one year only -> regime.
FLD a/b/c done (is3_fld.py, fld_ab.json): flow IC1 2021 .034 (t 2.4), then .005/-.009/.015/-.019/.010; liquid tercile +.04-.05 in 2022/24 only; longs paid in bull years only.
 Recent return = funding. Flagged for §4 live check. 3-d IC sign oddity in 2023 unresolved (not used). CLOSED OPEN.

## VRT venue routing of directional legs by funding (think-through 19:3x UTC 11-27, before any run)
Source: fspread_hold (HL short leg on 95 % of pair-days: HL longs pay more), TSH (HL tsmom longs pay 3.5-12 %/yr). Mechanism: HL retail is net long and pays more funding than Binance;
 a directional book that is long a coin can hold that long on Binance and its shorts on HL (where shorts receive more): same price exposure, better carry. Who pays: HL's crowded longs.
Unstated: (1) only coins on both venues can be routed (coverage); (2) the choice must be made from trailing funding (known), scored on realised; (3) costs: BN fee 5 vs HL 4.5 bp, basis at
 trade, extra trades when the best venue flips, and two accounts with no netting (margin, per-account drawdowns as in X1C); (4) the price series differ slightly (basis drift) - ignore in a,
 measure in b. Change my mind: routed saving >= 1 %/yr net of b's costs on the HL main book -> design backlog item.
VRT a/b/c done (is3_vrt.py, vrt_a.json): HL book funding -12.3 %/yr on HL vs -7.8 all-BN vs -3.5 routed; net of venue-switch costs +14 / +7.2 / +1.6 / -1.6 %/yr (2023..26): the gap closed. CLOSED OPEN.
CRB c done (crb_c.json, unit is3-crbc): dropping the top |funding| decile: carry dSR -.38 (1st pct of random), carry_trend -.15 (16th): FAIL. CLOSED OPEN: the extreme decile is the edge.

## LSB new-listing shorts on Binance (think-through 19:3x UTC 11-27, before any run)
Source: HLI (HL listings dried up in 2026), LVH/HLU1 (BN-only names). Mechanism: post-listing supply overhang (airdrops, unlocks, early holders selling to late longs), same as HL's listing_short.
Binance lists far more perps; if the decay holds there in 2025-26 it can replace HL's dry flow inside main_bn. Unstated: (1) BN-only listings are thinner and squeeze-prone (LVH: BN-only shorts
 pay -92 %/yr funding in lowvol) -> split by HL-listed at the time; (2) event P&L excludes funding here (bnall has funding; add it: shorts in new listings often pay); (3) equal-weight events,
 clustered by listing month. Change my mind: 2025-26 BN events mean > 0 AND median > 0 with funding -> backlog WF item.
LSB a/b/c done (is3_lsb.py, lsb_ab.json): BN listings 5.7/month in 2026 (HL ~1); event median +22..+41 % every year, mean squeezed (2021 -79 %, 2025 +4, 2026 +9 %); HL-listed vs BN-only no stable sign.
 Backlog LSB2 (research WF in main_bn). CLOSED OPEN.

## FLQ flow@bn on the most liquid names (think-through 19:3x UTC 11-27, before any run)
Source: FLD (liquid-tercile IC +.04/+.05 in 2022/2024, thin ~0). Mechanism: metaorder splitting by funds/algos is visible in the liquid majors' taker flow; in thin names taker flow is
 retail noise and pumps. Unstated: top-10 by volume ~ BTC/ETH/SOL/XRP/DOGE...: fewer names = more concentrated book (vol target scales up), beta hedge matters more; I saw the tercile ICs of
 2024-26 in FLD, so b is a weak confirm (stated). PRE-STATED (a): top_n 10 vs 30, lookback 3, cap .05, bnall 2021-23: PASS = SR higher pooled AND in 2 of 3 years.
FLQ a done (flq_a.json): flow top-10 SR .67 vs top-30 1.58 on 2021-23: FAIL. b skipped. CLOSED OPEN.

## LSP listing_short as a book on bnall (think-through 19:3x UTC 11-27, before any run)
Source: LSB; the 11-09 note (bnall WF 1.08 was BTC-leg P&L, corr BTC .63; SR .44 at band .005). Mechanism as LSB; the book shorts every qualifying listing equally and hedges with long BTC
 (beta 1 assumed for coins younger than 20 d). If new listings' beta > 1 and they fall with the market, the hedge leg's P&L carries the book in bull years: an artifact, not the decay.
Unstated: the split shorts vs BTC leg is the test; the squeeze tail (LSB: means crushed by a minority) shows as worst days; the 1/3-risk add to main_bn is descriptive only.
Change my mind: 2024-26 shorts-leg P&L > 0 every year net of costs and corr BTC < .3 -> LSB2 go; else LSB2 note why not.
LSP a/b/c done (is3_lsp.py, lsp_abc.json): bnall listing_short book SR .18 (2025 -.40, 2026 -.33); alt shorts lose in 2024-25, the BTC leg made 2023-24; squeezes (MARSCOIN) set the tail.
 LSB2 needs a squeeze control first. CLOSED OPEN.

## SQZ what predicts a listing short's squeeze (think-through 19:4x UTC 11-27, before any run)
Source: LSB/LSP. Who squeezes a new listing: a thin float (most supply locked), crowded shorts (perp opened before spot liquidity), and a narrative bid; market makers lift the book.
What should precede it: rising volume into a rising price (fuel), a price far above its post-listing low (momentum already turned), shorts paying (negative funding, but LSF: funding as an exit
 = random), young age (float thinnest), small dollar volume rank. State -> distribution: the next-7-d left tail of the short's P&L by feature quintile, dose curves, by explore year.
Unstated: equal-weight daily book: an exit on a squeeze signal costs the round trip and the decay of names that do NOT squeeze; judge in b against random masks.
Change my mind: a feature with a monotone left-tail dose (top quintile P(loss > 20 %) >= 2x bottom) in all 3 explore years -> b. Else SQZ OPEN, LSB2 stays parked.
SQZ a done (sqz_a.json): off_low (how far above its post-listing low) top quintile = the squeeze state: P(loss>20 %/7 d) 17 % vs 7-10 %, every explore year (1.7-1.9x the bottom, 2-2.5x the rest).
 Deviation, stated: my 2x-vs-bottom bar is missed narrowly (U-shape); I run b anyway because b was designed to take the best feature from a, and F0 + the held-out 2024-26/HL runs are the line.
PRE-STATED (b): block (exit / no entry) listing_short shorts whose off_low >= 0.433 (explore pooled 80th pct), F0 'apply', bnall explore 2021-23, 200 random masks;
 PASS = dSR > 0 at >= 95th pct AND dSR > 0 in 2021, 2022, 2023.
SQZ b done (sqz_b.json, unit is3-sqzb): off_low block dSR +.32 vs random median +.25 (60th pct): FAIL; c skipped. CLOSED OPEN; LSB2 parked.

## FRG funding regime vs the carry-earning books (think-through 19:4x UTC 11-27, before any run)
Source: BNB, CRB, VRT. Mechanism: carry income needs crowding (leveraged longs paying, or crowded shorts paying); crowding is a market regime (bull euphoria, meme seasons) that persists
 for months. If the state persists and the books' income follows it, their forward expectation should be quoted per regime, and a dry regime explains a weak live month without a bug.
Unstated: monthly sampling = few independent points (~70 months bnall, ~42 pair): descriptive, rank correlations, no rule. The state must be known at the month start.
Change my mind: rank corr(state_m, carry income_{m+1}) > .5 and AR(1) of income > .5 -> regime table goes to STATUS; else note.
FRG a/b/c done (is3_frg.py, frg_ab.json): next-month funding income vs market median funding: BN carry books rho -.42..-.48 (crowded shorts pay in low regimes), pair +.61; AR(1) .5-.66;
 BN net not forecastable. State now low (24th pct) -> pair book income ~.36 %/month. CLOSED OPEN.

## KSA per-venue-account drawdowns of main@pair (think-through 19:4x UTC 11-27, before any run)
Source: KSW, X1C a. The pair book is hedged across two accounts that cannot net: a rally loses on the HL short leg's account while the BN long leg's account gains; the losing account can hit
 margin trouble although the book is flat. The book-level -25 % kill never sees it. Unstated: account equity = half the capital each (alloc .5 -> 1.0x leverage per account); real transfers
 between venues take time and cost; the guard must not fire on ordinary alt rallies too often. Change my mind: P(account DD <= -50 % in 2 y) >= 5 % without transfers -> a transfer rule is
 required before funding main@pair; write it to KS1.
KSA a/b/c done (is3_ksa.py, ksa_abc.json): pair accounts without transfers: P(-50 % in 2 y) >= 90 %, historical path liquidates one; 'rebalance at 70 %' -> worst -29 %, 14 transfers/yr. KS1 updated. CLOSED OPEN.

## CRS carry's extreme-decile longs (think-through 19:4x UTC 11-27, before any run)
Source: CRB. These are coins whose shorts pay 1-2 %/day: a crowded short in a falling coin. The carry long collects the funding; it loses when the coin keeps falling (shorts were right:
 unlock/insider selling) and wins when shorts capitulate (squeeze). Unstated: the losers should be coins still in a fresh downtrend (close near the 30-d low, falling volume = no buyers),
 the winners those already off the lows with rising volume. Change my mind: a feature whose worst quintile has a next-7-d mean below -5 % with a dose in every explore year -> b.
CRS a done (crs_a.json): only 'funding fading' (f3/f7 bottom quintile) is same-signed every year (-5.2/-2.8/-2.6 % next 7 d vs ~+1 % others); my -5 % bar missed. Deviation, stated: b runs once
 anyway (as in SQZ) because b takes the best feature from a by design; F0 + 2024-26 are the line.
PRE-STATED (b): block carry LONGS in the top |7-d funding| decile when f3/f7 < 0.443 (explore 20th pct), side +1, carry on bnall explore 2021-23, 200 random masks (circular shifts of the
 mask per coin: on-share kept, but shifted blocks may land outside the decile: a weaker null, stated). PASS = dSR > 0 at >= 95th pct AND dSR > 0 in 2021, 2022, 2023.
CRS b done (crs_b.json, unit is3-crsb): dSR -.01, 36th pct: FAIL; c skipped. CLOSED OPEN.

## TFF tsmom HL longs vs extreme HL funding (think-through 19:5x UTC 11-27, before any run)
Source: TSH, VRT. A trend long in a coin whose HL longs pay heavy funding is a crowded long: either the trend continues (funding is the price of momentum) or the crowd is the top.
Unstated: funding paid is certain, the price edge is not; at the top quintile funding can be 50-100 %/yr. hlu_explore only (2023-04..2024-12); HL 2025-26 kept for c.
Change my mind: top-quintile longs' next-day price P&L < their funding paid in both explore years, with a dose -> b.
TFF a done (tff_a.json): tsmom HL top-funding longs: price +87/+33 vs funding -25/-24 bp/unit-day (2023/24): trend pays for funding; b/c skipped. CLOSED OPEN.

## PAC live per-venue account equity of the pair books (think-through 19:5x UTC 11-27, before any run)
Source: KSA. The paper ledger keeps one equity per pair book; real money would sit in two accounts. Reconstruct each venue's P&L from fills (positions), funding rows (per leg) and daily
 closes from the live caches (venue_pair.live_panel: the same closes the book trades on). Note already: funding per venue since 11-12 = HL legs -$39, BN legs +$59 (both venues' funding
 negative in Nov: the BN longs receive, the HL shorts pay; FRG: low-median regime). Change my mind: live divergence outside KSA's 15-d distribution -> a model error to fix first.
PAC a/b/c done (is3_pac.py, pac_a.json): live shadow pair accounts +28 / -27 % by 11-24 (book +$9); at alloc .5 ~ +/-14 % = 12.5th pct of KSA's 13-d range; 70 % transfer due by 11-20. KS1 spec. CLOSED OPEN.

## OVL the three main books together (think-through 19:5x UTC 11-27, before any run)
Source: KSW, BNB, BNH. If the owner funds more than one home, what matters is whether the books share bets: main (HL listing shorts + lowvol + tsmom) and main_bn (flow + carry/xsmom) both
 short weak alts and both hold carry; main@pair is hedged. Unstated: backtest correlations understate crash co-movement (look at the worst days); coin overlap by same-sign gross.
Change my mind: corr(main, main_bn) > .5 or most of the worst days shared -> say in STATUS that two homes are one bet.
OVL a/b/c done (is3_ovl.py, ovl_ab.json): main / main_bn / pair corr .05-.08, worst days not shared; main+main_bn SR 2.07 mdd -10.5 % vs alone 1.28/-19.8, 1.74/-13.4. CLOSED OPEN.

## HLD HL listing drought vs a data blind spot (think-through 19:5x UTC 11-27, before any run)
Source: HLI. Our HL universe comes from metaAndAssetCtxs = the main perp dex. If HL's new listings in 2026 went to builder-deployed dexes (HIP-3) or the main dex listed many coins that
 never reached $1M, listing_short is blind or starved, not facing a dry market. (a) uses only files on disk; (b) needs a few public info calls. Change my mind: main-dex listings per month
 fell like the qualifying ones -> drought on the main dex; builder dexes with >= $1M coins -> blind spot.
HLD a done (inline, hld_a.json): no coverage gap (179 main-dex coins all have files); main-dex listings 54/59/51/8 per year (2026: 8, 7 reached $1M): the main-dex drought is real. b (builder dexes) next session.
HLD b plan: public HL info endpoint only, kripto.hl.HL (min_interval 3 s): perpDexs once, then metaAndAssetCtxs per builder dex (dex=<name>); count perps and 24-h notional volume. Read-only, no keys.
HLD b/c done (is3_hld.py, hld_b.json, 11 public info calls): builder dexes = stock/index perps (xyz $4.1B/day), no new crypto tokens: the HL crypto listing drought is real. CLOSED OPEN.

## XST blend_nested@bn 3rd slot: xsmom vs tsmom (think-through 19:5x UTC 11-27, before any run)
Source: BNB c (pool 11-21: xsmom 1.25, tsmom 1.17), TSH (tsmom convex on HL). Descriptive only: the nested rule decides the refit. Question: what changes in main_bn's risk if the rule swaps
 them: tsmom (directional trend, convex) vs xsmom (market-neutral momentum). Change my mind: n/a (verdict note only).
XST a/b/c done (is3_xst.py, xst_ab.json): tsmom convex (BTC worst weeks +2.4 %/wk) and hedges carry's worst days; blend with tsmom SR 1.40 / mdd -19.9 vs xsmom 1.28 / -16.7 (2023-26). CLOSED OPEN.
FLB a/b/c done (flb_ab.json): known-answer tests pass; 2023 3-d IC vs daily lags = rank-of-sum vs sum-of-ranks (fat tail), not a bug. CLOSED OPEN.

## LSW listing shorts weighted by inverse own-days vol (think-through 00:5x UTC 11-28, before any run)
Source: LSP (bnall equal-weight book SR .18; squeezes like MARSCOIN set the tail), SQZ (blocking the squeeze state = random), LSV (zero-filled vol under-estimates young coins 4x). No chat records.
Mechanism: equal weights give a 300 %-vol micro-float the same short as a 90 %-vol name; the squeeze tail is a few very volatile names. Inverse-vol puts the risk budget where the decay is
 steadier. Unstated: (1) the decay may live IN the volatile names (high vol = overhang being sold), then inverse-vol cuts the edge with the tail; (2) vol is only known after 3 own returns:
 before that the name keeps relative weight 1 (stated choice); (3) the weighting changes the mix, the book-level vol target rescales gross, so the test is SR, not size.
Placebo: the same relative weights permuted across the day's eligible names (keeps concentration, breaks the vol link). Explore bnall 2021-23; HL is the held-out venue.
Change my mind: SR above equal weight in 2021, 2022 and 2023 AND >= 95th pct of 200 permutations -> b.
LSW a done (is3_lsw.py, lsw_a.json): replication of listing_short exact; inverse own-days vol SR .24 vs .18, years +.23/+.26/-.25, 73rd pct of 200 permutations; worst-10 mean -4.56 vs -4.67 %:
 FAIL. The tail is not in the already-volatile names. b skipped; c: listing shorts stay HL-only (LSB2 parked; 3 squeeze controls failed: SQZ, LSV, LSW). CLOSED OPEN.

## PRB partial rebalancing of the HL main book (think-through 01:0x UTC 11-28, before any run)
Source: mandate (costs bind on HL), T1c (EMA of the tsmom signal: DEAD). Mechanism (Garleanu-Pedersen aim portfolio): when the target moves a little every day (vol-target rescaling, tsmom
 drift, beta-hedge noise), trading the full gap pays the spread on noise that later reverses; trading a fraction lam of the gap cuts turnover more than it cuts signal, IF the signal's
 alpha decays slower than the noise (T9B: daily books' alpha accrues over 24-48 h, so a 1-2 day lag costs little). Unstated: (1) listing_short entries are events: lam<1 delays the entry
 and the early decay (LS1: days 1-14 carry the most) may be lost: that is the risk to watch per leg; (2) the band .005 already filters tiny trades: the gain must beat the band, not zero;
 (3) a smaller turnover lowers the realised exposure a bit: compare net SR, not return. Explore HL 2023-03..2024-12; 2025-26 held out. Live book = blend(listing_short, lowvol, tsmom).
Change my mind: a lam<1 with net SR >= lam=1 in 2023 AND 2024 -> b.
PRB a done (is3_prb.py, prb_a.json): lam .33 net SR .87/.93 vs .87/.75 (2023/24), costs 11.1 -> 5.7 %/yr, pre-cost SR 1.21 -> 1.11. PRE-STATED (b): lam .33, ONE run HL 2025-26; PASS = net SR >= lam 1 pooled AND 2025.
PRB b PASS (prb_b.json): HL 2025-26 lam .33 net 1.94 vs 1.86, costs 7.0 -> 3.4 %/yr. c (prb_c/prb_d.json): bnall fast books lose (blend_bn 2.10 -> 1.84, flow 1.60 -> 1.34); HL band .01: better 2024-26,
 worse 2023; band .05 ($200) worse every year. Mechanism holds: pays only where alpha decays slower than target noise (HL legs) and the band is small. CLOSED OPEN -> backlog PRB2 (shadow variant).

## HBL HL listing_short: shorts vs BTC hedge leg, young-coin beta (think-through 01:0x UTC 11-28, before any run)
Source: LSP (on bnall the 2023-24 profit was the BTC hedge leg), BNH/HLI (listing_short = the HL main book's edge). beta_to needs 20 d, so coins younger than 20 d are hedged at beta 1.
Mechanism: the HL main book's claim is 'new listings decay vs BTC'. If the book's P&L is mostly the long BTC leg in up years, it is a disguised long-BTC bet and its SR is regime luck.
Unstated: (1) new listings may have beta > 1 (thin, retail) -> hedge too small -> the short legs lose in rallies and the book is net short the market; or beta < 1 (idiosyncratic) -> the
 BTC leg is over-sized and long the market; (2) the leg split must include funding per leg (HL shorts in new listings often RECEIVE funding). Change my mind: BTC leg >= half the net in
 any year -> say in findings/STATUS that the HL edge is partly beta; pooled young beta outside 1 +/- .3 -> c.
HBL a/b done (is3_hbl.py, hbl_a/b.json): leg split exact; corr BTC ~0, 2024 profit = alts lagging a BTC rally. Young-coin beta 1.3-1.46 both venues (down 1.5-1.6). PRE-STATED (c): young beta 1.35 frozen, ONE run HL 2025-26, PASS = |corr| not larger AND SR >= beta-1 SR - .10, both books.
HBL c PASS (hbl_c.json): young beta 1.35, HL 2025-26: listing_short 1.71 vs 1.77 SR, corr +.01 vs -.04; blend 1.79 vs 1.86, corr -.07 vs -.09. Small; the beta-1 SR edge = net-short beta in a falling
 BTC year. CLOSED OPEN -> backlog HBL2 (apply as a risk fix in a research session, not as an SR gain). Note: LSP's 'BTC leg made 2023-24' is a leg-accounting artifact of a hedged spread.

## PRL per-leg costs of the HL main book, partial rebalancing on the slow legs only (think-through 01:0x UTC 11-28, before any run)
Source: PRB (whole-book lam .33: costs halved, pre-cost SR -0.1 on explore). Unstated in PRB: the listing leg is an event book (enter at day 2, exit at day 61): lam .33 delays both, and the
 decay is front-loaded (LS1 b); tsmom/lowvol targets drift slowly, so their trades are mostly noise. Who pays the noise: our spread. Per-leg contributions = the book's final weights split by
 each leg's share before the vol-target scalar (exact if scheduled() is a row scalar: checked in code). Standalone leg costs ignore netting between legs: report the netting share.
Change my mind: slow-legs-only lam .33 net SR >= whole-book lam .33 in 2023 AND 2024 -> c.
PRL a done (is3_prl.py, prl_a.json): split exact; tsmom pays 3-8 %/yr of costs (turnover 35-64x), listing 2-4, lowvol 1-4; book 5-14 %/yr.
PRL b PASS (prl_b.json): slow-legs lam .33 .95/1.01 vs whole .87/.93 vs lam1 .87/.75; pre-cost 1.25. PRE-STATED (c): ONE run HL 2025-26, PASS = slow33 >= whole33 and >= lam1 pooled, >= lam1 each year.
PRL c PASS (prl_c.json): HL 2025-26 slow33 2.10 vs whole33 1.94 vs lam1 1.86, costs 7.0 -> 4.0 %/yr. Stress (prl_s.json): causality 0; band .01 >= lam1 3/4 (2023 tie .84/.86); 2x cost
 better every year; $200 band .05 worse 3/4. CLOSED OPEN (best of the session) -> backlog PRB2 rewritten: engine option per leg, $1,000 HL main shadow variant.

## HBM young-coin beta in the Binance main books (think-through 01:0x UTC 11-28, before any run)
Source: HBL (young beta 1.3-1.46; hedge_beta fills a NaN 20-d beta with 1.0). The BN books (flow, carry, carry_trend, xsmom) pick from a liquid universe (min_days 30 in universe()), so
 most held coins have a beta; the fill matters only for names < 20 d in a book that does not require history (flow? carry?). Unstated: if the share is tiny the question is closed.
Cached panel only (data/is3/fc1c_bnall_1d.pkl, ends 11-21; nightly window). Change my mind: >= 3 % of gross in NaN-beta coins in some year -> b.
HBM a done (is3_hbm.py, hbm_a.json): BN books' gross in NaN-beta coins <= 0.2 %: irrelevant; HBL2 = listing_short only. CLOSED OPEN.

## PRN per-leg partial rebalancing on the Binance blend (think-through 01:1x UTC 11-28, before any run)
Source: PRL, PRB c. Whole-book lam .33 hurt the BN blend (pre-cost loss > cost saving) because some legs are fast. Carry (funding persists for weeks) and carry_trend should be slow; xsmom
 (lb 28, every 3 d tranches) medium. Unstated: carry's target jumps when funding flips sign (a real signal change, not noise): partial rebalancing delays that exit while paying funding.
Cached bnall only (nightly window). Leg chosen by turnover rule from a before b runs. Change my mind: b net SR >= lam 1 in 2021, 2022, 2023 -> c.
PRN a done (prn_a.json): BN turnover ct 42-74x, carry 36-51, xsmom 18-33; rule picks carry_trend only for b (stated before b).
PRN b FAIL (prn_b.json): ct lam .33 4.09/.01/1.98 vs 4.19/-.13/2.02; cost saving = signal loss. CLOSED OPEN: PRL is HL-specific (tsmom/lowvol turnover is noise there).

## TSB per-leg no-trade band vs partial rebalancing (think-through 01:1x UTC 11-28, before any run)
Source: PRL. A band (trade the full gap only when it exceeds 0.02 per coin) is the textbook alternative to lam: it ignores small noise entirely but jumps fully on big changes. Engine-wise both
 need the slow legs' held weights per coin. Unstated: a 0.02 band at leg level (the legs are ~1/3 of the book) is ~6 % of a leg's typical coin weight; it may freeze small coins' weights for
 weeks (staleness). Not tuning: one pre-stated band; if it loses to lam, lam is the form to build.
TSB a FAIL (tsb_a.json): band .02 1.00/.92 vs slow33 .95/1.01; sub-$10 trades 11 % vs 56 %. c: build lam, band = fallback. CLOSED OPEN.

## VTS vol-target scalar hysteresis (think-through 01:2x UTC 11-28, before any run)
Source: PRB/PRL. vol_target() rescales every row so ex-ante vol = target; the trailing 60-d covariance moves every day, so every position is resized every day by a few %: pure noise
 trades (the scalar carries no alpha). Hysteresis: keep the held scalar until the new one differs by > 10 %. Applied to EVERY vol_target call (component legs and the outer blend), as an
 engine change would. Unstated: (1) after a vol shock the scalar must fall fast (risk): a 10 % threshold still reacts within a day to big moves; (2) the band .005 already skips some of
 these trades; (3) a = the turnover the rule removes (descriptive), b = SR/vol verdict. Change my mind: net SR >= daily in every explore year for HL blend, BN blend, flow, and realised vol
 within 10 % -> c.
VTS a/b FAIL (is3_vts.py, vts_a.json): scalar hysteresis 10 % removes no turnover (+1 %) in HL blend, BN blend, flow; SR diffs noise. CLOSED OPEN.

## SML the $200 HL account (think-through 01:3x UTC 11-28, before any run)
Source: owner 11-10 ($200 twins), PRB/PRL d. At $200 the $10 minimum order = band .05: a coin's weight changes only in 5 % steps. Legs with many small positions (lowvol, tsmom across
 ~20 coins at 1/3 of the book) are mostly frozen or skipped; listing_short (few names, larger weights) survives. Unstated: a frozen leg is not neutral: it holds stale positions (old trend,
 old low-vol picks). Leg contributions = the book's own (is3_prl.legs), each run alone at band .05 (ignores netting, stated). Change my mind: a leg <= 0 net at .05 in 2023 and 2024 -> b.
SML a done (sml_a.json): at band .05 98-100 % of leg changes are skipped (frozen legs, lottery-like years: listing 2025 .02 vs 2.17); lowvol <= 0 in 2023/24 -> b: blend(listing_short, tsmom) at .05.
SML b FAIL (sml_b.json): 2-leg 1.83/1.10 vs 3-leg 1.91/1.00 at .05. CLOSED OPEN: $200 = frozen legs, path lottery; live small: twin is the only evidence.

## PRD dose-response of PRL (think-through 01:4x UTC 11-28, before any run)
Source: PRL. lam .33 came from a 3-point grid; a real noise-filter effect should be a plateau (any lam .25-.5 helps; very small lam starts to lose signal); a knife-edge means luck.
 Descriptive only: no new choice; the held-out years are shown but were already seen (PRB b, PRL c). Change my mind: every lam in [.25,.5] >= lam 1 in all four years -> robust.
PRD a/b/c done (is3_prd.py, prd_ab.json): lam .15-.75 all >= lam1 in 2023-26 (plateau); tsmom-only = cost, lowvol-only = pre-cost gain; both best. CLOSED OPEN; PRB2 lam .33 both legs.

## TSN tsmom HL turnover sources (think-through 01:5x UTC 11-28, before any run)
Source: PRL a (tsmom 35-64x/yr), T1c (EMA signal smoothing halved turnover but HL SR 1.11 -> .34: DEAD) vs PRD (partial rebalancing of tsmom costs no SR). Turnover sources: the trend signal
 (4 lookbacks, tanh: slow), per-coin vol (ann_vol, daily), the gross normalisation (sum |raw| = 1: one coin's change resizes all), and universe churn (top 20 by volume: names enter/exit
 at full size). Unstated: universe churn trades whole positions on rank noise (rank 20 <-> 21): a likely big part. Monthly freezes are causal (first value of the month, held).
 d first-suspects a bug/data difference in T1c vs PRL before any conclusion.
TSN a/d done (is3_tsn.py, tsn_ad.json): tsmom turnover = signal drift (monthly hold -73 %), not vol/universe. T1c fails to replicate: EMA3 .59, lam .21 .75 vs base .46 (2023-26). PRE-STATED (b): book = listing full + lowvol lam .33 + tsmom with monthly-held signal (lam 1), HL explore 2023-24 vs PRL slow33; PASS = >= in both years.
TSN b FAIL (tsn_b.json): monthly signal 1.49/.89 vs slow33 .95/1.01. CLOSED OPEN; T1c smoothing relabelled OPEN (no replication on 2023-26).

## CPB per-coin band .02 on the fast Binance books (think-through 02:0x UTC 11-28, before any run)
Source: PRB c/PRN (lam delays real signal changes on fast books: cost saving = signal loss), TSB (band form). A band ignores small changes (noise: flow's 3-d imbalance wobbles, vol rescaling)
 but executes big ones at once (sign flips, new extremes), so it should lose less signal than lam on fast books. Unstated: a held weight that never crosses the band goes stale (positions
 kept on old signals); flow has ~30 names at cap .05 = weights ~.03-.05: a .02 band is ~half a position, i.e. coarse. One pre-stated band, no grid. Cached bnall (window 01:15-03:30).
CPB a FAIL (is3_cpb.py, cpb_a.json): band .02 flow 1.28 vs 1.60, blend_bn 1.23 vs 2.10 (2021 halves). CLOSED OPEN: BN fast books' turnover is signal under both filters.

## CMB PRB2 + HBL2 together; live min-order rule (think-through 02:1x UTC 11-28, before any run)
Source: PRL/PRD, HBL, TSB c. Two changes to one book can interact (the beta fix moves the BTC leg, which is in no slow leg: lam does not touch it here since the BTC hedge sits inside
 listing_short's contribution). The bigger risk is execution: live skips orders < $10, so lam's many small steps may never execute; the rule 'trade when the gap clears $10' turns lam into
 a hybrid lam+band. Unstated: the gap is measured against the HELD weight (which drifts with price), so stale small gaps eventually trade. All years already seen: descriptive + a spec rule.
CMB a/b/c/d done (is3_cmb*.py, cmb_ab/d.json): PRL + HBL additive. Min-order $10 at $1,000: lam1 .85/.65/2.02/1.59, slow33 .78/.98/2.17/1.81, band02 .99/.94/1.66/1.57.
 Spec rule met 2/4 -> written fallback (band) is not better live (d): DEVIATION stated, spec stays lam .33 + $10 accumulation. CLOSED OPEN.

## PRX frozen replication of PRL on Binance (think-through 02:2x UTC 11-28, before any run)
Source: PRL/PRD. If slow-leg partial rebalancing works because tsmom/lowvol targets carry daily noise, the same legs on another venue's instruments should show it; if it is an HL-panel
 artifact (few coins, 2023-26 regime), it will not. Frozen: lam .33, the same legs, band .005, no change. bnall universe differs (tsmom top 20 by volume, listing events many more).
 PASS (a) = net SR >= lam 1 in 2 of 3 years and pooled 2021-23; b = 2024-26 the same way; c = where it lives.
PRX a/b/c done (is3_prx.py, prx_abc.json): frozen PRL on bnall 3-leg book: 2021-23 .73 vs .81 (FAIL), 2024-26 .52 vs .43; bnall tsmom lam .33 = lam 1 (1.29/1.30). Not a general law: HL-specific
 (HL tsmom noisier). PRB2 prior lowered to medium; forward days decide. CLOSED OPEN.

## HTN why HL tsmom turns over ~100x (think-through 02:3x UTC 11-28, before any run)
Source: PRX, TSN. tsmom weight = tanh trend / ann_vol, normalised to gross 1 over the top-20-by-volume universe. On HL the top 20 reach thin, high-vol coins whose trend signal and vol both
 swing daily, and the gross normalisation spreads each coin's swing over all weights. bnall's top 20 are deep majors. Unstated: if turnover concentrates in the high-vol tercile, PRB2's gain
 is a property of the coin set (lasting while HL lists thin coins), else a panel accident. a is descriptive; b uses HL listing dates on bnall.
HTN a/c done (is3_htn.py, htn_a.json): tsmom turnover HL 105x = bnall 100x; cost per unit HL 22/11/8/10 bp vs BN 6 bp. PRL's gain = cost-per-turnover effect (explains PRX). CLOSED OPEN.
HTN d (htn_d.json, after close): at the fills-fitted cost (slip x .5, L3S) slow33 >= lam1 every year 1.09/1.06/2.41/1.81 vs 1.09/.85/2.23/1.56: PRL's gain survives realistic costs.

## HLF HL main book funding drag (think-through 02:4x UTC 11-28, before any run)
Source: PRB/PRL summaries (book funding -5..-16 %/yr), HBL a. HL funding is mostly positive (longs pay) in up markets: every long leg pays (BTC hedge, tsmom longs, lowvol longs), shorts
 receive except crowded-short listings. Unstated: the BTC hedge pays funding for no alpha (pure risk control): a cheaper hedge instrument would be a free saving if it tracks.
 a = per-leg table (longs vs shorts), price P&L next to it.
HLF a done (is3_hlf.py, hlf_a.json): BTC hedge longs pay 1.6-8.9 %/yr funding (largest steady payer), listing alt shorts pay 3-5 % in 3 of 4 years. b (cheaper hedge: ETH / top-5 basket) next session.
HLF b/c (hlf_b.json): ETH hedge no cheaper (-5.8/-6.9 vs -4.0/-7.3 %), SR worse. CLOSED OPEN: funding drag is market-wide on one venue.

## HLE HL listing events: fresh tokens vs coins already on Binance (think-through 02:5x UTC 11-28, before any run)
Source: HLI/HLD, LSB. The decay story (airdrop/unlock overhang, early holders selling to late retail) is about FRESH tokens. A coin that has traded on Binance for a year and then lists on HL
 has no new float; its HL listing is a venue event: maybe a small HL premium (HL longs arrive) that arbitrage closes in days. Unstated: established coins' 'decay' would be beta + funding;
 fresh tokens should carry the edge. If so, the 2026 drought removed the edge itself, not just events. Event P&L: short coin, long BTC (beta 1), d2..d61 closes, HL funding on the short.
HLE a/b/c done (is3_hle.py, hle_ab.json): HL events by Binance history: >= 60 d n 42 mean +1 % (t .13; 2023 -13 %), < 60 d n 35 +29 % (t 2.4), fresh n 88 +25 % (t 2.1). The edge = new float;
 2026 drought removed it. Filter idea -> backlog HLE2 (held-out on bnall needed). CLOSED OPEN.

## HLX held-out for HLE on Binance (think-through 03:0x UTC 11-28, before any run)
Source: HLE. Same mechanism in mirror: a coin that traded on HL >= 60 d before its Binance perp listing has no new float at the Binance event. Frozen split and windows as HLE; only 2023-04+
 Binance listings can have HL history (HL data starts 2023). Unstated: Binance often lists coins that have spot/other-venue history too: 'not established on HL' is a noisy proxy for new float.
PASS pre-stated in the queue (established mean & median < others, established median <= +5 %).
HLX a/b/c done (is3_hlx*.py, hlx_ab/bh.json): bnall listings of coins on HL >= 60 d: n 10, buy-hold median -5 % win .30 vs new +36 % win .77; replicates HLE (both measures). Measure note: the
 daily-rebalanced short carries vol drag (~19 % over 60 d): LSB's medians are buy-hold. HLE2 -> one pre-registered WF. CLOSED OPEN.

## HLB book-level effect of the HLE skip rule (think-through 03:1x UTC 11-28, before any run)
Source: HLE/HLX. Event means can mislead at book level: the book equal-weights the names held each day, vol-targets and beta-hedges; dropping established coins concentrates the book in
 fewer, more volatile fresh names (squeeze tail up) and adds idle days. Mask = coin-days where the coin had >= 60 d of trading on the other venue at its listing date (fixed per event).
 F0 'apply' semantics (blocked shorts -> 0), weights renormalise? No: listing_short equal-weights by n eligible; implemented by removing the coins from eligibility before weighting (closer to
 what the rule would be live). bnall = held-out venue for the rule (book level).
HLB a/b/c done (is3_hlb.py, hlb_abc.json): skip rule at book level: HL listing_short 1.21 vs 1.37 pooled, blend worse 3/4, bnall no effect (10 coins). Event contrast != book gain. HLE2 downgraded. CLOSED OPEN.

## HFR HL main book funding drag vs regime (think-through 03:2x UTC 11-28, before any run)
Source: HLF, FRG. The book is net long-ish in funding terms (BTC hedges, trend longs) and pays when HL longs are crowded (bull months). If the drag persists month to month and follows the
 market's funding level, the forward expectation should be quoted per regime. Monthly = ~44 points: descriptive. Change my mind: AR(1) > .4 and rank corr > .4 -> regime note in STATUS.
HFR a/b/c done (is3_hfr.py, hfr_abc.json): drag -0.95 %/month, AR(1) .19; rank corr(state, next drag) +.47: low funding -> more drag (book net short alts). Now 23rd pct -> ~-1.4 %/month. CLOSED OPEN.

## LVS HL lowvol leg by side (think-through 02:5x UTC 11-28 real clock, before any run)
Source: HLF a (lowvol short alts price -16/-33/+28/+14 %/yr; long alts +14/+17/-1/-8; BTC hedge long +8/+20/-1/-7), LV2 (FRAGILE, one year deep). lowvol = rank(-vol) demeaned
 over top 30, beta-hedged to BTC: the short side holds high-beta names, so the hedge is a BTC LONG; the leg is long (low-vol alts + BTC) vs short high-vol alts. Unstated: it is a
 beta-mismatch bet in disguise: if the hedge beta (trailing) underestimates high-vol names' up-market beta, it loses in bull years (2024) and wins in alt bear years (2025-26).
 Then 'lowvol on HL' = short high-vol alts' idiosyncratic decay (listing overhang, same source as listing_short) and the yearly sign follows alt-season. a = per side price/funding/costs
 + corr of each side's daily P&L to BTC and to the alt index; c judges. b: are the losing shorts the coins already falling (crowded shorts squeeze) -> trailing 30-d return quintiles.
LVS a done (is3_lvs.py, lvs_a.json): each side is a market bet (corr to BTC +.73..+.93 long, -.63..-.71 short); they cancel to leg corr ~0. Price spread +6/+5/+26/-1 %/yr, long side pays funding
 1-8 %; leg net -1/0/+22/-7. 2025's whole return = the high-vol short side (+28 %). So: a small positive spread most years, one big year from high-vol alts collapsing.
LVS b done (lvs_b.json): short candidates by trailing-30-d quintile (2023-24): mean fwd +3/+9/+15/+12/+8 %, medians all -1..-5 %: no dose, inverted-U; already-falling names keep falling. The leg's
 losses are right-tail squeezes spread over every state (21-30 % of candidates +20 % in 30 d): no crowding filter here.

## HSQ SQZ's squeeze state on HL listing shorts (think-through 02:5x UTC 11-28, before any run)
Source: SQZ (bnall 2021-23: top off_low quintile P(7-d short loss > 20 %) 17 % vs 7-10 %, every year; blocking it = random), HLE (HL edge = new float). Mechanism: a coin far above its
 post-listing low has trapped shorts (who sold the decay story) and momentum longs; the squeeze is the forced cover. Unstated: on HL the shorts are retail-sized and HL has no spot
 market to borrow-and-sell into, so squeezes may be sharper; but HL lists after Binance often, when the post-listing low is already old. Frozen edges from bnall 2021-23 (verified
 from the cached panel), no refit on HL. Replicates if top quintile P(loss > 20 %) >= 1.5x the bottom-3 pooled and in >= 2 of 3 full years. Description only (SQZ F0 failed as a filter).
HSQ a/b done (is3_hsq.py, hsq_ab.json): SQZ replicates on HL (frozen edges): far-above-low top quintile P(7-d short loss > 20 %) 14.3 vs 9.3 % bottom 3 (2023/25/26 yes, 2024 no: q1 19 %).
 Same quintile has the HIGHEST median short return (+8 %): the squeeze tail rides on the strongest decay, so blocking it throws the edge away (consistent with SQZ F0). By group: risk ratio
 highest in established coins (14 vs 3-6 %), fresh 17 vs 10-12 %.

## TLQ HL tsmom cost by liquidity (think-through 02:5x UTC 11-28, before any run)
Source: HTN (HL tsmom 105x turnover; cost/unit 8-22 bp vs BN 6 bp), PRB/PRL (tsmom > half the HL book's cost). tsmom weights = trend/vol over HL's top 20 by volume: ranks 15-20 are thin,
 high-vol coins whose 1/vol weight is small but whose signal flips often and whose slippage is near the 25 bp cap. Unstated: the thin end may carry the trend (new coins trend hardest) AND
 the cost; a cost cut that removes the trend is no saving. a = per rank tercile (1-7 / 8-14 / 15-20, point-in-time 30-d dollar-volume rank) gross, funding, cost per unit held, by year.
 b = ONE stated variant top_n 10 (no grid), explore 2023-24 then confirm 2025-26 by prereg. c = is it the same saving as PRB2 (lam .33)?
TLQ a done (is3_tlq.py, tlq_a.json): tsmom by liquidity tier: tier1 net +11/+6/-4/+10 %/yr, tier2 ~0/0/+4/+12, tier3 (ranks 15-20) +3/-5/-3/-2 with ~0 price edge after 2023 at 10-27 bp/unit.
 Dose in liquidity. a saw 2025-26 (descriptive), so b's confirm is weakened: say so; b variant (top 10) was stated before a.
TLQ b/conf (tlq_b/conf.json): tsmom top 10 in the HL blend: explore 1.08/1.17 vs .87/.75; prereg TLQ_top10 confirm 2025 2.17 vs 2.19 (FAIL by .02 as written), 2026 1.99 vs 1.47, pooled 2.09 vs 1.85,
 costs lower every year. Strict rule failed; a tie in 2025, so no claim; backlog as a research-session WF candidate with the caveat that a saw 2025-26.

## HFX BTC hedge (and long alts) funding on Binance instead of HL (think-through 02:5x UTC 11-28, before any run)
Source: HLF (BTC hedge longs pay 1.6-8.9 %/yr of book on HL; ETH no cheaper), X1 (HL-BN funding spread is the fspread_hold edge). HL funding on BTC 2024 = 24 %/yr vs Binance 12 %:
 HL longs are more crowded (retail, no spot). Moving the long-only hedge leg to Binance saves the spread times the held weight. Unstated: the spread is exactly what fspread_hold@pair
 harvests, so the HL book's BTC hedge on BN and main@pair would partly be the same trade; and a two-account book needs per-account guards (KS1) and margin on both venues (idle cash).
 Price tracking: HL BTC vs BN BTC daily close diff should be bp-level. a = BTC; b = long alts with a BN twin; c = verdict. Uses cached bnall pickle (to 11-21) -> no nightly-window issue.
HFX a/b/c (is3_hfx.py, hfx_ab.json): BTC funding HL 24 vs BN 12 %/yr (2024); longs on BN would save +3.3/+8.7/+3.8/+2.2 %/yr of book; shorts belong on HL. Blocked by two-account risk (KS1). CLOSED OPEN.

## TLX held-out for TLQ on Binance (think-through 02:5x UTC 11-28, before any run)
Source: TLQ. If thin top-20 names trend worse (noisier, squeezes, listing churn), bnall's thin tier should show lower price P&L per unit gross than its liquid tier in most years, even
 though costs there are low (6 bp). If not, TLQ's gain is HL-specific (HL's thin end = recent listings with decaying float, which trend down and bounce). Unstated: bnall's top 20 by
 volume is mostly majors + a rotating hype name: tier3 there is the hype slot. Frozen tiers, frozen top 10; cached bnall (to 11-21), standalone tsmom defaults, band .005.
TLX a/b/c (is3_tlx.py, tlx_ab.json): bnall thin tier trends as well (tier3 < tier1 in 2/6 years); top 10 worse 5/7 years. TLQ HL-specific; TLQ2 low-medium. CLOSED OPEN.

## LVQ HL lowvol by side x liquidity tier (think-through 02:5x UTC 11-28, before any run)
Source: LVS (2025 = short side +28 %), LVH, TLQ (HL thin tier = fresh listings). High-vol names on HL are mostly the thin, young ones, i.e. listing_short's population after day 61:
 if lowvol's 2025 short gain sits in the thin tier, lowvol is partly a second listing-decay leg (overlap with listing_short, same 2026 drought risk). Unstated: breadth: one year carried
 by a handful of coins is luck-shaped. a = side x tier (ranks 1-10/11-20/21-30 of top 30) by year; b = top-5 coins' share of 2025 short price P&L; c = note for the refit.
LVQ a/b/c (is3_lvq.py, lvq_ab.json): 2025 short gain in tiers 2-3, broad (83 coins, top-5 33 %); corr with listing_short .27-.57. CLOSED OPEN.

## HFY main_bn's shorts on HL (think-through 02:5x UTC 11-28, before any run)
Source: HFX (HL longs pay ~2x; HL shorts receive more 3 of 4 years). main_bn = .5 flow@bn + .5 blend(carry_trend, carry, xsmom). Carry shorts high-funding names: on HL those names'
 funding is usually higher still (crowded HL longs), so the short gains. Unstated: HL slippage on thinner HL books is higher (8-22 bp vs 6), and flow turns over fast: the saving
 may be eaten by costs on the fast leg; carry is slow. a = book total; b = per leg + HL cost difference; c = with HFX: is the 'longs on BN, shorts on HL' split general?
HFY a/b/c (is3_hfy.py, hfy_ab.json): main_bn shorts on HL: funding +0.2..+1.6 %/yr < HL extra cost; net negative every year. Sign bug in the first run caught (fixed, noted). CLOSED DEAD.

## ERC HL blend legs: equal-risk-contribution weights (think-through 03:0x UTC 11-28, before any run)
Source: LVQ (lowvol vs listing_short corr .27-.57). The blend scales each leg to the same standalone vol (unit_vol) and sums 1/3 each: with two legs sharing a factor, that factor
 carries more than 2/3 of book risk. ERC equalises each leg's contribution to book variance. Unstated: with 3 legs and 90-d windows the covariance is noisy, and correlations flip with
 regimes (2024 .28 vs 2025 .57): ERC may chase last quarter. ERC is a general method with no tuned parameter except the window (90 d, monthly: the conventional choice, stated now).
 Implementation: leg multipliers m_i on the leg weights (fin from is3_prl.legs, already book-scaled), renormalised so the book's ex-ante vol under ERC equals the equal-weight book's
 (so the comparison is not a leverage change); multipliers from data up to the prior month end.
ERC a (is3_erc.py, erc_a.json): listing_short = 47-56 % of book variance, ls+lowvol 72-84 %; tsmom near-uncorrelated (diversifier). ERC fixed point checked on a known 3x3 (contributions 1/3 each).
ERC b/c (erc_b.json): ERC explore 1.13/.48 vs .87/.75: FAIL; flat-leg bug in run 1 fixed. CLOSED OPEN: the book needs another uncorrelated leg, not reweighting.

## NPC nested selection with a correlation cap (think-through 03:0x UTC 11-28, before any run)
Source: ERC (risk concentrated, reweighting fails), LVQ. H4 picks the top 3 by Sharpe; when two winners share a factor the book is a two-bet book. A cap makes the third slot go to the
 best different bet. Unstated: a lower-Sharpe uncorrelated leg can still dilute (if its Sharpe is ~0 the book loses); correlations on daily P&L understate tail co-movement (squeezes hit
 both short-alt legs on the same days). Prereg NPC_cap04 (0.4 stated before any run, greedy, hold fewer). Venues: HL (OOS 2024-26) + cached bnall 2021-26 (window-safe).
NPC a/b (is3_npc.py, npc_hl.json): HL capped 1.27 vs 1.21 pooled (2/3 years); binding corr ls-lowvol .41 = right at the cap (fragile). bnall in unit is3-npc -> data/is3/npc_bnall.log.

## HFZ per-account swings of a longs-on-BN / shorts-on-HL split (think-through 03:0x UTC 11-28, before any run)
Source: HFX, KSA. The whole book is ~beta-neutral, but each account alone is a directional bet: the HL account short ~1x alts, the BN account long BTC + low-vol alts. An alt rally that
 the book shrugs off is a large loss in the HL account; margin there can run out before the BN gain can be moved (transfers are manual-ish, minutes to hours, not intraday-free).
 Unstated: the transfer rule IS the risk control; how often it must fire decides whether this is operable for a small account. a = 7-d per-account returns; b = transfers under a
 stated 25 % deviation rule (no tuning) and own-account kill breaches; c = go/no-go.
NPC c (npc_bnall.json): bnall capped 1.72 vs 1.52 (5/6 years >=). Prereg PASS both venues; 2026 inside; CLOSED OPEN -> backlog NPC2 before the 2027-01-02 refit.
HFZ a/b/c (is3_hfz.py, hfz_ab.json): shorts account vol 109 %, worst 7-d -57 %; 122 transfers / 3.5 y. HFX2 -> low. CLOSED OPEN.

## FTL a fourth HL leg (think-through 03:0x UTC 11-28, before any run)
Source: ERC, NPC. NPC's cap swaps lowvol for xsmom_k / resrev / xsmom on HL. If those have ~0 standalone edge on HL, the capped rule "wins" by removing a one-year leg (LVS), not by adding
 a bet: that would still be fine at the refit but the reason matters for what to expect. Unstated: xsmom on HL is momentum across a thin, listing-heavy universe = partly the same
 short-new-coins factor (losers are fresh listings). a = pool SR by year + corr to the short-alt factor; b = the swap candidates in detail; c = verdict.
FTL a/b/c (is3_ftl.py, ftl_a.json): only listing_short 4/4; xsmom_k factor-free 3/4 (weak); NPC2 needs 2-leg baseline. CLOSED OPEN.

## ASR alt-season state vs the short-alt factor (think-through 03:0x UTC 11-28, before any run)
Source: ERC, LVS, R28. Both HL short legs are short alts vs BTC: an alt season (alts outrunning BTC) is their worst state, and alt seasons are trends (they persist for weeks), so a
 trailing alt-minus-BTC return should predict the factor's next month. Against: listing_short's edge is idiosyncratic decay that may continue in alt seasons (fresh float still sells),
 and the hedge is beta-scaled. Unstated: who is trapped: in an alt season retail longs pile into new listings, so listing shorts get squeezed first (HSQ: tail rides on decay).
 State = trailing 30-d (equal-weight alt index return - BTC return), known at the close. Edges from HL 2023-26 (a), frozen for bnall (b). Overlap: 30-d windows daily = ~30x overlap.
ASR a/b (is3_asr.py, asr_a/b.json): no dose HL (+.08) or bnall (+.04); c skipped. CLOSED OPEN.

## FTB FTL on Binance (think-through 03:0x UTC 11-28, before any run)
Source: NPC, FTL. On bnall the standard choice is carry_trend + carry + xsmom; carry and carry_trend are both funding-sorted (likely corr > .4), so the cap drops carry for tsmom /
 xsmom_k. Expect: tsmom on bnall is a strong, factor-free leg (bnall tsmom SR 1.3: PRX), so the BN cap gain should be real diversification, not dilution. a/b/c as queued.
FTB a/b/c (is3_ftb.py, ftb_a.json): bnall cap drops carry (.49 w carry_trend) for tsmom (6/6). CLOSED OPEN.

## FSO do the owner's books net the HL BTC funding drag? (think-through 03:1x UTC 11-28, before any run)
Source: HFX/HFZ, X1. fspread_hold@pair shorts the venue whose longs pay more (HL, mostly) and longs the other: if it holds BTC (or the HL book's long alts), then HL main (long BTC on HL)
 + main@pair (short BTC on HL, long BTC on BN) together = the HFX structure across two books, without a split of the HL book. Unstated: fspread_hold picks the WIDEST spreads among top-20
 pairs, likely thin alts, not BTC; and the books are separate accounts (no netting of margin), so only the funding P&L nets, not the risk. a = which coins it holds; b = aggregate
 funding vs separate; c = verdict. Runs after 03:30 (pair panel reads bn files the nightly job refreshes).
FSO a/b/c (is3_fso.py, fso_ab.json): pair book offsets 10-30 % of HL long funding; complementary. CLOSED OPEN.

## NPS NPC robustness (think-through 03:3x UTC 11-28, before any run)
Source: NPC, FTL. If the cap works because duplicated factors are wasted risk, nearby caps (.3, .5) should give similar results; if only .4 works, it is a knife-edge (HL ls-lowvol .41).
 Top 2 without a cap = 'hold fewer legs' baseline: if it matches cap .4, the gain is from concentration on the best two, not diversification. cap 1.0 top 2 = plain top 2. Reported, not chosen.
NPS a/b/c (npc_*_cap*.json, nps_bnall.log): cap .5 inert, .3 loses both venues, top 2 = standard: knife-edge. NPC2 -> low. CLOSED OPEN.

## T9D post-only fills for PRB2's slow legs (think-through 10:5x UTC 11-28, before any run)
Source: backlog T9c (library N15 gueant §7.2: a trading curve + envelope; child orders need not hit the curve every slice), PRB2 (tsmom+lowvol trade lam .33 of the gap a day), T9 (DEAD as a
 general fix: 5 bp trade-through in 4 h, taker fallback raised costs ~20 % via ~150 bp drift chasing; skip-unfilled cut costs 65-80 % but cost Sharpe: the filled half is the bad half for trend legs).
New angle: under lam .33 an unfilled order is not a missed trade, it is a lag: the gap stays and tomorrow's order covers part of it. So the T9 failure (chase or lose the signal) may not apply
 to a book that already lags on purpose. Unstated: who fills a resting buy at the close? Sellers pushing price down = adverse for a trend long (tsmom wants up-movers); for lowvol (low-beta,
 slow), fills are closer to noise. Fill model strict: a later 1h bar must trade THROUGH the level (low < L for buys, high > L for sells), no queue credit. BN-82 1h, legs built on BN-82 1d,
 explore <= 2023 only. a = fill fractions 1h/4h/24h at 0 / -2 bp by leg and side; b = adverse selection and net saving; c = envelope. Change my mind: 24h fill < 70 % or filled-minus-unfilled
 24h signed return < -5 bp (eats the 5 bp taker saving).
T9D b (t9d_b.json): fills are not adversely selected (filled r24 = all); the cost is the 0.3-4 % unfilled runaways (+450..700 bp/24h) that must be chased. BN net save q0 +2.5 bp/unit
 (.75 %/yr), q5 ~0, q10 -5: worthless on BN. The lever scales with the taker slip avoided: on HL (8-22 bp) the arithmetic is ~10 bp/unit, but untestable here (HL 1h too short). c = envelope (no chase inside 1x step).
T9D c (t9d_c.json): BN slow sub-book: post-only cuts costs 2.18 -> .65 %/yr, but missed runaways give it back: +.9 %/yr at q0, 0 at q5, -1.6 at q10 (envelope in between). Below bar on BN.
 Unstated condition that would make it work: taker cost much larger than the selection loss, i.e. HL thin names (slip 8-22 bp). Selection loss scales with volatility, saving with cost. add-form d (HL 7.5 months).

## LSX LSB2 precheck: legs, stress, sizing (think-through 10:5x UTC 11-28, before any run)
Source: backlog LSB2, LSB/LSP/LSW (no chat records). Already known: lsp_abc.json book corr BTC .00 every year (the 11-09 corr .63 is gone: that was an older listing_short version), alt shorts
 -44/+41/+9/-12/-7/+2 % by year 2021-26, LSW: 3 squeeze controls failed (SQZ, LSV, LSW). Event view (LSB): median +22..+41 % every year, mean crushed by a minority.
Unstated, what a trader shorting fresh listings must be doing: a hard buy-stop (no one holds a short through a 3x), a cap on concurrent names (margin), and staggered entry. A stop on a daily
 close path is a real, operable squeeze control that LSW/SQZ did not test (they tested predictors and weights, not exits on own P&L). Daily closes understate the gap: the stop fills at the
 close that crosses it (worse than the level). a = event split short-alone vs BTC-alone per year (d2->d61) + day-clustered t; b = drop worst 10, path stops at -50/-100 %, top-3 share; c = 5 concurrent.
Change my mind: a stop that lifts the event mean above 0 in >= 5 of 7 years with the median kept -> c sizing GO candidate; else LSB2 stays parked with this reason.
LSX a (is3_lsx.py, lsx_a.json): 678 bnall events: alt-leg median +20..37 % every year, net mean 4.5 % pooled, t_month .01; book corr BTC .00 (11-09 'BTC-leg' finding obsolete).
LSX b (lsx_b.json): path stops -100/-50/-30 % lift the pooled mean to 7-8 % and t to 1-2, but vs a same-size random-exit placebo the gain is all 2021 and negative in 2020, 2024-26. FAIL.
LSX c (lsx_c.json): 5/10-slot books SR -.08/-.16 (ruinous tail at 1/5 equity per name), .30/.42 with stop100 (2021-only lift); 2025-26 <= .5 everywhere. NO-GO. CLOSED OPEN: LSB2 parked (4 squeeze controls failed).

## E2C flow@bn decision anchor 00 vs 16/20 UTC (think-through 11:0x UTC 11-28, before any run)
Source: backlog E2b, E2 (CME-break buy-first/sell-after: flow +7.2/+2.1/+1.1 bp/unit by year 2024-26, fading), E2B (blend_nested's anchor costs nothing, but its 3-h sell deferral = placebo
 deferrals at other hours: not adopted; flow@bn untestable then: no hourly taker split). New: metrics_full has 5-min taker buy/sell ratio for 605 coins since 2021-12 (100 % coverage):
 hourly taker buy ~ qv x mean(r/(1+r)) (equal 5-min weights inside the hour: an approximation; validated at the 00 anchor against the true daily tbqv before any anchor is read).
Mechanism for an anchor cost: flow is a 3-day imbalance; its alpha decays within 24-48 h (T9B), so a 16 UTC anchor uses a window 8 h fresher than 04:03 live trading but the US session flow lands
 differently. Unstated: E2's saving is a 1-h net long over the break, i.e. a drift bet, not a cost cut; E2B showed such deferrals are generic. Explore 2022-23 (Dec 2021 = warm-up), then 2024-26.
Change my mind: approx-00 SR within .15 of true-00 AND 16/20 anchors >= 00 - .15 in every explore year -> b/c; an anchor loss > .15 in 2 of 2 explore years -> DEAD at current size.
E2C a (is3_e2c.py, e2c_a.json): approximate hourly taker split from metrics_full (xs rank corr .83 vs true daily; SR .63 vs .78 at 00). flow@bn anchors 00..20: 00 worst (.63), 16 = 1.05
 and >= 00 in 5/5 years; phase spread .47 SR. Anchor move costs nothing. b: the break execution itself (buys at the break hour, sells deferred) on flow's trades at the 16/20 anchors, with placebo hours.
E2C b (e2c_b.json): break sell deferral +2.8/+2.2 bp/unit (t ~1), 2024-only, rank 19-20 of 23 placebo hours; delay to the break free. DEAD at its size (~.2 %/yr).
E2C c (e2c_c.json): 6-anchor average flow@bn SR 1.16 vs 00 .63 (pair corr .55; sqrt(6/3.75) x .90 = 1.14 predicted): phase diversification, not a fit. CLOSED OPEN -> backlog FPD.

## FPT flow@bn anchors on the TRUE hourly taker split (think-through 11:1x UTC 11-28, before any run)
Source: E2C (approx split from 5-min taker ratios: anchors .63-1.10, avg6 1.16). The approximation weights 5-min ratios equally inside an hour; a burst minute carries most of an hour's
 volume, so the approx imbalance is noisier, and noise differs by hour of day (US hours bursty): the phase spread itself could be partly approximation noise. If the true split shrinks the
 anchor spread and the pair corr rises (> .8), the avg6 lift shrinks with it (sqrt(6/(1+5 rho))). Unstated: E2B's blend anchors spread .3 SR on true data: some phase noise is real.
 Data: same public archive files as bn100, column 10 kept, only coins ever in the point-in-time top 40 (flow uses top 30). Known answer: 24 hourly tbqv sum == daily tbqv.
Change my mind: as queued (c). 

## PDX phase diversification of the Binance daily legs (think-through 11:1x UTC 11-28, before any run)
Source: E2C c (flow avg6 1.16 vs 00 .63), E2B a (blend anchors 1.57-1.87 on bn100, 'phase noise +-.15'), the 2026-11-10 staggering of every_days > 1 schedules (same argument, adopted).
Mechanism: a daily book sampled at one hour carries the noise of that hour's prices (signal and fills both): 6 anchors are 6 noisy draws of the same bet; their average keeps the bet and
 cuts the timing noise, by sqrt(6/(1+5 rho)). Slow signals (carry: funding averages over days) should be phase-stable (rho ~ .95, no gain); fast ones (flow 3-d, xsmom short lookbacks) noisy.
Unstated: (1) the gain is free only if the 6 sub-books net their trades (one account), else costs x ~1; (2) live trades at 04:03 on the 00 bar, so live's phase is ~04; (3) rho from the same
 sample that measures SR: the predicted lift is a check of arithmetic, not evidence. Change my mind: a leg with rho > .9 that still gains > .2 SR from avg6 = a bug (the arithmetic cannot do it).
PDX a/b/c (is3_pdx.py, pdx_ab.json naive, pdx_x.json exact): the naive avg6 lift (x1.22-1.27 on every leg, = sqrt(6/(1+5 rho)) exactly) was an ARTEFACT: averaging daily returns whose windows are shifted
 4-20 h smooths them. On one hourly clock rho .95 and avg6 = mean single (blend 1.54 vs 1.58). CLOSED DEAD. E2C c's flow 1.16 used the same flawed alignment: re-check in unit is3-pdxf.
 Peak RAM of pdx x was 2.19 GB (over the 2 GB rule): the flow re-check runs in a unit with MemoryMax 1800M and fewer columns.

## T5D OI building on a 3-day fall as a SHORT-side filter (think-through 11:2x UTC 11-28, before any run)
Source: T5b (2023: losers with rising OI bounce, IC +.032), T5c (long-side filter failed confirm, sign flipped after 2024). Data: the Binance metrics archive starts 2021-12-01 for every coin
 but BTC, so explore = 2021-12..2022-12 only (one bear year; the queue's '2021-22' is in practice 2022). Mechanism: OI rising while price falls = new shorts piling in (or longs averaging down);
 if new shorts are late, they are the fuel of a short squeeze (bounce); our books' shorts in those names sit next to them. Unstated: in a bear trend (2022) new shorts are RIGHT more often
 (continuation), so 2022 may show the opposite of 2023: that is the T5c regime flip again. Outcome = the short's next-day P&L, market-relative (minus the universe's equal-weight mean), plus funding.
Change my mind: top OI-build tercile short P&L below the bottom tercile by >= 10 bp/day with a dose (quintiles monotone-ish) in 2022 -> b; else the filter has no explore support.
T5D a/c/d (is3_t5x.py, t5x_a_<yyyy-mm>.json, t5x_d.json): short-side OI-build spread by year +12/-18/+22/-35/-25 bp (2022-26), |t| <= 1.34, shuffle null 14-88th pct, no dose. d: books' own shorts mixed sign (only 2026 favours a filter). b skipped. CLOSED DEAD (F3: 3 forms).

## T9F post-only execution for flow@bn (think-through 11:2x UTC 11-28, before any run)
Source: T9D (PRB2 slow legs: 99 % fill at the touch, the unfilled 1-4 % are runaways that cost back most of the saving; BN +.9 %/yr at q0, 0 at q5), T9 r2 (BN-82 tsmom/xsmom post-only lost
 SR), flow@bn never tested on Binance. flow is a 3-day taker-imbalance continuation signal: its trades chase recent flow, so a resting buy fills when price dips against the flow, i.e. when
 the signal is momentarily wrong; the unfilled are where the flow continues hardest. Unstated: turnover 175x/yr means the saving per unit (~3 bp + slip) is multiplied 5x vs the slow legs,
 but the runaway cost scales with the signal's own 24-h alpha (T9B: flow's alpha accrues within 24-48 h), so the ratio, not the turnover, decides. Change my mind: as queued (c).
T9F a/b/c (is3_t9f.py, t9f_ab.json, t9f_b2.json): BN daily books: fills free, unfilled runaways +4-7 %/24h; post-only at the close +2..5 %/yr at q0 but <= 0 at 5 bp stress; resting k=10 bp below
 (filled there) +2-3 %/yr for flow/carry/carry_trend at 3 bp extra stress, xsmom 0. Written bar fails everywhere; post-hoc cells not confirmed. CLOSED OPEN -> backlog T9G (live fills decide).
 Note for T9D: its q-stress gave no price improvement (fills at the close), so its HL/BN numbers are the conservative side of this model.

## T9K rest-below depth dose (think-through 11:3x UTC 11-28, before any run)
Source: T9F. Resting a buy k bp below the close earns k on fills and loses the runaways; daily alt ranges (3-8 %) mean fills barely fall until k is a sizeable share of the range, so the
 curve should rise then fall; the peak sits where the marginal lost fill (a runaway, +4-7 %) outweighs k x fills. Checked, no timing bias: the added piece earns C1/L - 1 with
 L = C0 (1 - k) wherever inside the day it fills = drift + k, which is what the sim books. Unstated: a deep resting order is a free option given to faster traders (it fills on news
 gaps first); the 3 bp extra stress is the only guard here. Rule for c, stated
 now: the smallest k within 80 % of the explore peak. Bias of deep k is upward, so c prefers small k.
T9K a/b/c (is3_t9f k/kp, t9k_a.json, t9k_placebo_flow.json, t9k_b.json): rest-below gain grows with k (flow +10.6 at k100) but the matched placebo shows fee = the lever (+8-9 %/yr), level k paid
 back by selection ~1:1; HL slow legs below placebo. Frozen for T9G: flow k 50, carry_trend k 20. CLOSED OPEN.

## LSH listing shorts, hourly squeeze stop (think-through 11:3x UTC 11-28, before any run)
Source: LSX (daily stops lose to a random-exit placebo outside 2021; the stop pays a ~25 % gap beyond its level on daily closes). Question: is the failure the gap (fixable by an hourly
 exit) or the selection (stopped names would have decayed later anyway)? If the gap: hourly stops cut the beyond-level loss to a few % and beat the placebo in most years. If selection:
 hourly stops trigger MORE often on intraday wicks that later revert, and lose more. Unstated: squeezes on fresh listings often wick and retrace within hours (thin books), so finer stops
 may be worse. Change my mind: hourly stop beats placebo in >= 5 of 7 years.
LSH a/b (is3_lsh.py, lsh_ab.json): hourly stops: gap beyond -9 % (daily -30 %) but more stop-outs on retracing squeezes; mean unchanged; vs placebo 4/7 years (2021 only). c skipped. CLOSED OPEN.

## T9L live precheck of the rest-below fill model (think-through 11:4x UTC 11-28, before any run)
Source: T9K. The backtest says 90 % of flow's daily orders would fill 50 bp below within 24 h (k50 + 3 bp), with the unfilled being runaways. Live orders (Nov 2026, ~390 fills over 18 days,
 low-vol market?) test whether that fill share holds on this month's ranges; the live slip_bps tells whether the backtest's taker cost (fee 5 + slip model) is what live pays. Unstated:
 18 days is one regime; fills are clustered by day (~20 per day), so the effective n is ~18: only a gross contradiction (fill share < 70 %) would count. 4h bars are coarser than 1h:
 the 24 h window = the 6 bars opening after the fill (conservative: the bar containing the fill is excluded).
T9L a/b/c (is3_t9l.py, t9l_ab.json): live Nov orders of flow@bn: k50 fill 88 % (bt 90 %), filled -264 / unfilled +543 bp at 24 h (selection as predicted), live slip 1.1 bp. CLOSED OPEN.
T9C a/b (prereg T9C_flow_k50 / _carry_trend_k20, t9c_confirm.json): FAIL both: vs taker +8.7 / +2.5 %/yr pooled 2024-26 but <= random fee-only fills (-0.2 / -0.95); flow 2026 -1.0. CLOSED OPEN.
FLL a/b/c (is3_fll.py, fll_a.json; first recorded under the id FLD, which collided with the closed FLD item of 11-2x: repaired the same session, old item and is3_fld.py restored from git; no think-through was written before this run, a lapse): shadow:flow@bn -9 % / 19 d = 3-5th pct of backtest 19-day windows; price loss (fees -$4, funding +$2); same-days replay -13.6 % (corr .83): no implementation gap. CLOSED OPEN.

## FHM flow on HL prices at maker fees (think-through 11:4x UTC 11-28, before any run)
Source: L2b (Binance taker flow continuation transfers to HL prices, +19 %/yr gross, killed by 17-50 %/yr HL taker costs), T9C (OOS the maker fee is the lever). Mechanism: Binance's
 taker imbalance leads HL (deeper venue leads); HL thin books make taker execution expensive, but a resting order on HL costs 1.5 bp. Unstated: (1) the random-fill placebo is an UPPER
 bound (real fills are selected against us ~1:1 with any improvement, T9K/T9C); (2) HL queues on thin names are short, so fills are likelier but adverse selection by faster HL
 makers may be worse; (3) HL perps list fast: the hlx universe is the HL coins with Binance flow. Frozen config (live flow@bn), no grid. Change my mind: as queued (c).
FHM a/c (is3_fhm.py, fhm_a.json): flow on HL at maker fees: selection-free upper bound SR .39 (-.79/.79/.50/.65), taker ~0, corr HL book .06. b skipped. CLOSED OPEN.

## MBL main_bn's first 19 live days (think-through 11:4x UTC 11-28, before any run)
Source: FLL (shadow:flow@bn -9 % = flow's own loss, replay -13.6 %). main_bn = .5 flow@bn + .5 blend_nested@bn (+ the ladder sleeve). If the blend half also matches its replay, the book's
 -9 % is the strategies, not the plumbing; if the blend half diverges, it is an implementation gap (universe, timing, sleeve). Unstated: the two halves can both be fine and the book still
 look worse than the mean of its shadows (sleeve fills, rounding at $1,000, min orders). Change my mind: replay corr < .7 or live < replay by > 3 % -> a fault to chase.
MBL a/b/c (is3_mbl.py, mbl_c.json): main_bn -9.1 % / 19 d = 1.8-3.0th pct of its mix's 19-day windows, price-driven, both halves down, flow replay worse than live. Not a fault. CLOSED OPEN. Tool gap -> backlog LVB.
PDX-lesson audit (11:5x): grep of research/studies + kripto/research.py for multi-anchor / phase averaging: only is3_e2c c and is3_pdx ab averaged shifted daily windows (both corrected);
 strategies.scheduled(phase=None) averages POSITIONS of staggered schedules on one daily grid (returns on one clock): correct by construction; research.py phase spread reports phases separately.
HANDOFF (11:56 UTC 11-28): unit is3-fpt chunk 2 downloading the rest of the true 1h taker split (1463 coin-months, ends ~12:21) -> data/is3/k1h_tb. FPT next (due 12:45): first
 `python -m research.studies.is3_fpt check` (known answer: 24 x hourly tbqv == daily tbqv; if coin-months are left, run `dl` again in a unit), then b in a unit (MemoryMax 1800M: is3_pdx xf
 peaked 2.19 GB unrestricted): `systemd-run ... python -c "from research.studies import is3_fpt as F; F.form_b()"` -> fpt_b_a.json + fpt_b_xf.json; c verdict by the queued rule.
 Open threads: T9G (live maker shadow for flow@bn, LOW-MEDIUM after T9C), LVB (live_vs_backtest for main books), FPD (low).

## FPT true hourly taker split (think-through 12:5x UTC 11-28, before b)
Source: E2C a/c (approx split from 5-min metrics ratios, rank corr .83 vs true daily), PDX xf (approx split, exact one-clock avg6 .86 vs mean single .81, rho .88, singles .52-1.01).
Question: is flow@bn's anchor spread (00 .52 worst, 16 1.01) a property of the signal (e.g. the 00 UTC anchor trades into the Asia open / funding stamp) or noise from the approximation?
With the true split the approx noise is gone; if the spread stays (.5 SR range) at rho ~.9, it is one sub-book's luck over 5 years (SE of SR on 5 y ~ .45), not diversifiable: avg6 can't lift
 much when rho is .9 (max lift sqrt(6/(1+5*.9)) = 1.04x). Prediction: avg6 - mean single < .1 -> FPD closes. Unstated: live flow@bn trades the 00 anchor; if 00 stays the worst by a lot in
 every year, a cheaper fix is just moving the anchor (but choosing the best of 6 in-sample is selection: a 6-way max of SR with SE .45 is worth ~ +.5 by luck alone), so no anchor switch on this.
a done: 439 coins, known answer passes (p99 rel err ~1e-16), 8 coin-months have no archive.

## LVB main-book live vs backtest (think-through 13:0x UTC 11-28, before any code)
Source: MBL (main_bn -9.1 % / 19 d checked only leg by leg), paper.run_books: main target = main_scale x sum(alloc_i x last saved target_i), then apply_risk, rebalanced whenever any
 entry has a fresh row. A replay of exactly that on the live panel is the main book's own check. Unstated pitfalls: (1) allocs and main_scale CHANGED during the period (PRB2 11-28,
 main_scale 11-27, ladder sleeve 11-27): current config replays are valid only after the last change (--since), earlier days carry a config gap I must not read as a fault; (2) the ladder sleeve
 trades inside main_bn's account: its P&L is in live equity but not in the replay (report sleeve fills separately); (3) $1,000 with 5 % caps: min orders bind more than in a $2,000 shadow (band).
Change my mind (MBL rule): corr < .7 or live < replay by > 3 % on post-change days, sleeve excluded -> chase a fault.
FPT b/c (is3_fpt.py, fpt_check.json, fpt_b_a.json, fpt_b_xf.json): true split known answer exact; one-clock singles .42-.90 (mean .705), avg6 .74, rho .91: lift +.035, bounded x1.04 by rho.
 FPD closed (no staggering of flow@bn), no anchor switch (00 -.19 vs mean = .4 SE). CLOSED OPEN.

## T9P maker at the touch, live Nov orders of flow@bn (think-through 13:2x UTC 11-28, before any run)
Source: T9C (depth adds nothing OOS; the fee saving is the only robust part), T9L (k50 live fill 88 %). At k = 0 a resting order sits at the decision mid: it fills on any trade-through,
 so the fill share should be ~95 %+, and the unfilled are the orders where price ran away immediately (flow continuing hardest). Saving per filled unit = 5 - 2 bp fee + live slip 1.1 = ~4 bp;
 cost = the unfilled share x their 24-h runaway (or, carried, the next day's re-decision). Unstated: (1) live bars are 4 h and I exclude the bar containing the order: a k0 order that would fill
 within minutes is counted only if price comes back in hours 4-24 -> fill share is UNDERSTATED, the runaway cost OVERSTATED (conservative); (2) queue position: at the touch we are behind the
 queue, a trade-through of q bp is the proxy; (3) selection: fills happen when price moves against the signal, measured as the signed move decision -> 24 h on filled vs unfilled.
Change my mind: as queued (c): net >= +2 bp/unit at q3 and fill >= 85 %.
LVB a/b/c (scripts.live_vs_backtest --main, tests/test_lvb_main.py, is3_lvb.py, lvb_b.json): main corr .95; main_bn since 11-18 corr .95, live -3.2 vs replay -5.1. small:main_bn corr -.02 on the $5 band,
 .79 and -0.60 = -0.60 with per-symbol minima: holds 3/31 targets, 10 % of the 57 % target gross (BTC target $36 < $50). The $200 BN twin is not main_bn at $200. CLOSED OPEN -> SMB.
T9P a/b/c (is3_t9p.py, t9p_ab.json, t9p_b.json): at-touch k0 on 4h bars -32 bp/unit (an exclusion artefact: hand-checked BTC 11-21 fills 2 min later); on HL 1-min paths 99.9 % fill,
 median 1 min, net +3.97 bp/unit vs live taker, 14/14 days. PASS by the stated rule -> T9G frozen k0/q3/carry. CLOSED OPEN.

## SMQ $200 Binance with per-symbol minima (think-through 13:0x UTC 11-28, before any run)
Source: LVB (small:main_bn holds 3/31 targets, 10 % of target gross; BTC target $36 < $50). main_bn's mix is ~57 % gross over ~30 names = ~2 % per name = $4 at $200: below $5 for most names,
 so a truncated $200 book holds only its largest weights (BTC hedge? capped alts). Expect: SR falls a lot and the book is mostly cash; the band-only small_acct says little changes (it skips
 trades < $5 but lets every position be opened by a bigger move). Unstated: a $200 trader would not hold 30 names; he'd hold the few strongest. That is form c (top-N re-scaled), a different book,
 judged only descriptively. Account kept at a constant $200 (no compounding; re-funded) so the minimum binds the same way every year. Change my mind: truncated $200 SR within 80 % of $1,000 ->
 the $200 BN account is fine and only STATUS needs a deployed-gross note.
SMQ a/b/c/d (is3_smq.py, smq_abc.json, smq_d.json): main_bn mix $1,000 1.75 (vol 23.5); $200 band 1.71; $200 per-symbol minima 1.70 at gross .45, deployed .47/.58/.65/.62/.39/.19 by year (2026: 2.6 names).
 Legs alone die at $200 (flow .19). Top-N vol-matched: N4 1.56 / deployed 2026 .47: deployment only. First run of a forgot the .5 allocs (gross 1.6, vol 47 %): caught by the vol, rerun. CLOSED OPEN.

## T9Q maker at the touch on HL's own live fills (think-through 13:1x UTC 11-28, before any run)
Source: T9P (BN orders on HL-proxy minute paths: 99.9 % fill, +4 bp/unit). Here venue = path = HL, so no proxy. HL saving per filled unit = 4.5 - 1.5 = 3 bp + live slip (HL thin books:
 slip larger than BN's 1.1 bp, so the saving should be bigger on thin names). Unstated: (1) HL queues on thin names are short but a trade-through by q on a thin name can be one small print
 (the 1-min low is a single trade): q 5-10 bp guards; (2) HL fills from the slow legs (PRB2 lam .33) are small partial steps: many tiny orders, maybe below the $10 minimum when maker-split;
 (3) adverse selection again lives only in the unfilled tail. Change my mind: as queued (c).
T9Q a/b/c (is3_t9q.py, t9q_ab.json): HL books' own fills on HL 1-min paths: 99.8 % fill at q5, median 1 min; main +3.89 bp/unit (40 orders, 13/13 d), all books +2.61 (one thin-name runaway +583 bp).
 ~+1.2 %/yr at main's turnover: real, small. T9c frozen k0/q5/carry. CLOSED OPEN.

## SMH $200 HL main book (think-through 13:1x UTC 11-28, before any run)
Source: LVB/SMQ. Live: small:main holds ONLY BTC ($31, 16 % gross) vs main 26 names / 67 % gross: its -4 % is BTC's November fall, not the strategy. HL main = blend(listing_short, lowvol, tsmom,
 slow_lam .33) x main_scale .871, ~26 names at ~2.6 % each = $5 at $200 < $10 HL minimum: only BTC (the beta hedge, big weight) clears it. Expect the backtest deployed share to be
 tiny for all years with many names; unstated: the slow legs (lam .33) make trades even smaller (partial steps), so with the band model even more is skipped.
SMH a/b/c (is3_smh.py, smh_a.json, smh_b.json): HL $200 holds 2-3.6 names (BTC + 1-2) of 27-144, deployed .41-.57; live = BTC only ($31). SR 1.12 is BTC timing. CLOSED OPEN -> SMB (both venues).
SMR a/b/c (kripto/research.py small_minima / min_weight / small_acct_min + small_deployed, tests, is3_smr.py, smr_b.json): known answer exact (diff 0.0). Docs + standing lesson. CLOSED FEATURE.
 Left for a research session (SMB): STATUS $200 rows with deployed share; re-quote candidates' small_acct_min when their WFs are next re-run (no extra registry lines today).

## SMD a $200-able book (think-through 13:1x UTC 11-28, before any run)
Source: SMQ d (BN top-N vol-matched: N4 1.56, deployed 2026 .47), SMH (HL $200 = BTC + 1-2). A $200 trader with a 25 % vol target has ~$120-170 of gross: at $10 per name that is <= 12-17 names,
 and with BTC as the hedge leg taking a big share, fewer. Unstated: he would not truncate (drop everything small) but ROUND: place the minimum on a name the model wants at >= half the minimum,
 accepting over-weighting the weakest names; that keeps breadth (the source of a x-sec book's SR) at the price of tracking. Over-weighting raises gross, so the vol is capped at the $1,000 book's.
Change my mind: as queued (c). Prior: low for HL (the blend's tsmom/lowvol legs are broad; few-name versions lose breadth), medium for round-to-min.
SMD a/b/c (is3_smd.py, smd_a.json, smd_b.json, smd_track.json): top-N fails (3.7 names); round-to-minimum PASSES: HL 1.21-1.23 vs 1.58, deployed .61/.72, corr .78; BN 1.50 vs 1.77, .83/.75, corr .91.
 BN band bug ($10 -> $5) caught by comparing with SMQ. CLOSED OPEN -> backlog SMX (small: twins trade round-to-min).

## SMY round-to-min on the live small twins (think-through 13:2x UTC 11-28, before any run)
Source: SMD (history: round-to-min tracks .78 HL / .91 BN). Live since 11-18 is 10 days: a replay of what small:main / small:main_bn WOULD have held with the rule, compared with the live
 big sibling (main / main_bn) day by day. Unstated: (1) at $200 a minimum-sized position is 5 % (HL $10) or 2.5 % (BN $5), BTC 25 % on BN ($50): rounding BTC up to $50 when the target is $25-49 doubles
 the BTC leg; (2) names hovering near half the minimum enter and leave at full minimum size: churn at 4.5-5 bp per crossing; the $10 trade band does not stop a crossing (it is a 5 % jump);
 (3) 10 days, effective n ~10: only a gross failure (corr < .5) would count against SMX.
SMY a/b/c (is3_smy.py, is3_smd churn, smy_a.json, smy_b.json): truncation replay = live small twins exactly (known answer); round-min live corr .94 HL / .87 BN; churn 13/15 % of gross;
 hysteresis worse (1.01/1.39). SMX spec frozen: round-to-min at half the minimum, no hysteresis. CLOSED OPEN.

## T9R pair book at the touch, leg risk (think-through 13:2x UTC 11-28, before any run)
Source: T9P/T9Q. The pair book is long one venue, short the other in the same coin. Both legs rest at the decision price; on one price path a buy fills on a dip, a sell on a rise. If both fill
 at the same level, the gap between them costs nothing (each leg's entry is the level; the open leg's P&L over the gap is zero when the other fills at that level). The cost is a leg that NEVER
 fills in 24 h: the filled leg is then unhedged and, by construction, on the wrong side of a one-way move (the hedge failed to fill because price ran in the direction that hurts the filled leg).
 Unstated: the pair book's edge is funding spread (bp/day), tiny next to a 1 % directional move, so even rare one-leg cases can eat the saving; the fallback (taker at the end) caps it.
 BN leg judged on the HL path (same coin; basis few bp; q 5 bp).
T9R a/b/c (is3_t9r.py, t9r_ab.json): pair legs at the touch: 97.8 % of pairs both filled, gap median 5 / p90 124 min, 1 one-leg pair -306 bp; net +3.06 bp/leg unit. Gap clause fails: pair stays taker. CLOSED OPEN.

## MBT main_bn turnover gap (think-through 13:2x UTC 11-28, before any run)
LVB b: since 11-18 main_bn live turn 1.40 vs replay 2.12; shadow:flow@bn 4.74 vs 5.13 (close). main_bn = .5 flow + .5 blend_nested@bn; blend_nested@bn's shadow only started 11-26.
Suspects: (1) the 11-26 mix change: before 11-26 main_bn traded a different second leg; the replay uses today's (blend_nested@bn since 11-18): a config gap, not a fault: test by splitting
 days before/after 11-26; (2) netting: flow and blend opposite on a coin -> live nets, replay nets too (same); (3) per-symbol minimum at $1,000 (BTC $50 = 5 %): replay now has it;
 (4) the 'due' logic: main rebalances only on a fresh row or alloc change. Expect (1) to explain most of it.
MBT a/b/c (is3_mbt.py, mbt_ab.json): main_bn turnover gap = the 11-26 mix change (before .62 vs 1.45, after .35 vs .40); no skipped rebalance; tool prints the last config change. CLOSED DEAD (no fault).
SMP a/b/c (is3_smp.py, smp_a.json, smp_b.json, kripto/venue_pair.whole_pairs + tests): live small:main@pair held GRAM@bn / ZEC@bn unhedged (27 % of gross). FIXED: pairs whole or nothing.
 History $200: per-leg truncation SR 1.32, whole 6.57, round-up both 7.33 ($1,000 7.34). CLOSED OPEN.
TWC a/b/c (scripts/twin_check.py + health WARN + tests, twc_ab.json): first run found the 2 known orphans + 2 new faults (pair INIT resized on BN only; small DOGE kept the wrong side after
 a below-minimum flip); fixed: venue_pair.whole_pair_trades, paper.rebalance closes on a below-min flip. CLOSED FEATURE.
LVP a/b/c (live_vs_backtest venue pair, lvp_ab.json): shadow pair corr .82 (lag test .03/.82/-.11), live +0.88 vs +0.67 %, funding .97 vs 1.05 %. main@pair 1 day. CLOSED OPEN.

## T6P T6b precheck (13:3x UTC 11-28): data integrity + power, no returns looked at
T6P a/b (is3_t6p.py, t6p_ab.json): 453/453 hours, 0 gaps, 38 accounts/snapshot but only 14 % day-to-day overlap (3812 accounts in 19 d); 177 coins/day with >= 3 accounts; x sd .70, AC .70.
 MDE daily rank IC: 14 d .135, 28 d .096, 60 d .065. PRE-REGISTRATION T6b (written before any return is joined): signal x(coin, day) = mean over the day's hourly snapshots of
 sum(sign(szi) x positionValue) / sum(positionValue) over accounts holding the coin, coins with >= 3 accounts; outcome = next UTC day's simple return on HL (close to close), ranked
 cross-sectionally; statistic = mean daily Spearman IC, t from day-clustered (one IC per day) with Newey-West 3 lags. EXPLORE = 2026-11-10 .. 2026-12-07 (28 d): look, choose sign,
 at most 2 variants (level x, and per-account change dx over 1 d on accounts present both days). CONFIRM = 2026-12-08 .. 2027-02-05 (60 d), untouched until then: PASS = same sign as
 explore, t >= 2, and IC >= .03. Fade vs follow is decided on explore only.
T6P c: pre-registration above, copied to backlog T6b. CLOSED.

## FLX flow@bn decay (think-through 13:3x UTC 11-28, before any run)
Source: SMQ b (flow alone SR by year 2.66/-.01/2.02/1.07/.47/.22 at main weight), FLL (live = 3-5th pct of backtest 19-d windows). Decay mechanisms: (1) crowding (taker-flow
 continuation is a known signal; more market makers lean on it); (2) the universe grew 113 -> 532 names: the 5 % cap spreads the book over more, thinner names where costs eat the edge;
 (3) a regime (2023 was a trend year for alts). Unstated: 2021 and 2023 dominate the average; a 'decay' test with 6 yearly points has no power: slope t over monthly returns with HAC is
 the minimum. Change my mind: monthly-return slope HAC t <= -2 AND IC by year falling in 2025-26 vs 2021-24 -> real decay; else 'weak recent years' consistent with noise.
FLX a/b/c (is3_flx.py, flx_ab.json): flow slope HAC t -1.0 (blend -1.34): no significant decay; but 2025-26 flow = funding 18.9/15.4 %/yr + price +4.7/-1.6 (2023-24 price 33-35): the price
 edge is ~0 for 2 years, flow is now a carry book overlapping blend. No clause met, no lifecycle change. CLOSED OPEN -> backlog FLX2.
SXR a/b/c (sxr_a.json, sxr_b.json): live $200 twins deployed 0-.90 of their shadow (carry@bn 0, flow@bn .15, blend_nested .21); round-to-min would give .79-1.09 for all entries. carry_trend@bn gap -> TWV d. CLOSED OPEN.
CTG a/b/c (ctg_ab.json): small:carry_trend@bn: BTC target $56.40 = 58 % of its gross, Binance step .001 BTC > $56 -> floored to 0; the rest < $5. No fault; SMX rounds to max(min, one step). CLOSED OPEN.
SMA a/b/c (kripto/research.round_to_min, small_acct_round, tests, is3_sma.py, sma_b.json): known answer exact. CLOSED FEATURE.
FLP a/b/c (is3_flp.py, flp_ab.json): main_bn mix .5 flow 1.75 vs blend alone 1.66 vs .25 flow 1.80 (2025-26 .86/.98/.99); funding overlap per coin .85. FLX2 pre-registered (+.1 OOS SR keep bar). CLOSED OPEN.

## SMXB build SMX (14:5x UTC 11-28)
SMXB a/b: built round-to-min for the live small: twins (paper.round_targets_to_min, effective_min = minimum rounded up to whole steps; venue_pair.round_pairs_to_min); 222 pass, trader 14:50 exit 0.
 Not capped by max_gross after rounding (worst case at $200: every name at the minimum; HL 20 x $10 = 1.0x, far below max_gross). Form c after the 11-29 00:00 rebalances (deferred 01:30).

## SMXR dry-run of SMX before its first live rebalance (think-through 15:0x UTC 11-28, before any run)
Source: SMXB (code shipped 14:50), SXR (would-be deployed .79-1.09), CTG (BN BTC step). Question: what will each small: twin hold at the 11-29 00:00 bar, and does any rounded target
 break a risk cap? Unstated by the spec: (1) apply_risk caps weights BEFORE rounding, so rounding can push one name past max_asset_weight .35: BN BTC one step ~$90 = .45 of $200;
 a small trader with a 35 % per-name cap would simply not hold BTC there; (2) rounding raises gross most for books with many tiny weights (flow@bn ~500 names x $2-3 -> up to N x $5);
 (3) the first rebalance is a transition: every rounded name is opened at once, one-off fees. Method: copy state/paper.db to /tmp, re-run run_books there with the latest saved targets,
 live marks (one HL + one BN public request) and the shipped rebalance with mark fills; read positions. Change my mind: any small book > max_gross or a name > .35 -> fix in code (general rule).
SMXR a/b/c (is3_smxr.py, smxr_ab.json): dry-run of shipped SMX: deployed .00-.84 -> .62-1.36 of the sibling; no cap breach (max w .30 = BN BTC one step $59); transition fees $0.34 total.
 Open: small:main_bn gross x1.36 its sibling (over-weighting the weakest names) -> watch vol in SMXB c / 30 d. CLOSED OPEN.

## TLQP TLQ2 precheck (think-through 15:1x UTC 11-28, before any run)
Source: TLQ (top10 in the lam1 blend: 2026 1.99 vs 1.47, 2025 tie), TLQ c (explore years with slow .33: 1.20 vs PRB2's own number), TLX (Binance held-out fails: HL-specific).
 Form a would repeat TLQ b/conf: skipped. New: (d) top10 inside the SHIPPED main config (blend_nested slow_lam .33): does top10 still add once PRB2 already cut the slow legs' turnover?
 TLQ said they overlap by half. (c) phase: HL daily bars close at 00:00 UTC; if top10's 2026 gain sits on one anchor it is noise. Unstated: thin HL names are fresh listings
 (decaying float, squeezes): top_n 10 removes them from tsmom but listing_short still trades them, so the book keeps that exposure through the other leg.
 Change my mind: top10 >= top20 with slow .33 in >= 3 of 4 years AND on >= 3 of 4 anchors -> the WF is worth its DSR count; else TLQ2 drops to low.
TLQP d/b (is3_tlqp.py, tlqp_d.json): in the shipped slow-.33 main, tsmom top10 vs top20 1.63 vs 1.49 pooled 2023-26 (3/4 years, 2025 -.10), 2x cost 1.43 vs 1.28; known answer lam1 = TLQ.
 Overlap with PRB2 ~full (top10 lam1 1.61 ~ top10 slow 1.63). a skipped (dup TLQ), c skipped (HL hourly 228 d: listing ages/lookbacks broken). CLOSED OPEN -> TLQ2 WF = shipped vs top10 slow .33.

## SMV rounded twins' gross/vol tail (think-through 15:1x UTC 11-28, before any run)
Source: SMXR (today small:main_bn gross x1.36 its sibling), SMD b (full-sample vol equal: HL 24.9 vs 24.3 %, BN 23.4 vs 23.5; mean deployed .62-.89). Rounding adds gross when many
 targets sit between half the minimum and the minimum (each is pushed up by up to x2) and removes it below half; on average they cancel, but on a day with a wide, flat target book
 (BN: flow spreads 5 % caps over hundreds of names) the push-ups dominate. Unstated: what a $200 trader fears is not the mean but a stretch of weeks at 1.5x the risk he chose.
 Change my mind: p90 of the 60-d rolling vol ratio > 1.25 on either venue -> a general gross cap; else no change.
SMV a/b/c (is3_smv.py, smv_ab.json): rounded-$200 vs $1,000 gross p90 .95 HL / 1.01 BN (>1.25 on 1 day each); 60-d vol ratio p90 1.20/1.19 (bar 1.25), yearly peaks HL 2024 1.53, BN 2025 1.31.
 The tail is concentration (few minimum-sized names), not gross: no cap. CLOSED DEAD (no fault).

## PRBF power of the PRB2-F forward judge (think-through 16:5x UTC 11-28, before any run)
Source: PRB2 WF (slow .33 OOS 1.82 vs 1.45; costs 8.6 -> 5.5 %/yr full period), backlog PRB2-F (KEEP if slow fees+slippage/day <= 75 % of lam1's AND t(slow - lam1 daily P&L) > -1 at >= 30 d).
 The two shadows hold the same names most days, so the difference series is far less noisy than either book; but the slow legs lag, so the difference is autocorrelated (t needs HAC).
 Expect: mean gain ~ (1.62-1.33) x 25 % vol ~ 7 %/yr = ~2 bp/day against a diff sd of maybe 30-60 bp/day -> MDE at 90 d ~ 6-12 bp/day: the P&L clause cannot confirm, only catch a disaster.
 The cost clause is the one with power: costs are deterministic given turnover, but turnover itself swings with regime (trend reversals make both trade), so the 30-d ratio has a spread.
 Unstated: live slippage is the thin-book spread, not the model's; the ratio is self-normalising (same names, same spreads), so model error mostly cancels. Change my mind: if >= 20 %
 of 30-d windows fail the 75 % cost clause in backtest, the clause is a coin flip and needs a longer window (restated, no gate change).
PRBF a/b/c (is3_prbf.py, prbf_ab.json): slow vs lam1 corr .976, diff sd 31.9 bp/d, mean +1.39 bp/d (+5.1 %/yr, HAC t 1.57, + in all 4 years); MDE 7.1 bp at 90 d = 5x the gain.
 Cost ratio .655, fails <= .75 by chance 23/18/13 % at 30/60/90 d. Backlog PRB2-F restated: 30 d disaster check, verdict at 90 d. CLOSED OPEN.

## FLXF FLX2 precheck (think-through 16:5x UTC 11-28, before any run)
Source: FLX (2025-26 flow gross = funding 18.9/15.4 %/yr + price +4.7/-1.6), FLP (funding overlap with blend per coin .85). Mechanism: 3-d taker-buy imbalance is highest where
 crowds chase (longs pile in -> funding high); flow is LONG those (continuation), so it should PAY funding, not receive it. That FLX found funding income means flow is often short the
 crowded names or long the negative-funding ones: i.e. late in the move the imbalance has turned (sellers absorbing) while funding still lags. Unstated: the trader he imitates
 never looks at funding; a funding-neutral flow tests whether the flow information has price content of its own. Frozen (iii) = residualise the score on trailing 7-d mean funding.
 Change my mind: if (iii)'s price part is ~0 in 2021-24 too, flow's 'price edge' was always partly funding-correlated price drift, and FLX2's 'flow-without-funding' arm is moot.
LV1S: closed as a duplicate of LV2 (funding filter = random drops) / LVH (universe) before any run; the refill had read the stale backlog LV1 line, not findings. Backlog LV1 corrected.
FLXF a/b/c/d (is3_flxf.py, flxf_abc.json, flxf_mix.json): flow@bn gross 50 % on the funding-receiving side (+10..26 %/yr funding, small price); paying side = the price edge (2021/23/24), ~0/-7 in 2025/26.
 Frozen (iii) resid_f7: SR .77 (vs 1.06), corr blend .17 (vs .40), price 2025/26 +12/+3; .5/.5 mix with blend 1.75 = 1.75 (blend alone 1.66). Paying-only dead (.09). CLOSED OPEN -> FLX2 arm (iii).

## NPC3 threshold-free nested selection (think-through 16:5x UTC 11-28, before any run)
Source: NPC (cap .4 passed prereg), NPS (knife-edge: .5 inert, .3 loses). The idea behind the cap is right (two legs on the same factor waste risk) but a hard cap turns it into a threshold.
 The direct, threshold-free statement: choose the SET whose equal-risk sum had the best expanding Sharpe (that already prices the correlation). Unstated risk: with 175 candidate sets per
 refit the max is an optimiser on noisy Sharpes (error maximisation); it may pick odd pairs with short common histories. Guard: every leg needs its own SR > 0 and 240 d, common window
 = from the latest leg's start; shrinking correlations 50 % to 0 is the standard antidote and is a variant, not a tuned knob. Change my mind: >= 3 of 4 variants (size 2/3/4, shrunk 3)
 beat standard pooled on BOTH venues -> WF worth its DSR count; else NPC2 stays low and H4 unchanged.
NPC3 a (npc3_hl.json): HL max combined Sharpe over sets <= k mostly holds listing_short ALONE (mean 1.4-1.5 legs): pooled 1.24-1.31 vs 1.21 but 2026 1.20 vs 1.45 = concentration, not diversification.
 Added e (exact 3 legs): 1.02 (differs on 3 refits, 2026 .79); exact3 shrunk 1.22 (2 refits) = standard. bnall in unit is3-npc3 -> data/is3/npc3_bnall.log.
NPC3 b/c/d (npc3_bnall.json): bnall size3 1.82 vs 1.52 (6/6 years >=), size2/4/shr3 1.60/1.88/1.79; swaps carry_trend -> tsmom. Bar met by letter (HL 3/4 via concentration). Backlog NPC2: one WF on bnall. CLOSED OPEN.
TLQB a/b/c (is3_tlqb.py, tlqb_a.json): batch 2026-11-29_tlq2.json (1 config, baseline = live params exactly, probe .31 GB). CLOSED OPEN (WF = research session).
NPCB a/b (kripto select='combo' + test, npcb_*.json): known answer exact HL + bnall, H4 unchanged; batch 2026-11-29_npc2.json (probe .75 GB). c after the trader run.

## T3S HL-BN funding spread as a crowding signal (think-through 17:1x UTC 11-28, before any run)
Source: backlog T3 (HL retail flow distinct; HL hourly vs BN 8h funding). Mechanism: HL funding above Binance's for the same coin = HL longs pay more than the wider market's = leveraged retail
 demand concentrated on HL. If that retail is late/wrong (chasing), the coin underperforms; if it is informed (HL whales), it outperforms. Arbitrage (fspread_hold) keeps prices aligned, so the
 signal is about the coin's price on both venues, not the HL-BN basis. Unstated confounders: (1) the spread rises with HL's own funding level (= the carry sort tsmom/lowvol already touch);
 (2) chasers arrive after a rally, so the spread correlates with the 7-d return (momentum / reversal); (3) new HL listings have extreme spreads (listing_short overlap). Form b controls (1),
 I add the 7-d return to the partial IC too. Change my mind: explore |t| >= 2 on daily IC after both controls, monotone quintiles, else DEAD/OPEN by MDE.
T3S a/b/c (is3_t3s.py, is3_t3s_c.py, t3s_explore.json, t3s_c.json): HL-BN 7-d funding spread vs next HL return: IC +.021 at 7 d (t 1.43), partial after funding level + r7 +.023 (t 1.71), placebo 0;
 sign = follow (HL premium -> outperforms), quintiles top-vs-rest not monotone. In the main book longs on high spread +16.5 vs +0.8 bp/unit/day (t 1.58). Below the bar; confirm 2025-04+ unopened. CLOSED OPEN.
 Overlaps FC1C (11-27; missed at queueing: grep "gap" too): follow sign already failed a frozen confirm 2025-07+ inside listing_short. Prior LOW.

## L6M ewm20 vol forecasts on the shipped main books (think-through 17:1x UTC 11-28, before any run)
Source: L6V (ewm20 cut quarterly TE 9-23 % in 6/6 single-book cells; SR mixed; xsmom prereg confirm failed). The decision is design-level (all books), so what matters is the two books
 that trade. Mechanism: cc60 lags vol regime shifts by weeks; ewm20 (halflife 20 d) reacts faster, so the book is smaller right after a vol spike (good: fewer worst months) and larger
 sooner after calm (bad if calm precedes a crash). Unstated: faster vol = more size changes = turnover and costs, which on HL thin names cost 8-22 bp/unit (HTN); the slow legs (PRB2)
 damp part of that. Change my mind: TE down on both books AND worst month not worse AND SR not worse in > half the years -> recommend L6 to the research session; else stays low.

## FJP power of today's three forward judges (think-through 17:1x UTC 11-28, before any run)
Source: PRBF (slow vs lam1: corr .976, MDE 5x the gain at 90 d; only the cost ratio has power). The three new arms differ from their baselines much more than PRB2 did (FLX2 iii corr .85 to
 flow; NPC2 swaps a whole leg; TLQ2 drops half of tsmom's names), so their difference series are noisier and the P&L clause will have even less power; their cost ratios differ by less.
 Expect: no P&L clause can confirm in 180 d; forward days are a disaster check only, and the decision rests on the WF + the general rationale. Writing that down before any shadow starts
 keeps a lucky 90 days from becoming an adoption. Change my mind: an MDE at 180 d <= the in-sample gap for any arm -> that arm's forward clause can be a real test.
L6M a/b/c (is3_l6m.py, l6m_hl.json, l6m_bn.json): ewm20 vs cc60: main_bn better on all (TE .30/.35, worst month -12.8/-15.4, SR 1.88/1.75); HL main worse (TE .51/.45, worst month -13.1/-12.1, SR 2/4 y worse).
 Clause 'both books' fails -> CLOSED DEAD as an all-books design change. Side note: HL main realised vol 28 % vs 25 % target over 2023-26 (cc60): main_scale (AL2b) is the live fix.
FJP a/b/c/d (is3_fjp.py, fjp_abc.json): MDE at 180 d = 4.1-4.9x each arm's gap (FLX2 mix iii-i mean -4.0 %/yr t -1.43; NPC2 +8.3 %/yr t 1.42; TLQ2 +3.6 %/yr t 1.36). TLQ2 cost ratio .93:
 my 17:07 '<= .85' clause would fail 95 % by chance -> restated (batch note + backlog) to disaster checks. CLOSED OPEN. Lesson: compute the power of a forward clause before writing it.

## L1T lead-lag as execution timing (think-through 17:2x UTC 11-28, before any run)
Source: findings L1 (HL lagging Binance this hour predicts HL next hour, rank IC +.031, t 7.9, but 5 bp top-bottom = dead as a taker strategy). New angle (A1 audit, owner: use a signal as a filter
 for a book that works): the HL main book must trade anyway each day; choosing WHEN (now vs +1 h) costs no extra fee, so a 2-5 bp edge is pure saving. Unstated: waiting 1 h also lets the
 daily signal decay (tiny at daily horizons) and the HL book trades thin names where the lag is largest. Rule fixed now: per trade, L = sign(trade) x (BN 1h ret - HL 1h ret) before the
 decision; L < 0 means Binance moved against our trade direction and HL has not caught up -> HL should move our way?? No: HL follows Binance, so if BN fell relative to HL and we buy, HL
 will fall -> waiting buys cheaper. So wait when L < 0, trade now when L >= 0. Change my mind: held-out saving < 1 bp/unit or not above the random-delay placebo -> DEAD.
L1T a/b (is3_l1t.py, l1t_abc.json): HL main daily trades: waiting 1 h costs 3.7 bp/unit on average (price keeps moving our way); by lag tercile -.2/-4.9/-5.6 bp. Rule saving -.02 bp. CLOSED OPEN (one form; queue needs 3 for DEAD).
 Corollary: the live fill delay (3 min) matters more than timing; 3.7 bp/h x 42 units/yr ~ 1.5 %/yr if trades slipped by an hour.
 L1T caveat: measured on the 1d clock (decision at the 00:00 close); live daily books decide on the 4h bar closing 04:00 and fill ~04:06 (findings 976), 6 min after the decision: the 3.7 bp/h continuation costs ~0.4 bp/unit at that delay. Checked fills table 11-20..28: no fault.
A1T a/b/c (reading, 11 findings entries opened): T9 family relabel (r1/r2 dead, maker fee OPEN -> T9G); minute-bar holds (dead at taker; maker = ladder); resrev holds. A1 list exhausted. CLOSED OPEN.
A1T a/b/c (reading, 14 findings entries opened, a1t_ab.json): T9 family relabel (r1/r2 dead, maker fee OPEN -> T9G); minute-bar holds (dead at taker; maker = ladder); resrev holds. A1 list exhausted. CLOSED OPEN.
NPCB c: trader 17:11-17:24 exit 0. CLOSED FEATURE.
T9W a/b/c (scripts/maker_ledger.py, tests/test_maker_ledger.py, t9w_ab.json): T9G as a frozen forward ledger (orders since 11-29, two 4h bounds), known answer = T9P exactly (-32.25 / +4.08);
 retro runs it; MDE at 60 order-days ~12 bp vs a +4 bp saving. CLOSED FEATURE.
T9WH a/b/c (maker_ledger --venue hl, t9wh_ab.json): HL forward maker ledger, known answer = T9Q exactly (main 40/+3.89, blend_nested 91/+3.92); retro runs it. CLOSED FEATURE.

## T6S T6b frozen code (17:3x UTC 11-28, before any return is joined)
Source: T6P pre-registration (x, IC vs next UTC day HL return, NW 3, explore 11-10..12-07, confirm 12-08..02-05, PASS = same sign, t >= 2, IC >= .03). Freezing the second variant here:
 dx(coin, d) = sum over accounts holding the coin on BOTH day d and d-1 of (sv_d - sv_{d-1}) / sum over them of (value_d + value_{d-1}) / 2, with sv = sign(szi) x positionValue averaged
 over the day's hourly snapshots; coins with >= 3 such accounts. Code refuses an explore run before 12-08 and a confirm run before 02-06, so nobody (me) peeks early.
T6S a/b/c (is3_t6b.py, tests/test_t6b.py, t6b_dry.json): T6b frozen in code (dx defined before any return), guards refuse early runs; 173 coins/day. CLOSED FEATURE; T6E due 12-09.

## E1H lshock on HL 1-min (think-through 17:3x UTC 11-28, before any run)
Source: findings lshock (OPEN, tail-event: 3 crash days = 72 % of P&L; z=8 pre-registered 11-15 on 52 unseen BN coins, +91 bp/trade, every year positive). HL is retail-heavy with its own
 liquidation engine (HLP vault takes over liquidations, no auto-deleveraging bursts the same way), so the spring-back may differ: a liquidation on HL is absorbed by the vault, which
 itself unwinds = a slower, smaller bounce. Unstated: the bounce is paid by the forced seller; on HL the vault's inventory risk is the counterparty. 16 days with probably no cascade
 day: expect very few z=8 trades; the value is that it accrues. No tuning: frozen configs only, verdict at >= 60 trades.
E1H a/b/c (is3_e1h.py, e1h_ab.json): lshock frozen on HL 1-min (101 coins, 16 d): z=8 2 trades (PAXG -21, LIT +378 bp), z=6 3; hand check exact. Weekly in the retro. CLOSED OPEN.
SMB1 a/b/c (scripts/twin_deployed.py + scoreboard, smb1_abc.json): $200 deployed share now a fact line; baseline small:main .24, main_bn .22, main@pair .75. CLOSED FEATURE.

## LSH2 listing_short hold 60/90/120 (think-through 17:3x UTC 11-28, before any run)
Source: T2b(b) (abnormal return median HL -17/-49/-82 % at d14/60/120, bnall -12/-34/-51 %: ~linear to d120), registry (hold 30/60/90 in grids, 120 never). Mechanism: supply overhang
 (unlocks, airdrop sellers) keeps coming for months; but by d60-120 the survivors are the coins that held up (selection), the float has rotated, and shorts are crowded (funding paid
 by shorts rises: LS1 found shorts PAY funding 2-10 %/yr). Unstated: a late-tranche short is short the names that already fell 50 %: squeeze risk per unit is higher (low price, high
 vol, thin). So the question is the 90-120 tranche alone, after funding and costs, not the book's Sharpe. Rule (form c) written in the queue before running.
LSH2 a/b/c (is3_lsh2.py, lsh2_bnall.json, lsh2_hl.json): hold 60/90/120 SR bnall .49/.32/.19, HL 1.33/1.21/.96; 90-125 d tranche bnall -9.8 bp/unit/day (2/4 y), HL +5.6. CLOSED DEAD (60 stays).

## T5E pre-statement (17:3x UTC 11-28, before any 2021-22 metric is read)
Metrics coverage 2021-22 now 100 % (was 72/76 % on 11-27). T5c's diagnosis was 'regime-dependent sign' (OI-building winners faded in 2023's range, continued in 2025-26). That is a story
 fitted after seeing 2023-26; 2021-22 is its only clean test. Frozen split: trend day = |BTC trailing 60-d simple return| >= 20 %, else range (round number, not fitted). Order: check the
 story holds on the seen years under this exact split (else stop), then one look at 2021-22.
T5E a/c (is3_t5e.py, t5e_seen.json): F3 winners' fade sits on trend days (+.021) not range (-.002): regime story fails; my first flag had the sign flipped (caught, fixed before any unseen look). 2021-22 unseen. CLOSED OPEN.

## X1P power of the X1f forward judge (think-through 18:5x UTC 11-28, before any run)
Source: backlog X1f (retire per §4 if live 60-d Sharpe < 0; 'if live vol stays >= 3x backtest, recompute DSR'), X1V (live vol = backtest's own vol on those days), FJP method. No chat records.
The judge as written has two clauses: (1) live 60-d SR < 0 -> retire; (2) live vol >= 3x backtest -> recompute DSR. Neither had its power computed. fspread_hold is a carry book: high SR
 (backtest ~2 on low vol ~1.4 %/yr) with positive AC (holdings persist), so short windows have fat-tailed vol (X1V: a 10-d window at the 98th pct). Unstated: main@pair = the same strategy
 at alloc .5 (scaled), so one series answers both; live started 11-12 (shadow) and 11-27 (main@pair): ~16 and 1 days. What a sceptic wants: P(60-d SR < 0 | backtest true) = the false-retire
 rate, and the 60/90-d MDE of live-minus-backtest mean vs the backtest mean itself (can we tell 'edge gone' from luck?).
Change my mind: false-retire rate < 10 % and MDE(90 d) < backtest mean -> clause (1) is a real test; else it becomes a disaster veto and the horizon moves to where MDE < mean.
X1P a/b (is3_x1p.py, x1p_ab.json): bt 2024+ 2.4 bp/d, AC1 .15; MDE of the mean = 1.05x the mean at 90 d, .52x at 365 d; at the 2026 edge (0.58 bp/d) 2.1x at 90 d, 1.06x at 365 d.
 False-retire P(60-d SR<0) 6.6 % (2024+) / 16.5 % (2026). Live 16 d: +5.5 bp/d (+.52 MDE units), vol 3.07x full-sample bt but = bt's own on those days (X1V). Clause needs restating (form c).

## LSH3 listing_short weighted by age (think-through 18:5x UTC 11-28, before any run)
Source: LSH2 tranches (hold-120 book; price+funding bp/unit/day by age). HL: 0-30 +52-4, 30-60 +22-3, 60-90 +8, 90-125 +7 = front-loaded; bnall 2020-23: 0-30 +8+3, 30-60 -8+3, 60-90 -28+2 = no slope.
Mechanism if real: HL listings are perp-only fresh float (pre-market hype, airdrop recipients sell into perp longs), so the overhang clears in weeks; Binance perps often list after spot
 (float already price-discovered), so the decay is slower and noisier. Unstated: (1) front-loading = more weight in the first days, where squeezes are worst (low float, max hype) -> the
 tail per unit is fatter, so judge at matched vol and quote the worst day; (2) fewer effective names -> more idiosyncratic risk; (3) skip_days=1 stays (day-0 prices are not tradable).
CONTAMINATION: LSH2 already printed HL 2025-26 tranches (0-30 +34.6 % in 2025), so HL 2025-26 is SEEN; the clean check is bnall 2024-26 (tranches never computed there). Form b rule fixed:
 linear decay (w ∝ 60 - age) or flat 30 worth a WF only if it beats flat 60 at matched vol in >= 3 of 4 explore years on bnall 2020-23 AND both HL 2023-24 years; then ONE look at bnall 2024-26.
Prior: low (bnall explore shows no slope, so the bnall clause probably fails; then it is an HL-only story, which needs a venue reason, and the venue reason above is plausible but unproven).
LSH3 a/b/c (is3_lsh3.py, lsh3_hl.json, lsh3_bnall.json): null check 0.0. bnall 2020-23 SR flat60 .49 / linear .91 / flat30 1.14 (3/4 y each); HL 2023-24 .85/.93/.91 but 2024 worse for both.
 Rule (bnall 3/4 AND both HL years) fails on HL 2024 -> no WF, bnall 2024-26 unseen. My prior 'bnall has no slope' was wrong (LSH2's 30-60 tranche was -8 bp/unit/d). CLOSED OPEN -> backlog T2b(f).

## X1F fspread_hold@pair live funding vs the backtest's (think-through 18:5x UTC 11-28, before any run)
Source: X1P (P&L clauses have no power; the funding flow is a measured cash flow, little noise). Live funding rows: amount = -notional x rate per print (sign checked on 2 rows: long + positive
 rate pays). Three ways live can differ: (i) PRINTS: live BN prints come from a separate cache (data/bn/live_funding) than research (data/bn/funding_all), HL from the same files (so the HL check
 is only internal consistency, it cannot see a wrong HL source); (ii) NOTIONAL/TIMING: which hours a leg was held and at what mark; (iii) PAIRS: live holds other pairs (X1V: 4.2 of 7.4 overlap)
 with possibly lower spreads. (i)+(ii) = plumbing (form a/b1), (iii) = whether the live book earns the modelled carry per unit gross (b2). Overlap with research data: 11-12..11-21 (10 d).
Change my mind: replay/live funding within 10 % and live funding per unit gross >= 0.5x the backtest's on the same days -> 'funding as modelled'; else find which leg.
X1F a/b/c (is3_x1f.py, x1f_ab.json): prints exact on both venues (2198 prints); live funding $21.04 vs replay $20.88 (x1.007, corr .992); per unit gross 7.0 vs bt 6.1 bp/d on the same days.
 MDE: replay .36 bp/d, carry 2.25 bp/d at 30 d. 12-12 clause in backlog X1f. CLOSED OPEN (judge works; repeat 12-12). bnall/funding_all is weekly (retro): refresh before the 12-12 look.

## LFV listing venue order (think-through 19:0x UTC 11-28, before any run)
Source: LSH3 (front-loading helps on bnall explore, HL split; a bnall-only prereg needs a venue reason), T2b(b) (decay ~linear to d120 on both), HLD. No chat records.
Mechanism to test: the overhang is sold where the float first meets leverage. A listing that is NEW to perps (first perp anywhere) carries pre-market hype, airdrop recipients and
 maximal retail longs -> fast early decay. A listing that already trades on Binance perps has its price discovered there; HL just adds a venue -> slower, flatter decay (or none).
 Unstated: (1) simultaneous listings (same day on both, the hyped launches) are the purest 'new float' class; (2) HL-only coins are often HL-native/meme (no Binance demand at all);
 (3) the bnall analogue is first-day dollar volume (hot vs quiet launch), a continuous state, not a venue flag. Explore only: HL listings 2023-24 (windows run into early 2025), bnall 2020-23.
Change my mind: HL 'new to perps' (HL-first or same day) CAR d1-30 more negative than 'BN-first' by > 5 pp with the d31-60 gap smaller (= front-loaded) -> venue reason holds;
 otherwise LSH3's bnall effect has no venue story and stays OPEN without a prereg.
LFV a/b/c (is3_lfv.py, lfv_ab.json): HL 2023-24 n 64: new-to-perps listings d31-60 -16.7 % vs BN-first -7.0 (CI incl 0), d2-30 no front-loading -> venue story reversed.
 bnall 2020-23 by first-week $vol tercile: hot d2-60 -21 % (back-loaded), quiet -3 % mean / -20 % median (d31-60 squeeze tail). flat30's gain = skipping that tail. CLOSED OPEN; launch-heat idea -> backlog T2b(f).

## LHT listing_short by launch heat (think-through 19:0x UTC 11-28, before any run)
Source: LFV b (explore-born: hot tercile d2-60 -21 % back-loaded, quiet -3 % mean / -20 % median). Risk: an explore-born split chosen after seeing it; so (a) asks for a DOSE (deciles,
 monotone?) and a market-relative heat (2021's boom inflates every launch's $vol), (b) a second venue, (c) a book rule written before it runs. Mechanism: a hot launch = big float sold
 to many late longs (overhang sold over months: unlocks, market-maker inventory); a quiet launch = small float held by few -> easy to squeeze once shorts pile in (late squeezes).
 Unstated: who shorts quiet launches late? funding-paying shorts (LS1) -> crowding; a quiet coin also drops out of min_dv, so the shipped book holds fewer of them anyway.
Change my mind: d31-60 CAR monotone in heat decile (Spearman over deciles <= -.6) in >= 3/4 years with the relative heat too -> real dose; else the tercile result was noise.
LHT a/b (is3_lht.py, lht_a/b.json): bnall heat-decile dose -.53 over bins but per-year rho 2021 -.28, others -.11/+.08/+.02; quiet tercile d31-60 = 5 mania events (CHZ, ANKR, ALPHA, GALA, SAND).
 HL relative heat reversed (quiet -23.5 vs hot -0.5, MDE 23 pp). c skipped (no dose = tuning). CLOSED OPEN; T2b(f) = a 2021 regime note, no prereg. Chain LSH3 -> LFV -> LHT ends here.

## FCX flow@bn vs carry (think-through 19:0x UTC 11-28, before any run)
Overlap found at the start: FLXF already gives flow's corr to the blend (.40; .17 residualised) and its funding split; FJP gives FLX2's power (MDE 4-5x the gap at 180 d). So forms a (corr part)
 and c are covered; the new question is (b): after regressing flow on carry and carry_trend (the two carry books in the blend leg), is there alpha left in 2025-26, or is flow@bn a
 levered copy of the carry the blend already holds? Mechanism: taker buying imbalance correlates with longs paying funding (crowded longs), so a flow-follow book is long the crowded
 side... but FLXF says half its gross RECEIVES funding, so it is not plain carry. Change my mind: alpha t < 1 in 2025-26 with beta to carry > .5 -> flow half double-counts carry.
FCX b (is3_fcx.py, fcx_b.json): flow on carry + carry_trend by year: alpha 62/0/21/22/-1/-6 %/yr, beta to carry_trend .80/.70 in 2025/26 (R2 .29/.24); 2022 same signature, then recovered.
 a, c skipped (FLXF, FJP already did them). CLOSED OPEN; FLX2 line: judge flow's alpha after carry_trend, check arm (iii)'s beta.

## LDR HL main in a listing drought (think-through 19:0x UTC 11-28, before any run)
Source: HLD (HL main-dex listings 54/59/51/8 per year 2023-26), BNH (listing_short = +102 of the blend's +178 % P&L). Reading kripto/strategies.blend: legs are summed /n, then the SUM
 is vol-targeted (max gross 3), so an empty listing_short leg is NOT idle cash: its budget goes to lowvol + tsmom, scaled up until the book hits 25 %. Consequence (unstated): in a
 drought the HL main becomes a 2-leg lowvol + tsmom book at full vol, and lowvol is the FRAGILE leg (LV2: one year deep). Who pays the short side in a drought: nobody new; the remaining
 listing shorts are old names (by d60 they leave). Question: how empty was the leg in 2026, how much did k_t (the scale) rise, and what did the book earn per quarter?
Change my mind: listing_short names/day in 2026 >= half of 2023-25 -> no drought effect on the book; else write a general rule for the refit (a leg with no positions for > 60 d).
LDR a/b/c (is3_ldr.py, ldr_ab.json): 2026 listing_short 2.6 names/day (8.3 before), leg +30 %/yr of book from 17 coins (top 3 = 82 %, CHIP +15 %); k 2.0 -> 2.8; book SR 1.68 (2023-25 1.49).
 Empty-leg budget is redistributed (blend vol-targets the sum). No change; breadth rule (min(1, names/5)) for the refit session -> backlog LDR. CLOSED OPEN.

## FCY does flow arm (iii) remove the carry_trend overlap? (think-through 19:0x UTC 11-28, before any run)
Source: FCX (flow beta to carry_trend .80/.70 in 2025/26), FLXF (iii = flow score residualised on trailing 7-d funding, frozen; corr to blend .17). If the overlap comes from HOLDINGS
 (flow long the same high-funding trending names carry_trend is long), residualising on funding should cut the beta; if from common market moves (both net long alts in a rally), it will not.
 b separates these: same-coin-same-side gross share vs return corr. c is the mix table FLX2 needs. Change my mind: iii's 2025-26 beta to carry_trend < .3 with alpha >= 0 -> iii is the arm.
FCY a/b/c (is3_fcy.py, fcy_abc.json): iii beta to carry_trend .60/.64 in 2025/26 (flow .80/.70), alpha -5/-4 %/yr: rule fails. Same-side holdings share flat ~.34 all years -> co-movement, not holdings.
 Mix SR 2026 YTD blend 1.61 / +flow 1.16 / +iii 1.19; 2021-25 flow half added. CLOSED OPEN; FLX2 unchanged + alpha-after-carry_trend column.

## CTD carry_trend decay on bnall (think-through 19:0x UTC 11-28, before any run)
Source: FCY (blend R2 on carry_trend .79/.87 in 2025/26), findings (carry_trend positive 6/6 years 2021-26). Mechanism: long names whose longs PAY high funding only when they also trend
 (crowded but still rising); short the reverse. Gross = price trend + funding received (shorts on high funding receive... no: the book is long-trend AND collects funding where it can).
 Unstated: a crowded carry trade decays when more capital chases it (funding compresses: BN funding medians fell 2024->2026), and its tail is a crowded unwind. Decay vs lull: a lull is
 price-side (trend fails), decay is funding-side (spread compresses). So split gross into price and funding by year, and test the funding share's trend.
Change my mind: funding P&L per unit gross falling every year since 2023 AND HAC slope t < -2 -> decay; else lull/regime.
CTD a/b/c (is3_ctd.py, ctd_abc.json): carry_trend source shift: price +93 % (2021) -> -6.9 % (2026), funding +2 % -> +29 % (20 bp/d per unit gross; 8 squeezed coins at -1.6..-3.6 %/d = half).
 Net slope t -1.79 (not decay by rule). CLOSED OPEN -> backlog CTF (X1F-style funding judge on main_bn, live reach of those coins, event risk).

## BRD pre-register the breadth rule (19:06 due; run 22:5x UTC 11-28)
No chat records (rule from LDR). a: kripto/strategies.breadth_scale + blend/blend_nested breadth_n (None = unchanged), known-answer test; no returns seen.
b (is3_brd.py, brd_ab.json, no returns): binds ONLY on HL listing_short (2023-25 30/36/18 % of days, mean scale .87/.80/.95; 2026 86 %, scale .48). HL lowvol/tsmom
 and BN carry_trend/carry/xsmom never bind (>= 15 names). So the BN arm would be the same book: c registers ONE HL config only (no DSR spent on a no-op).

## CTF main_bn's extreme-funding income (think-through 22:5x UTC 11-28, before any run)
Source: CTD (carry_trend 2026: funding +29 %, price -6.9 %; 8 squeezed coins = half). No chat records. carry_trend is LONG below-median-funding names in an uptrend: in 2026 that is
 squeezed small caps whose shorts pay 1-4 %/day. Unstated: who pays = shorts that cannot leave (hedged airdrop/unlock holders, basis traders short perp vs locked spot), so funding
 stays extreme until the unlock/hedge ends; the exit is a crash (the long side's spot supply arrives) or Binance capping the rate / shortening the interval / delisting.
 Three ways the income is not real: (i) live cannot hold those coins (top-60 live universe, min order, depth); (ii) price gives the funding back (dose: more negative funding ->
 more price loss); (iii) it is a short-gamma tail (few days carry the losses). Data limit: bnall ends 11-21/22, live carry_trend shadow starts 11-26 -> no same-day overlap; (a) is a
 universe-reach check on 11-17..11-21 plus a 3-day live funding rate quoted as a first look only.
Change my mind: (b) price per unit gross in the < -50 bp/d bucket more negative than its funding is positive in >= 2 of 2024-26 -> income not real; (c) sleeve's worst day < -3x its mean
 daily income x 30 -> tail risk dominates.
CTF a/b/c (is3_ctf.py, ctf_abc.json): live universe reaches every quoted bt holding; the 18-27 % 'missing' gross is STALE positions in delisted coins (bt.run holds forever) -> item DLS.
 Longs at funding < -50 bp/d: funding +151/+220 vs price -39/-142 bp/d per unit gross (2025/26): real but half eaten. 2026 carry_trend = that sleeve (rest -0.8 %); top-3 days = all of it.
 Live 2.5 d 2.0 vs bt 18.9 bp/d: too early. CLOSED OPEN: income real, lumpy, event-driven; judge live at 30 d (X1F method) in backlog CTF.

## DLS delisted coins (found in CTF a, 23:0x UTC 11-28)
bt.run kept positions in coins whose prices ended ('keep whatever we hold') forever: zero-return gross + phantom ~3 bp/d post-delisting funding (archives keep a default rate, 57 coins).
 Fix settle_delisted=True (settle the bar after the last price; prices end > 3 d before panel end). Impact (dls_b.json): SR <= .03 on all four main configs; gross overstated 3-12 % in 2026.
 Live: an unquoted held coin froze the book's peak/kill switch and was valued at 0 -> paper.settle_unmarked (3 runs, last mark, fee). Pair legs/sleeves not covered. CLOSED (fixed).
DLP a/b/c: HL meta keeps 56/235 delisted coins with a frozen markPx and empty book -> a held one would have raised in simulate_fill; settled at once now (isDelisted). Pair legs
 settled via settle_unmarked('pair'); replays (evaluate, forward_score, live_vs_backtest) all use bt.run's new rule. CLOSED FEATURE.

## CTP power of CTF's live funding judge (23:1x UTC 11-28)
ctp_ab.json: carry_trend funding/gross 2024-26 mean 10.6, median 2.2, sd 23.8 bp/d, AC1 .54 (1.7/7.9/23.6 by year): 'live >= 0.5x bt mean' false-fails 41-47 % of windows.
 Same-days design (1-day-late proxy) MDE 4.5/3.2/2.6 bp/d at 30/60/90 d. Clause in backlog CTF (~12-26). CLOSED OPEN. Also checked: bnall funding = sum of prints per day (1h/4h intervals fine).

## DLX delisting-window P&L (think-through 23:1x UTC 11-28, before any run)
Mechanism: Binance announces a delisting ~5-10 days ahead; spot holders and market makers dump, open interest unwinds, funding goes extreme either way. Books with a short tilt
 on dying coins (carry shorts high-funding junk, flow shorts net taker selling, lowvol shorts high-vol names) would earn the crash; longs eat it. Unstated: is this executable?
 volume falls (or spikes on the announcement), the slippage model prices it from trailing volume; short borrow does not apply to perps, but Binance may raise margin / reduce max
 leverage, forcing exits. Change my mind: if positions in final-30-day windows are > 20 % of a main config's P&L in any year, its edge leans on delisting crashes -> haircut by the
 executability check; < 5 % -> irrelevant, close.
DLX a/b/c (is3_dlx.py, dlx_abc.json): delisted coins' last 30 d median -30 % (bnall, n 168), -11 % (HL 56). Books slightly net long them; P&L = ALPACA 2025-04 squeeze (+520 % last day)
 = flow +19.5 % of its 2025 29.4 % (blend_nested +12.5, carry_trend +6.7), LUNA 2022 = flow -15.3. Otherwise noise; SR without: -.01..+.04. ALPACA's last print != settlement price
 (unverified). CLOSED OPEN: flow@bn's 2025 is mostly one lottery ticket -> FLX2 line.
DLX addendum: ALPACA 1h bars (klines_1h_all): 0.19 -> 1.19 within 9 h on $90-360M/h, trading stopped 04-30 09:00 at 1.19 and archives print 1.19 flat after: settlement = last print.
 So the +520 % is real and executable (and would have cost a short 520 %); 'unverified' in DLX c is withdrawn.

## DSQ scheduled-delisting endgame (think-through 23:1x UTC 11-28, before any run)
No chat records (from DLX). Binance announces a perp delisting days ahead and sets exchangeInfo deliveryDate (settlement 09:00 UTC, the last print). Who is trapped: spot
 holders dump (spot often delisted too) -> perp shorts pile in for the 'goes to zero' trade, funding goes very negative; longs leave; OI and depth shrink. Into the settlement,
 shorts must buy back in a vanishing book (ALPACA +520 % in 9 h); when shorts are NOT crowded the coin just bleeds (median -18 % last week). Unstated: (1) side = by funding
 crowding, (2) size is tiny (thin books: this is a small-account edge), (3) exit = settlement itself (no exit trade), (4) he stays out when spot is not delisted? (unknown here).
 Look-ahead risk: the settlement date is known only from the announcement; T-3 d entry assumes the announcement came >= 3 d before (Binance usually ~5-7 d); confirm in exchangeInfo
 live. Change my mind: long when trailing-3d funding < -50 bp/d: mean AND median T-3 -> T return > +10 % on explore with >= 10 events and positive in 2 of 3 explore years;
 else the ALPACA type is a lottery, not a rule. Short side: median T-7 -> T-3 < -5 % after costs and placebo (same coins' random earlier windows) does not do the same.
DSQ a/b/b2/c (is3_dsq.py, is3_dsq2.py; dsq_ab/b2/confirm.json): long into settlement = lottery (median -1.9 %, ALPACA 155 % of sum). T-7 short = look-ahead (pre-announcement).
 Honest post-announcement short (detector: first hour > 5x median $vol in [S-240h, S-24h]; enter A+1h, cover S-24h; funding [-10,5) bp/d): explore n 38 median +14 %, t 3.25;
 prereg DSQ_post_announcement_short; CONFIRM n 54 mean +17.4 / median +20.0 %, t 3.05, both halves +; placebo median 2.31 % > written 2 % -> fails ONE clause, not CONFIRMED.
 First confirm run had a sample bug (live coins at the 1h archive end), fixed by the prereg's own 'settlement' definition (non-TRADING), disclosed. Next: form d forward ledger.

## FIS funding-interval switches (think-through 23:2x UTC 11-28, before any run)
No chat records (from CTF). Binance shortens a perp's funding interval (8h -> 4h, later -> 1h) when the rate sits at its cap: the public sign that one side is maximally crowded and
 paying the cap. Who is trapped: the crowded side pays 2-8x more often; with negative funding that is shorts (hedgers, 'goes to zero' traders) -> squeeze continuation (shorts cover)
 OR the exhausted end of the move (the interval change itself is the top). Unstated: the switch is announced/visible at the first short-interval print, so an honest entry is after
 that print; the relevant state is the funding sign and how long it has been pinned. Change my mind: next-3-d return in the direction that the crowded side LOSES (neg funding -> up)
 beats the matched same-funding-decile baseline by > 3 % with the same sign in >= 2 of 3 explore years -> continuation; opposite sign -> exhaustion; neither -> no event beyond the level.
FIS a/b (is3_fis.py, fis_a_to2024.json, fis_ab.json): explore <= 2024 only 30 switches -> extended to 2025-06 before looking (53). Neg-funding switches (f3 -306 bp/d): 3 d price -3.6 mean /
 -8.1 median, funding to longs +7.7 % -> long +4 % mean, median < 0 = CTF sleeve again. The cap forces the switch: no event beyond the level. c skipped. CLOSED OPEN; 2025-07+ unseen.

## DSH DSQ on Hyperliquid prices (think-through 23:2x UTC 11-28, before any run)
If the post-announcement drift is selling pressure from Binance-specific forced flows (spot delisting, MMs pulling, Binance-only holders), HL's perp of the same coin should be
 dragged by arbitrage (HL marks to an oracle built from spot venues incl. Binance spot) -> same drift, possibly with a basis. If it is Binance-perp-specific (OI unwind on that
 contract), HL may not follow. Unstated: HL keeps listing many of these coins, so HL is where a short could be held THROUGH the settlement; HL funding may differ. Only ~23 coins
 overlap (4h candles), many migrations (FTM, MATIC, RNDR, MKR) where no drift is expected. Change my mind: HL short mean AND median > 0 after HL costs on >= 10 events -> the drift
 is the coin, not the contract; < 0 -> Binance-contract-specific.
DSH a/b (is3_dsh.py, dsh_ab.json): frozen DSQ rule on HL 4h prices: 13 events, uncrowded n 7 mean +8.2 / median +14.5 %, t 1.79 (MDE ~9 %); HL ret = BN ret (median -14.55 vs -14.57):
 drift is the coin's. c skipped (ledger on BN measures it). CLOSED OPEN: same sign/size, too few.
DSQ timing check: 92 uncrowded events, drift in the first 24 h after A median -2.1 % of -17.7 % (after 24 h -13.6 %): the ledger's <= 24 h exchangeInfo lag costs little.

## DSF DSQ as a filter (think-through 23:3x UTC 11-28)
If announced coins drift -18 % median in a week when shorts are not crowded, any long the books hold there is a known loss and any short a gain; the books are slightly net long
 dying coins (DLX). A guard removes known losses but also ALPACA-type wins (crowded) -> apply only to uncrowded. Both samples are seen: this is a description of what the guard
 would have done, not evidence for adopting it; adoption only via the ledger + a research session. Change my mind: guard changes SR by < .02 on every config -> nothing to do.
DSF a/b/c (is3_dsf.py, dsf_ab.json): books hold ~nothing in announced coins; guard's SR gain (flow +.12, blend +.04) = LUNA 2022 only. CLOSED OPEN: no filter.
DSM a/b (is3_dsm.py, dsm_ab.json): price-only migration flags unreliable (v1 noise; v2 finds AGIX/OCEAN + 4 spurious 2024-05 locks, misses MATIC/RNDR/GAL/FTM). Flagged-real 2024 median +13 % vs flagged-migration +3.5 %: consistent, not proof. CLOSED OPEN; ledger unchanged.
DSB a/b/c (is3_dsb.py, dsb_abc.json): book SR 1.83, +33.5 %/yr, DD -14.8 %, 2024 +3.4 %; participation .14 % at $10k; corr main_bn mix -.003. CLOSED OPEN (waits on ledger).

## BLH Binance listing of an HL coin (think-through 23:3x UTC 11-28, before any run)
Binance perp listings bring a new, larger leveraged venue to a coin that already trades on HL. Who acts: announcement buyers (the 'Binance listing pump', mostly spot listings);
 for a perp-only listing the new venue adds shorting capacity -> the HL price may fall after the listing (sell-the-news / hedgers can now short size), HLX found coins already on
 HL decay little after their BN listing. Unstated: timing; Binance announces perp listings hours to a day ahead and exchangeInfo shows PENDING_TRADING before onboardDate.
Change my mind: any window's HL return beats the same-coin placebo by > 2x HL round-trip cost (~20-50 bp) with the same sign in both explore halves -> worth a prereg; else no.
BLH a/c (is3_blh.py, blh_a/confirm.json): explore n 9 (-24..0 h median +4.4 %), prereg, confirm n 4 fails (median +0.6 %). b skipped (4 events / 16 months). CLOSED OPEN: too few.
DSQ ledger clause power (bootstrap, 92 seen events, sd 30 %): n 20 power .76, false pass .067 at a +1 % median null; n 30 .87 / .063. Judged once at 20.
DSV a/b/c (is3_dsv.py, dsv_abc.json): HL own delistings uncrowded n 13 median +14.6 %, clustered t 5.9 (HL-only n 11 t 4.5), placebo -0.7 %. CLOSED OPEN: independent replication of DSQ's mechanism.
DSY a/b/c (is3_dsq2.py --young, dsy_a.json): unseen young coins uncrowded n 13 median +21 % vs placebo +4 %, MEMEFI -131 % -> clustered t .72. CLOSED OPEN: direction holds, tail fatter; ledger splits young/seasoned.

## DSC DSQ squeeze tail (think-through 23:4x UTC 11-28, before any run)
A delisting squeeze needs shorts who cannot leave and a float that vanishes: OI that does NOT fall after the announcement (shorts piling in, longs gone), long/short account
 ratio falling (retail short), price already pumping in the days before entry, funding trending more negative. The normal bleed: OI falls with price (both sides leave),
 volume decays. So candidates: OI change A-24h..A (+ = shorts arriving), price change S-240h..A, funding slope. Unstated: Binance's last-hours liquidity, the settlement price
 being the last trade (ALPACA). Change my mind: a feature whose top tercile holds >= 2/3 of the < -30 % losses on Binance AND does the same on HL's delistings -> a guard;
 else the tail is unpredictable at entry and only sizing helps.
DSC a/b/c (is3_dsc.py, dsc_a.json): 9/145 tails; funding, run-up flat; spike top tercile 6/9 tails on BN but reversed on HL (1 tail). CLOSED OPEN: tail unpredictable at entry; size small.
delist_ledger end-to-end (11-28 23:40, temp ledger, 2 public requests): VELODROMEUSDT (settled 2026-10-28) scored from fapi klines/funding after settlement: entry 10-21 10:00, exit 10-27 09:00, ret -19.8 %, funding bucket 8.6 bp/d -> not traded. Tool works on dead symbols.
DSS a/b/c (is3_dss.py, dss_ab.json): stop x1.5 BN uncrowded mean 17.4 -> 14.9, P(tail) .038 -> .086 (6/8 stop-outs retraced); HL 0 triggers. CLOSED DEAD (as a squeeze control): sizing only.
DSO a/b/c (is3_dso.py, is3_dsc.py dso_b, dso_b.json): OI top tercile 5/9 tails (bar 6/9 missed), OI-falling tercile 0/48 tails. CLOSED OPEN: observation for the ledger look, not a clause.
DSE a/b/c (is3_dse.py, dse_ab.json): max 8 open, 4-cap binds 3 %, $100 = .016 % of entry-hour vol; engine design in backlog DSQ. CLOSED OPEN.

## DSP DSQ placebo robustness (think-through 02:5x UTC 11-29, before any run)
No chat records (from DSQ c). The same-coin placebo (earlier 5-d windows of coins later delisted) earned median +2.31 % short in the confirm years: dying coins bleed anyway and
 2025-26 was an alt downtrend. Question: is the +20 % median post-announcement drift the announcement, or generic small-cap decay that a sceptic gets from any small falling coin?
 Unstated: who sells after the announcement (spot holders forced by the spot delisting, MMs pulling quotes, index/copy funds) is absent in the placebo and in live coins of the
 same size; so market-relative, the event should keep ~all of its drift and the placebo should drop to ~0; matched live coins (same $vol, same trailing 30-d return, same dates)
 should drift little. Index = equal-weight buy-and-hold of the top-100 by trailing-30-d $vol at entry (ex BTC/ETH/the coin), from data/bn/klines_1h_all (untouched since 11-17).
 Change my mind: event market-relative median minus placebo market-relative median < 5 pp, or matched-live median > 1/2 of the event median -> the drift is generic decay, not
 delisting (DSQ's ledger then needs the matched baseline as its clause). Descriptive only: both samples are seen; the prereg verdict (one clause failed) stays.
DSP a/b (is3_dsp.py, dsp_ab.json; counts reproduce DSQ exactly): CONFIRM uncrowded n 54 raw median +20.1 % -> market-relative +15.5 % (t 3.84); same-coin placebo 2.31 -> 0.66 % rel;
 5 matched live coins/event (same $vol, same trailing 30-d ret) median +0.55 % raw, event minus matched median +17.6 pp. EXPLORE weaker: rel +5.7 vs placebo rel +0.9, matched live
 +7.6 % raw (2024 small caps bled too), event minus matched +7.4 pp: my written bar (5 pp / half) missed by a hair in explore, passed widely in confirm. The failed placebo clause = alt downtrend.
 Process slip: the run peaked at 2.34 GB RSS (698 wide float32 frames + per-coin copies) inside the 01:15-03:30 window (limit 1.5 GB); next time probe, or drop the wide frames to the top-150 coins.

## DSK DSQ book hedge design (think-through 02:5x UTC 11-29, before any run)
No chat records (from DSP). DSP: ~1/4 of the confirm drift (+20.1 raw vs +15.5 market-relative) is alt beta; in 2024 the market went up and the raw short was weak. A hedge (long alts or
 BTC against the short) removes beta and its variance but costs fees/funding (alt longs pay positive funding most of the time) and gives back the beta part of the return in down years.
 Unstated: the event book runs ~1 event/week at 10 %/event, so beta of the BOOK is small (<= 4 open x 10 % x beta ~1-1.5) next to the coin-specific variance (sd 30 %/event): a hedge
 probably changes little in SR and costs a second leg that a $200 account cannot place (BTC min $50 vs a $20 short). Hedges: equal-weight top-100 alts (ideal, not placeable), top-10
 alts (placeable at $1,000), BTC x trailing-30-d beta. Change my mind: a hedge raises book SR by >= .2 in BOTH samples' years and cuts max DD -> the engine carries it; else no hedge leg.
DSK a/b/c (is3_dsk.py, dsk_ab.json): hedges (alt-100, top-10, BTC x beta) lower the book SR 1.75 -> 1.50-1.65 in both samples, DD not cut (-14.8 -> -16..-17 %), worst event -120 % in all:
 the risk is coin-specific squeezes. $200 twin can't place a hedge (BTC $19 < half the $50 min). CLOSED OPEN: the DSQ engine stays single-leg. RSS 2.19 GB again at load (698 parquets): lean loader needed.

## DSN who gets delisted next (think-through 02:5x UTC 11-29, before any run)
No chat records (from DSQ/DSP). Binance reviews listed perps periodically and removes those with low liquidity/volume/OI (its own words in announcements: "low trading volume and liquidity").
 If that selection is predictable from public data weeks ahead, the coins that WILL be announced can be held short before the announcement, catching part of the -18 % drift and the
 announcement-hour gap DSQ could not time. Who is trapped: holders who do not watch volume ranks; MMs keep quoting until the announcement. Unstated: (1) the base rate is low (a few
 delistings per month among ~300-500 perps), so precision of 'bottom $vol decile' may be ~5-10 % and the rest of the decile is just illiquid coins (PL1/LV1: thin coins are where
 momentum lives; shorting them blind loses in alt rallies); (2) migrations/renames sit in the delisted set too (noise); (3) an honest entry is >= 14 d before S. Change my mind: bottom-decile
 precision >= 3x the base rate AND a market-relative 30-d short of the bottom decile > +2 % after costs and funding with a monotone decile curve on explore -> prereg; else selection
 is predictable but not tradeable (or not predictable at all).
DSN a/b/c/d (is3_dsn.py, dsn_ab.json): delisting 14-104 d ahead from low $vol: AUC .62, bottom-decile precision 3.8 % (2.3x the 1.7 % base); its short loses rel -3.9 %/month
 (illiquid coins outperform, decile curve monotone the wrong way); volume decay adds nothing (AUC .48). Oracle: true delistings lag the market ~+4-6 %/month before the announcement,
 too little at 4 % precision. CLOSED DEAD (price/volume selectors); OI/positioning selectors untested.

## DSN2 delisting selectors from OI / positioning (think-through 03:0x UTC 11-29, before any run)
No chat records (from DSN). Binance's notices name "liquidity and open interest" among review criteria; $vol alone gave AUC .62. OI in $ is a closer proxy for what Binance (and its MMs)
 earn on a contract; OI/$vol separates a coin that is traded but not held (wash-like volume) from one held. Unstated: Binance also delists for project events (migrations, hacks, team
 abandonment) that no market feature sees; those set a ceiling on any selector's recall. Who is trapped: nobody until the notice; so even a good selector needs the DSN oracle drift
 (+4-6 %/month rel) to be concentrated in its picks. Change my mind: any OI feature with lift >= 4x at the bottom decile -> its short (form c); else the selection is not predictable from
 market data and DSN stays DEAD for all market-data selectors.

## DSL delisting-announcement spillover (think-through 03:0x UTC 11-29, before any run)
No chat records (from DSQ/DSN). A batch notice tells holders of every OTHER small coin that Binance is pruning: "am I next?" -> pre-emptive selling of look-alikes (fear) for a day or
 two; or relief/rotation (the batch removes supply of attention; small caps outperformed in DSN). Unstated: who sells is spot-and-perp holders of coins with similar profile (small $vol,
 old, falling), so the peer group matters; the move, if any, is fast (hours), so the honest entry is A+1h from the live notice (ledger timing). Change my mind: bottom-tercile peers'
 market-relative 24-h or 72-h return beyond the random-hour placebo by > 2x round trip (~30 bp) with the same sign in >= 2 explore years -> prereg; else no spillover.
DSL a/b (is3_dsl.py [--lookalike], dsl_a/b.json): after a batch notice the other small coins rise +44-60 bp market-relative over 72 h (t 1.1-2.3), look-alikes no worse; placebo ~0-17 bp.
 Relief, not fear; below a small-basket round trip (~60 bp). CLOSED OPEN. (RSS 1.3 GB in the data window: daily $vol at load kept it under 1.5.)
DSR b/c: guard (cdeda19) recorded; decision rule for the first live batch written in backlog DSQ. CLOSED OPEN (answerable only by a live batch).
SMXB c (smxb_c.json): after the 11-29 rebalances all trading $200 twins deploy .64-1.06 of their sibling (small:main .24->.71, small:main_bn .22->1.05, carry@bn 0->.84). CLOSED FEATURE.
TWV a/b (twv_ab.json): only the GRAM@bn orphan left (fix acts 11-30 00:14); fills/fees right; deferred to 11-30 00:40 for c.

## DSW DSQ hold anatomy (think-through 10:5x UTC 11-29, before any run)
No chat records (from DSQ/DSC/DSS). The frozen rule shorts from A+1h to S-24h. If the drift is front-loaded (forced sellers act on the notice: spot delisting, copy funds, MMs pulling quotes),
 most of it is in by S-48h and the last days only carry squeeze risk; if back-loaded (holders wait for the last day, liquidity vanishes into settlement) the S-24h exit leaves money and
 the final-day squeeze (ALPACA-style: settlement price = thin last trades) sits just after the exit. Unstated: who is trapped late is shorts who stayed into the last hours, as float shrinks
 and MMs leave; a rational exit is before the book thins, i.e. the S-24h choice is a guess at that. DSS: stops hurt (6/8 stop-outs retraced) -> squeezes are mostly round-trips inside the hold.
 Change my mind: share of the final (S-24h) drift earned by S-48h >= .8 in both samples AND tails' adverse peaks after S-48h -> an S-48h exit is a candidate NEW prereg rule (ledger only, forward);
 if the drift keeps accruing to S-1h with no extra tail mass -> S-6h candidate. Either way the frozen S-24h ledger rule is unchanged (form c). Descriptive, seen samples: context, not evidence.
DSW a/b/c (is3_dsw.py, dsw_ab.json): drift >= .9 in by S-48h (median), last day = small median, fat left tail (min -348 %); tails start at entry (4/8) or mid-hold (4/8);
 S-48h exit saves DAM/ZKJ (one batch), worsens BSW. Frozen S-24h exit stays, no new exit prereg. CLOSED OPEN.

## XSD xsmom on HL: signal or execution? (think-through 10:5x UTC 11-29, before any run)
No chat records (backlog XSH, dead-list audit). Broad xsmom on HL failed WF (-0.09) while top-k +0.73 and bnall 1.34. HL's universe is thinner, its taker costs per $ traded are
 higher for the tail names, funding on HL alts is paid by longs (momentum longs = crowded longs). Unstated: a 3-day full rebalance of 30 names trades the middle ranks whose expected return
 is ~0 but cost is full; so the broad form may carry the signal but pay for noise. Change my mind: price-only (pre-cost, pre-funding) SR <= 0 on HL -> dead signal, no WF; > .4 with costs
 eating it -> execution, and a slow-rebalance WF (lam .33) is worth one trial if form c shows the lag loses < 1/3 of gross while saving > 1/2 of cost.
XSD a (inspect_strategy, xsd_a.txt; full sample HL 1d 2023-26): xsmom price-only SR .53, net .02: costs 10.4 %/yr (turnover 74x), funding -2.1 %/yr, BTC hedge leg -6.2 %/yr, alt legs +19 %/yr (SR .78).
 2023 cost 17 % (thin HL). xsmom_k price-only .90, net .32. => execution + hedge drag, not a dead signal.
XSD b/c (is3_xsd.py, xsd_bc.json): decile curve: edge in the bottom deciles (-52/-32 bp/3d rel), middle ~0, top-bottom t 1.97. lam .33 keeps .93 of price P&L, cuts cost only 36 %
 (bar 50 %); [corrected 11:2x: 'turnover = vol-target rescale' was my unverified guess, VTS 11-28 says the targets churn]. CLOSED OPEN: losers-only short is the untried research-session form (backlog XSH).

## LBH BN perp listing seen on HL prices (think-through 10:5x UTC 11-29, before any run)
No chat records (backlog LBX). When Binance lists a perp for a coin that already trades on HL, new leverage and a bigger audience arrive: late buyers chase (pump into launch, then fade as
 Binance shorts can finally short it), or the listing is an exit for HL early holders (sell the news). Unstated: the announcement precedes the launch by ~1-3 days (Binance notice), so
 the 'before launch' part needs first-sight timing a ledger would have (PENDING_TRADING in exchangeInfo); the 'after launch' part is catchable from onboardDate alone. Data limit found
 at once: HL hourly only since 2026-04, HL daily only for 235 coins alive in the cache -> 17 events where HL traded >= 14 d before the BN launch (2023-11..2026-01; many are HL pre-launch
 markets: JUP, W, ZRO, EIGEN, HYPE). MDE at n 17 with event sd ~15 %/3 d is ~10 %: only a large effect is visible. Change my mind: |median rel| > 5 % in one window with sign agreement
 >= 13/17 and placebo ~0 -> a listing ledger (LBX) is worth building; else LBX stays LOW and untested forward.
LBH a/b/c (is3_lbh.py, lbh_ab.json, lbh_c.json): 17 BN launches of HL coins: pre +6.9 % rel median 13/17 (t 1.8), post -4.9 % (young -6.1 %, 1/9 up), placebo -1..-2.5 %.
 Lead time of listings unmeasurable from one cache snapshot -> first-sight logger (delist_ledger.record_listings, research/listing_ledger.json). CLOSED OPEN.

## DQH DSQ-HL scorer (think-through 11:0x UTC 11-29): build item, no chat records. The HL column must use the same hours as the BN rule (else it measures a different trade), HL costs, HL funding sign;
 report only. Risk: coin-name mapping (1000X -> kX) and HL's 5000-candle limit (fine: scoring runs days after S).
DQH a/b/c (dqh_abc.json): built + tested; IP 06-28 end-to-end HL +7.8 % vs BN +7.2 % same hours; 33 % of live BN perps on HL but 13 % of past delisted coins -> ~6 HL-scored/yr. CLOSED FEATURE.

## XLS losers side of xsmom, cross-venue (think-through 11:0x UTC 11-29, before any run)
No chat records (from XSD). XSD found HL's cross-sectional momentum lives in the bottom deciles (losers keep losing). Mechanism candidates: (1) slow information diffusion on bad news
 (holders anchor, sell late); (2) on perps, losers often have negative funding (crowded shorts) -> a losers short PAYS funding, and squeezes; (3) HL-specific: HL lists many young coins that
 bleed after launch (the listing_short effect), so 'losers' may just be young coins. Unstated: who is trapped is longs averaging down; the short side is where costs + funding bite.
 Change my mind: bnall bottom-decile rel drift < -20 bp/3d in >= 4/7 years AND same sign on the common 2023-26 coins -> losers continuation is general (a losers-short form is a cross-venue
 hypothesis, not HL-mined); if the losers' funding cost per 3 d >= half their drift, the short leg is dead net of funding and the XSH form is dropped.
XLS a/b/c/d (is3_xls.py [--dying], xls_abc.json): bnall bottom decile -75 bp/3d (t -3.2, 5/7 y), HL -50; excl. dying (60 d) and young (120 d) coins: -51/-61, still there; funding helps the short on
 bnall (+4 bp/3d), neutral on HL; on BN's biggest shared coins ~0. CLOSED OPEN -> one losers-short WF config written in backlog XSH (research session).

## DSP2 DSRC precheck (11:0x UTC 11-29): no chat records; descriptive. Think-through: the convention question matters only where a verdict flips; count forms per family by title and by rule-shaping.
DSP2 a/b/c (dsp2_ab.json): ladder@bn DSR .975 (WF 91) / .895 (+716 forms) / .970-.972 (+family 17-25); fspread 1.00 always; others fail at 91. Arguments + middle rule in backlog DSRC. CLOSED OPEN.
XLP a/b/c (is3_xlp.py, xlp_abc.json): bottom-3 short sizes fine at $200 (.95-.99 placeable) and $1,000; capacity ample; but the main books are already short the picks 73 % (HL) / 89 % (BN)
 of pick-days. CLOSED OPEN; XSH WF back to LOW.

## LBY LBH fade vs what the HL books hold (11-1x UTC 11-29): no chat records; overlap question like XLP. listing_short shorts HL coins from day skip+1 after their HL listing for 60 d,
 so coins listed on HL < 60 d before their BN launch are probably already short; the young-coin fade (1/9 up) may be listing_short's own effect seen from a new angle.
LBY a/b/c (is3_lby.py, lby_abc.json): HL books short 5/9 young-coin post-launch fades at tiny weight; 4 unheld median -4.75 %. CLOSED OPEN (forward ledger).

## XLC XLS robustness (11-1x UTC 11-29): no chat records. Losers are high-vol coins; even vol-normalised, their beta to the alt universe may exceed 1, so 'rel = r - mean' is negative
 whenever the market falls; 2025-26 alts fell. And the bnall 2026 -296 bp/3d smells of a few crash windows. Change my mind: beta-adjusted drift < half the raw, or median window >= 0 -> XLS downgraded.
XLC a/b/c (is3_xlc.py, xlc_ab.json): losers drift broad (top-3 windows 12 % bnall / 23 % HL, median windows negative), beta ~1, beta-adj keeps 89 / 82 %; HL = down markets. XLS stands. CLOSED OPEN.
Z0 a/b/c (z0_triage.json): 167 OPEN closes: forward 32, WF 19(+6 relabelled), underpowered 18, costs 17; Z1-INPUT ranked in backlog (NPC3, DSQ book, XSH LOW; BN listing shorts removed: LSX NO-GO, I had ranked it from a truncated reason). Caught + fixed my XSD 'vol-target' claim (VTS). CLOSED FEATURE.
DQB a/b/c (dqb_a.json, dqb_b.json): events.py ignores funding + bar-count holds -> reuse is3_dsq2.trade for replay; 4.3 % of past events in the live top-60 (median rank 320): refresh must add scheduled coins. Checklist in backlog DSQ. CLOSED FEATURE.

## LDF ladder forward clause (11-3x UTC 11-29): no chat records. The ladder trades in main_bn; its gate rests on a backtest whose DSR depends on how trials are counted (DSP2),
 so the live fills are the independent evidence. Fills come in batches (cascade minutes), so a per-fill t overstates n: bootstrap whole days. Live quotes one bar late and needs 30 bp
 through on later minutes, so the live mean should sit below the backtest's (E2b: ~116 bp gross). Change my mind: if even 60 fills cannot fail a true-zero edge with >= 80 % chance,
 the clause is a disaster check only and the real decision stays with the DSR convention.
LDF a/b/c (is3_ldf.py, ldf_abc.json): live 5 trips mean +462 / median +62 bp, fees right; backtest sd 1177 bp/fill -> no powered pass test in 100 fills; disaster bar n 40 -142 bp (backlog LDF-CLAUSE). CLOSED OPEN. Caught a pandas row.size bug via the fee check.
FDP a/b/c (is3_fdp.py, fdp_abc.json): HL drift before 11-25 +9.5 bp (t 2.6, 11 min), after -2.4 (4 runs, 6.6 min); judge FDJ at 16 runs (12-10, MDE 10 bp). CLOSED OPEN.
FLA a/b/c (fla_abc.json): ledgers' inputs audited; added exchangeInfo cache + BN live_4h to data_status/health ages; T5b was the only silent failure. CLOSED FEATURE.

## XSW xsmom on HL, weekly + slow + blend-leg (think-through 12:5x UTC 11-29, before any run)
No chat records (backlog XSH; follows XSD/XLS/XLP). XSD: HL xsmom price-only SR .53 but net .02 (turnover 74x, cost 10 %/yr); lam .33 cut cost only 36 %. A 28-d score changes slowly, so
 a 7-d tranche schedule should keep most of the price P&L if the edge lives at the 1-4 week horizon (decile curve: losers keep losing over weeks, not days). Unstated: cost on HL is paid by
 the thin tail names whose ranks flip around the middle; weekly cuts flip-count but each trade is the same size, so the saving is ~ (1 - 3/7) of the rank-churn part only, not the
 vol-target rescale part. Change my mind: weekly keeps >= .8 of price P&L AND cuts cost >= 50 % (XSD's bar) -> a weekly WF config is worth one research-session trial; weekly + lam .33
 combined must do the same; as a blend leg (c) marginal SR < +.05 every year -> DEAD as an HL leg. XLP already says the books hold the losers short 73 % of pick-days, so c is the real test.
XSW a/b (is3_xsw.py, xsw_ab.json): ed3/7/14 tranches keep price P&L (.98-.96 broad, .90-.83 k) but cut cost only 30-50 %; ed7+lam .33 no better than ed14. Cost floor = rank churn of the
 28-d score itself (30x/yr per unit gross at 14 d, vol target +10 %, hedge ~0): signal decay, not execution. Best net: xsmom_k ed14 SR .44 (2026 -3.6 %, 2025 carries).
XSW c (is3_xsw_c.py, xsw_c.json): + xsmom_k leg to HL main blend: SR 1.62 -> 1.51/1.51/1.45 (ed3/7/14), corr .13, years mixed. CLOSED OPEN.

## BNY Binance books' 2025-26 weakness (think-through 12:5x UTC 11-29, before any run)
No chat records (retro 11-29). Nine BN factor books (WF on bnall 1d) show fold OOS SR ~.5 in 2025-26 vs ~1.2 in 2023-24; per book within noise. But the books are correlated
 (blend/blend_nested contain carry, xsmom, tsmom), so 'common across nine' may be ~3 independent observations, and the pooled drop may still be noise. Candidate common causes:
 (1) lower cross-sectional dispersion (factor spreads shrink when alts move together); (2) funding regime change (carry income moved to squeezed coins, CTD); (3) costs rising with more
 tiny listings in the top universe; (4) plain luck. Unstated: what main_bn trades is a 3-leg mix + overlays, so the number that matters is the mix's halves, not the nine.
 Change my mind: pooled equal-weight mix SR drop 2023-24 -> 2025-26 with block-bootstrap p < .05 AND effective books >= 3 -> a common regime shift, quote the 2025-26 band as the
 expectation; p > .2 -> noise, quote the full-sample band with the low half named. Reconstruction: stitch each WF's fold choices re-run on today's bnall (log=False); check fold SRs vs stored.
BNY b (is3_bny_b.py, bny_b.json): main_bn mix since 2025H2 earns funding (+13/+22/+7 %/half) and loses price (-7/+11/-10 %); blend leg price -16/+1/-22 %. Gross .35-.39 (was .8-.9). Dispersion UP, market funding
 deeply negative; quarterly Spearman net vs state <= .30 (n 28). My candidate cause (1) low dispersion is wrong in sign; the pattern is CTD's squeezed-coin funding harvest.
BNY c (bny_c.json): HL main blend fine in 2025-26 (SR 3.35/2.03/1.47/2.35 by half); fspread_hold income compresses steadily (16 -> 3 %/half). BN weakness = BN's factor families, not the market.
BNY a (is3_bny_a.py, bny_a.json): mix SR 2.10 -> .98 (p .15, CI of drop [-.57, 2.71]), n_eff 4.5; only carry significant alone (p .02 of 9). Unproven drop, carry-led.
BNY d (is3_bny_d.py, bny_d.json): main_bn mix $1,000 2025-26 SR .97 [-.06, 2.03] (full 2.00 inside); $200 2025-26 -.18, deployed .25: the twin is a rounded-up BTC hedge. CLOSED OPEN.

## SMB $200 twins as live holds them (think-through 13:0x UTC 11-29, before any run)
No chat records (from BNY d). Backtest: the $200 main_bn twin's alt targets (median .8 % of equity = $1.6) fall below half a $5 minimum, the BTC hedge rounds up to $50 (live: step .001 x $59k = $59,
 30 % of equity) and flips. Live twin_deployed said 1.05 on one day: either live weights are larger (main_scale 1.16, ladder sleeve, live universe = top-60 not bnall's top-30?) or the snapshot was a
 BTC-on day. Unstated: what a $200 account really is = a few rounded names + whatever BTC does; its P&L is then BTC beta, not the strategy. Change my mind: live BTC share of small gross < 30 % on most
 days AND names >= 1/3 of the sibling's -> the backtest replica is wrong (find why) and SMBH drops; BTC > 50 % on most days -> SMBH's rule test (form c) is worth it.
SMB a (is3_smb.py, smb_ad.json): pre-SMX twins = BTC-only (HL) / 2-4 names (BN), deployed .2-.3; post-SMX 11-29: BN 11 names, deployed 1.04, BTC 54 %; HL 7 names, .72, BTC 36 %. Live main_bn gross .53 vs replica .31.
SMB b (is3_smb_b.py, smb_b.json): $200 replica 2025-26 holds ~1 name (R2 SR .05, deployed .25) but live post-SMX holds 11: replica per-name weight half of live's -> $200 sits on the half-minimum cliff; form e = gross dose.
SMB e (is3_smb_e.py, smb_e.json): $200 deployed .25->.69 as book gross x1->x2; SR .05/1.32/.67/.70 = name-count noise. Live ~ x1.2.
SMB c (is3_smb_c.py, smb_c.json): nohedge / scaled hedge / top-8 concentrate vs SMX at m 1, 1.3: none wins both samples at both doses (top-8 explore +.6-.9, confirm +.65 / -1.03). No $200 rule.
SMB d (is3_smb_d.py, smb_d.json): HL $200 twin deployed .64-.88, 6-10 names, BTC .35-.61 of gross, corr .6-.9, SR 1.27 vs 1.65: a usable proxy. CLOSED OPEN.

## FSC fspread_hold@pair income compression (think-through 13:0x UTC 11-29, before any run)
No chat records (from BNY c). The pair book's funding income fell from 16 %/half (2023H2) to ~3 % (2026) at constant gross ~1.8-2.0. Candidates: (1) HL and Binance funding converge
 (arbitrageurs: more capital doing exactly this trade, HL's own funding formula/caps); (2) fewer coins with a durable spread (breadth); (3) spreads still appear but flip sign faster so
 hysteresis exits earn less per pair-day. Unstated: who pays = the crowded leveraged longs on one venue; if HL's retail long bias fell (or HL's market makers now arb it), the
 payer is gone and the edge ends for structural reasons, not luck. Change my mind: |spread| of the top-5 eligible pairs flat (HAC slope n.s.) and only breadth fell -> the book is
 waiting for its events (keep, expect lumpy); top-5 |spread| falling with HAC t < -2 -> structural convergence, expect ~today's 3 %/half or less and write that into STATUS's expectation.
FSC a/b/c (is3_fsc.py, fsc_ab.json): spreads converge broad (top-5 .61 -> .13/yr, t -5.4; above-.10 pairs 16 -> 3); per pair-day income 4x lower; 2026 ~2 %/yr net. CLOSED OPEN, backlog FSCR.

## RLG research replica vs live gross on main_bn (think-through 13:1x UTC 11-29, before any run)
No chat records (from SMB). Live main_bn gross .53 vs bnall 1d replica .31 (11-28). Every BN research number (SR, vol, DD, $200) comes from the replica; live trades the 4h live panel
 (venue_bn.live_panel, ~HISTORY_DAYS of 4h bars, funding from funding_panel, recorded universe ~75 coins). Candidates: (1) vol target estimated on 4h returns (intraday mean reversion makes
 4h-annualised vol differ from daily: if 4h vol < daily-annualised, the 25 % target buys more gross); (2) universe: live's 75 coins vs bnall's point-in-time top-30 changes ranks and the
 BTC hedge; (3) carry_trend's BTC +.275 = a different trend state on 4h bars; (4) main_scale. Change my mind: if the live-panel rebuild matches the targets table (known answer) and the
 bnall-restricted-to-live-universe replica stays at ~.31, bar size / vol estimation is the cause -> live runs hotter than every BN backtest and its vol/DD expectation must be scaled.
RLG a (is3_rlg.py, rlg_ab.json): live = live-panel rebuild exactly; live/research gross 1.45x median on both legs (blend 1.2-2.3, flow 1.1-1.8), signals same ex-BTC (.8-.97).
RLG b (is3_rlg_b.py, rlg_b.json): live panel aggregated to 1d == bnall 1d replica exactly (both legs, 14 days): universe/source irrelevant. Cause = 4h covariance in vol_target: live weights are .25 ex-ante
 on 4h cov but .30-.39 on daily cov (x1.38 blend, x1.48 flow); per-coin 1d/4h vol .93, so it is cross-coin lead-lag (portfolio variance ratio ~2), not coin vol. Form c: does realised daily vol of live/long history confirm?

## CRY carry's 2025-26 collapse on bnall (think-through 16:5x UTC 11-29, before any run)
No chat records (from BNY a: carry WF OOS SR 1.97 -> -.40, the one book whose drop is significant, p .02 of 9 tests -> ~.17 after multiplicity). carry = short the top funding-payers, long the
 receivers, beta-hedged; blend_nested@bn holds it with default params (1/6 of main_bn). In 2025-26 market funding was deeply negative and the receivers were squeezed small caps (-1..-4 %/d, CTD/CTF).
 Unstated: carry has no trend filter, so it is long the squeezed coin through the unlock / hedge exit, when the trapped shorts leave and spot supply lands = the crash that pays for the funding;
 and short the payers = the strong alts in a rally (short-squeeze on the short leg). Change my mind: top-5 coins >= 50 % of the 2025-26 loss and they sit in the extreme-negative-funding long
 bucket -> a tail on one sleeve (a cap on |funding| rank or a trend filter is the fix to test, i.e. carry_trend already is); loss spread over buckets/coins -> funding stopped ranking residual
 returns (regime) and carry's 1/3 in the blend is the question for the next nested refit, not a rule change now.
CRY a (is3_cry.py, cry_a.json): carry (lb7 default and WF lb1/ed3) SR .66/-1.85/1.82/-.19 by half since 2025, gross 1.0 -> .3; long funding +9..+19 %/half vs long price -7..-25 %. 2025H2's -15.5 % = worst-5
 -26.9 % (MYX/AIA/LIGHT squeezes, both sides). Tail on squeezed coins + funding given back in price; form b tests the dose by funding bucket.
RLG c (is3_rlg_c.py, is3_rlg_c2.py, rlg_c.json): long-run 4h/1d realised vol 1.03 (bn100 blend 2020-26), HL .96; live 220-d panel mix 1.20; live main_bn 27 % / 17 d. State, not bias. CLOSED OPEN (backlog RLGW).
CRY b (is3_cry_b.py, cry_b.json): D1-D10 bp/wk +671/+61/+145/+297/-498 (med -27)/+607 (2021-26). 2025 = tails both sides: D10 +607 excess (short squeezes), squeezed longs -938 px vs +606 fund; D1 ex-squeezed fine.
 Squeezed bucket net sign flips by year: a cap rule would be fitted to 2025. Next: c (does carry's loss reach main_bn after carry_trend/xsmom netting).
CRY c (is3_cry_c.py, cry_c.json): inside blend_nested@bn 2025-26 carry +4.9 % vs carry_trend +14.0, xsmom +23.3 (book +42.2, gross of costs); one bad half (2025H2 -9.4). CLOSED OPEN.

## VTH vol-target horizon on 4h books (think-through 17:0x UTC 11-29, before any run)
No chat records (from RLG). Live books trade 4h bars and vol_target annualises a 60-d covariance of 4h returns x6x365; the book is held ~a day (daily rebalance grid), so the risk that matters is
 daily. If the hedged book's 4h returns are autocorrelated (lead-lag across coins: RLG b, variance ratio ~2 in late 2026), 4h cov mis-states daily risk in either direction. Fix candidate: covariance of
 daily-summed 4h returns (60 non-overlapping 6-bar blocks ending at the bar), same window. Unstated: it costs estimation noise (60 obs instead of 360 per pair, 30+ coins: a 30x30 cov from 60 obs is
 noisy -> overconfident small-vol rows, higher gross); L6M showed a faster estimator helped BN, failed HL. Change my mind: daily-cov TE (quarterly log, L6M's metric) lower on BOTH bn100 blend leg and
 HL main AND worst month not worse -> write the general rule + batch (c); TE mixed across venues -> 4h stays (same bar as L6M).

## FSCP fspread_hold@pair retire-trigger precheck (think-through 17:0x UTC 11-29, before any run)
No chat records (backlog FSCR). A retire trigger is a forward rule; its value is when it fires and how often it would have fired falsely. FSC: top-5 |spread| fell .83 -> .13 per half, so the
 proposed 'top-5 < .10 for 3 months' may never have fired (then it is late by construction) or fire only now. Unstated: the book's income is in bursts (new spreads at listings / squeezes), so a
 quiet quarter is normal and a level trigger alone mis-fires in lulls; an income-vs-cost trigger measures what the owner cares about (does it pay its costs) but is noisier. Change my mind: the trigger
 whose fires are followed by worse 6-month net than random 3-month windows (placebo distribution), with <= 1 false alarm 2023-25, is the one to write; if neither separates, write the level trigger as a
 review prompt only (a human-style review, not an automatic retire) and say it has no tested power.
FSCP a/b (is3_fscp.py, fscp_ab.json): neither trigger fires in 43 months; top-5 floor .10-.16 in 2026; funding/cost per pair-day 1.0-3.6x in 2026 (was 10-30x 2023). Every 6-month net > 0.
 So 'retire on a level' never triggers: the decision is an opportunity-cost one (2 %/yr on half of main@pair), which is an allocation question, not a broken-edge trigger.
VTH a/b/c (is3_vth.py, vth_ab.json): daily-block cov vs 4h cov on 4h books: TE bn .179 vs .195 (better), HL .209 vs .168 (worse); SR/DD within 1 se. Mixed -> 4h stays. CLOSED OPEN.
FSCP c (fscp_c.json): margin trigger at the 2x-cost convention (income/cost per pair-day < 2 for 3 month-ends) or 6-m loss; fired once (2025-12), now 2.8. Review prompt, no power. CLOSED OPEN; backlog FSCR updated.

## LDD main_bn live -9.3 % in 17 days (think-through 17:0x UTC 11-29, before any run)
No chat records (retro 11-29 said 'too few days'). At ~25-30 % vol a 17-day sd is ~6 %; -9.3 % is ~-1.6 sd before the positive mean, so luck is plausible, but 'too few days' without a number is how a fault
 hides. Unstated: main_bn changed composition on 11-26 (flow+xsmom+blend 1/3 -> flow+blend_nested 1/2), carries a ladder sleeve, live runs ~1.2x hot (RLG) and BN books earned funding while losing
 price in 2025-26 (BNY b): so the right null is the 2025-26 distribution at the live scale, not the full-sample one. Change my mind: P(<= -9.3 % in 17 d) >= 10 % under 2025-26 at live scale -> luck,
 note it; < 2 % under both samples -> look for a fault first (b/c attribution), not luck.
LDD a-e (is3_ldd*.py, ldd_a..e.json): P(-9.3 %/17 d) 1-4 % under backtest; loss = AKE/EVAA/IDOL/INIT jumps; replica held 0 AKE because band .01 (HL $10) never opens BN targets < 1 %, live ($5) did.
 Mix SR 1.81 (.01) vs 1.64 (.005), diff +.6..+2.3 %/yr every year 2021-25, +19.6 in 2026; kept-out coin-days vol 186 %. FIX committed: live band = max(min, .01 x eq) (paper.no_trade_frac). CLOSED OPEN.

## SQZ squeezed coins in the whole main_bn mix (think-through 17:1x UTC 11-29, before any run)
No chat records (from CRY: carry's 2025 loss = two-sided squeeze tails; LDD: live's loss = micro-cap jumps). The mix holds squeezed coins via three routes: carry/carry_trend long the receivers,
 xsmom/flow long the risers (often the squeezed-up shorts' coins) and short the payers. Unstated: who is trapped = the side paying extreme funding; the exit is a jump against them (short squeeze up,
 or the long side's unlock dump), so P&L in |f7| > 50 bp/d coin-days is jump P&L with funding as the premium. Now that live uses the .01 band (LDD), the tiniest vol-scaled weights are out; what is left
 is the size the book really carries. Change my mind: extreme-bucket gross share < 10 % and its net P&L share within +-20 % of its gross share every half -> not a special risk, nothing to do;
 extreme-bucket net negative in >= 3 of 4 halves 2025-26 with price loss > funding -> a live risk to price into the expectation (and a filter idea for a research session).
SQZ a/b (is3_sqz.py, sqz_ab.json): squeezed longs = funding harvest net + in 5/8 halves (26H1 +15.5 %), per unit gross +94..+372 bp/d 5/6 years; the tail is high-funding SHORTS (2025H2 -9.1 % on 1.4 % gross, top-3 .57).
SQZ c (is3_sqz_c.py, sqz_c.json): live main_bn holds INIT/MMT/EVAA (9.1 % of eq) in extreme-funding buckets; hist q01 7-d squeezed long -89 % -> tail -6.9 % of eq. CLOSED OPEN.
EXP a/b/c (exp_a/b/c.json): research fee on BN data was HL's 4.5 bp -> research.venue_fee (BN 5 bp; -.4 %/yr main_bn). Slippage model conservative vs 2,212 live fills except HL > $200 (n 18). CLOSED OPEN.
FTM a/b/c (is3_ftm_b/c.py, ftm_b/c.json): live funding rule = research's; ledger complete (2,229/2,229, sign 100 %); replica 41.7 vs live 44.6 bp / 16 d (corr .91). CLOSED OPEN.
RQX a/b/c (is3_rqx.py, rqx_ab/c.json): live rules (band .01, fee 5 bp, x1.156): $1,000 2021-26 SR 1.77, 2025-26 .74 [-.29, 1.92]; $200 2025-26 .20 (deployed .81). x1 -> x1.156 moves 2025-26 .99 -> .74:
 more tiny high-vol names cross the band. main_scale unchanged (1.15). CLOSED OPEN. Next VOLX.

## VOLX high-vol exclusion for the Binance books (think-through 17:2x UTC 11-29, before any run)
No chat records (from LDD e / RQX: the .01 band helps by never opening the smallest = most volatile vol-scaled targets; RQX: a 16 % scale change moves 2025-26 SR .99 -> .74). Mechanism candidates: the
 highest-vol names are where the signals (flow, momentum, carry) meet jump risk (listings, squeezes, delist pumps); their expected P&L per unit gross may be <= 0 after costs while vol-targeting gives them
 small but non-zero weight. Unstated: the band is an accidental, size-dependent filter (changes with equity and scale); an explicit rule would be size-independent. But dropping names changes the hedge
 and concentration (R1: removing alt shorts collapsed the books). Change my mind: explore 2021-23 per-unit-gross P&L falls monotonically in the top vol deciles on both sides and the placebo is flat ->
 pre-register ONE rule (drop names above the daily cross-sectional 90th pct of vol60, before vol targeting) and confirm 2024-26 once; flat or non-monotone -> the band effect is name luck, DEAD-ish (OPEN).
VOLX a/c/d (is3_volx*.py, volx_a/d.json): explore 2021-23: top vol decile +57 bp/d (placebo 25), small weights +9..+15, only-.005 positions ~0; band .01 gain = resize/turnover. No rule, confirm unopened. CLOSED OPEN.
HLQ a/b/c (is3_hlq.py, hlq_abc.json): HL main x.871 2025-26 SR 2.31 [1.22, 3.32], 2023-26 1.63; $200 twin 1.92 (deployed .72, corr .74); band .005/.01/.02 SR 1.54/1.63/1.38 mixed by year. CLOSED OPEN.
PWR a/b/c (is3_pwr.py, pwr_ab.json): power vs 0 at 365 d: main_bn 18 %, HL main 81 %, fspread x.5 99 % (87 % at 180 d). main_bn's first 17 live days breached the 2.5 % bound (-9.0 vs -8.2 %); clock restarted 11-30 (backlog MBD). CLOSED OPEN.
LSZ a/b/c (lsz_abc.json): listing_short flat since 11-17 = real (research flat too; 3 HL listings since Aug, none eligible now; live universe has them). CLOSED OPEN.
SCL a/b/c (is3_scl.py, scl_ab.json): main_bn 2025-26 SR .55-.97 across scales at band .01 (spread .42; full sample 1.69-1.78 stable); band .005 smooth .50-.69. Switching 1.3 % coin-days (ALPACA) = -6 %/yr. CLOSED OPEN.
LDX a/b/c (ldx_a.json, ldx_lvb.txt): band change consistent: main_bn 12 % untraded (= research), no book > 20 %, lvb exit 0. CLOSED OPEN. Fill check -> TWV d.
ALT a/b/c (is3_alt.py, alt_abc.json): HL main 1.46 (25-26 2.29), main_bn 1.57 (25-26 .74), main@pair 3-6 %/yr near-cash; $200: HL 1.91 vs BN .20 (25-26); corr ~0. CLOSED OPEN.
DSR3 a/b/c (dsr3_abc.json): ladder@bn DSR .975 (WF 91) / .97 (family 25) / .889 (all 806 forms); no ladder-family form today; DSRC line refreshed. CLOSED OPEN.
KSC a/b (is3_ksc.py, ksc_ab.json): from -7.2 % main_bn P(kill 1 y) 18.6 % (25-26) / 6.8 % (full), zero edge ~45 %; HL main ~1-3 %. KS1b unchanged. CLOSED OPEN.
FDRI a/b/c (fdri_abc.json): BH q .10 over 33 confirm cards: 5 keep (T1 x4, T5e confirmC); only CONFIRMED close (T1) intact. CLOSED OPEN.

## FT5E T5e upspike forward ledger on HL minute bars (think-through 17:4x UTC 11-29, before any score)
Frozen rule (prereg T5e_upspike_z8_b2_h60, 11-24) applied unchanged to HL's flow minute bars 11-12..: one decision made BEFORE any score: HL minutes without trades carry a forward-filled close
 (45 % of coin-minutes), which deflates the 24-h sigma and inflates '8 sigma' in thin coins; so the universe = coins with trades in >= 80 % of minutes (closest to the liquid Binance sets the rule was
 built on), breadth counted among those coins. Power is weak: per-event sd ~560 bp (confirmT MDE 59 at n 559) -> ~2,000 events for a 30 bp MDE; weekly accrual, judged at n >= 500 (MDE ~60).
FT5E a/b/c (is3_ft5e.py, ft5e_a/c.json): frozen T5e forward ledger on HL minute bars: selftest + causal ok; null +67 bp (convexity on thin coins, not zero); first n 170 (13 d): +52 mean, median +1, ex-top-3 -48. No evidence yet; retro weekly, judge at n >= 500 vs null. CLOSED OPEN.
CVX a/b/c (is3_cvx.py, cvx_a.json): sign-flip nulls rule-specific (FT5E +67, E1H -78, T1 -34 bp); T1 judge vs 0 conservative; retro lines quote the null. CLOSED OPEN.
NRP a/b/c (nrp_ab.json): H4 keeps both configs at 11-03; bnall gap .13 (carry 2nd), HL tsmom vs xsmom_k gap .10 and shrinking. CLOSED OPEN.
FWDF a/b/c (fwdf_a.json): fee step on BN forward ledger <= 2 bp; forward_score one-dataset mode clobbers forward.json (backlog FWDS). CLOSED OPEN.
MBDA a/b/c (mbda_a/bc.json): main_bn disaster clock base 949.78 @ 11-30 00:21Z in risk.json; health.disaster_check WARNs on breach (sticky until ack), known-answer test; today +0.25 % vs -10.3 %. CLOSED OPEN.
TWV c (twv_d.json): twin_check OK 0 violations after the 11-30 00:14 pair step (GRAM two-legged). d partial: 8 non-small fills since 17:10 (all pair), 0 below band; BN books trade bar D at D 04:xx -> d rerun after 05:00 (study is3_twv_d.py).

## EXP2 HL large-order slippage at n 38 (think-through 00:5x UTC 11-30, before any run)
No chat records (backlog EXPS). EXP 11-29: HL live fills > $200 cost 13.8 bp vs model 9.6 (n 18); every other cell below model. The model is a function of notional / daily volume;
 real impact on a taker sweep is set by size vs the resting depth at the touch at that minute, which the daily-volume proxy cannot see (thin alts at 00:00-00:15 UTC rebalance time may have
 thin books). Unstated: the > $200 fills are almost all HL main / shadow rebalances on a few coins; per-coin luck (one name with a wide spread) can make the mean. Change my mind: day-clustered
 90 % interval of live/model ratio above 1.3 at n >= 38 AND slip rising with size/touch-depth -> recalibrate (at n 60 per EXPS); interval spanning 1 or excess from 1-2 coins -> noise, wait.
EXP2 a/b/c (is3_exp2.py, exp2_ab.json): HL >$200 live/model 1.02 [.25, 1.68] n 29; excess = XTEN day-1 listing short (spread 44-60 bp vs model 23); cost = half-spread, walk ~0, never past 10 levels. CLOSED OPEN; backlog LSC.

## RLV live realised vol vs the vol target before 12-01 main_scale (think-through 00:5x UTC 11-30, before any run)
No chat records (backlog RLGW). RLG: main_bn live ran ~1.2x hot vs its 1d replica; the 12-01 main_scale run uses bnall 1d returns, i.e. a bar size live does not trade. 18 live days give a wide
 vol interval (chi2 90 %: roughly x.75..x1.4), so 'live > 30 %' alone is weak; the clause should need the interval's low end above the 25 % target. Unstated: main_bn changed composition 11-26 and
 band 11-29 (LDD), so the pre-11-26 days measure a different book; daily-UTC first-mark returns are the common clock for all three books. Change my mind: live vol interval entirely above 25 % in
 main_bn after the changes -> the RLGW rule (scale from the 4h book) applies on 12-01; interval covering 25 % -> main_scale as written, quote the interval.
RLV a/b (is3_rlv.py, rlv_a/b.json, data/is3/rlv_b_lvb.txt): main_bn live 32-35 % vs its current-mix replica on live 4h bars 23 % (x1.49); HL main 18.6 vs 15.1. The 4h book is at target: RLGW's 'scale from 4h' would not fix it; the excess = pre-LDD holdings. Re-measure post-fix at 30 d.
RLV c: main_scale prints live ledger vol + RLGW flag (test). CLOSED OPEN.
FCMP a/b/c (fcmp.json): R1, T1, F0 findings entries compressed to 5 lines, verbatim copies in research/is3; 0 over 5. CLOSED OPEN.

## V1E liquidity withdrawal on HL's own book (think-through 01:0x UTC 11-30, before any run)
Records (claims): wa 18.10.35 (3) 'liquidations cause changes in book, orders are pulled and dont come back; algos price off volume posted on bid/ask; lower availability of dormant orders
 create volatility aberrations'; 18.10.35 (2) Nanex heat map 'high volume + low liquidity = big move'; 18.10.30 (2) vol crush after FOMC as event uncertainty passes. R11 says limits return ~1 h after.
What he does not say but must be doing: he reads depth as a STATE that scales how far a given flow moves price (impact per $), so a thin book is a sizing/stop input and a fade opportunity
 only when the move happened on thin depth with little volume (empty move, R9); he stays out when the book is thick and flow is heavy (real move). Who is trapped: takers who chase a move made
 through an empty book; the exit is the makers returning (~1 h). Data limit: hourly top-10 snapshots on ~10 HL coins (BTC ETH SOL HYPE XRP NEAR TRUMP ZEC XMR WLFI), 22 days, so this is a
 state -> distribution study, not a pull/lift tape. Continuous features: log(depth10 / trailing-72h median), spread, imbalance, volume. Baseline that must be beaten: trailing realised vol
 (thin books follow big moves, so depth may only proxy vol). Change my mind: depth adds a monotone effect on next-hour |ret| within vol terciles and beats a shuffled-day placebo -> it is real
 (sizing input, forward confirm 12-01..12-14); flat within terciles -> depth is a vol proxy here. Direction/empty-move forms need ~13 bp round trip: expect too few hours for power (quote MDE).
V1E a (is3_v1e.py, v1e_a.json): 3,877 coin-hours, plumbing ok (causal, hand row); rel depth ~uncorrelated with trailing vol (-.03): depth is not a vol proxy here. Next b.
V1E b (v1e_b.json, v1e_bv.json): depth level and change add nothing to next-hour vol beyond trailing vol (coef -.03 [-.09,.02], placebo p .29); Nanex interaction absent; only volume matters. Snapshot = top ~3 bp: a minute-scale pull/lift tape would be the real test (R11 caveat).
V1E c (is3_v1e_c.py, v1e_c.json): imbalance nothing; 2-sigma hour fade only in thin books (n 85 +38 bp, terciles +28/-12/-24, p .24, MDE 90, ex-top3 -10); light-volume moves continue (n 10). Prereg V1E_thin_fade_h180, forward from 12-01; deferred to 12-14 (verdict at n >= 400).

## L2 liquidation prints: real cascades vs ordinary dumps (think-through 01:1x UTC 11-30, before any run)
Records: tg:167 'liquidation fade is mechanical... do a round quickly unless it is an impressive liq cascade, in which case we sit... at the end of liquidations... consolidate, price spikes
 against the previous impulse'; tg:168 market orders becoming smaller & less frequent = exhaustion; R12 (wa 18.10.38 (3)) size clusters at ~20x get liquidated before profit.
What he does not say but must be doing: he sees the prints (a tape), so his trigger is the END of forced selling (print rate decays), not the price low; ordinary dumps (no prints) are not
 his trade; he enters at market or with resting bids (T1 = the resting version, CONFIRMED on Binance) and exits fast (half at an intermediate level). Trapped: late shorts who sell the cascade.
 Data: Binance forceOrder stream 11-17.. (throttled to the latest liquidation per symbol per second = a lower bound of counts), prices = HL minute closes of the same coins (no BN minute bars for Nov),
 so the trade is 'BN prints -> HL fill'. side SELL = a long liquidated. Explore = 11-17..11-30 (13 days), frozen rule forward from 12-01. Change my mind: dumps with heavy long-liq prints
 revert more over 30-60 min than same-size dumps without prints (matched by coin and move size), and entering at the print-rate decay beats entering at the price low -> prereg forward;
 no difference -> prints add nothing beyond the price move (lshock on price alone stands).
L2 a-d (is3_l2liq.py, l2liq_explore.json, l2liq_d.json): 1,071 HL dumps 11-17..29 with BN liq prints: dumps continue (-14 bp/60 min); prints, print-decay entry and size cohorts add nothing; tail z<=-5 heavy 5-min fade +21 bp n 40 p .09 -> prereg L2_tail_heavy_fade_5m forward. CLOSED OPEN.
E1 a (e1_decision.json): no live 1-min liquidation-fade engine; build trigger = E1H z=8 n>=30 mean>60 bp 1-min late, or L2 tail forward pass. CLOSED OPEN.

## ADS persistent skill of HL taker addresses (think-through 01:1x UTC 11-30, before any run)
No chat records (HL-only angle; Toth: persistent flow = one investor splitting an order). W2 (11-25) found address metaorder WINDOWS carry no information beyond the move; that pooled all
 addresses. The untested question is heterogeneity: a few informed addresses inside a crowd of noise. Unstated: the informed take liquidity only when urgent (news, liquidations elsewhere, listings),
 trade few coins, and their edge decays in hours; market makers/HLP-like accounts also appear as takers when flattening inventory (they would look anti-skilled). Pitfall: with 800 addresses some
 will look skilled by luck, so only out-of-sample persistence counts (first half -> second half), against a shuffled-address placebo, market-adjusted (HL fell in Nov: raw sign x return rewards sellers).
 Change my mind: explore-top-decile addresses earn > 13 bp per followed event at 1h/4h in the second half AND rank corr of skill > .1 (placebo ~0) -> prereg forward; corr ~0 -> skill is luck here (OPEN, too few days?).
ADS a/b/c (is3_ads.py, ads_abc.json): HL large-taker addresses: skill dispersion = placebo, between-halves rho -.02, top decile +1-2 bp vs 13 bp costs. CLOSED DEAD (18 d, 1-4 h horizon).
ADS d (ads_d.json): >= $250k, 24 h: rho .02, follow-top -2.8 bp (MDE 12). DEAD stands (4 forms).
FWE a/b/c (is3_fwd_events.py, fwe.json): one scorer for V1E_thin_fade_h180 + L2_tail_heavy_fade_5m, known answers exact, retro bullet. CLOSED OPEN.

## V1 a liquidity withdrawal around weekends and cascades (think-through 01:1x UTC 11-30, before any run)
R11 records as in V1E (wa 18.10.35 (3): orders pulled at liquidations 'dont come back'; R11 row: makers pull before FOMC/CPI, on weekends and after liquidations; limits return ~1 h after).
Testable now: weekends (3 in 11-13..29) and liquidation-heavy hours (BN prints, data/bn/liq) on the 10 hourly-L2 HL coins; no FOMC/CPI in the window (FOMC 12-08/09 falls in V1E's forward period:
 note it there). Unstated: 'don't come back' vs '~1 h' are two different claims; the hourly grid can see the snapshot after the cascade hour and 1-3 h later, not minutes. Change my mind:
 depth after heavy-liquidation hours below the coin's same-hour norm by > 20 % and recovered within 1-2 snapshots -> R11 holds on HL (a sizing/timing note for the ladder and execution);
 no dip -> HL makers (HLP vault, quoting bots) do not withdraw at the hourly scale.
V1 a (is3_v1a.py, v1a.json): weekends depth -8 % (t -1.8); after BN-liq-heavy hours depth +8 % [+2,+15], spreads wider: no pull at hourly scale. b/c = V1E. CLOSED OPEN.
N5 d via V1E c; N5 CLOSED OPEN.
Z1 a/b (z1_ab.json): FDR unchanged (T1 family + T5e confirmC keep); no new WF (DSQ = research build, XSH low, rest forward). c (final report) deferred to 12-14.
WFP a/b/c (wfp.json, wfp_table.json): oos_daily in every WF result, scripts.sr_diff paired test; '+.1 SR' clears by luck 11-35 % (6 y) / 24-40 % (2.2 y). Research prompt step 3 updated. CLOSED OPEN.
FSCM c (fscm_c.json): scripts.fspread_review + scoreboard line + test; a/b deferred to 12-01 04:00 (after the data window).
RLM a/b/c (is3_rlm.py, rlm.json): CORRECTION of RLV: old mix replica 34.6 % = live 34.8 % (corr .95, TE 58); band .005 vs .01 same 23 %. Excess vol = pre-11-26 composition. CLOSED OPEN.
TWV d (twv_d.json, rerun 04:5x 11-30): 70 non-small fills since LDD incl. the 11-30 04:xx daily steps, 0 below band except 6 full closes (hand-checked). CLOSED OPEN.

## MBP precheck of Monday's three pre-registered batches (05:0x UTC 11-30; no WF run here)
No chat records (operational). Risk being checked: the 06:40 research session runs FLX2/NPC2/TLQ2 and decides by '+.1 OOS SR' rules; WFP (11-30) showed that bar clears by luck 11-40 %
 and sr_diff needs oos_daily, which no existing baseline result has. Unstated in the batch notes: FLX2's mix partner is the LIVE blend_nested@bn = blend(carry_trend, carry, xsmom) fixed,
 not the nested H4 (NPC2's comparison); a session could pair the wrong file.
MBP a: data ok for the batches (bnall 1d to 11-28 = weekly refresh, hl 1d to 11-30); probes flow bnall .53 GB 19 s, blend_nested bnall .79 GB 40 s, blend hl .33 GB 9 s; old WFs 20-56 s.
MBP b: rules quoted from the batch _notes; all needed numbers exist (oos_daily since 11-30, robust.worst); added to sr_diff: --mix-new/--mix-base (FLX2 mix) and by-year SR + years_new_ge_base (NPC2 4/6), tests.
MBP c: baseline batch files 2026-11-30_mbp_base_bnall.json (flow, blend fixed, blend_nested top 3) and _base_hl.json (HL shipped blend); run sheet in backlog Next priorities line: 7 WF, workers 2.

## HLM HL meta flags as a delisting precursor (think-through 05:0x UTC 11-30, before any run)
No chat records (backlog DSVP; HL delistings replicate DSQ at t 5.9 but HL publishes no announcement feed). Data: 22 hourly snapshots 11-29 11:12..11-30 04:03 of 235 assets
 (isDelisted, onlyIsolated, marginMode, marginTableId, maxLeverage, szDecimals). Unstated: HL's team decides delistings by vote/low OI and usually first cuts leverage or moves an asset to
 strict-isolated margin; a 17-h window will almost surely show no change, so the value is (i) a baseline that the snapshot is stable (no noise flips that would fire false alerts) and
 (ii) a tested change-printer for the retro. Binance side: delist_ledger has 0 events; exchangeInfo statuses (SETTLING/deliveryDate set) of coins also on HL give the cross-venue check.
 Change my mind: any flag change on a coin later delisted -> forward ledger; zero changes in 17 h -> say so, the printer accrues the evidence (no verdict before >= 2 HL delistings).
HLM a/b/c (hlm.json, scripts/hl_meta_changes.py): 0 flag changes in 22 snapshots, 0 BN scheduled delistings, 0 BN-settled coins live on HL; 3x = low-cap class. Printer in delist_ledger. CLOSED OPEN.

## LBL listing first-sight ledger status (think-through 05:1x UTC 11-30, before any run)
No chat records (LBX/LBH; claim: late buyers chase a big-venue listing, HL side holdable by a small account). The ledger started 11-29 (baseline of all listed perps); the cache refreshes
 daily (~01:17), so lead_h is known only to a day. Unstated: Binance announces most perps 0.5-1 day ahead and lists ~5x HL's rate, but only coins ALREADY on HL make the HL-price event, and
 those are the minority (LBH found 17 in history). So the question is a date, not a verdict: rate of BN perp launches x share already on HL x share seen > 24 h ahead. Change my mind:
 >= 1 qualifying event per week -> scoring wired now; << 1/week -> write the expected date and leave the logger running.
LBL a/b/c (lbl.json): ledger 0 new perps since 11-29; 2026 BN launches 2-7/month, only PONS was on HL first (+129 % pre, -14 % post vs BTC, n 1). n 5 ~2029: LBX dormant, logger stays. CLOSED OPEN.

## T7L liquidation-cluster proximity from HL top-account positions (think-through 05:2x UTC 11-30, before any run)
Records (claims): R12 wa 18.10.38 (3) 'size clusters at ~20x get liquidated before profit'; tg:167 liquidation cascades end in a spike against the impulse; the common retail claim (not his)
 that price is 'drawn' to liquidation clusters. Data: hourly snapshots 11-09.. of ~50 top HL accounts, each position with liq px (null = cross margin too rich to be liquidated).
What he does not say but must be doing: he sees where forced orders sit (liq levels of crowded, levered size), and trades the CASCADE when price reaches them (stop-like market orders extend
 the move), not a magnet before; he stays out when the levered size is small vs the book. Who is trapped: the levered side whose liq px is near. Limit: top accounts are rich and low-levered,
 so near clusters will be rare and small vs the market (a $31M account at 20x on BTC has liq px far away); expect few coin-hours with a cluster within 1 daily vol -> quote n and MDE.
 Placebo: same distance on the opposite side (touch prob is symmetric for a random walk with no drift). Use only hours <= 12-07 (T6b explore window; its confirm data stays unseen).
 Change my mind: touch prob of near cluster levels > placebo by > 10 pp with n >= 100 cluster-hours, and the excess grows with cluster notional -> magnet/cascade real here (prereg forward);
 equal -> clusters of top accounts carry no information (the retail 'liquidation map' claim fails on the only accounts we can see).
T7L a (is3_t7l.py, t7l_a.json, t7l_a2.json): near clusters rare (49 events at 1 sigma/$100k in 20 d; 102 at 2 sigma/$50k); touch = mirror placebo (.38 vs .39, MDE 15 pp), sides = Nov drift, no dose. No magnet.
T7L b/c (t7l_b.json, t7l_c.json, is3_t7l_c.py): imbalance nonzero 3 % of coin-days, slope t .66 (placebo p .66); tsmom filter n 30 opposing, +61 bp the wrong way, MDE 265. CLOSED OPEN (no power; whales low-levered).

## FFR friday_follow relative form (05:0x UTC 11-30)
Duplicate: FF2 (11-26) already ran it (excess -3 bp t .6, shorts-only -5..-10, universe confirm fail). My refill trusted the stale FF1 backlog line instead of reading friday_follow_summary.md. Backlog line fixed. CLOSED OPEN as a duplicate (ffr.json).

## CBD shadow:carry@bn -13 % in 4 days (think-through 05:1x UTC 11-30, before any run)
No chat records (live anomaly in paper status). Suspect order: plumbing (marks, sizes) -> one coin -> regime. Change my mind: replay does not lose -> fault; replay loses and one coin drives it -> known squeeze tail (CRY).
CBD a/b/c (is3_cbd.py, is3_cbd_c.py, cbd_a_carry_bn.json, cbd_c.json, data/is3/cbd_b_lvb.txt): EVAA short +555 % in 24 h = 93 % of the loss; replay -9.9 vs live -8.8 (corr 1.0); = the backtest's worst 4-d window (MYX 2025-09); P(kill 30 d) 1.4-3.7 %. CLOSED OPEN. Untested idea -> backlog CBS (stop on carry short legs).

## CBS squeeze stop on carry short legs (think-through 05:2x UTC 11-30, before any run)
No chat records (live EVAA squeeze, CBD). Mechanism: carry shorts coins whose longs pay high funding; those are crowded, often low-float pumps, and a squeeze is a positive-feedback cascade
 (short liquidations buy). A stop sells the convexity back at the worst moment; it helps only if squeezes, once started, keep going more often than they retrace (LSH found the opposite
 for listing shorts: stops hit retracing squeezes; result = selection, not the gap). Unstated: what an operator does is not a price stop but a size cap per name or exiting when funding
 flips (the crowd leaves); also the weekly rebalance already exits most squeezed names at the next rebalance. Pitfall: a stop on a fat-tailed short always looks good on the worst
 episodes (by construction) -> judge on ALL episodes vs a random-time cover placebo, include forgone funding, explore <= 2023, held-out 2024-26. Change my mind: 3-sigma stop improves
 the mean episode change vs placebo in both samples AND cuts the worst 4-d window -> prereg ONE WF config; else stops cost more than they save here too (LSH-type selection).
CBS a (is3_cbs.py, cbs.json): 1,609 short episodes; median +4-5 %/episode with funding; MAE p99 22-29 sigma; worst 1 % = 18 % / 39 % of losses (explore / held-out): the tail grew in 2024-26.
CBS b/c (cbs.json, data/is3/cbs_run.txt): stops 2/3/4 sigma: explore SR up (blind placebo p <= .04) but worst 4-d worse (95th pct of placebos); held-out SR down, worst 4-d -13.5 -> -9 % (p .15-.30). Signs flip: no WF.
 Bug caught: the same-episode random-hour placebo used hindsight (stopped episodes are the ones that rose); replaced by an outcome-blind one. CLOSED OPEN.

## CSQ carry squeeze controls (think-through 05:2x UTC 11-30, before any run)
No chat records (follow-up of CBS). Unstated operator behaviour around a squeeze: (1) never let one name matter (size cap; R1 found .05 a free risk limit on the momentum books, never tried on
 carry); (2) leave when the reason for the trade is gone: carry shorts because longs pay; when funding flips the crowd has capitulated or the shorts are now the crowd (EVAA funding turned
 negative into its squeeze? check); (3) don't stand in front of a pump: high funding plus a big recent rise = the squeeze is already under way. Pitfalls: CRY showed dropping the top funding
 decile kills the income (carry is paid for the tail), so a filter must remove FEW coin-days; masks are judged against random masks of the same size (F0 convention); cap has no placebo,
 judge its dose curve. Change my mind: a form improves SR and worst 4-d in BOTH samples beyond its placebo -> one WF config; else carry's tail is the price of its income.
CSQ a/b/c (is3_csq.py, is3_csq_chk.py, is3_csq_ct.py, csq.json, csq_years.json, csq_ct.json): cap U-shaped dose (no); pump filter flips sign (dead); funding-flip exit +SR in 6/6 (carry) and 5/6 (carry_trend)
 years, mask placebo p .02-.12, tail unchanged = removes shorts that pay carry. Prereg CSQ_short_exit_negative_funding: one WF per strategy (research session), rule in prereg.json. CLOSED OPEN.

## CSR frozen replication of the negative-funding short exit (05:3x UTC 11-30; criterion written in the item before running: >= 4/5 books improve SR in both samples)
CSR a/b/c (is3_csr.py, csr_*.json): xsmom@bn ex 1.16->1.11 (tail x2), ho +.22; flow@bn flat/worse, tail -13.8 -> -22.9 %; HL tsmom +.20/+.015. 3/5 < 4/5: no general rule; carry family only (shorts chosen BY funding).
 Caveat: CSQ ran at the default 4.5 bp fee on Binance data (CSR used 5 bp, venue_fee); both arms equal, the 0.5 bp does not change a comparison. CLOSED OPEN.

## SQT intraday weight-drift trim of short legs (think-through 10:5x UTC 11-30, before any run)
No chat records (live EVAA squeeze, CBD/CBS/CSQ). The backtest rebalances every close to target (band .01), so between closes a short's weight drifts with price:
 |w_h| = |w0| x P_h/P0 / (1 + book_h). A 2x trigger = the coin up ~100 % inside one UTC day (less once the book itself loses): rare, so n will be small; 1.5x (+50 %) is the dose.
Unstated operator behaviour: a desk does not hold a fixed price stop on a crowded short, it holds a RISK budget per name and cuts what exceeds it, whatever the cause (vol-targeting
 intraday). Unlike CBS (full cover, sells the whole convexity) a trim keeps the target exposure and only removes the excess that the squeeze itself created, so it should cost less on
 retracing squeezes. Who is trapped: the short crowd whose liquidations push the move; if squeezes mean-revert within the day (LSH, CBS held-out), the trim buys the top and loses.
Placebo: the same notional trimmed at random (coin-day, hour) of held shorts, 50 draws. Pitfalls: book_h ignored (trigger slightly late, conservative); trim cost 10 bp on the excess while
 the close rebalance would pay it anyway (conservative); forgone funding on the trimmed part for the rest of the day counted.
Change my mind (written in the item): SR not worse by > .05 AND worst 4-d better by >= 2 pp in BOTH samples AND held-out placebo p <= .10 -> one WF; else drift trim is not worth a rule.
SQT a (is3_sqt.py, sqt_a.json): first run was a bug (treated weekly-rebalanced carry as daily-restored; trims fired at hour 0 from band/drift, median move .2 %); rewritten as a bt.run clone with the trim inside (K=inf matches bt.run to 2e-16).
 carry@bn: 25-35 trims/yr, +.04 / +.11 SR (explore / held-out), worst 4-d +0.01 / +2.9 pp (held-out gain = MYX 2025-09). carry_trend: ~8 trims/yr, nothing. Pre-written rule fails (explore tail untouched).
SQT b (sqt_b.json): main_bn mix, K=2: explore +.008 SR / 0 pp, held-out +.037 SR / +2.1 pp (LIGHT 12-2025). Same shape as a: helps only where the tail IS a squeeze (2024-26 new-listing pumps).
SQT c (sqt_c.json, sqt_c_evaa.json, is3_sqt_evaa.py): monotone dose in held-out only; explore flat (its worst windows were market-wide, not squeezes). EVAA replay: trim at 4h checks saves ~5 % of equity. CLOSED OPEN: pre-written rule fails on explore; never harmful; a forward squeeze ledger is the honest next test.

## SQF forward squeeze ledger (think-through 11:0x UTC 11-30, before any run)
No chat records (follow-up of SQT). SQT's rule could not be judged on 2021-23 because that sample's tail was market-wide; the honest judge is events that come after the rule was written.
A ledger needs: (1) a tool that, from live fills/equity + 4h bars, finds every 4h check where a short's weight > 2x its weight at the book's last rebalance and prices the trim to the next rebalance
 (known answer: EVAA 11-29 = +103 USD in is3_sqt_evaa); (2) its backfill (n is tiny: books are 2-4 weeks old; say so); (3) whether squeezes are structural (new low-float listings, rising share
 of the short book) or one 2025 cluster. Unstated: a squeeze needs a crowded short + thin float + a catalyst; carry picks the crowded shorts by construction (high positive funding = longs pay,
 so shorts are the CONTRARIAN side there, not the crowd... the crowd being squeezed is the other shorts). Change my mind: squeeze count/yr and new-listing share both rise 2021->2026 -> structural,
 the re-prereg criterion can require improvement only in years with >= N squeeze events; one cluster -> SQT stays a 2025 story.
SQF a/b (scripts/squeeze_ledger.py, tests/test_squeeze_ledger.py, sqf_ab.json): EVAA +100.8 USD (replay +103). Live since 11-10: 2 squeeze episodes (AKE 11-13 in 4 momentum books + main_bn, EVAA 11-29 carry),
 trim would have saved 1.4 % (main_bn) to 5-6 % (carry) of equity. Rate ~1 episode / 10 days across BN books = far above what SQT's 25-35 trims/yr on one book suggests? check in c (per-book vs all books).
SQF c (is3_sqf_c.py, sqf_c.json): squeezes every year (carry 44 trims 2021, 15 in 2022-23, ~33/yr 2024-26); trim-day effect sign flips by book/year, top-2 coins carry most. Not structural. CLOSED OPEN; forward criterion in backlog SQF.

## CSQP CSQX precheck (think-through 11:0x UTC 11-30, before any run)
No chat records. Tomorrow's research session runs CSQX: one WF each of carry@bn / carry_trend@bn with the negative-funding short exit (prereg: sr_diff diff >= .1, p_diff_le_0 <= .2,
 worst 4-d not worse by > 2 pp, BOTH). What it does not answer: (1) the money is in main_bn, where carry and carry_trend are two of blend_nested's pool legs (chosen by expanding Sharpe), so the
 exit also changes which legs get chosen; (2) whether a +.1 bar has power at all (CSQ: +.06 / +.26 SR explore/held-out on carry; corr of the two daily series is high, so se may be small);
 (3) whether it and SQT's trim overlap (EVAA's funding stayed positive: CSQ found the tail unchanged, so expect additive, not redundant). Unstated: the exit drops shorts that PAY carry, i.e. where
 the funding crowd has flipped; a squeezed short usually has rising positive funding, so the two rules act on different coin-days. Change my mind: main_bn mix gains nothing or loses in a sample ->
 note in CSQX that adoption must be judged at the mix too; p_clear_if_equal > .3 -> the WF rule is mostly luck, say so before the WF runs.
CSQP b (csqp_b.json): exit vs plain +.16/+.17 SR, se .12-.15, the +.1 bar clears by luck 20-28 %. CSQP c (csqp_c.json): exit and SQT trim are additive (held-out 1.05 -> 1.34 exit, 1.16 trim, 1.49 both); BUT exit's explore worst 4-d is WORSE by 2.2 pp (LUNA 2022-05-12: market-wide negative funding covers the profitable shorts) = right at CSQX's 2 pp clause. Form d added.
CSQP a (csqp_a.json): main_bn mix +.26 / +.02 SR explore / held-out with the exit inside blend_nested; tail -0.8 / -0.1 pp; 2025 worse.
CSQP d (is3_csqp_d.py, is3_csqp_beta.py, csqp_d.json, csqp_beta.json): idio-flip version is worse; the real reason for the worse crash tail: the exit masks shorts AFTER the beta hedge, leaving
 the book net long (+.03-.04); ~40 % of the exit's gain is BTC beta, residual alpha t .3-1.3. CSQX must re-hedge after the mask (or judge the beta-adjusted diff). CLOSED OPEN.

## CSQH re-hedged negative-funding exit (think-through 11:0x UTC 11-30, before any run)
No chat records (CSQP follow-up). Mechanism claim of CSQ: a short whose funding flipped <= 0 no longer earns carry, so drop it. CSQP showed the drop leaves the book net long; also the BTC hedge leg
 is itself a short and is masked whenever BTC's funding <= 0 (crash days), which un-hedges the whole book exactly when it hurts. A fair test of the IDEA re-hedges after the mask.
Change my mind: re-hedged exit keeps >= half the plain-vs-exit gain in both samples, tail within 2 pp -> it is a carry-quality rule, implement it for CSQX; < half -> the CSQ result was beta, drop CSQX.
CSQH a (is3_csqh.py, csqh_a.json): re-hedged after the mask, carry's exit gain vanishes (-.03 SR), carry_trend keeps +.06 (tail better in 2021-23, held-out < half). CSQ's +SR was mostly the beta of the masked alt shorts. The BTC leg itself is not the leak.
CSQH b/c (csqh_b.json): main_bn mix -.01 with the re-hedged exit. Decision: recommend dropping CSQX (backlog + Next priorities). CLOSED OPEN.

## BLK beta-leak audit (think-through 11:1x UTC 11-30, before any run)
No chat records (CSQH: a post-hedge mask turned a 'carry quality' rule into long beta). The shipped cross-sectional books hedge to BTC with trailing 60-d betas (NaN -> 1), THEN: tranche-average
 old rows (scheduled), vol-target, clip alts at .05 (flow, xsmom), trade with a .01 band. Each step can leave residual beta; the young-coin beta is 1.3-1.5 (HBL), so the NaN->1 fill under-hedges shorts
 of new listings (=> net long beta? shorts with true beta 1.4 hedged as 1 leave the book SHORT beta... sign depends on which side the young coins sit). Small books gain from beta in bull years and
 we would call it alpha. Change my mind: |realised beta| < .05 and beta part < 10 % of the mean everywhere -> hedges work, note it in assumptions; larger -> find the step and propose a re-hedge
 (general rule: a neutral book is re-hedged after its LAST weight transform).
BLK a/b (is3_blk.py, blk_ab.json): BN books' hedges hold (|beta| <= .03, caps do not leak). HL lowvol: realised beta .06-.12 in 2024/26 with ex-ante 0 = 60-d beta estimation error (net weight +.16-.25 dollars long by construction); 2024/26 lowvol SR is mostly beta.
BLK c (is3_blk_c.py, blk_c.json): live books ~neutral; the main_bn +.31 flag = AKE's squeeze beta -6.96 (one coin). Added form d: extreme betas inside hedge_beta.
BLK d (is3_blk_d.py, blk_d.json): extreme betas rising but harmless; clip changes nothing. CLOSED OPEN; assumptions row 23.

## LHS live hedge sanity (think-through 11:1x UTC 11-30, before any run)
No chat records. Live BN books compute their BTC hedge on the live 4h panel (venue_bn, data/bn/live_4h, 60 d). A coin in a squeeze gets an absurd trailing beta (AKE -6.96 on 1d); if the hedge
 uses it, the BTC leg absorbs -w x beta of one coin (a -4 % AKE short with beta -7 -> the hedge shorts .28 of equity less BTC, i.e. makes the book .28 LONG beta in true terms). Unstated: the
 squeezed coin is also the one whose true beta is least known; shrinkage toward 1 is the textbook fix. Change my mind (written before the run): any coin moving a book's BTC leg by > .05 of equity
 through a beta < 0 or > 4 -> clip/shrink live (a code change for a research session, general rationale: a hedge must not depend on one coin's squeeze); none -> no change.
LHS a/b/c (is3_lhs.py, lhs_abc.json): live hedge sees AKE -.48 (4h), not -7 (1d); books ~0 on 4h betas, max extreme-beta effect .015 < .05 trigger. 1d vs 4h betas corr .68: neutrality is estimator-dependent at +-.2. CLOSED OPEN, no change.

## LVBT HL lowvol beta leak (think-through 11:1x UTC 11-30, before any run)
No chat records (BLK). lowvol = long low-vol alts, short high-vol alts, BTC-hedged on 60-d betas. Realised beta .06/.12 in 2024/26 with ex-ante ~0. Likely cause: betas are asymmetric: high-vol
 alts have higher DOWN-beta than up-beta (HBL: young coins down-beta 1.5-1.6) and low-vol alts the reverse; a 60-d OLS beta averages them, so in rally years the short side rises less than its beta
 (book long beta) and in crashes the short side falls more (book short beta). If so, no symmetric re-estimate removes it; a longer window or shrinkage only changes the noise. Change my mind:
 a hedge variant that brings realised |beta| < .03 in BOTH 2023-24 and 2025-26 without lowering SR ex-beta -> refit note; else lowvol's beta is a regime feature and the leg should be quoted ex-beta.
LVBT a/b/c (is3_lvbt.py, lvbt_abc.json): short side's beta over-estimated ~10-15 %, asymmetry flips by year; no variant zeroes beta in both halves; HL main beta = tsmom. CLOSED OPEN, refit note only.
ADB a/b/c (is3_adb.py, adb_ab.json, scripts/sr_diff.py --btc): NPC2 / PRB2 / R1 clean of beta; sr_diff gains the beta line (test). Note: my studies' betas use ndarray.var (ddof 0) vs np.cov (ddof 1): x1.0007, no conclusion changes. CLOSED OPEN.

## SQP squeeze predictor from positioning (think-through 11:2x UTC 11-30, before any run)
No chat records (R12 'size clusters at 20x get liquidated' is the nearest claim). A short squeeze needs fuel: shorts that must buy. Visible fuel on Binance: open interest built while price fell or
 stayed flat (new shorts), retail account long/short ratio low (retail short), funding near zero or negative while carry still shorts it (carry shorts HIGH funding, so the fuel there is the opposite:
 crowded longs paying; a squeeze in a high-funding coin is a pump that feeds itself through more longs, not short covering). So for carry shorts the trapped side is US and other shorts fading the pump;
 the visible state may be 'OI rising fast with price' (leveraged longs piling in) and young age. Unstated by anyone: the operator avoids shorting a coin whose OI doubled in 3 days. Pitfalls: T5D found
 no mean effect; tails need many events (squeeze rate ~1-2 % of short coin-days -> ~150-300 events in explore); masks must re-hedge. Change my mind: a feature's top quintile squeezes >= 2x the base
 rate with monotone dose in explore -> filter test; flat -> squeezes are not positioning-visible on the daily close.
SQP a (is3_sqp.py, sqp_a.json): retail long/short ratio of carry's shorts: low (retail short) -> 2.6 % squeezes and -31 bp/d; high -> .9 % and +72 bp/d; monotone, t -4.2. Others flat. Suspect bug/coin-identity first: by-year and within-day ranks next.
SQP a2 (is3_sqp_a2.py, sqp_a2.json): a's dose was partly the BTC hedge leg + coin identity; within-day only the squeeze rate (t 2.3) survives, medians reversed. b = coin-level filter test (re-hedged, F0), explore only.
SQP b (is3_sqp_b.py, sqp_b_explore.json): retail-ratio filter beats random masks (1.86 vs 1.49, p 0) but beats plain only +.09 with 2022 worse; no prereg. c: half-size + carry_trend frozen.
SQP c/d (sqp_b_*_carry_f0.5.json, sqp_b_explore_carry_trend_f0.json, is3_sqp_chk.py, sqp_chk.json): half-size passes explore every year and the prereg held-out card (1.05 -> 1.27, tail -13.5 -> -7.7),
 but = AKE + MYX avoided, alpha t .2, and lag-1 (live-implementable) flips explore. CLOSED OPEN. A sceptic would say: I tested the idea (positioning-visible squeeze fuel) and found it real as a RATE but
 not as tradable P&L at the lag live can see.

## SQH drift trim on HL listing_short (think-through 11:3x UTC 11-30, before any run)
No chat records. listing_short shorts new HL listings for 60 d; its median decays but squeezes eat it (LSH2); stops hurt (LSH: they hit retracing squeezes). A trim keeps the target and only cuts what
 the squeeze added, so it should lose less on retraces than a stop. HL hourly candles exist only from 2026-04 (API limit): intraday paths come from Binance 1h klines of the same coin (proxy;
 HL-BN basis is small vs a +100 % move; coverage reported). Change my mind (written in the item): SR not worse by > .05 AND worst 4-d >= +2 pp in BOTH halves -> WF candidate; else no.
SQH a/b/c (is3_sqh.py, sqh_*.json): trim inert on listing_short (HL 1-3 trims/half, bnall no effect), HL main tail worse. CLOSED OPEN. The SQT trim is a carry-only idea.

## SQPL lag decay of the retail ratio (think-through 11:3x UTC 11-30, before any run)
No chat records. If the ratio is a slow coin trait (SQP a2: mostly between-coin), lag 1 should carry nearly the same information and the explore flip is P&L-path noise (2022, re-hedge cost);
 if it is a fast state (retail piles into shorts the day before a squeeze), the gap collapses at lag 1 and live cannot use it. Written in the item: lag-1 keeps >= 2/3 of the lag-0 gap in both samples -> path.
SQPL a/b/c (is3_sqpl.py, sqpl.json): ratio = slow trait (lag1 64 %/110 % of gap; held-out within-day t ~4.7 at all lags). Criterion missed by a hair in explore. CLOSED OPEN; lag-1 forward ledger.

## SQR frozen replication of the retail-ratio rule (think-through 11:3x UTC 11-30, before any run)
No chat records. The trait (retail-shorted coins squeeze ~2x more) should matter for ANY short leg; flow/xsmom pick shorts by price/flow, so their shorts are losers, where retail may already be short
 (T5D: no mean effect on losers' shorts). Frozen: lag 1, thr 1.6253, x .5, re-hedge; no tuning. Criterion in the item. Expect weaker than carry (carry's shorts are pumps; xsmom's are dumps).
SQR a/b/c (is3_sqr.py, sqr.json): lag-1 rule beats random masks 6/6 but plain only 3/6 (xsmom +.08/+.13, main_bn mix ho -.16). CLOSED FEATURE.
SQLG a (scripts/squeeze_ledger.py retail flag, tests, sqlg_a.json): live EVAA flagged, AKE not. b/c (non-squeeze controls, power) due for the next session.
SQLG a fix: the ledger's lag 1 (day before the trim day) = SQP lag 0 (not live-usable); flag now uses lag 2 (= SQP lag 1). EVAA 1.48 flagged, AKE 2.05 not: unchanged.
SQLG b/c (is3_sqlg.py, sqlg_bc.json): live 442 short coin-days: flagged 2.1 % vs .5 % squeezes; power 2,458 coin-days ~2027-03-15; forward clause in backlog SQF. CLOSED OPEN.

## DPL retail ratio on LONG legs (think-through 11:4x UTC 11-30, before any run)
No chat records. SQP: retail-short coins squeeze our shorts ~2x more (slow trait). Mirror: retail-long-heavy coins should dump more (longs liquidated), hurting our longs. But retail is long-biased
 almost everywhere (median ratio > 1.5), so the long-side tail may be market-wide (crashes hit all longs) and the ratio carry little extra. Lag 1 (live-usable). Change my mind: top-quintile dump
 rate >= 1.5x base with a monotone dose, within-day too -> filter test (form b); flat -> short-side-only trait.
DPL a/b/c (is3_dpl.py, dpl_a.json): no dump dose on longs; bottom-ratio longs +55 bp/d = the same squeeze-up trait. CLOSED OPEN.

## SQB carry-legs-only retail rule inside main_bn (think-through 11:5x UTC 11-30, before any run)
No chat records. SQR: book-wide the rule costs main_bn .16 SR in 2024-26 (it halves flow/xsmom shorts that earn); SQP: on carry it helps (prereg card). The only form the forward clause allows is
 carry-family legs only; inside blend_nested those legs are ~2/3 of the blend and are chosen by expanding Sharpe, so the effect on the money book is diluted (~1/3 of main_bn). Expect +.0x at most.
 Change my mind: main_bn mix worse than plain in either sample -> the forward clause should say 'carry@bn shadow only', not main_bn.
SQB a (is3_sqb.py, sqb_a.json): carry-legs-only rule inside main_bn +.08 / -.01 SR (explore / held-out): diluted to ~0. Forward clause now says carry@bn book only. b/c due next session.
SQB b/c (sqb_bc.json): rule beats random inside main_bn's carry legs (p 0) but ~0 vs plain held-out; with the trim, the trim does the work. CLOSED OPEN.

## SQRC squeeze recidivism (think-through 12:0x UTC 11-30, before any run)
No chat records. If being squeeze-prone is a slow coin trait (SQPL), a coin's own recent squeezes should predict the next (thin float, crowded shorts, same holders). Price-only = no data lag.
 Unstated: after a squeeze the shorts are flushed, so the NEXT squeeze needs new fuel: recidivism may be weak right after (30 d) and stronger at 90-180 d. Change my mind: rate with >= 1 squeeze in 90 d
 >= 1.5x base, monotone in count, within-day too -> filter test; flat -> squeezes are one-off events and the retail ratio's information is not just squeeze history.
SQRC a/c (is3_sqrc.py, sqrc_a.json): no coin-level recidivism (within-day t ~0); retail flag independent of history. CLOSED OPEN.

## TUE 12-01 slate (12:5x UTC 11-30)
No chat records (triage). 47 preregs: 45 closed via their items; open = CSQ (CSQX WF) + V1E (study, 12-14). CSQX probe .46/.52 GB but fails the beta test (shipped arm ~40 % beta; re-hedged < bar).
Slate (backlog item 1): NO WF 12-01; close CSQX; build the DSQ shadow event book (0 DSR). XSH LOW (books hold it), BRD 01-02. CLOSED OPEN.

## DQP DSQ shadow-book pre-build checks (think-through 13:0x UTC 11-30, before any run)
No chat records (build prep for the 12-01 research session). Unstated by DQB: the live path only works if Binance sets deliveryDate while status is TRADING; a daily cache gives first_seen up to 24 h late (DQB: costs ~2 pp of -17.7).
Change my mind: a cached TRADING perp with deliveryDate now -> pipeline proven early; none -> unverified, guard stands. The fixture must reproduce is3_dsq2.trade() exactly.
DQP a (dqp_a.json): 0 TRADING perps with deliveryDate, 137 SETTLING keep S; last settlement 10-28 < ledger start. 2026: 68 delistings in 10 months (~1.6/week).
DQP b (is3_dqp.py, dqp_fixture.json): 3-event known-answer fixture (SWELL +12.2 %, HFT -120.3 %, DAM untraded >5 bucket) reproduces dsq_confirm; study S = deliveryDate + 1 h in 50/76 events -> live replay uses deliveryDate.
DQP c (is3_dqp_c.py, dqp_c.json): 4.9 -> 2.9 traded/month; clustered power .61 at 20 events (not .76), .75 at 30, false pass .03 -> look moved to 30 (ledger look_clause + backlog, before any event). CLOSED OPEN.

## DSZ per-event size of the DSQ event book (think-through 13:0x UTC 11-30, before any run)
No chat records. DSB sized 10 %/event a priori; a short in a delisting coin can lose > 100 % of its notional (HFT -120 %, MEMEFI -131 %), so the per-event size IS the risk control (DSC: nothing else is).
Batches (1.5 events/settlement day, max 6) may squeeze together (one market-maker exit), so the batch, not the event, may be the risk unit. Unstated: whoever trades this sizes so one squeeze is survivable.
RULE (written before the table): f* = the largest f in {2.5..20 %} with, on EXPLORE: worst single-event loss <= 10 % of book (at -130 % a squeeze -> f <= 7.7 %), max DD <= 20 %, ann vol <= 25 % (steady mode).
 Confirm checks the frozen f*; never re-chosen on confirm. Change my mind: a f* < 10 % -> the build uses f*, not DSB's 10 %.
DSZ a-d (is3_dsz.py, dsz.json): explore rule -> 12.5 %; confirm FAILS worst-event (HFT -14.9 % of book); 7.5 % from the worst seen squeeze; batches ICC .6; twin placeable. CLOSED OPEN (sizing for the build).

## DQL DSQ entry latency (think-through 12:5x UTC 11-30, before any run)
No chat records. The drift is front-loaded (DSW: >= .9 of it by S-48h) but the first 24 h after the announcement is only -2.1 of -17.7 % (DQB): the move starts slowly, so latency may be cheap.
Unstated: the first hours are where informed sellers (the project, market makers withdrawing) act; a fast entry competes with them, a slow one gets the drift. Change my mind: +24 h costs >= 2 pp median
 with day-clustered t > 2 vs +1 h -> the build refreshes exchangeInfo hourly; else daily is enough.
DQL a-c (is3_dql.py, dql.json): entry delay decays slowly (+24 h -2.1 pp, t -1.8); daily cache -1.8 pp/event, hourly = free; rule (sig.) not met but hourly refresh recommended (weight 1). CLOSED OPEN.

## DKS kill switch vs the DSQ event book (think-through 12:5x UTC 11-30, before any run)
No chat records. At 7.5 %/event the worst seen squeeze costs ~10 % of book, a batch day can hold up to 6 events (ICC .6): two bad batches in a year could reach -25 % without the edge being gone.
Change my mind: P(DD <= -25 % in 1 y) > 10 % on the seen edge -> the event book needs its own kill level (KS1 rule) in the build; < 5 % -> keep -25 %. Zero-edge null gives the switch's power.
DKS a-c (is3_dks.py, dks.json): 7.5 % book: P(-25 %) .8 %/y seen edge vs 31 % zero-median null; -10 % DDs 41 % of years; keep -25 %. CLOSED OPEN.

## DQY young delistings in the DSQ book (think-through 13:0x UTC 11-30, before any run)
No chat records. The confirm sample (is3_dsq2) skipped coins with < 200 d of hourly bars, so the frozen rule's evidence is for SEASONED coins; the ledger/book trade every delisting.
Young delistings are usually failed 2025-26 launches: thin floats, concentrated holders who can squeeze a crowded short (MEMEFI -131 %). Unstated: a trader would size by float, not by rule.
General principle (written first): a forward test judges the population its evidence came from; an extension (young) is reported beside it at a size its own tail allows.
DQY a-c (dqy.json): young 9-16 % of delistings, same median, p5 -58 vs -20 %: half size 3.75 %; forward look judges seasoned only (written before any event). CLOSED OPEN.

## DQR DSQ spec card (13:0x UTC 11-30, before any run)
No chat records. Pure consolidation: today's sizing/latency/population choices change the book's numbers (DSB quoted 10 %, max 4, seasoned only). Expect lower ann and DD than DSB (7.5 % < 10 %),
 young adds ~14 % more events at half size. No choice is re-made here; the card only replays the frozen spec. A worse-than-DSB SR would be expected only from the A+2h entry (DQL: -0.02 pp, none).
DQR a-c (is3_dqr.py, dqr_spec.json): frozen spec replay SR 1.79, +26.6 %/yr, DD -12.1, worst event -8.8 %; old DSB spec reproduced exactly; $200 identical. CLOSED OPEN (spec card).

## DQX DSQ walk-forward blockers (think-through 20:5x UTC 11-30, before any run)
No chat records (source = backlog DQW). The WF needs an event list; the study's A (first 5x $vol hour in [S-240h, S-24h]) is computed from S, which is only public after the notice.
Lookahead exists iff A comes BEFORE the public notice (leak-driven volume). No announcement timestamps on disk (exchangeInfo keeps deliveryDate, not the notice time; the live ledger has 0 events),
 so form a bounds it two ways: (i) shape: a notice is a STEP (volume at A-6..A-1 near base, A-hour return negative, A hour-of-day clustered on Binance's publishing hours); a leak is a RAMP (spread hours, elevated pre-A volume);
 (ii) P&L if the true notice were 24/48/72 h after A (entry delayed, exit fixed): if the edge survives a 72-h delay, lookahead cannot explain it. Unstated: the volume spike may also be an EARLIER exchange's
 delisting (Bybit/OKX) or a project announcement, which is public too -> earlier-than-Binance A is still public information, not lookahead.
Change my mind: >= 25 % of events with a ramp (pre-A 6-h $vol > 2x base) AND the edge gone at +48 h -> WF must use a delayed entry or is not honest. b: coverage table; c: daily replay vs hourly (expect -1.8 pp/event).
DQX a (is3_dqx.py a, dqx_a.json, dqx_a2.json): no notice timestamps on disk. 60 % of events had a >5x spike in the 72 h before the window -> A is usually after the market knew (late, not early).
 Edge survives a hypothetical notice 24/48 h after A (median 14.3/10.4 %, day-t 3.6/3.2). Ramp events (28 %) earn MORE (+30 % median), mostly with a pre-window spike = earlier public news. Lookahead bounded; WF uses A + a +24 h line.
DQX b (dqx_b.json): data are not the blocker: 105/105 event coins have hourly (99 % full) and daily bars; load_panel('bn100') reads every klines_1h_all file (698) incl. delisted -> WF on bn100 1h, no loader change.
DQX c (dqx_c.json): daily entry/exit costs -1.1 pp/event (t -0.3); book SR 1.75 vs 1.76 hourly. Bar size is no blocker.
DQX d (dqx.json, dqx_events.json): WF design = bnall 1d + frozen 145-event file, DQR config, an events_file param still to add; DSR est .94 = the at-risk clause.
 Found a live fault on the way: delist_short held the bar crossing S-24h (4h live: 0-4 h into the final day, -0.86 pp/event, worst -25; 1d: SR .99, DD -40 %). Fixed: never short past S-24h, tests 4h + 1d.

## DQM DSQ book inside main_bn's money (think-through 21:0x UTC 11-30, before any run)
No chat records (source: backlog DQW, Z1-INPUT 1). If the delist_short WF passes, held_back puts it into main_bn; the book is flat most days with a written per-event risk cap (DSZ 7.5 %), so the
 design.md 11-27 overlay rule applies (like ladder): orders = frozen size x alloc x WHOLE main_bn equity, outside sum(alloc). RULE written now: alloc = min(1, sigma_leg / sigma_dsq_at_cap), sigma_leg = the
 mean full-sample daily vol of the two daily legs as held in main_bn (.5 x main_scale x leg), sigma_dsq_at_cap = the book's vol on all days at 7.5 %/event (= equal risk per leg). Clock: hourly P&L grouped by
 the UTC day of the hour's OPEN = bnall bar label (bt.run: ret at label d = move during UTC day d). Unstated: in the same margin account the sleeve's shorts sit on top of the daily mix; a squeeze day
 (-10 % of book) coincides with nothing in the mix (corr ~0), so the mix's DD barely moves; the $200 twin is the binding constraint ($15 x alloc per event vs a $5 minimum).
 Change my mind: alloc < .33 (twin orders < $2.5 -> dropped) -> the $200 twin cannot hold this book as a sleeve; mix+sleeve worse than mix in either sample -> do not add it even after a WF pass.
DQM a-c (is3_dqm.py, dqm.json): overlay alloc 1.0 by the written rule (sleeve vol 13.2 % = a leg's); mix 1.54 -> 2.17 SR, DD -27 -> -18.5, explore 1.80 -> 2.22, no year lower; $200 twin $15/event placeable; gross <= 2.12.
 Same events that built the spec: descriptive. It says what a passed WF would deploy, not that it will pass.

## DQHV HL clause of the delist_short WF (think-through 21:0x UTC 11-30, before any run)
No chat records. Gate §4: 'positive on the other venue where the signal is testable there'. DSV found HL's own delistings (n 22, uncrowded 13 median +14.6 %, t 4.9; the 7 shared with BN ~0).
 HL delisting notices are not in HL's /info meta ahead of time (isDelisted flips at delisting), so the signal is TESTABLE on HL history (volume proxy) but not TRADABLE live there; the clause asks only for testable.
 Unstated: HL delists illiquid coins after a vote/announcement on Discord/Twitter; HL perps are thinner, so the post-notice drift may be the same mechanism (holders exit, MMs withdraw) on a different venue = an
 independent replication. Power is the issue: 13 events. General rule written first: a venue counts as 'testable' for a clause when it has >= 20 events of the signal (DQP: day-clustered power .61 at 20);
 below that the clause is reported, not judged ('not testable on that venue'). Change my mind: >= 20 HL events in delist_short's own form -> an HL WF is owed; < 20 -> clause reads 'not testable on HL', DSV cited.
DQHV a-c (is3_dqhv.py, dqhv.json, dqhv_events.json): 22 HL events, delist_short enters 11 on hl 1d (0 exits past S-24h): mean +13.0 % median +9.8 % t 3.65; power for 'mean > 0' .97 at n 11.
DQHV d: my pre-written '>= 20 events' borrowed DQP's power for a DIFFERENT clause (mean AND median > 5 %, t > 2). Corrected by the standing power lesson, general: a venue is testable for 'positive on the other
 venue' when that clause has >= .8 power at the main venue's seen edge. HL: .97 -> testable, so the WF batch owes an HL WF (hl 1d, events_file dqhv_events.json). This makes the gate harder, not easier.

## DQWP delist_short WF prep (21:0x UTC 11-30, before any run)
No chat records. Pure plumbing so the 12-01 research session spends its budget on the two WFs, not on code. A JSON-able events_file param is the only way a registry line can name the event set.
 The WF reads one frozen config; the probe returns RAM only (log=False). Risk: a param that is a path makes the registry line depend on a file that can change -> the file is committed and frozen (sha in the _note).
DQWP a-c (dqwp.json): events_file param + test; batches 2026-12-01_dqw_{bnall,hl}.json probed (.42/.29 GB); overlay wiring after a pass = summed target after main_scale, no sleeve table. CLOSED OPEN.

## DQE earlier-notice entry (think-through 21:1x UTC 11-30, before any run)
No chat records. Live enters at deliveryDate first sight = the notice; the study enters at A, which DQX a showed is often days AFTER an earlier spike (60 % had one in the 72 h before S-240h). If that earlier spike is the
 notice, live trades a different distribution: a longer hold (more drift, more funding, more squeeze exposure) from an entry right in the announcement's selling. Unstated: the first notice day is when holders dump
 and spot/perp liquidity is worst; shorts entered then are crowded fast (funding flips negative -> the bucket filter may drop more events). A longer window raises false triggers: check the placebo rate.
 Change my mind: early-entry median < A-entry median by >= 3 pp with day-t < -2 -> the look clause's expectation is too high for live (rewrite before the first event); squeeze share up >= 2x -> size note.
DQE a-d (is3_dqe.py, is3_dqe_b.py, is3_dqe_c.py, dqe*.json): LOOKAHEAD. A fires on 76 % of ordinary same-coin windows; on 25 events with independent Binance notice times A came first in 76 % (median 51 h).
 At the notice: uncrowded n 12 mean +5.8 / median +9.1 %. Fixed-lead edge 168 h 16 %, 120 h 8.6, 96 h 3.9 (t 1.0); 2026 notice leads 45-118 h. Look clause power .09 at 96 h. DQX a withdrawn;
 WF batch re-pointed to dqe_events_notice.json, HL batch DO NOT RUN; DQR/DQM/DSB numbers inflated. My error: I bounded lookahead with the very detector under suspicion instead of checking it against a placebo first.

## DQ4 live 4h timing of delist_short (21:1x UTC 11-30, before any run)
No chat records. Live BN panel = UTC-anchored 4h bars; after the DQX fix entry is 0-4 h after the ledger's hourly entry and exit 0-4 h before S-24h. Events at the NOTICE (dqe_events_notice.json), since that is what live sees.
 Expect a small mean gap (DQL: +6 h delay -0.4 pp) and a symmetric spread; change my mind: |mean gap| > 1 pp -> run delist_short on 1h bars for its coins.
DQ4 a-c (is3_dq4.py, dq4.json): 4h vs hourly gap +.03 pp mean, band -7.4/+6.7 pp per event; no 1h change. CLOSED OPEN.
DQN a-c (is3_dqn.py, dqn.json, dqn_book.json): 45 Binance notices (33 exact via binance.com announcement API) -> 91 events: at the notice +7.3/+8.1 % (n 62, t 2.2), book SR .70 vs 1.79 inflated.
 Decision: no DQW WF 12-01 (would fail gate/DSR, raise N); shadow + ledger stay. WF event file dqe_events_notice.json rebuilt with all 91 notices. CLOSED OPEN.

## DQL2 delist_short at the public notice: lead filter / beta hedge / BN+HL book (think-through 04:5x UTC 12-01, before any run)
No chat records (source: backlog DQW; DQN/DQE). Events = dqn.json rows (91 with real notice times, all 2024+), entry close of first full hour after the notice, exit S-24h, DQR sizes (7.5 % seasoned / 3.75 % young, max 8).
Split as titled: explore S <= 2024-12-31 (18 events, 14 uncrowded: tiny), confirm 2025+. Descriptive already on disk: leads shrank (2024 median 173 h, 2026 102 h) and the uncrowded tercile curve is NOT monotone
 (short lead 2 %, mid 13 %, long 8 %; all buckets: short lead BEST 12 %). So a: expect a lead filter to fail or to keep almost no 2026 events; I freeze 'lead >= explore median' and report the keep share.
Unstated: who is trapped after a notice = holders who cannot use the spot exit after delisting, MMs pulling quotes; the drift is mostly the alt market's beta + idiosyncratic selling. DSQ's placebo failure says part is alt beta:
 b hedges with trailing-30d beta to BTC and to an equal-weight large-alt basket (ETH SOL BNB XRP DOGE ADA LINK AVAX), entry/exit costs on the hedge leg 5 bp + 1.5 bp. If the idio part is the edge, SR rises because vol falls more than mean.
c: HL events' entry is a volume-spike proxy (same family that was lookahead on BN): before using it, check first_seen vs the BN notice for coins on both venues; count each coin once (BN wins).
Change my mind: any form whose confirm book SR < .8 or confirm mean per event <= 0 -> no WF; a form that needs explore tuning on 14 events is reported as descriptive only.
DQL2 a (is3_dql2.py a, dql2_a.json): lead filter dead: frozen 'lead >= 172 h' keeps 1/32 2026 events, confirm n 3 SR .42; confirm lead terciles 13.2/2.5/12.8 % = no dose-response.
 Baseline at the notice (66 uncrowded, 7.5 % DQR sizing): SR .96 (explore .77 n 14, confirm 1.05 n 52, DD -15.6); WITHOUT the funding bucket 91 ev SR 1.22 (confirm 1.57, explore -.04 n 18).
 So DQN's .70 'all' was not the notice-only number (dqn_book known_notice_only = .96 = mine). Worst event -154 % (squeeze) sits in confirm.
DQL2 b (dql2_b.json): beta hedge changes little: uncrowded SR .96 -> 1.01 (BTC) / 1.02 (alt8), explore worse (.77 -> .5), confirm +.1; vol 15.2 -> 14.8. Book risk is idiosyncratic squeezes, not alt beta. Not the lever.
 Side: the funding-bucket filter is mixed-sign at the notice (explore uncrowded .77 vs all -.04 n 18; confirm 1.05 vs 1.57): a two-hypothesis grid, not a choice to make on confirm.
DQL2 c (is3_dql2c.py, dql2_c.json): +8 HL-only delistings lift SR .96 -> 1.15 but HL has no live notice feed (untradable) and its detector fires on 25 % of ordinary windows; on shared coins it is 16-18 h after BN's notice (late). CLOSED OPEN:
 no lift is WF-worthy; the honest notice book is SR ~1 on 2.5 y, the DSR clause (> .9) is what blocks it. Fault found: dqn_book.json had no committed script; is3_dql2.py now builds the notice book reproducibly.

## FSCM fspread month-end review 2026-11 (04:5x UTC 12-01; mechanical, no chat records)
FSCM a (fscp_ab.json): ratio 06..11 = 4.29/4.30/3.12/2.89/2.40/2.79, streak 0, 6-m net +1.03 % -> ok (pair panel ends 11-28: bnall is weekly). is3_fscp now refreshes fscp_c.json for fspread_review.
FSCM b (is3_fscm_b.py, fscm_b.json): live 17 d income/cost 2.77 vs backtest 3.13; funding .97 vs .83 % of book; live holds ~40 % more pair-days (universe/band). No fault. CLOSED OPEN; next 12-31.

## DQB2 delist_short funding filter at the notice (think-through 04:5x UTC 12-01, before any run)
No chat records (source DQL2/DQN). The [-10,5) bp/d bucket came from DSQ on proxy-A entries (lookahead-inflated): '<-10' = shorts already crowded -> squeeze risk (DSQ's mechanism);
 '>5' = longs paying = the coin is still bid (perhaps a squeeze/pump in progress, or a thin perp whose funding sits at the cap) - the reason to exclude >5 was never written down. At the notice the filter drops 25/91.
Unstated: crowding matters for the TAIL, not the median; a filter that removes 27 % of events to dodge 1-2 squeezes costs ~27 % of the forward test's speed (the look needs >= 30 traded).
Rule written before running: drop the filter (or a bucket of it) only if bucket-free >= bucket on explore (2024, n 18) AND the dropped bucket's mean > 0 in BOTH samples; else keep as is.
 A '>5'-only change is a separate hypothesis judged the same way. Change my mind on the mechanism: if '<-10' events are NOT worse in the tail (worst-decile share) in both samples, the squeeze story is not what the filter does.
DQB2 a (is3_dqb2.py, dqb2_a.json): funding at entry has no dose-response at the notice (Spearman .06/.04); [-10,inf) book 1.30 vs uncrowded .96 vs all 1.22, but explore n 4 dropped (XEM -64 %): pre-written rule -> KEEP. b skipped (no effect).
DQB2 c (is3_dqb2c.py, dqb2_c.json): taker buy/sell 24 h before entry: confirm terciles 19.9/10.1/-1.3 %, explore .8/4.7/-5.2, all 3 tails in the top tercile; OI, L/S, ret7d mixed. Seen on both samples ->
 forward report-only column (DQV), not a rule. CLOSED OPEN.

## DQX2 delist_short hold path at the notice (think-through 05:0x UTC 12-01, before any run)
No chat records (source DQL2; DSW/DSS on proxy-A entries). DSW: drift >= .9 in by S-48h, tails start at entry or mid-hold, stops hurt (DSS: 6/8 stop-outs retraced). At the notice the clock changes:
 entry is later (A preceded the notice by a median 51 h) and holds are 45-118 h in 2026, so 'front-loaded' may now mean the first hours after OUR entry, or the drift may be mostly gone before it.
Unstated: who sells after the notice is spot holders before spot delisting + perp longs closing; after the bulk leaves, the last days are thin and squeezable (who is trapped: late shorts).
 So an exit at entry + X h (X from explore's path) could keep most of the drift and skip the thin end. Rule: X = the first hour where explore's median cumulative P&L reaches 80 % of its S-24h value,
 frozen, then confirm book vs S-24h ONE look. Form c (size cut on a run-up) is close to DSS's stop (which hurt): expect it to fail; run it only if a/b show tails come late.
Change my mind: confirm SR with the early exit >= S-24h's + .1 AND worst event better -> candidate prereg for the ledger (report-only column); else the frozen S-24h stays.
DQX2 a/b (is3_dqx2.py, is3_dqx2_chk.py, dqx2_*.json): the post-notice dump runs ~6 h after entry, then bounces; entry delay costs 1.5-2 pp/event per hour (confirm 1 h t -4.9). 6-h exit (X frozen on explore = 6) confirm SR 1.90 vs 1.05
 on time, 1.37 vs .75 at 1 h late, .41 vs .63 at 2 h late. DQ4b (is3_dq4b.py): live 4h bars cost -1.87 pp/event on REAL notices; DQ4's +.03 came from S-96h proxies -> DQ4's own rule fires: hourly bars (backlog DQT).
 c skipped (round trips, DSS). CLOSED OPEN. My error 11-30: DQ4's verdict was taken on an event file that was rebuilt 7 minutes later; a result whose input file changes must be re-run.

## DQM1 delist_short minutes after the notice (think-through 05:0x UTC 12-01, before any run)
No chat records (source DQX2). The hourly path says the dump runs ~6 h after the first-full-hour close; the minute path says whether most of the move is in the first minutes (then a 5-min poll
 is the build that matters and an hourly engine catches the tail of it) or spread over hours (then hourly bars are enough). Unstated: the first minutes after a notice are the most crowded, spreads blow out;
 a fill at notice+5 min may cost 20-50 bp more than the model -> form a reports costs x2 and uses only the 77 exact-time notices. Who is on the other side: spot holders dumping into the perp/spot books, bots
 shorting the announcement (we are not faster than them: the question is what is LEFT at 5/15/30/60 min). Change my mind: if notice+60 min captures >= 80 % of notice+5 min's 6-h P&L, the 5-min poll is not worth building.
DQM1 b (is3_dqm1b.py, dqm1_b.json): 6-h exit on time t 3.4 (S-24h 2.2), x2 costs -.3 pp, 2025 weak (1.5 %), fragile at 1 h late (+8 h ~0). No choice made.
DQM1 c rule (written before the run): size f per event = min(.10 / worst seen single-event 6-h loss, .10 / worst seen same-notice-batch summed 6-h loss), all 66 events (DSZ convention: worst seen loss
 capped near 10 % of book), gross <= 3 (risk.json-style cap), separately for on-time and 1-h-late entry; then book ann/SR/DD per sample and the $200 per-event $ vs $5.
DQM1 c (is3_dqm1c.py, dqm1_c.json): 6-h hold sized by rule f .365 (on time) / .448 (1 h late): SR 2.11 / 1.45, +56 / +37 %/yr, DD -17.8 / -10.3; 2025 +11 / -0.4 %. Seen data (X and worst-loss bound from the same events).
DQM1 a (is3_dqm1_dl.py, is3_dqm1a.py, dqm1_a.json): notice minute -7.6 % (bots); then +1.4 % @5 min, 4.5 @60, 8.6 @360. Entry n+5 vs first-full-hour close +1.75 pp (t 1.8), n+60 = 68 % of n+5 -> 5-min poll worth building (rule).
 CLOSED OPEN. Money ranking for DQT: (1) a 5-min exchangeInfo poll + immediate entry (~+2 pp vs hourly on-time, ~+4 pp vs 1 h late, ~+6 pp vs today's 4h bars); (2) the 6-h exit variant as its own shadow.
DQM1 hand-check: TOKEN/BNX/FORTH 1-min bars: volume x100-1000 exactly in the notice minute -> notice times aligned, no lookahead; per-event direction varies (BNX/TOKEN up, FORTH -16 % in minute 0).

## DQLAT delist_short live latency chain (think-through 05:1x UTC 12-01, before any run)
No chat records (source DQM1). Measured: trader timer :03, BN fills at ~:10 (fills table 11-24..), exchangeInfo refreshed in the step when older than .9 h (~:05) -> first_seen ~ the first :05 after the notice.
Today: entry at the first 4h close >= ceil(first_seen)+1h, filled ~:10 after it. Designs: H1RULE = same rule on 1h bars; H1STEP = enter in the step that first sees it (~first_seen + 5 min);
 POLL5 = 5-min poll + immediate order (notice + ~5-10 min). Unstated: the paper fill is at the live mark when the step runs, so the decisive time is the FILL time, not a bar close.
Change my mind: if H1STEP gets >= 80 % of POLL5's per-event P&L, the poll is not worth its complexity (a one-line rule change suffices).
DQLAT a/b (is3_dqlat.py, dqlat_b.json): notices mostly at hh:00, the :03 step sees them by ~:05; today's rule then waits to the 4h close after ceil(first_seen)+1h = median 220 min -> +4.0 %/event, book SR .39.
 Entering in the step that first sees it (median 10 min): +10.5 %/event, book SR 1.25 (+6.6 pp paired, t 5.1); a 5-min poll adds nothing more (rule: H1STEP >= 80 % of POLL5). The build is a rule change.

## DQSC delist_short spec card at step entry (think-through 05:1x UTC 12-01, before any run)
No chat records (source DQLAT). Pure consolidation for the DQT build: one frozen spec per variant (S-24h at 7.5/3.75 %, 6-h at a rule size), replayed at H1STEP fills (minute entry price) on the 77 exact notices.
 Nothing is chosen here except by rules already written (DSZ/DQM1 c size rule, DQB2 bucket rule, DQY half-size young). Unstated: at step entry the fill is in the most volatile minutes; the cost model is the
 trailing-7-d one and the minute after a notice trades 100x the usual volume (DQM1 hand-check), so costs are likely overstated, not understated; spreads in minute 1-10 are unknown (report x2 costs).
Change my mind: the 6-h variant's rule size at H1STEP > .5/event -> cap at .5 (gross 3 at 6 open) and say so; a forward clause with power < .5 at 30 events is written as a veto, not a test.
DQSC a-c (is3_dqsc.py, dqsc.json): at step entry S-24h spec SR 1.25 (+19 %/yr, DD -16); 6-h variant f .311 SR 2.04 (+55 %/yr, DD -10); <-10 bucket n 6 -11.9 % (filter's lower bound earns its keep at step entry);
 6-h clause (n 30, mean & median > 3 %, t > 2) power .88 / false .02; S-24h clause power ~.5 = veto. CLOSED OPEN; card in backlog DQT.

## DQHL BN notice -> HL short (think-through 05:1x UTC 12-01, before any run)
No chat records. Mechanism: the BN notice is public; HL prices follow BN by arbitrage (DSH: HL ret = BN ret), HL keeps listing the coin until its own vote, so an HL short captures the same drift with
 HL fees (4.5 bp) and HL funding (often positive = shorts paid). Unstated: HL books are thinner for these names; HL often delists the same coin later (DQHV), so the HL leg could be held longer. Value is capacity/venue,
 not a new edge (same events). Change my mind: n < 15 HL-listed notice coins with hourly data -> underpowered, stop at a.
DQHL a (dqhl_a.json): 9/91 BN-notice coins on HL, 0 with HL 1h bars; MDE 9-28 pp -> underpowered, b/c skipped. CLOSED OPEN (too few events).
DQTB (5b96750): delist_short step entry + record() before targets + hold_h/delist_short6@bn; pytest 290, trader success, books created. CLOSED OPEN.

## LMP Binance perp launches in minutes (think-through 05:3x UTC 12-01, before any run)
No chat records (source DQM1 lens; LSX/LSB/LSH dead at daily/hourly: squeezes). Who trades the first hours of a new perp: airdrop/spot holders hedging or dumping (short pressure), and leverage
 gamblers chasing the launch (long pressure); MMs quote wide. Unstated: the launch open is often far from fair (pre-market / spot price elsewhere), so the first minutes mean-revert toward spot; whether
 that is a fade or a continuation is the question, not assumed. Launch time = first 1h bar of the coin in klines_1h_all (the first trade minute in the archive refines it).
Change my mind: no |median| > 1 % at any of +30 min..6 h in explore vs placebo -> no minute-scale edge, close (the daily verdicts stand); a same-sign effect in explore AND a size-matched placebo near 0 -> b.
DQE2E (test_dqe2e_...): offline chain exchangeInfo -> ledger -> universe -> same-step short; 6-h exit; venue_bn order guarded. CLOSED OPEN.
LMP b rule (written 05:4x before the full explore sample; 18 explore events were seen in a partial bug-check run): direction = sign of explore's pooled median at the horizon with the largest
 |launch median - placebo median| among 30/60/120/360 min, only if that gap >= 2 pp AND the explore day-clustered t >= 2; entry t0 + 5 min, exit at that horizon; confirm (2025+) one look with
 2 x (5 bp + 25 bp launch slippage). Else form b is skipped as 'no explore effect'.
LMP a (is3_lmp_dl.py, is3_lmp.py, lmp_a.json): 535 launches, short from t0+5 min: medians within .65 pp (explore) / 1.0 pp (confirm) of a +30-d placebo up to 6 h; means negative from squeezes (29/320 confirm < -30 % in 6 h).
 b/c skipped by the pre-written rule. CLOSED OPEN (no effect before costs, one form). The launch-hour tail is the daily squeeze tail.

## DQR3 6-h delist variant as a main_bn overlay (think-through 06:0x UTC 12-01, before any run)
No chat records. Descriptive, seen events: what the DQM overlay rule (alloc = min(1, mean leg vol in main_bn / sleeve vol at the cap)) would deploy if delist_short6's forward clause passes,
 and whether mix+sleeve beats mix on SR and DD in 2024-26 (the only years with real notice times). Same clock as DQM (hour's open -> UTC day = bnall label). Unstated: a 6-h sleeve is flat ~97 % of days,
 so its daily vol is lumpy; the alloc rule may give 1.0 and the twin's $ per event stays far above $5. Change my mind: mix+sleeve worse than mix in any of 2024/2025/2026 -> note it in the card.
DQR3 (is3_dqr3.py, dqr3.json): 6-h sleeve alloc .549 by the DQM rule, corr -.02; main_bn mix SR .90 -> 1.75 (2024-26, seen), every year higher; $200 twin $34/event. CLOSED OPEN (deployment card).

## DQV2 delist_ledger scores the step-entry rule (think-through 10:5x UTC 12-01)
No chat records (tooling item; lesson 'a tracker changes with the rule it tracks'). The books trade step entry (DQT) and a 6-h exit; the ledger only scored the frozen hourly clause, so a live-vs-replica gap
 could not be seen. Unstated risk: minute-label off-by-one (open vs close time) would shift the fill by 1 min in the most volatile minutes -> check against an independent derivation on the 77 real notices.
DQV2 a/b (scripts/delist_ledger.score_event_step, is3_dqv2.py, dqv2.json): 77/77 events equal is3_dqsc conventions; step S-24h +10.5 %/event (DQLAT 10.5), 6-h +7.2 %, hourly frozen +5.4 % on the same 60 uncrowded.

## DQNM notice-minute dump vs what is left (think-through 11:0x UTC 12-01, before any run)
No chat records (source DQM1 a: the notice minute drops ~7.6 %, bots). Question: is the step-entry short's P&L a function of how much already happened between the notice minute's open and our fill
 (~10 min later)? Two mechanisms, opposite signs: (i) exhaustion: a big bot dump took the easy part, the rest is a bounce (skip/half-size the big-dump tercile); (ii) information: a big dump = the market
 judges the coin worthless (no relisting elsewhere, thin spot), so the drift continues (size up the big-dump tercile). Unstated: who is trapped = spot holders who cannot exit before S and the perp longs;
 a coin that barely moved in the first 10 min may simply be one the market had already priced (rumour, earlier spot delisting) = less left. Explore n 14 uncrowded (+4 crowded) is far too small
 to choose a threshold, so a only sets the SIGN and the cut points (explore all-bucket terciles of the pre-move); b's rule = halve the tercile explore says is worst, frozen before confirm (n 46).
 Placebo: same coins, 1h bars on 30 random hours in the 60 d before each notice: pre = 1-h move, outcome = next 6 h short, same cut points (is the relation generic short-term reversal?).
Change my mind: confirm worst-tercile mean < rest by > MDE80 AND the filtered book's SR > unfiltered + .1 with a smaller worst event -> report-only column in the ledger (not a live change, seen data).
DQNM a (is3_dqnm.py, dqnm_a.json): explore n 14, no sign (6-h rho .04 p .90; S-24h rho -.31 p .29; worst tercile = middle for 6-h, top for S-24h); placebo flat. The pre-written b (halve the worst tercile)
 has no defensible tercile. b REWRITTEN before the confirm look (nothing chosen, so safe): two-sided Spearman of pre-move vs 6-h and vs S-24h P&L on confirm traded (n ~46) + terciles at explore cuts;
 |rho| with p < .05 on the 6-h outcome = a lead to pre-register on the forward ledger (report-only column), else 'no state effect'. c (volume) explore first, then the same confirm test if its explore rho p < .3.
DQNM c explore (dqnm_c.json): notice-minute volume x trailing median minute volume, 6-h rho +.39 (p .16, n 14; T1 +1.7 / T2 +12.8 / T3 +8.3 %), S-24h rho .04 -> confirm test due (rule above). Predicted sign if real: + (attention = drift).
DQNM b/c (dqnm_b.json, dqnm_c.json): confirm n 46: pre-move rho -.05 (p .72) = nothing; volume rho -.29 (p .053) = opposite of explore's +.39 -> failed; low-volume tercile +14.3 vs +4.4 % is confirm-seen only.
 CLOSED OPEN. Both books stay unfiltered. If ever revisited: the forward ledger would need the notice-hour 1-min volume (fetch 1m from first_seen - 6 h); not built (power ~.3 at 30 events).

## DQXP 6-h exit plateau at step entry (think-through 10:5x UTC 12-01, before any run)
No chat records (source DQX2: X=6 frozen on 14 explore events at HOURLY entry; the book now enters ~1 h earlier at the step). If the drift is front-loaded, an earlier entry shifts the
 optimum earlier too (the dump may be done by fill+4 h, and 6 h then holds into the bounce). Unstated: the bounce comes from shorts covering and dip buyers; its timing is tied to the clock of
 the notice, not to our fill, so at step entry the 'same' X is effectively X+1 h on the notice clock. This is a robustness check of a frozen choice, NOT a re-pick: X stays 6 whatever the curve says
 (re-picking on seen data is the tuning HARD RULE 5 forbids); the output is a statement of how sensitive the live shadow is. Minute data covers notice day + next day, so X <= 12 h is covered
 for notices before ~11:00 UTC; later notices lose long X (report n per X). Change my mind: X 4-8 within 25 % of X=6's mean on both samples = plateau; a cliff = note in the config.
DQXP a/b (is3_dqxp.py, dqxp.json): confirm n 46 plateau 3-8 h (+7.3..+8.7 %/event, X=6 +7.5); explore n 14 still rising at 6 h; after 8 h means fall (10 h +5.8) while medians hold = late squeezes.
 No year cliff at 6 h (2024/25/26: 6.4/6.2/8.5). c skipped (plateau). CLOSED OPEN; X stays 6; config note: live cover later than fill + 8 h = fault.

## DQWS can a gate WF of delist_short6 pass honestly now? (think-through 11:0x UTC 12-01, before any number)
No chat records. The 6-h sleeve is the largest lever found for main_bn (DQR3), but its forward clause needs ~14 months. A WF is the gate's route; DQN/DQSC said DSR blocks on 2.5 y. Re-ask with the
 step-entry spec: SR is size-free, so the only SR-relevant choices are entry (step: a latency fact, not a fit), bucket [-10,5) (DSQ 11-28, chosen on pre-2025 proxy data), X=6 (DQX2, 14 explore
 events 2024) and max_open (never binding). So 2025-01..2026-11 (46 events) is clean for every SR-relevant choice; 2024 is not. Unstated: the event LIST (exact notices) came from binance.com
 pages read 11-30, after all of these, which is fine (it is the population, not a choice); the young/seasoned half-size and bucket width were seen on 2021-24 proxies (DQE: lookahead) -> not tuned on 2025+.
 N for DSR = 97 WFs + every done form of the delisting family (152 incl. engine-plumbing items DLS/DLP/DLX: conservative) = 250.
Decision (written before reading the numbers): DSR >= .95 on 2025-26 at N 250 -> backlog DQW gets a ready step-entry WF design for the next research session; .90-.95 -> design + 'thin margin';
 < .90 -> no WF; the forward clause stays the route. Also report DSR at N 97 (WF count only) beside, never used to decide.
DQWS (is3_dqws.py, dqws.json): clean 2025-26 SR 1.89 (x2 1.83), +53 %/yr, DD -10, but 24 event days -> DSR .37 at N 250 (.56 at N 97). Rule: < .90 -> no WF. CLOSED OPEN; forward clause is the route.

## DQMG migrations look like delistings to the live ledger (think-through 11:0x UTC 12-01, before any run)
No chat records. The research population (dqn.json) is Binance's delisting NOTICES; the live trigger is ANY deliveryDate on a TRADING perp. Token swaps / rebrands / 1000x redenominations
 (MATIC->POL, RNDR->RENDER, FTM->S style) settle the old perp with a deliveryDate while a successor lists; holders are not forced sellers (they get the new token), so there is no reason for the
 post-notice dump, and the book would put .311 of equity short into noise (sd ~10 %/event -> ~3 % of book per event). Unstated: Binance often lists the successor BEFORE the old perp settles, so a guard
 can see it live; a 1000x redenomination keeps the base asset name with a 1000 prefix. Change my mind: 0 migrations among the 137 settled perps -> no guard needed (note it); >= 1 with no down-drift -> c.
DQMG (is3_dqmg.py, dqmg_a/b.json): auto successor match found 0 (method miss: FTM->S S+10 d, MKR->SKY 1:24000, old symbols vanish from exchangeInfo). Hand labels: 8 migrations, all in dqn's notices
 (same population live/research); 6-h at step +5.4 %/event, 8/8 > 0 vs delistings +7.7 %. Guard condition not met (c skipped). CLOSED OPEN: migrations are tradable events, not a fault.

## T6F freeze T6E form b before 12-07 (11:1x UTC 12-01)
No chat records. is3_t6b + placebo_ic / partial_ic / funding_spread (HL 1d funding - BN funding_all, 7-d; the pair panel ends 11-28 so not used); tests; dry: spread covers 173 of x's 174 coins/day.
 Hand check BTC 11-20 exact. CLOSED FEATURE. No return joined (guard).

## STK three shipped books stacked in two venue accounts (think-through 19:0x UTC 12-01, before any number)
No chat records (source OVL 11-27, ALT 11-29, KS1). Question: one $1,000 as HL $500 (HL main at its live weights on $500 + the pair's HL legs at the pair's $1,000 notional)
 and BN $500 (main_bn flow/blend_nested x main_scale 1.153 + ladder sleeve 2.9 %/order + the pair's BN legs). Total = .5 R_main + .5 (R_bn + R_lad) + R_pair (pair legs re-based on $1,000).
 Nothing searched: the weights are the live ones. Clock: every leg on 00-UTC daily bars; ladder fills booked on their fill day (exits <= 60 min later; fills after 23:00 spill = small, noted).
 Unstated: stacking is leverage. The SR gain over the best home comes from the near-zero corr (OVL), but each ACCOUNT carries unhedged pair legs (the hedge sits in the other account), so the
 account-level tail is what can kill it: a squeeze on the pair's short leg lands in one account while the gain lands in the other -> transfers (70 % rule) and the 40 % guard are the real constraints.
 Who pays: same payers as each book (funding-spread receivers, flow/carry, cascade sellers); no new edge, only capital efficiency. Exit/when out: per book rules unchanged.
 Change my mind: if stack SR <= best single home SR in confirm (2025-01..), or either account's worst 7-d < -25 %, or P(account -50 % in 2 y) > 5 % -> keep homes separate (c's rule as written in the queue).
 Honest limit: every leg's config was chosen on data overlapping both samples (seen); the explore/confirm split only checks stability, it is not held-out evidence.
STK a-d (is3_stk.py, stk.json): stack SR 2.77 (confirm 2.55 > HL main 2.21) but each $500 account holds .96x unhedged pair leg: worst 7-d -42 % (HL, 2024-11) / -34 % (BN, 10-10) -> b FAIL, c FAIL.
 d (no pair legs, = OVL split with current configs): confirm SR 2.54, tails each book's own, $200 deployed .47 < .5 -> fails by .03. CLOSED OPEN; backlog SPL = report the split live (no build).

## SPL the $1,000 split live (think-through 19:0x UTC 12-01, before any run)
No chat records (source STK d). The split is not a new signal; its whole case is the near-zero corr of HL main and main_bn (backtest .03). What can falsify it now: live daily corr far above
 the backtest (both books long the same alt beta in live days), or $500 min-order rules eating the gain (HL $10 at $500 = band .02: SML showed HL's legs freeze at band .05). Unstated: a split account
 needs no transfers between venues (each book trades its own account), so the only operational cost is two accounts. Power: ~21 live days -> an SR difference is unmeasurable (MDE >> 2); a only checks
 corr and sign, reported as context, never as a verdict. Change my mind: b's $500 confirm SR <= HL main 2.21 -> keep quoting books separately; live corr > .5 on >= 20 days -> note as a warning.
SPL a (is3_spl.py a, spl_a.json): 20 live days, split -2.6 % vs main -1.4 / main_bn -3.7; live corr .21 inside the backtest's 20-d band (-.29..+.45). No verdict possible (SR se 4.3). Trackers fine (live_vs_backtest --main).
SPL b (is3_spl.py b, spl_b.json): split at $500/account under live rules confirm SR 2.28 (pass > 2.21), mdd -8.6; rules cost ~.14 SR vs $1,000/account. Also S2H b: min sensible funding HL main $1,000, main_bn+ladder $500.
SPL c: scripts/split_line.py + scoreboard line + tests (known answers). CLOSED OPEN (backtest fact; live accrues on the scoreboard line).
SPL c: scripts/split_line.py + scoreboard line + tests (known answers). CLOSED OPEN (backtest fact; live accrues on the scoreboard line).

## S2H the $200 answer with the ladder sleeve (think-through 19:0x UTC 12-01; b was run inside SPL b, rule written at refill before it)
No chat records (sources ALT/SMB/SML/STK). The owner may fund $200. ALT said $200 main_bn ~ SR .20 (2025-26) without the ladder; the ladder's 2.9 % orders are $5.8 at $200, above most $5 minimums,
 so it is the one leg that keeps full size in a small account. Unstated: at $200 the daily books are mostly cash or a few rounded-up names (SML: HL legs freeze at band .05), so their year results are
 path luck; the ladder's per-fill edge does not depend on the rounding. Change my mind: main_bn+ladder $200 confirm SR below HL main $200 -> the $200 answer is HL main; both < .5 -> '$200 is too
 small for these books' goes in findings. c: live twin deployed share outside the replica's 10-90 % band = a plumbing suspect, not a verdict on the books.
S2H a/c (is3_s2h.py, s2h_ac.json): $200 home flips explore vs confirm (HL main .17/1.83, main_bn+lad 2.94/.99) -> no robust $200 answer; ladder alone >= 1.45 every year (~10 %/yr). Live small:main_bn deployed .52 vs replica p10 .57 (4 d). CLOSED OPEN.

## SVT the split at the steady-mode vol (think-through 19:1x UTC 12-01, before any run)
No chat records. AL2b (general rule) runs each main book's mix at 25 % vol because diversification inside a mix lowers realised vol; the same logic applied one level up gives the split
 x ~1.4. SR is scale-free, so the gain is return (~40 -> ~55 %/yr in backtest) bought with each account's vol (~23 -> ~33 %), and the binding risk is each book's own 25 % kill: KSC put
 main_bn's P(kill in 1 y) at 18.6 % on the 2025-26 edge at its CURRENT size. Unstated: a combined kill on the split's total equity is the natural structure for one owner's $1,000 (the two
 accounts are one decision), but per-account kills are what the live engine has; I report both. Returns are scaled linearly (r x s): rounding/band effects at x1.4 ignored (SPL b: rules cost .14 SR
 at $500; larger size only reduces that). Change my mind: P(kill in 1 y) > 10 % on the 2025-26 edge under the structure that would be used, or per-account gross p99 > 3.0 -> no.

## CLP research ignores live's .35 asset clip (think-through 19:2x UTC 12-01)
Found in SVT c: HL main's blend carries a BTC beta hedge whose weight is > .35 on 41 % of days (median max |w| .325); live paper.apply_risk clips every asset to .35 and rescales gross > 3,
 research (evaluate, bt.run, all is3 studies) does not; live_vs_backtest does (so the tracker matched live and could not see the gap: 'a check that reuses live's own input cannot see it').
 Expected: clipping the hedge leaves the book net long alt beta on those days: more vol, lower SR in down markets. Change my mind: clipped vs unclipped SR within .1 and beta within .1 -> note only.
CLP a-c (is3_clp.py, clp_a.json): HL main BTC hedge > .35 on 41 % of days; clipped SR +.08..+.12 (benign). Fix: research.live_clip in evaluate (not pair), tests. CLOSED FEATURE.
SVT a-c (is3_svt.py, svt.json): x1.42 -> SR 2.39, 62 %/yr, mdd -13.6; P(kill 1 y) per-account .351 vs combined .018; gross p99 2.96. CLOSED OPEN -> backlog SVB (build, research session).

## SPLT tail dependence of the split (think-through 19:1x UTC 12-01, before any run)
No chat records. Average corr .03 can hide a crash corr: both books hold alt shorts/longs with BTC hedges; on a market crash day the HL main long legs (tsmom/lowvol) and main_bn's carry longs
 could lose together while their quiet-day P&L is unrelated. Unstated: SVT's kill numbers bootstrap 30-d blocks of the joint series, so they already contain the historical joint tails; SPLT
 asks whether that history has enough crash days to trust it. Change my mind: corr on BTC's worst-5 % days > .5 with the CI above .2 -> SVB must size on the stress corr (note it in SVB).
SPLT a-c (is3_splt.py, splt.json): stress corr .10 (CI -.12..+.37), joint tails x1.3, worst split days 76 % HL main. CLOSED OPEN.

## SVBP split build prechecks (think-through 19:1x UTC 12-01)
No chat records. The build is a research session's job; what can start NOW is the live evidence: the live ledgers of main and main_bn already trade the two halves at x1, so the steady-vol split
 is r_split x s day by day (linear scaling; rounding at x1.42 only helps). A virtual combined kill on that line says whether the kill would have fired. Unstated: scaling the realised live
 returns assumes s would not have changed the trades except by size, true up to min-order rounding. Change my mind: none here (tooling); c's tracker must match before any build.
SVBP a: split_line scaled line + virtual combined kill (live x1.42: -3.70 %, dd -3.7 %). tests.
SVBP b: research/is3/svb_spec.json (split@hl/@bn, group kill, run_books alloc_books, tracker).
SVBP c (svbp_c.json): split replica from live_vs_backtest --main --daily x1.42: corr .90, TE 80 bp/d (main_bn's), live -3.6 vs replica -6.5 % on 19 d. CLOSED OPEN; SVB build ready for a research session.

## HLT HL main's tail by leg (think-through 19:1x UTC 12-01, before any run)
No chat records. HL main = equal-risk blend of listing_short (shorts new HL listings), lowvol and tsmom (slow legs, lam .33), one vol scale per day. 2023H2-24 SR ~.4 vs 2025-26 ~2.2.
 Prior guesses: listing_short pays when new listings dump (2025-26 many HL listings, then the 2026 drought, HLD) and bleeds on listing pumps (2023-24 alt mania / launch squeezes); tsmom loses in
 chop. Unstated: the blend's vol scale is shared, so a leg that is quiet raises the others' size. Decomposition: leg weight = k_t x w_i / 3 with k_t = the day's scale from scheduled(); leg P&L by
 bt.run on its own weights (costs not additive: approximate). b: state -> 30-d P&L, explore and confirm, same sign or nothing. c is report-only by its own text.
 Change my mind: no leg explains > 50 % of the worst days' loss -> the tail is the blend's, not a leg's (close with that).
HLT a-c (is3_hlt.py, hlt*.json): tail = listing_short (57 % of HL main worst-20, 39 % of split's; 2023 SR -1.08, 2025-26 best leg). No state lead. CLOSED OPEN.
LTX a-c (ltx_a.json table, is3_ltx.py, ltx_b.json): BN symbol minimum +.01 SR, clip order .00 -> nothing to fix. CLOSED OPEN (audit clean).

## SPLM split account rebalancing (think-through 19:2x UTC 12-01, before any run)
No chat records. With no cross-account hedge, the two accounts only need rebalancing to keep the 50/50 risk split; drift toward the better half is momentum in book returns (a bet nobody
 tested), rebalancing is mean reversion. Unstated: each transfer is a real-world act (withdraw stablecoin, deposit) the owner would do by hand, so fewer is better; the combined kill does not care
 about the split. Rule written in the queue: the simplest of never / monthly / 40-60 band within .05 SR and 1 pp mdd of the best is the default. Same x s (causal) and $500 rules as SVT.
SPLM a-c (is3_splm.py, splm.json): 40-60 band rebalancing (~1/yr) SR 2.34 vs never 2.27 / monthly 2.39 -> SVB default. CLOSED OPEN.
SVB1 a-c: main_scale.split_scale + tests; 1.41 now (SVT 1.42). CLOSED FEATURE.
SVB2 a-c: paper.group_kill_check + 4 tests (equals split_line's dd). CLOSED FEATURE. SVB now = wiring only.

## SVB3 the split's $200 twin (think-through 19:3x UTC 12-01, before any run)
No chat records. At x1.42 every target is 42 % larger, so names near half the minimum cross it: deployment should rise vs S2H's x1 numbers. Unstated: in a $100 HL account the band is
 $10/$100 = .10, so HL main barely trades (SML: legs frozen at .05 already); the BN account's $5 minimum is .05 at $100. A whole-$200 single-account twin halves the band. The ladder stays
 2.9 % (kill-bound, not vol-scaled) and is rounded up by SMX at small sizes. Rule written at refill (c). Same causal s series as SVT.
SVB3 a-c (is3_svb3.py, svb3.json): twin = split $100/$100 x s (SR 2.17, deployed .70); rule c's hl_200 pick not used (CLAUDE.md twin = same targets). CLOSED OPEN.
SVB4 a-c: live_vs_backtest split_row (virtual split vs replay; == SVBP c). CLOSED FEATURE.
SVB5 a-c: clauses + 13 touchpoints + design.md draft in svb_spec.json. CLOSED FEATURE.
SPF a-c: split_frozen.json (19:37Z), is3_spf score (0 days yet), tests, retro line. CLOSED FEATURE.
SVB6 a: run_books alloc_books + group skip + test (inactive until risk.json keys). b (live.py group kill + ladder) and c (config, design entry, replay) remain.
SVB6 b: live.py group kill + ladder.books overlay for split@bn, tests, kripto-live restarted (heartbeat ok). Left for c: risk.json alloc_books/kill_groups/split_scale, design.md entry (draft in svb_spec), live_vs_backtest replay of split books, 40-60 paper transfers, ladder restart, trader run + first fills.

## SVB6 c (insilico 20:5x UTC 12-01)
Built: risk.json alloc_books/kill_groups (+ twins)/split_scale 1.41/group_band .4; live.py 40-60 transfer (paper.group_transfer_plan/apply_transfer, test); live_vs_backtest replays split books
 (virtual row dropped once alloc_books exist); twin_check/twin_deployed mappings; dash group line; design.md 12-01 entry. Trader run + first fills next (SVB7 a = the known-answer check).

## SPW split disaster clock (think-through 21:0x UTC 12-01, before any run)
No chat records. PWR showed main_bn's live evidence has no power within months; the split (SR ~2.3 in 2025-26 at x1.41) has more, but a 90-d clause still mostly measures luck.
 So SPW writes a disaster check (2.5 % lower bounds of the 2025-26 replica's cumulative return at 30/60/90 d, 20-d blocks) and states the power, not a pass test. Unstated: the built split
 runs a FIXED 1.41 (monthly main_scale --write updates it), so the replica uses x1.41 flat; the ladder sleeve sits on split@bn (its $500 returns added to the BN half as in SVT).
 Change my mind: bounds tighter than -10 % at 90 d would make a breach likely from ordinary noise in a worse regime -> use the full-sample (2023H2+) bounds instead.
SPW a/b (is3_spw.py, spw.json): split x1.41 2025-26 SR 2.28; 2.5 % bounds -8.3/-9.1/-9.4 % at 30/60/90 d; zero edge passes 79-90 %, power .29 -> disaster check only. c: health generalised to every risk.json *_disaster (group = summed per tick), test.
SVB7 a: split@hl fills == targets x .832 x 1.41 x 500 for every name >= $10; 17 small names dropped by the $10 minimum (held gross 332 of 478 expected, = SPL b's $500 cost).
SVB7 a: split@hl fills == targets x .832 x 1.41 x 500 for every name >= $10; 17 small names dropped by the $10 minimum (held gross 332 of 478 expected, = SPL b's $500 cost).

## SRU split books at $500: truncation (live) vs round-up (research) (think-through 21:1x UTC 12-01, before any run)
No chat records. Found in SVB7 a/b: live split books drop every target below the venue minimum ($10 HL, $5+ BN per symbol), but is3_stk.run (behind SVT/SPL/SVB3's $500 numbers)
 applied round_to_min (SMX: >= half the minimum placed AT it). So the split's 2.39 was measured under a rule live does not use. Expected: round-up keeps ~all names (deployed ~1), truncation
 drops the long tail of small alt weights (~30 % of gross on day 1); the dropped names are mostly the diversified tail, so truncation should raise concentration and lower SR a little.
 Unstated: round-up over-weights the smallest names (SMXR: twin gross x1.36), adding vol; at $500 with x1.41 fewer names sit near the minimum than at $100. Rule b written before running.
 Change my mind: truncation within .05 SR of round-up in both samples -> no live change, just restate numbers.
SRU a-c (is3_sru.py, sru.json): $500 rule none/roundup/trunc split SR 1.96/1.98/1.92; per-venue rule -> split@hl round-up (risk.round_min_books), split@bn truncation; tracker replays the same. CLOSED FEATURE.
SPS a-c: split_line.built()/built_line (real split books, group dd, disaster bound) first in the scoreboard; hand sum 999.88 ok. CLOSED FEATURE.

## SLT ladder sleeve at the live rule (think-through 21:3x UTC 12-01, before any run)
No chat records. Live ladder.py skips an order below the symbol minimum; is3_spl.ladder_at (SVT/SVB3) rounded >= half-min up. At $100 (twin's BN account) 2.9 % = $2.90 < $5 everywhere
 -> live twin has NO ladder; research gave it one at 5 %/order. At $500 = $14.50: only symbols with minimum in ($14.5, $29] differ (ETH $20 etc.). Unstated: rounding up would break E2d's
 sizing (17-fill batch x 50 % loss x 5 % = 42 % > 25 % kill), so the fix is the research numbers, not live. Expected: twin loses the ladder's share (~5-10 %/yr of the BN half), $1,000 split ~unchanged.
 Change my mind: twin SR drop > .2 -> say plainly the $200 version is weaker than reported and look for a twin-specific sleeve rule only if E2d-safe.
SLT a-c (is3_slt.py, slt.json): live ladder skips sub-min orders -> $100 twin has no ladder; $1,000 split 2.38 (unchanged), $200 twin 2.17 -> 1.85 (confirm 1.39, mdd -26 %). Live stays (E2d). CLOSED OPEN.

## SKT $200 twin kill risk (think-through 21:2x UTC 12-01, before any run)
No chat records. SLT's twin path reached -26 % once in 2023H2-26; one path says little, the 30-d block bootstrap (SVT's p_kill) gives the 1-y chance. Unstated: the twin and the big split share
 one kill rule; a twin-only kill change would be a size-specific rule with no general reason. Change my mind: twin P(kill) <= .05 -> the -26 % was one bad block, no STATUS warning.
SKT a-c (is3_skt.py, skt.json): P(kill 1y) $200 twin .234/.135 vs $1,000 split .019/.006. STATUS warns. CLOSED OPEN.

## SLT2P E2d-safe ladder sleeve for the $100 twin account (think-through 22:5x UTC 12-01, before any run)
No chat records. Live twin BN account ($100) has no ladder (2.9 % = $2.90 < $5 min). A 5 %/order sleeve ($5) trades only symbols with minimum <= $5 (not BTC/ETH).
 E2d bound: worst same-minute batch x 50 % loss x size <= 25 % kill. Unstated: the kill is ONE combined group kill on $200 (risk.kill_groups), so the bound in group terms is
 N x .5 x $5 <= $50 (N <= 20), while held positions add: kept() admits a batch when < 5 are open, so max open = 4 + N. I judge safety on the stricter standalone form
 (4+N) x .5 x .05 <= .25 of the $100 account -> N <= 6; N = 5 is safe both ways, N = 10 only in group terms. Expected: batches > 5 are rare (cascade days), and those are the
 ladder's best days, so the cap costs some P&L. Change my mind: capped sleeve SR gain < .15 in either sample -> twin runs without a ladder (rule c written at refill).
SLT2P a-c (is3_slt2p.py, slt2p.json): N5 per-minute cap at 5 % ($5): max open 9 -> 22.5 % worst standalone (E2d-safe); twin SR 2.42->2.64 / 1.39->1.71, P(kill 1y) .234->.168 confirm. Rule c passes -> build (SLT3).
SLT2P a-c: built ladder small mode (max(5 %, min) rounded UP, <= 5.5 %, cap 5/min) after the test showed $5.00 rounds below the minimum. CLOSED FEATURE.

## LCS ladder cap-and-size for every sleeve (think-through 23:1x UTC 12-01, before any run)
No chat records. E2d sizes the ladder by its worst case: all open positions -50 % at once must stay inside the 25 % kill. Uncapped, max open = 16 (4 held + a 12+ batch) -> 2.9 %.
 Capping new fills at 5 a minute bounds open at 9 -> 5.5 % at the same worst case. The cap drops 14 % of fills (the 6th+ of a cascade batch, which LD1/LD2 found earn less), so expected
 sleeve P&L ~ x1.7. Unstated: a bigger sleeve also adds daily vol to main_bn/split@bn (ladder worst day x1.9), and the realistic tail is a cascade where the 5 kept fills keep falling;
 the mark-low path (account_path) shows that. Fair base: equal worst-case bound; tail base: uncapped at a size with the same ann %. Rule c written at refill.
 Change my mind: split SR gain < .1 in either sample (the sleeve is small vs the split's vol) -> no change.
LCS a-c (is3_lcs.py, lcs.json): (5.5 %, N5) vs (2.9 %, uncapped): split SR +.07/+.18, sleeve mark-low mdd -16.4 vs -10.1 %; rule c fails (explore gain, tail). CLOSED OPEN, live unchanged.

## LRP ladder live-vs-replay (think-through 23:2x UTC 12-01, before any run)
No chat records. Only CONFIRMED edge, no tracker comparing live fills with the research rule (live_vs_backtest drops ladder fills). Replay events_late's rule on fresh klines, kept(5),
 match by (coin, bar open). Expected: same minutes; differences from step rounding (BTC at $58) and exit timing (live exits at t+61 open vs research c[t+61]).
LRP a-c (is3_lrp.py, lrp.json, scripts/ladder_replay): 6/6 matched at the quote, 1 replay-only BTC = step; live - replay -7.5 bp (n 6). CLOSED FEATURE, retro tracker.

## TWD twin deployed .49 vs .70 (think-through 23:1x UTC 12-01, before any run)
No chat records. Either live rounds differently from the replica (a fix) or today's weights are small (regime). Check name by name, then the replica's distribution on the same denominator.
TWD a-c (is3_twd.py, twd.json, twd_a.json): 0/28 names differ from the round-up rule; replica deployed p50 .68, live .49 at its 23rd pct, replica last 10 d .28-.55. CLOSED OPEN (regime, not a bug).

## LT40 ladder on ranks 21-40 (think-through 23:1x UTC 12-01, before any run)
No chat records (T1 source = the liquidation-cascade wick claim). Mechanism: forced selling in a cascade sweeps thin books deepest; a resting bid 30 sigma down is liquidity provision
 paid by the forced seller. Thinner names wick more often but (i) slippage on the taker exit is larger, (ii) sigma is larger so the bid is further away, (iii) some are pumps/delistings
 (bands, delisting settle). Unstated: whoever runs this as a business quotes many names at once and survives on breadth; a cascade hits all names together, so breadth adds fills
 mostly on the SAME minutes (bigger batches -> smaller E2d size). So compare accounts at E2d-matched size, not per-fill means alone. Change my mind: ranks 21-40 per-fill median <= 0
 in explore, or the batch growth eats the extra fills (top-40 E2d size x fills <= top-20's) -> stop at b.
LT40 a/b (is3_lt40.py, lt40_explore.json): ranks 21-40 per-fill +99/+94 bp (= top-20), t 3.8, every year +; account at own E2d size SR 1.69 vs 2.26 (batch 35 vs 17 halves size). Next d: per-minute cap makes breadth count.
LT40 c/d: capped top-40 5.5 % confirm SR 3.07 vs live 2.08 but mark-low -15.41 vs -15.12 limit -> FAIL by .3 pp (tail = size; breadth helps at equal size). CLOSED OPEN; LT40S forward shadow at 2.9 % in backlog (websocket klines needed).
LT40P a-c (lt40p_b.json, lt40s_spec.json): ws klines needed (42 req/min REST no slack); .87 fills/d, MDE 123 bp at 1 y -> disaster clause -77/-5 bp at 40/80 fills; spec written. CLOSED FEATURE.
LT40D a-c (lt40d.json): 2025 ranks 21-40 loss = 2025-10-10 only (ex it +155 bp/fill). CLOSED OPEN.
LT40W a-c (kripto/klws.py, tests/test_klws.py, lt40w_b.json): ws closed bars == REST exactly (40 coins, 199 bars, 0 missing). CLOSED FEATURE; wiring in lt40s_spec.json.

## TWB twin halves' BTC exposure (think-through 23:4x UTC 12-01, before any run)
No chat records. At $100 the HL minimum ($10 = 10 %) keeps only weights >= 5 %: the BTC hedge (blend's beta hedge, a long when the book is net short alts) and the 1-2 largest names.
 So the HL twin half may be a BTC long plus noise; its P&L then follows BTC, not the book's edge. Change my mind: beta < .3 and SR within .3 of the $500 half -> the half still carries the edge.
TWB a-c (is3_twb.py, twb.json): $100 HL half = mostly BTC (share .57-.60, beta .31-.36, SR .89 vs 2.03 at $500); BN half beta .04. CLOSED OPEN.
LT40O a-c (lt40o.json): rank order >= random (2.59 vs 2.48, 3.07 vs 2.87), deepest mixed -> spec unchanged; at 2.9 % capped top-40 tail -5.6/-8.1 vs live -9.8/-10.1. CLOSED OPEN.
SLTL a0 (sltl_a0.json): small mode tradable on 12/20 coins today; step-blocked coins = 2 % of the sleeve's backtest P&L -> negligible.
LSLV a-c (lslv.json): sleeves = shadow fills (same quote, 2.9 % x own equity), gaps = minimums / pre-incubation. CLOSED OPEN. Queue fix: start refuses closed items.
LT40F a-c (scripts/ladder40_ledger.py, lt40f.json): forward ledger from 12-02, known answer 7/7. CLOSED FEATURE.

## SVB7 c split books live vs replay at 3 live days (think-through 10:5x UTC 12-04, before any run)
No chat records (plumbing item). Split books first filled 12-01 ~21 UTC -> 12-02..12-03 full days (2-3 days). Expected: split@hl/@bn daily P&L corr with replay similar to main/main_bn's own
 (SVBP c: .90 / TE 80 bp); differences from minimums (17 HL names dropped) are in BOTH the replay (if replay applies min rules) and live. A gap > 2x main's TE = plumbing suspect.
 Unstated: 3 days give no corr power (n=3); the useful check is per-day |live - replay| in bp vs main's on the same days, plus positions vs replay targets.
SLTL a-c (sltl.json): 1 live fill 12-03 AKE $5.08 = 5.01 % of small:split@bn, same minute as shadow; max 1/min; ladder_replay 0 undiagnosed. CLOSED OPEN.
SVB7 c (svb7_c.txt): split@hl TE 30 bp (main 31), split@bn 58 (main_bn 104); 12-03 split@bn -.88 % gap = main_bn's -.84 (shared, LVF). CLOSED OPEN.
SVB7 c (svb7_c.json): split@hl TE 30 bp (main 31), split@bn 58 (main_bn 104); 12-03 UTC-day split@bn -.88 % gap = main_bn's -.84 (shared, LVF). CLOSED OPEN.

## LE2 ladder E2d worst case vs data (think-through 11:0x UTC 12-04, before any run)
No chat records (refill from F1 NEXT). E2d (design.md 11-27) sizes the ladder so that -50 % on EVERY fill of the largest batch stays inside the 25 % kill; written a priori.
 Mechanism: the bid is 30 sigma below; a fill means a cascade is in progress; the loss risk is the second leg (LMX: unfilled exits are knives; 2025-10-10 avg -1,770 bp/fill at exit).
 Unstated by the rule: (i) whether the 50 % is ever approached simultaneously (cascades are short; open fills mark at different depths), (ii) exchange events beyond history (a coin
 gapping -80 % on a hack/delist while the bid sits), (iii) correlation: the worst minute's mean low across ALL open fills is the real account number, not a per-fill max.
 Expected: worst simultaneous mean low ~ -15..-25 % (2025-10-10), single fills to -60 % (thin names), so -50 % mean is ~2x headroom; whether that is enough is a judgment (c's stress).
 Change my mind: worst mean low >= -33 % anywhere (i.e. < 1.5x headroom) -> E2d is tight, no size change. Bias guard: the result can raise size only via a written general rule applied next session.
LE2 a (le2_a.json): -50 %/fill is NOT conservative: 2025-10-10 21:20 mean mark low of open fills -55.8 % (live top-20) / -57.7 % (cap-5 top-40); per-fill p1 -32 %, min -82.5 % (FARTCOIN); ADA hand-checked on raw 1-min (low .2743 vs entry .733 = -62.6 %). Headroom comes only from fewer open fills (6 of 19).
LE2 c (le2_c.json): at the observed -56 %/fill a FULL live book (19 open, uncapped) loses 30.7 % at 2.9 % > 25 % kill; cap-5 top-40 15.1 % (x1.5 22.6, x2 26.1). Live breaks E2d's own premise -> d.
LE2 d (le2_d.json): compliant options: top-20 cap5 2.9 % SR 2.36/2.02 (stress 14.6 %) vs uncapped 2.36 % 2.26/2.08 (25.0) vs live 2.26/2.08 (30.7). Built: RULES[ladder@bn] cap 5 rank order; design.md 12-04 entry. b skipped (one-event tail). CLOSED FEATURE.

## F2H HL maker-only judge: power and ETA (think-through 11:0x UTC 12-04, before any run)
No chat records (refill from F2's one form left). F2W HL +4.45 bp/unit on 194 orders (main 79 + blend_nested 115). Questions: when does HL reach 500, and can 500 separate +4.4 from 0?
 Unstated: (i) mk:main's matched orders and the replay of main's fills are the SAME trades -> the written count double-counts (n inflated, se too small); count distinct orders.
 (ii) orders cluster by day (one runaway day moves many orders): se must be day-clustered, not iid. Expected: per-order sd ~50 bp -> iid se at 500 ~2.3 bp, clustered larger; +4.4 vs bar max(2, 1.3 se) borderline.
F2H a-c (is3_f2h.py, f2h_a/b.json, f2h_prereg.json): HL 6.2 distinct orders/day -> 500 ~02-22; HL sd 22 bp: at 500 P(adopt|+4.45) .96, false .07; 12-04 count double-counted mk:main + main (fixed, prompts/research.md). CLOSED OPEN.

## LE3 corrected E2d on the other sleeves (think-through 11:1x UTC 12-04, before any run)
From LE2: the -56 % observed loss and the full-book reading apply to every sleeve. Expected: the twin small mode (9 x 5.5 %) breaks; the capped main sleeve has room (9 x 2.9 % x .558 = 14.6 %).
 Unstated: the kill sees the account, and main_bn is net short alts in a cascade, so the sleeve-alone bound may be conservative (c).
LE3 a-c (is3_le3.py, le3_a/b/c.json): twin N5 27.6 % > 25 -> SMALL_CAP 4 built (24.6 %, SR same); cap5 3.3 % dominates old live (stress 16.6 vs 30.7) -> next research session; main_bn +3.2 % on 10-10. CLOSED FEATURE.

## LE4 risk numbers vs observed worst (think-through 11:1x UTC 12-04, before any run)
LE2's lesson generalised. Inventory: kill .25, max_gross 3, max_asset .35 (both signs, any coin), pair ACCOUNT_GUARD .40, ladder DELISTED_BAND .15, ladder slots/cap.
 b found: max_asset .35 lets HL main hold a single ALT short at 35 % (MATIC 2023, GRAM 2026; 213 days > 10 %), mostly listing_short's new listings; HL 1-day up p9999 +107 %, max +365 %.
 At 35 % a +72 % day on one name alone takes the book to the kill (main_bn alt shorts <= 12.6 %: fine). Realised worst so far -5.2 % (CHIP) = luck, not design.
 Rule written NOW (before c's numbers): E2d analogue for single names: alt short cap x worst observed 1-day up of an HL coin <= the 25 % kill -> cap = .25 / 3.65 = .068 (round .07 would breach: .068).
 Adopt as a risk rule regardless of SR unless it costs > .2 SR in BOTH samples (then write the conflict, research session decides). Change my mind: the cap almost never binds outside 2023's tiny universe -> cost ~0, adopt.
LE4 a-c (is3_le4.py, le4_a/b/c/c_bn.json): HL alt shorts to 35 % (listing_short) vs +365 % pumps -> single_name_caps HL .068/.277, BN .047/.252 (BTC/ETH, pairs exempt); HL main SR 1.48 -> 1.26, main_bn ~0. Built (apply_risk venue, live_clip, replay). CLOSED FEATURE.

## T6Q T6b input check (think-through 11:2x UTC 12-04, before any run)
Plumbing check for the 12-09 explore run (no IC read). Expected complete (T6P 0 gaps in 453 h). Unstated: a coin in x without an HL close drops silently from the IC.
T6Q a-c (t6q_a.json, t6b_dry.json, t6q_b.json): 0 missing hours 11-09..12-04, 24/day, ~38 accounts/h, 178 coins/h; dry: x 26 d x 174 coins, dx 25 d x 166; all 179 x coins in the HL panel (172-177/day with a close); spread control 173 coins. Inputs complete. CLOSED OPEN.
LE5 a-c (le5_a.json): LE4 follow-through: twins' round-up could exceed caps (\$10 = 10 % of \$100 HL); kill-group members now capped in group equity (cap_mult); round-up beyond cap -> 0; live/research/tracker + tests. CLOSED FEATURE.
LE6 a-c (is3_le6.py, le6.json): main_scale ignored the clip/caps; HL main live-rule vol 21.2 % vs 25 % target -> tool fixed (one step on live_clip), next --write .98 (due 12-05, next session). CLOSED FEATURE.

## LE7 split headline under the caps (think-through 11:3x UTC 12-04, before any run)
STATUS quotes the split (SPL b confirm SR 2.28) as the owner's funding candidate; LE4 cut HL main's backtest SR 1.48 -> 1.26 standalone. In the split each half is capped in
 group equity (x2), so HL alt shorts may reach 13.6 % of the half (= 6.8 % of the group) vs 35 % before: smaller cut than standalone. Expected split SR -.1 or so. Honest number either way.
LE7 a-c (is3_le7.py, le7.json): split under caps (group x2): SR 2.28 -> 2.18 (confirm 2.32 -> 2.17), 52 -> 48 %/yr, P(kill) .002 same. Quote 2.18. CLOSED OPEN.
LE4 note: pair books exempt checked: main@pair legs ~10 % of each venue account (9 pairs, gross ~.9/account); +365 % on one leg = -36.5 % of that account, offset by the other account; no single-leg kill/liquidation path. No change.

## LE8 listing_short in HL main under the caps (think-through 11:3x UTC 12-04, before any run)
LE4 caps hit mostly listing_short (new-listing shorts 18-35 % -> 6.8 %). Its edge is concentrated in few big shorts, so the cap may remove most of it while keeping its costs/turnover.
 Unstated: the nested selection may already drop it in some months; the cap also cuts its tail (JELLY-type squeezes), which the backtest under-samples. Change my mind: with > without in either sample -> keep.
LE8 a-c (is3_le8.py, le8.json): HL main with caps: with listing_short .27/1.91 vs without .50/1.51; ls alone capped -.11/1.66 (uncapped .35/1.96). Rule (both samples) fails -> no change. CLOSED OPEN.

## BTO main_bn turnover lever (think-through 18:5x UTC 12-04, before any run)
No chat records (backlog F2 refill). F2W: on Binance the maker saving is ~0 after adverse selection, so the certain cost lever left is turnover. main_bn = .5 flow@bn + .5 blend_nested@bn
 x main_scale 1.153, live_clip (caps), band .01 (paper.no_trade_frac), taker 5 bp + slippage model. Mechanism: daily re-targeting chases noise in the signal; a partial step
 (w += lam*(tgt-w)) or a wider band skips small trades whose expected alpha < their cost. Counter (T1c, X1b 262): smoothing lags trend/flow signals, the lost return can exceed the fee.
 Unstated: (i) flow is the fast leg (most turnover) and the one most hurt by lag -> test lam on the combined book AND smoothing only the slow leg / only flow;
 (ii) closes (tgt=0) always trade fully live -> keep that; (iii) costs on BN are 5 bp + slippage, small vs a 30 %-vol book: expected fee cut 30-50 % but SR change within luck.
 Expected: no setting clears rule c in both samples (fees are maybe 2-4 %/yr of a ~40 %/yr gross). Change my mind: a setting with >= +.1 SR in both samples and >= 25 % fee cut.
 Partial rebalance needs the held weight -> backtest.run gets `partial` (default 1.0 = unchanged; closes trade fully).
BTO a-c (is3_bto.py, bto.json; backtest.run partial + test): main_bn live SR 2.36/.68, fees 8.2/5.2 %/yr. Book partial .5/.33 and band 2-3x cut fees 21-84 % but lose .34-.56 SR in 2023-24
 (and win in 2025-26: regime, path noise se .35-.6). Only flow-leg EMA .5 passes rule c (+.11 se .17 / +.39 se .24; fees -31/-36 %): 1 of 7, weak -> backlog BTO-WF (one research WF). First luck
 measure (centred mean diff) was wrong (var change), replaced by paired block bootstrap of dSR before the verdict. CLOSED OPEN.

## BTOY BTO flow-EMA replication on 2021-22 (think-through 18:5x UTC 12-04, before any run)
No chat records. BTO's only pass (flow EMA .5) contradicts PRB/PRL (flow lam .33 on BN lost .26 SR). 2021-22 bnall is unseen by BTO (explore 23-24, confirm 25-26); PRB used 2021 halves on flow alone.
 Unstated: EMA-of-target (ignores drift, closes fully) differs from partial-on-held; flow targets are capped at .05/name so the EMA mostly delays sign flips. 2021 = strong trend (lag hurts),
 2022 = bear/chop. Expected: dSR < 0 in 2021, ~0 in 2022 -> BTO-WF dropped. Rule (written now): flow_ema .5 dSR >= 0 on 2021-22 combined, else drop BTO-WF.
BTOY a-c (is3_btoy.py, btoy.json): flow-EMA .5 on unseen 2021-22 dSR -.12 (rule fails, BTO-WF dropped). Standalone flow smoothing loses 2021, wins 2022-26 (= PRB c, no conflict).
 By year main_bn: fee saved 1.2-2.6 %/yr steady, gross change -11.5..+9.2 with the regime -> slowing is a regime bet, not a cost lever. CLOSED OPEN; BTO -> DEAD as cost lever.

## X1C c fspread_hold@pair: 40 live days vs replay (think-through 16:5x UTC 12-22, before any run)
No chat records. Form c = X1V (10 d) + X1F (10 d) repeated at >= 30 d, as the backlog X1f clauses require: (1) live/replay-same-days vol >= 2 -> marks/fills/timing fault;
 (2) live/replay funding outside .9-1.1 -> plumbing fault; (3) live minus bt per-gross funding < -2.25 bp/d at 30 d -> carry not as modelled (pair selection, X1U).
 Unstated: the 12-06 PCS lesson (pair book's coins followed BN's daily volume list, turnover 4.5x replay) may have moved live away from the backtest after X1V; read pair overlap and
 turnover, not just vol. Expected: vol ratio ~1 (X1V .9), funding ratio ~1.0, per-gross funding inside the band. Also main@pair (live 11-27) with the same tools where they apply.
 Change my mind: any clause fires -> diagnose which leg/coins before closing.
X1C c (is3_x1v/is3_x1f with X1_BOOK/X1_OUT/X1_CUT, x1cc_v/f/vmain/fmain.json): 40 d live vol 2.43 vs replay 2.36 vs bt-same-days 2.79 (99th pct window); funding prints exact, live/replay .92 = one day
 (12-21 INIT -39 %, HL funding -4.5 %/d, replay uses start-of-day notional), .984 ex it; per-gross carry 3.02 vs bt 3.65 bp/d. main@pair same picture. No X1f clause fires. CLOSED OPEN.
V1E d (v1e_d.json): forward 12-01..14 thin n 63 -10.5 bp vs thick -20.5 (diff +10 vs explore +73), terciles flat; to 12-21 n 92 +2.4. Explore dose-response gone; descriptive, verdict n 400 (retro fwd_events). CLOSED OPEN.
LVF a-c (lvf_a.json): live_vs_backtest --main: main_bn since 12-06 corr .95 te 30 bp (pass), since 11-30 .88 = days before the 12-04 caps/12-05 ladder size (replay uses today's config). LDD fix holds. CLOSED OPEN.

## HLL3 HL ladder brought forward (think-through 17:1x UTC 12-22, before any run)
No chat records (focus track 1 refill). HLL1 = frozen ladder@bn rule on our HL flow minute bars: 7 explore fills (mean -203, median +13), 8 early-confirm fills (6 in one minute). HLL2 (BN-priced bids) failed.
Mechanism: forced sellers (liquidations) sweep thin books; a resting bid 30 sigma under is paid the liquidity premium if the price snaps back within 60 min.
Unstated (what HLL1 got wrong vs the CONFIRMED rule): T1 is confirmed for the causal TOP-20 by volume only; the any-coin version was refuted (T1g). HLL1 ran on all ~60 collected HL coins,
 i.e. the refuted form; its two disasters (ASTER, WLFI) are exactly thin names. Second: on HL, liquidations are executed by the protocol's liquidator/HLP against the book, so a cascade on a
 top-20 HL coin is the same forced flow; on a micro-cap it is often a lasting repricing (HLL2: ACE/INIT). Third: fills cluster in one flush minute (11-29 08:22), so n is the number of DAYS, not fills.
Forms: a = frozen rule unchanged to 12-21 (all coins, as registered) + the same rule restricted to the causal HL top-20 by trailing-24h notional (the T1 form, stated now, before seeing it);
 b = power in distinct flush days; c = prereg if (b) says waiting is the bottleneck. Change my mind: top-20 HL fills median <= 0 or worse than all-coin -> HL ladder has no route before 2027-01-15.
HLL3 a/b (is3_hll3.py, hll3_a.json): all-coin HL ladder n 59 mean -69 bp (as HLL1); causal HL top-20 n 18 / 6 days mean +123 median +43, + in every period (unseen 12-03..20 +155, n 12 / 3 d); rank>20 -154.
 HL top-20 fill minutes = Binance ladder fill minutes (11-29, 12-04, 12-14, 12-20): same flushes, not independent evidence. Waiting to 01-15 adds ~2 flush days. -> c: prereg the top-20 HL form as a transfer check.
HLL3 c: prereg HLL3_top20_hl_ladder (forward from 12-23, verdict >= 10 flush days & 30 fills ~2027-03); retro_ledgers.sh runs is3_hll3 -> hll3_fwd.json. CLOSED OPEN.
FDJ a-c (fdj.json): HL drift after reorder +2.8 bp (27 runs, t .94) < 5 bp rule -> assumption row 20 closed for HL; BN median -1.5. CLOSED OPEN.
EXPS a-c (exps.json): HL > $200 live/model .93 [.39,1.45] n 43, excess only XTEN day-1; no rescale. CLOSED OPEN.

## W2R W2 pre-registered re-check (think-through 17:2x UTC 12-22, before any run)
Source: findings W2 first look (11-25): 4h flow -> 24h IC +.07 (t 2.5, 12 days, 1 of 12 cells) with past-return IC +.075 in the same cell; prereg pass = IC > .02, t > 2 on days after 11-25.
Mechanism if real: HL taker imbalance = informed or persistent demand that the cross-section has not priced (flow@bn's continuation on Binance). Unstated: (i) on HL, flow and the same-window
 return are nearly the same thing (takers move thin books), so the 11-25 IC may be momentum; the resid IC is the test of 'flow beyond price'; (ii) coins that leave the collected top-60 drop
 out (ffill limit 2), so the cross-section is the liquid HL set; (iii) the 24-h cell has ~26 independent decision hours after 11-25: t > 2 needs IC ~.06+ at that n.
Expected: IC ~.02-.04, t < 2 (one lucky cell of 12 at 11-25). Change my mind: both cells pass AND resid IC > .02 AND shuffle placebo q95 below the IC.
W2R a/b (is3_w2r.py, w2r.json): prereg cells after 11-25: IC +.023 (t .87) / +.030 (t 1.04), resid +.021/+.034, placebo p .18; FAIL prereg, MDE .08. CLOSED OPEN (underpowered).
DLG a-c (dlg.json): gaps = 4-h-grid cover timing (S-24h book -0.84 h: -2..-5 pts; 6-h book +2 h: 0..+5), re-weights = bt.run convention; tracker fixed (cover_vs_rule_h, 3x band off-time), faults 6 -> 0. CLOSED FEATURE.

## HLLB HL ladder build precheck (think-through 17:3x UTC 12-22, before any run)
No chat records. HLL3: only the causal HL top-20 works (+123 bp/fill, n 18 / 6 days), same flushes as Binance. A build needs (1) a live minute feed for those coins (flow collector = HL top-60,
 6-h universe refresh, websocket; gaps split series), (2) a size that passes E2d on HL: slots x size x worst observed mean loss <= kill/1.5 (16.7 %); HL's own worst may differ from BN's -56 %
 (HL liquidations hit HL's book; 2025-10-10 HL wicks were deeper on some alts), but we have HL minute data only since 11-12 -> the HL worst is unknown from our data; BN's -56 % is the only
 observed cascade; (3) $200: $10 HL minimum = 5 % per fill -> at most 16.7/(5 x .56) = 5 slots. Unstated: the BN ladder already fills in the same minutes; an HL sleeve in the same account
 family doubles exposure to ONE flush (BN + HL fills at once): E2d must count both venues' open fills if they share a kill group (split books) or the owner funds both.
HLLB a-c (hllb_a/b.json, hllb_spec.json): feed OK (98.3 % top-20 minutes), HL worst flush -9.4 % (no cascade in our data; E2d uses BN -56 %), $200 = 5 slots at $10; cross-venue E2d counts both venues; build trigger = 5 forward flush days positive. CLOSED OPEN.

## POSR positioning@bn live-vs-replay tracker (think-through 00:5x UTC 12-24, before any run)
No chat records (T6L build item). Book trades daily 00:xx from kripto/positioning.targets (frozen T6D hold3). A tracker must replay the SAME inputs live had: that day's snapshot files,
 HL daily volume through D-1, the Binance tradable set (point-in-time: live_exchange_info.json is today's; a later delisting would show as 'missing live' and must be read as such).
 Unstated: targets table keeps only the latest bar, so live weights per day = cumulative fills x fill px / start equity; $200 twin drops/rounds at BN per-symbol minimums (SMXB), so its
 corr is a deployed-share number, not a fault. Expected shadow corr > .99. Change my mind: any name on one side only in the shadow book, or max |diff| > .005.
POSR a (sql fills): 12-23 shadow 65 fills $1,970 (buy 984 / sell 986), fee 5.0 bp, slip 2.6 bp; 12-24 30 fills $364 (turnover 18 %); small 44 then 13 fills, gross 1.12x day 1, no ERROR events.
 twin_deployed: small .99 gross, 39 of 70 names. b (/tmp replay of PO.targets on the stored snapshots): shadow corr .9999 both days, max |diff| .0017 (= drift of fill px), 0 names one-sided.
 small corr .93/.89: 21/31 names dropped at BN minimums, net +7 % long on 12-24 (round-up asymmetry, SMXB). No fault.
POSR c: scripts/positioning_replay.py (compare + live_days, known-answer tests tests/test_positioning_replay.py), research/is3/posr.json, runs in retro_ledgers.sh with --gate.
 Live cost 7.64 bp per unit (fee 5.0 + paper slip model 2.6) vs study 10 -> ratio .76. d: gate_evidence positioning@bn live_corr .9999 (min over days), cost_ratio .764; held_back reads them (no longer 'missing').
 Caveat: slip is the paper model, not a real fill; corr is the min over days, so one bad day fails clause 4. CLOSED FEATURE.

## F2HI maker ledgers' pace (think-through 01:0x UTC 12-24, before any run)
No chat records (refill). F2H prereg: HL verdict on DISTINCT replayed orders of main + shadow:blend_nested after 12-04 11:00 (6.2/day -> 250 ~01-13); BN the same 500 rule.
 Unstated: nothing in the retro produced that count (maker_book = mk book's own 50/98 matched orders; f2p_pair_maker had no --since) -> the verdict could silently never be read.
 Second: BN minutes come from the daily archive (1-day lag); a day missing at fetch time may stay missing. Counts only; no mean read (F2H: no early adopt, stop only at 250).
F2HI a-c (f2hi*.json): HL 131/132 orders replayed (6.7/day) -> 250 ~01-10, 500 ~02-16; BN 345/364 (19.2/day) -> 500 ~01-01. Known answer: mk:main 49/49, mk:main_bn 94/94 same kind
 and fill minute. BUG fixed: load_bn_minutes' early .missing markers (12-05/06) were never retried -> 26 BN orders lost (319 -> 345); test added. retro_ledgers.sh runs f2hi_hl/bn. CLOSED FEATURE.

## SPDP split disaster pre-read (think-through 02:5x UTC 12-27, before any run)
No chat records (refill; due.json split_disaster_30d 12-31). SPW bound -8.3 % = 2.5 % lower quantile of the x1.41 replica's 30-d cum return (2025-26 20-d blocks): a disaster check, power .29 at 90 d.
 Live -5.4 % at 25 d is ~ the replica's 10 % quantile if its 30-d sd ~ 23.5 %*sqrt(30/365) = 6.7 % around +4.4 % mean: unusual, not yet a breach. Unstated: (i) the two books share one
 kill group, so the sum of both legs is the number; (ii) a loss concentrated in one component (listing shorts squeezed / ladder fills) is a sizing question, a loss spread over all legs is
 the market; (iii) the replica is daily, live is hourly + sleeve: tracking (corr, turnover, cost ratio) decides 'market vs fault'. Expected: corr >= .9, gap < 3 pp, loss = BTC/alt drawdown.
 Change my mind: one leg/name > 50 % of the loss, or live cost ratio > 1.5, or corr < .8.
SPDP a (spdp_a.json): pair -$48.9 (-4.9 %); HL -39.7 (price), BN -9.1 (price -27, funding +17.9). BTC long -36.9 = 76 % of net in an 18.6 % BTC drop (60.5k -> 49.3k);
 XTEN (HL) / EVAA (BN) listing shorts -15 each; ladder ~0; worst-3 days -55.6 > net (spread). split@hl -7.9 % = main -3.6 % x scale. Market, not a leg fault.

## F2SP maker half-spread filter pace (think-through 03:1x UTC 12-27, before any run)
No chat records (refill). F2s prereg (backlog F2, 12-04; library N17): judge on orders posted after 12-04, half-spread = (mid-limit)/mid for mk books, main-book fills' slip for the replay;
 at >= 250 orders in the >= 1.5 bp class adopt if class saves > max(2, 1.3 se) AND beats < 1.5 by > 2 bp. No file holds the prereg and no retro line counts it (F2HI's fault again).
 Unstated: (i) slip_bps of a paper fill is the MODEL's half-spread estimate (book at fill), not the post-time spread: two definitions in one class; (ii) BTC/ETH sit at ~0.01 bp -> the
 >= 1.5 class is the thin names only, maybe 30 % of orders -> 250 may be months away; (iii) counts only, no mean read (prereg). Expected: BN class share ~35 %, HL ~50 %; 250 at BN ~02, HL ~04.
F2SP b: f2s_class_counts in f2p_pair_maker (+test); HL 34 ge, ETA 2027-05-20; BN ~01-18; prereg file f2s_prereg.json; due.json lines.

## LTNB ladder breadth beyond rank 40 (think-through 03:1x UTC 12-27, before any run)
No chat records (refill from LTN 'untried use'). LTN: surge coins (30d/180d $vol > 2) are the best ladder fills inside the top 40 (+211 vs +99 bp confirm). Mechanism: a surge = new
 leveraged crowd -> forced selling overshoots more and the bid gets paid for providing liquidity into it. Beyond rank 40 the crowd is smaller, books thinner: overshoot can be bigger (good)
 or a real repricing (knife; T1g's 'any coin' refutation). Unstated: (i) the refuted 'any coin' class was dominated by fresh listings, not surges; (ii) surge beyond 40 might be the
 coins that will enter the top 40 next week (rank momentum) = the LT40 effect early; (iii) E2d: crash minutes fire every coin at once, so extra quotes take slots from top-40 fills unless
 the 5/min cap is shared by priority; (iv) BN minimum $5 is fine, but depth at 30 sigma under on rank 60-100 may not hold our $29. Expected: daily count ~3-8 coins; fills/yr ~50-150.
 Go needs >= 300 explore fills (2021-23) and a fetch < 10 GB.
LTNB a (ltnb_a.json): ranks 41-100 surge coin-days 18.2k (2022 only .6/day); expected explore fills 2021-23 = 267 < 300 go bar; fetch 190 coin-months (0.06 GB).
 Decision (power, no outcome seen): explore = LT40's split 2021-24 (~424 expected), confirm 2025-26 (~280). Baselines: (i) top-40 surge fills (lt40/top fills), (ii) non-surge 41-100 fills.
SPDP c (spdp_c.json, spdp.json): live -4.93 % = replica pct 8-9; P(cross by d30 | now) 10-12 %. Bound is checked as a barrier but was estimated as an endpoint: false alarm 6-9 % (not 2.5);
 replica re-run today vol 25.7 % / q025 -10.2 (SPW 23.5 / -8.3). Pre-read + decision rule written; no bound change while near it (recompute from the 60-d bound after 12-31).

## SPBN BN tracker per-symbol minimum (think-through 03:3x UTC 12-27, before any run)
From SPDP b: split@bn turnover live 2.77 vs replay 4.86, main_bn 1.85 vs 2.79. The replay already zeroes targets below a symbol's MIN_NOTIONAL (LVB 11-28) but bt.run's band is a flat
 max($5/eq, .01); live skips any trade < max(symbol min, .01 x eq) unless closing. BTC ($50 min, $49 step) on a $500 book: every adjustment < 10 % of equity is skipped live.
 Expected: most of the gap = sub-minimum BTC/ETH adjustments. Change my mind: < 30 % of the gap below the minimum -> another cause (hourly vs daily steps, sleeve, caps).
SPBN a (spbn_a.json): after fixing my drift bug (diff of held weights counted price drift), sub-minimum trades are only 16 / 28 % of the BN turnover gap. BTC = 54 % (split) / 61 % (main_bn):
 live holds BTC at one $49 step and never trades it (step rounding); replay trades it finely. Rest = alts at 1.5-2x: second cause unnamed (a2). Form b = replay with step rounding, after a2.
SPBN a2: cadence refuted (92 % of replay turnover at the daily 00:00 bar); ex-BTC replay 1.36x live, cause unnamed -> a3 (targets per coin-day). Deferred.
SPBN a3: where both trade, sizes match (.99 / .93); replay-only = 302 small trims (< 2x min) $587, live-only $210. BN gap = BTC step rounding + band trims; no live fault. b next: replay rounds to step + skips < max(min, band) like paper.rebalance (+ known-answer test).
LTNB b (ltnb_b_explore.json): surge 41-100 +244 bp n 426 (t 4.0, top-3 .31, 3 of 4 years +; 2022 n 3) vs non-surge 41-100 +56 (t 1.9) and surge 21-40 +224: surge = the
 ladder's best class at every rank band. No within-surge dose. Next (c): E2d with the extra quotes sharing the 5/min cap on crash minutes (2021-05-19, 2024-01-03, 2025-10-10 style) BEFORE any prereg.
 Unchecked: one fill printed bar by bar (frozen code, same as LT40; do it in c).
 LTNB hand-check: EGLD 2024-01-03 12:01 (rank 60, surge 3.1): bid 63.66 = 12:00 close x (1-.0376), low 60.54 through by > 30 bp, close +60 60.26 -> -5.34 % vs stored -5.44 (10 bp ref convention). A crash-day fill: exactly E2d's case.
LTNB c think-through (04:5x UTC 12-27, before any run): the ladder40 book's E2d limit is 25 % / (n_max open x observed worst mean loss) = 3.2 % at -57.7 %; it trades .029.
 Extra quotes enter the same queue: slots (< 5 open, hold 60) + cap 5 new fills/min, priority by volume rank, so a surge coin at rank 60 only takes a slot no top-40 coin wanted.
 That bounds n_max open by the same 9 (cap 5 + 4 open) -> stress changes only through the WORST MEAN loss of the open set (thin coins fall further: LE2 per-fill p1 -32 %, min -83 %).
 Also measure: share of crash-minute slots the extras take, top-40 fills displaced (they would be the forgone, already-proven fills), and the explore return of the combined book vs ladder40
 at the same size (returns on explore only; path lows for the risk use all years, like LE2, since a bound is not an outcome). Change my mind: worst mean < -60 % -> size limit < .029 = no-go as is.
LTNB c (ltnb_c.json): shared queue keeps n_max open 9 and the worst open SUM (-2.73 units) = ladder40's; worst open MEAN -70 % (TRADOOR 04-24, alone) -> limit 3.97 % > .029. Extras take 2 % of
 crash-minute slots, displace 28 top-40 fills worth +428 bp each; explore ann +0.6 pp. Extras' per-fill MAE p1 -66 % vs top-40 -32 %: a knife tail.
 PROTOCOL SLIP: a diagnostic per-year print included 2025-26 (confirm). The rule was frozen since b, so I ran the frozen confirm card as THE confirm (a peek can only favour a pass):
 surge 41-100 n 270 +9.8 bp (median +212, t .09; 2025-10-10 -2.5 units, TRADOOR -.65; ex worst 3 days +147) vs surge 21-40 +178 (t 3.1). FAIL. Diagnosis: beyond rank 40 a crash fill is a knife
 (depth gone, real repricing); the median edge exists but the mean belongs to the tail. Inside top 40 the LTN surge effect confirms again. No change to ladder40. Closed OPEN.
SPBN b (05:0x UTC 12-27): the replay's BN path now applies paper.rebalance's per-trade rule (live_rule_targets: units rounded toward zero to the step, skip < max(symbol min, .01 x eq)
 unless closing, close in full; equity held at start) and bt.run at band 0; replaces LVB's zeroing of sub-minimum targets. Known-answer tests tests/test_lvb_live_rule.py.
 Before (old code, --main --since 12-02): turn live/replay main_bn 1.86/2.83, split@bn 2.81/4.95, small:main_bn 2.43/3.03; corr .89/.89/.88; cost .117/.200, .183/.347.
 Expect: turn ratio -> ~.9-1.1 and cost ratio -> ~1; corr may rise (BTC now held at 1 step as live).
SPBN b result: turn ratio main_bn .66 -> .83, split@bn .57 -> .85; wcorr .64/.60 -> .95/.99; replay cost .200/.347 -> .161/.240 (live .117/.183). Rest ~15 %: equity held at start, 04:xx prices.
 c skipped (book rule change, no disagreement left). CLOSED FEATURE.

## SPBR split disaster bounds as a running-min quantile (think-through 05:4x UTC 12-27, before any run)
No chat records (refill; due.json split_bounds_recompute 01-02). SPDP c: the bounds in force (-8.3/-9.1/-9.4 %) are 2.5 % ENDPOINT quantiles at d30/60/90, but health checks them as a
 barrier (any day's mark below the bound in force until its date) -> false alarm 6-9 %, not 2.5. A barrier bound must be the 2.5 % quantile of the running MIN to its date; it will be
 lower (looser), e.g. ~ -10..-12 % at 30 d. Unstated: (i) the replica drifted (vol 23.5 -> 25.7 %): use today's stored replica, both windows, and take the tighter (less negative) of the two
 so the check keeps its bite; (ii) the bound's job is a disaster check, so state its power vs zero edge and vs SR -1; (iii) never move a bound while live sits near it (SPDP rule): this item
 writes the proposal, the first session on/after 01-02 applies it (from the 60-d bound). Change my mind: if the running-min q025 is within 1 pp of the endpoint one, no change.
SPBR a/b (spbr_a/b.json): running-min q025 d30/60/90 -10.9/-13.1/-14.7 (2023H2, the tighter window) vs in force -8.3/-9.1/-9.4 (endpoint, older replica). Over 90 d the in-force staircase fires
 12-16 % on the replica itself (zero edge 43 %, SR -1 61 %); proposed 4.5-7.3 % (zero edge 22-26 %, SR -1 38-40 %). Live now -4.9 % (min -6.4 %): far from both; apply from 01-02 (c).
SPBR c/d: prereg spbr_prereg.json (general rule: a barrier-checked disaster bound = running-min q025). split 60/90-d -13.1/-14.7; main_bn (PWR replica reproduced) 01-28/02-27 steps -14.9/-17.6;
 the next steps (12-29 main_bn, 12-31 split) stay. In force, the clocks fire 9-16 % by 90 d on their own replicas. CLOSED FEATURE; apply on/after 01-02 (due.json).

## LT40Q LT40-WF prep (think-through 14:5x UTC 12-27, before any run)
No chat records (refill from backlog 1). The research session must run ONE registered WF of the top-40 capped ladder; this item makes that a single command.
 E2a (registry, e2_wf.json): top-20, NON-late `events` fills (k30 = ladtop_x/c/v), grid k 20/30/40 x hold 15/60/240 x slots 5/10, 5 % size, OOS SR 1.939, grid median 1.88.
 LT40 used the one-bar-LATE k30 fills for ranks 21-40 (lt40_fills); a WF that mixes late 21-40 with non-late 1-20 would bias the tier mix. Decision: ranks 21-40 get their own
 non-late builds at k 20/30/40 (same code path as E2a's top-20), so top40 = E2a's universe extended, nothing else changed; the late (-30) build stays a stress (it is what live can do).
 Cap: <= 5 new fills per minute in volume-rank order (LT40O), applied BEFORE the slot rule, in every config. Size .029 (SR is size-free; size moves cagr/mdd only).
 Unstated risk: (i) E2a's 18-config grid was picked on top-20 history: re-using it unchanged is the protection, not tuning; (ii) slots 10 with cap 5 -> up to 14 open
 at .029 = 41 % gross: E2d stress at the pick must be re-done (LE2 rule: worst observed loss x exposure the rule ALLOWS); (iii) data holes in k1m_top would silently drop 21-40 fills (b).
 Known answer: top20 mode with no cap and 5 % must give OOS 1.939 / median 1.88 exactly, without log_trial.
LT40Q a: is3_e2 has universe modes (UNIV: top20 = E2a, top40 = + e2t40_k<k> ranks 21-40, cap 5/min by rank after the band filter, size .029), `dry` = unregistered run.
 Known answer `is3_e2 dry top20`: OOS SR 1.939, grid median 1.88 = E2a exactly (asserted; 14 s, 0.22 GB); cap known-answer inline (rank order 1,2,3,5,7). Registry unchanged (2360 lines).
LT40Q b (lt40q_b.json): minute coverage of 85,200 universe coin-days 99.98 % (every year x tier >= 99.8 %); one hole 2026-10-28 (17 coin-days, archive day missing; named).
 Ranks 21-40 non-late builds k30/k20/k40 = 1,075/2,584/543 fills, ~330 s and 1.2 GB each; hand-checked OP 2023-01-12 exactly. `is3_e2 counts top40` (NO returns printed):
 cap 5/min drops 31 % of k30 fills (crash minutes), k30 h60 s5 keeps 1,273 (top-20 1,005), 37 % ranks 21-40. Also `is3_e2 robust` = E2b as code (top20 reproduces worst 2.00).

## LT40E E2d table for the LT40-WF's possible picks (think-through 15:1x UTC 12-27, before any run)
No chat records (refill from LT40Q c). The prereg's E2d clause = allowed n_max x .029 x W <= 25 %; W was only measured for k30 h60 s5 (LE2: -58 %). The WF may pick any of 18 configs.
 Allowed n_max = slots - 1 + cap 5 (9 / 14), independent of k and hold. W depends on the open set: hold 15 = fewer simultaneous fills (W from paths truncated at m 15); hold 240
 = paths end at m 61, so W at 240 is not measurable from them: a 4-h hold through a cascade can only be bounded by a per-fill tail (LE2 per-fill min -83 %) or by new paths.
 k20 = shallower bids, more fills per crash minute (cap binds more), maybe smaller per-fill loss; k40 = deeper, fewer, bigger rebound. Marks only: never print returns (LT40Q rule).
 Expected: s5 rows pass at W <= .95 (9 x .029 x W <= .25 -> W <= .958); s10 rows pass only at W <= .616: the s10 rows are the knife-edge ones. Change my mind: W > .616 at s10.
LT40E a (lt40e_a.json, marks only): known answer LE2 coin order h60 s5 W 57.7 % ok. Rank order (live): h15 s5 W 54.9 bound 14.3 %; h15 s10 44.2 / 17.9; h60 s5 54.5 / 14.2;
 h60 s10 61.4 / 24.9 % (passes the 25 % kill by .1 pp, on 2025-10-10 21:20 alone; real worst simultaneous loss 17.8 %). All on that minute. s10 = no headroom: the LE3 rule (a rise in
 exposure over live needs 1.5x headroom) applies -> if the WF picks s10, trade it at .25/(14 x W x 1.5) (h60: 1.94 %), written now, before any top-40 return exists.
DLA2 (dla2.json): weekend_revert mirror = friday_follow (failed FF1/FF2), Sunday fade W3 failed; range_retest = adverse selection (M5), not the ladder's mechanism. Both HOLD DEAD.
LT40E b (lt40e_b.json): 241-min paths for the WF's own non-late fills (k20/30/40: 5,347/2,097/997, 282 s, 1.35 GB). Seen open can exceed slots-1+cap by the exit minute -> n_max = max(both).
 All s5 rows pass at 2.9 % (11.9-18.8 %); s10 rows 15.4-29.2 %, three fail (k20 h60/h240 29.2: LAB 2026-06-02 single fill -72 % mark sets W, W n>=5 54 %; k30 h240 27.2). Every worst minute = 2025-10-10 21:20/21 except LAB.
 Non-late k30 h60 s5 (the live config) W 67.1 vs late 54.5: on 10-10 the on-time fills sat deeper into the crash. size_if_picked per row (LE3 1.5x for s10) 1.65-2.75 %.
LT40E c: E2d_table written into lt40wf_prereg.json; the research session reads its pick's row. No top-40 return computed anywhere in LT40Q/LT40E.
LT40R (lt40r.json): ONE registered WF ladder/bntop40_1m: pick 1.749 (+7.9 %/yr at 2.9 %, mdd -6.0 %), grid avg 2.60, median 2.25, 18/18 +, robust worst 2.45; DSR .84 < .9 -> gate FAIL. Same N: top-20 .97. Cause: refit selection (pick-avg gap .86 vs .25), not edge. Candidate shadow stays.
DSRL (dsrl.json): ladder@bn family +10 items (32 forms) -> 65 forms, DSR .967; all-in .948; bar at N ~729. Excluded list written in dsr_family.json.

## SELX WF selector gap (think-through 15:2x UTC 12-27, before any run)
No chat records (from LT40R: pick 1.75 vs grid avg 2.60). Every WF refits by max in-sample SR every 60 d; the gate uses min(pick, grid avg) for one clause but DSR on the pick only.
 If the selector is noise among good configs, pick - avg < 0 on average (selection costs return: chasing the hot config, mean reversion of config rank). The prior is that it does (a known
 'winner's curse' of WF refits). Unstated: re-runs of the same strategy/dataset are not independent (dedupe by strategy x dataset, newest); mixed-sign grids average to ~0 by construction (exclude);
 grids with 1 config have gap 0. This is descriptive evidence about our tooling, no decision for any strategy in this session (HARD RULE 5). Change my mind: median gap >= 0 -> no case.
SELX (selx.json): good grids 9/9 pick < grid avg (median -.16); ladder40 -.86 largest. Reading for a retro: DSR on the traded rule's record (ladder@bn trades frozen k30h60s5). No gate change.
DLA3 (dla3.json): tsize_capit and mousetrap HOLD DEAD (literal rule on his venue t 1.6; mirror = flow; mousetrap = generic dip bounce, placebo-equal).
DLA4 (dla4.json): profile levels + spike_high_short HOLD DEAD (placebo-equal; simple mean ~0 + funding).
DLA5 (dla5.json): unit-price bias + US-session momentum HOLD DEAD (3 forms each reversed held-out).

## S2HC small:main_bn deployed share at >= 30 live days (think-through 10:5x UTC 12-28, before any run)
No chat records (backlog 15). S2H c 12-01: small:main_bn deployed .52 (4 d) < replica 2025-26 p10 .57. Live days since SMXB 11-28 now ~30. Question: is the $200 twin's
 deployed share (twin gross/eq over sibling gross/eq) inside the replica band? Unstated: (i) the replica used MIN_NOTIONAL while live uses step x price (BNY effective_min),
 and live rounds targets >= half min UP (SMXB): both move share in opposite directions; (ii) main_scale changes and the 12-02 ladder sleeve change sibling gross, not only twin;
 (iii) days with sibling gross ~0 blow up the ratio (dropped). Change my mind: live median inside [p10,p90] -> no fault, close; below p10 for >50 % of days -> form b.

## T3P funding spread as a signal: one prereg or close (think-through 11:2x UTC 12-28, before any run)
No chat records (refill, CLAUDE.md track 3 "one pre-registered test each, then decide"). T3S explore IC +.021 at 7 d (t 1.43, 553 d); its 2025-04+ sample was never opened for the IC.
 Unstated: (i) a standalone signal must clear t 2 on UNSEEN days; (ii) the only cheap use is a filter on the book that already trades (HL main longs: hi spread +16.5 vs lo +0.8 bp/unit/day,
 t 1.58, measured on the OLD blend); the shipped HL main is blend_nested, so the split must be re-done on it in explore before a confirm is spent.
T3P a: t 2 at IC .021 needs ~1,082 unseen days (3 y); by 2027-06-30 214 d -> expected t .89, MDE .063 (3x the effect). Standalone signal: no route to a verdict in 6 months.
T3P c (is3_t3p.py, t3p_explore/confirm.json): shipped HL main longs, hi minus lo HL-BN spread: explore +16.9 bp/unit/day t 2.11 -> confirm once +14.3 t 1.81 < 2.0 FAIL by the bar
 (same sign and size; long_lo 13 % of gross). Closed OPEN for focus per prereg; T3 standalone no power. Track 3 = T6C only.
S2HC (is3_s2hc.py, s2hc_b.json): live small:main_bn deployed .55 (31 d) = replica with step x price minimum (.55 last 60 d; band .42/.66/1.09). The S2H p10 .57 was MIN_NOTIONAL. LVB 26 d corr .89,
 cost .155 vs .223. CLOSED FEATURE -> SMEF (research small_minima).
SMEF (kripto/research.py effective_minima; is3_smef.py smef_b.json): robust $200 numbers on bnall old -> new: flow@bn min .61 -> .52 (deployed .23 -> .20), blend_nested@bn .79 -> .87 (.35 -> .28);
 round-up .72 -> .74 / .65 -> .50. Noise-sized; deployed falls toward live. is3_s2h quotes the corrected band (live .55 inside). CLOSED FEATURE.

## HLLF HL ladder forward count (think-through 11:1x UTC 12-28, before any run)
No chat records (refill, track 1 #2). HLL3 prereg: forward from 12-23, verdict >= 10 flush days & 30 fills (~2027-03); HLLB build trigger = 5 forward flush days positive.
 Rate so far: top-20 6 flush days in ~39 data days -> ~1/6.5 d, so 5 forward days ~ 32 d after 12-23 (~01-24) unless December is busier. Unstated: a quiet tape gives
 0 fills, which must be told from a dead feed (c); a single cascade day can carry 5 coins but counts as 1 day. Change my mind: >= 3 forward flush days already -> earlier build.
HLLF (hll3_fwd.json): forward top-20 1 flush day (12-27, 4 fills, +124 bp mean, 4/4 +); trigger 5 days -> ~01-23 at 7 days/45 d. Feed: 75 reconnects, 12.5 min down, 7198/7200 minutes. CLOSED OPEN.

## PLDH ladder in main@pair's HL account (think-through 11:1x UTC 12-28, before any run; rule in research/studies/pldh.py docstring)
No chat records (refill, backlog track 1 #2 "pre-register PLD-H"). PLD failed only c3: BN account long alts + ladder in the same cascade. HL account = short alts: on 10-10 the shorts
 gain in the very minutes the ladder marks down. Unstated: (i) no HL ladder history -> BN top-20 fills on HL-listed coins as proxy (HLL3: same flushes); (ii) the HL short legs'
 adverse extreme is the DAILY HIGH, which on 10-10 came before the crash, so c3 at daily extremes is pessimistic for the hedge; (iii) HL $10 min: a $500 HL account holds .027 x 500 = $13.5 OK.
 Change my mind: c3 fails even here -> the ladder's tail is too big for any pair account at LFL sizes.
PLDH (pldh.py, pldh.json): c1 FAIL (confirm +1.5 pp < 2), c2 pass, c3 PASS wide (10-10 HL shorts -3.4 % at highs + ladder -9.3 % -> eq .87, buffer 7.5). Proxy ladder on HL-listed coins: 9.1 %/yr explore,
 3.1 % confirm: 82 % of the BN ladder's 2025-26 net is BN-only coins (LIGHT 27 %). Live overlap: HL events +123 vs BN-proxy +51 bp on the same flushes. CLOSED OPEN; rerun on real HL history after HLL3.

## LCON ladder@bn edge concentration (think-through 11:1x UTC 12-28, before any run)
No chat records (from PLDH). Fact found: in 2025-26 the live-rule ladder's net is 82 % BN-only coins, LIGHT alone 27 %. Mechanism guess: new, thin listings with leveraged longs give the deepest
 forced selling and the biggest snap-backs (the ladder's best case), but also the -2,400 bp JCT tails. If the edge lives in a handful of young coins, the ladder's SR 2.2 is a few events, the
 HL ladder (older, HL-listed coins) should expect far less, and ladder40 adds more of the same. Unstated: (i) young = BN-only mostly, so age and venue must be split (b); (ii) leave-top-k-out
 on the coin that is known AFTER the fact is a fragility measure, not a rule; (iii) nothing here changes the live rule (it already trades whatever ranks top-20). Change my mind: ex-top-3
 coins SR > 1.5 every year -> concentration is noise, no implication.
LCON (is3_lcon.py, lcon.json): ex-top-3-coin SR explore/confirm 2.05/2.72 (ex-top5 1.88/2.42); 2025 alone concentrated (LIGHT 56 %, ex-top3 1.30). Old coins >365 d +60/+82 bp/fill t 3.1/3.9 both samples
 (HL-listed the same, t 4); 90-365 d BN-only = 2025-26 windfall (+478 bp, worst -3,491). Correction: PLDH's "20 vs 3 bp" was account units; size-weighted +388 vs +63 bp. CLOSED OPEN.

## LAGE ladder size by listing age at the same E2d bound (think-through 11:1x UTC 12-28, before any run)
No chat records (from LCON). The binding limit is E2d: 9 allowed open x W (-55.8 %, 10-10-2025) x size x 1.5 <= 25 %. A rule that sizes old coins up and young down keeps the bound only if
 the worst case for EVERY mix the rule allows stays inside: 9 old fills x s_old x W_old <= .25/1.5. So a gain needs W_old well below .558. On 10-10 everything crashed together, so
 my prior is W_old ~ W_all -> no room. Unstated: young coins carry the 2025-26 return, so sizing them down costs return even if the bound allowed. Change my mind: W_old <= .48 (x1.15 room).
LAGE a (lage_a.json): W old -49.4 % (10-10, the cascade was in old coins) vs young -21.6 %; old-up room 1.13x < 1.15 -> no gain. Young-up fits the bound but no unseen sample (LCON) and no forward power. LFL stays. CLOSED OPEN.

## FEED fee discounts (think-through 11:1x UTC 12-28): certain savings if they matter; read the venues' pages, size them on live fees.
FEED a-c (feed.json): HL referral 4 % (first $25M), HYPE staking 5 % at >10 HYPE; Binance BNB % unverified (pages empty). Live fees/yr: main $8, main_bn $19, main@pair $9, split $21 per $1,000:
 discounts < $2/yr. CLOSED DEAD. Side fact: fees are .8-1.9 %/yr of equity per main book = the ceiling on any maker saving.

## LCON40 ladder40 edge by coin and age (think-through 11:2x UTC 12-28, before any run)
No chat records (from LCON). LT40R: top-40 grid avg 2.60 vs top-20 2.19, DSR .84 fail. Ranks 21-40 are smaller, often younger BN-only coins: if LCON's windfall lives there, the top-40 gain is
 the same 2025-26 young-coin luck, and LT40S's forward disaster check should expect fat single-fill tails. Unstated: ranks 21-40 come from the one-bar-late fills (what live can do);
 cap 5/min by rank means 21-40 fill only when 1-20 leave room. Change my mind: ranks 21-40 old coins earn >= top-20 old coins per fill in both samples -> breadth, not windfall.
LCON40 (is3_lcon40.py, lcon40.json): top-40 cap-5 SR 2.37/3.09 vs top-20 2.89/2.23; ex-top-3 coins 2.00/3.23. Ranks 21-40 OLD coins +64/+145 bp/fill (t 2.1/3.3) >= top-20 old +57/+75:
 breadth, not windfall. LT40S live 25/28 fills old coins. CLOSED OPEN (supports the forward LT40S; gate unchanged).

## LTP2 ladder take-profit at ~2x size (think-through 10:5x UTC 01-01, before any run)
No chat records (refill from LADV F4: tp .5 worst minute -4.1 vs -9.0 %, ann 5.1/5.4 vs 7.5/11.7). Idea: a resting ask halves the observed worst minute, so orders could be ~2x at the same bound.
Unstated / where it breaks: (i) a take-profit exits only IN PROFIT, so it cannot help a fill that never bounces; the E2d worst case (n allowed open x W fresh-fill loss) is reachable
 under both rules -> the ALLOWED bound is unchanged by construction; (ii) LADV F4 kept slots at the 60-min timer, so slots freed by the ask were never refilled: the -4.1 % is
 optimistic; with refill, more fills enter the same cascade lower down; (iii) at 2x the single-fill clause (-82.5 % x s) must also hold.
Change my mind: the refill-honest observed worst under tp .5 stays <= half the base AND an argument that the allowed worst case is not reachable (none expected).
LTP2 a (is3_ltp2.py, ltp2_a.json): base worst open minute -2.73 units (10-10-2025); tp .5 LADV timer slots -1.25 but slots freed at the ask (live rule) -4.54 (8 open, refilled lower in the cascade);
 tp 1.0 = base. Max size multiplier E2d .99, observed 1.11, single fill 2.94 -> no x1.5. LADV F4 "-4.1 %" was a slot-model artifact. b, c skipped. CLOSED DEAD (for sizing; tp .5 returns were already below base).

## LTPR ladder_target@bn expectation with honest slot refill (think-through 10:5x UTC 01-01, before any run)
No chat records (from LTP2). LADV F4 held slots to the 60-min timer; live ladder_target@bn frees them at the ask, so it takes MORE fills (1333 vs 1298 in 2021-26), the extra ones
 later in the same cascades (deeper entries, often the best fills, but also the 10-10 tail). Expectation for the book and its stop (-142 bp mean at 40 trades) were set on the wrong model.
Unstated: (i) the extra fills come only in cascades (slots full), so they are correlated with the worst minute; (ii) per-fill net of a tp fill is capped at .5 x depth - 4 bp, the timer ones carry the tail.
Change my mind: refill ann within +-10 % of F4's 5.1/5.4 -> expectation unchanged, record it; stop's false rate > 5 % -> rewrite as disaster-only.
LTPR (is3_ltpr.py, ltpr_a.json): live slot rule -> ladder_target 5.6/4.2 %/yr SR 2.69/1.28 (LADV F4 said 5.1/5.4, 2.53/2.57), base 7.5/11.7. 2025 +1.6 %: the 35 extra cascade fills. Stop -142@40: false .07 % boot,
 1/33 chrono blocks (10-10). Live 2 trades in 3 d = expected. strategies.json note corrected. CLOSED OPEN.

## DLA6 dead-list audit: PL1 pump tail + InSilico T3 spring strength (10:5x UTC 01-01, before any run)
PL1: 4 filter forms on xsmom@bn longs, all helped only in 2022 (per-year fail); diagnosis "pumped thin longs are where momentum earns". Untried: intraday stop. xsmom@bn is no longer a book
 of its own (main_bn = flow + blend_nested; lead books = engine3), and the focus reset stops new trend/momentum variants -> no route; HOLD unless a live squeeze disaster fires (SQF ledger covers it).
T3: tested the spring (3-min retrace share) as a predictor of a MARKET fade after the climax close: flat, strong spring = bounce used up, all below taker cost. T1's ladder works on the FILL
 (resting bid at the extreme, maker), not on the spring, so no contradiction. Unstated: on the ladder's own fills the spring might still tell how much of the hour's bounce is left;
 one explore-only check (2021-24, e2_paths): return from min 3 to 61 by spring tercile. Change my mind: monotone and > 50 bp between terciles in explore -> REOPEN as an exit form (T4 family).
DLA6 (dla6_a/b.json): PL1 HOLD DEAD (no run: focus). T3 on ladder fills (explore 958): rest after min 3 by spring tercile +118/+5/+27 bp -> "used up" shape holds, no exit/add form. CLOSED DEAD (audit holds).

## CFW conquer first-days parity (think-through 11:0x UTC 01-01, before the run)
Precheck of due conquer_first_week (01-05). After the 12-30 .86 fault the live panel = bnall + fapi day: is the trader's target the research target, and does the book hold it?
CFW (is3_cfw.py, is3_cfw_v1.py, cfw_a/a2.json): fapi fetch = refreshed bnall exactly (corr 1.000). Held book vs stored target .907 looked like a fault: cause = scripts.one_refit replaced
 config/one_beta.json at 03:05 01-01 (kripto-data ExecStartPost) and the 03:03 step rewrote the targets row for the same 12-31 bar with the Jan fit; the 00:16 trades used the Dec fit (rebuilt: held corr .967).
 Residual = lots: BTC step .001 ~ $49 < $50 min -> conquer@bn never holds its $60 BTC. Fix: one_refit archives each fit in state/one_beta/<asof>.json (+ test). CLOSED FEATURE.
 Lesson: a targets row is the LAST computation of its bar, not what traded; a monthly refit inside the bar's steps makes them differ. Replays read fills + the archived fit.
DLA7 (dla7.json): funding_contra HOLD (4 forms, carry not price); fspread continuous HOLD (turnover); live fspread_hold fees 5.7 % of its funding -> no maker test. CLOSED DEAD.

## LSQ ladder strict quoting (think-through 11:1x UTC 01-01, before any run; rule in is3_lsq.py docstring, committed)
No chat records (from LTP2/LFL). E2d pays for 9 open, the book holds 1-2. Quoting only the top (m - open) non-held ranks makes m a hard cap -> size 9/m. Unstated: (i) the quoted
 top ranks are the most liquid, older coins (LCON: +60-80 bp/fill, below the young windfall), so per-fill net falls; (ii) in a cascade the strict rule stops at m while the live one
 keeps buying lower (LTPR: those refills hurt in 2025), so the tail could even improve; (iii) empty-book minutes quote only m coins, losing most rank 6-20 fills. Change my mind: any m passes.
LSQ (is3_lsq.py, lsq_a/lsq_d.json): top-(m-open) quoting m3-6 0.4-4.6 / -0.1-2.3 %/yr vs base 7.5/11.7 (per fill 7-88 vs 116 bp); lowest-rank quoting m5/6 4.3-4.9 / 4.6-8.6, worst -11.5/-9.6 vs -9.0 %.
 Breadth beats size under the same bound in both orderings. CLOSED OPEN (two formulations, reason known). Live rule unchanged.

## LOT conquer lot/min loss (think-through 11:1x UTC 01-01, before the run): CFW found BTC never opens in conquer@bn; question = how much gross and return the lots cost at $1,000. Change my mind: SR loss > .1.
LOT (is3_lot.py, lot_ab.json): 12-31 lost gross 9.3 / 9.6 % (BTC); 365 d mean 4.1 / 8.7 % (p90 6.7 / 14.4); SR 1.84->1.83, 1.95->2.00, ann 142.7->139.8, 72.1->72.7. Noise on return; no rule change. CLOSED FEATURE.
HLLF2 (hll3_fwd2.json): forward 6 fills / 2 flush days (12-27 4/4 +; 12-29 HYPE -294, LIT -474), mean -45 median +91; trigger 2/5 not met; feed 5760/5760 min. CLOSED OPEN.

## FSCM2 fspread month-end 2026-12 (mechanical, 11:1x UTC 01-01, no chat records; pair panel ended 12-31 already, run 3 d before its due)
FSCM2 (fscp_ab.json, fscm_b.json): ratio Dec 11.36 (Jul-Nov 2.90/2.30/2.02/1.74/2.57), streak 0, 6-m net +9.4 %; live 50 d funding 8.39 vs bt 8.17 % of book, +8.6 % live; INIT@hl = $150 of ~$160
 Dec funding (one coin's HL funding spike). CLOSED OPEN; next month-end 01-31. Note: Aug-Oct ratios 2.02/1.74 were near the 2.0 line; December is one event.
LCB (lcb.json): combo-book ladder sleeves = source ladder fills (BTW 12-31, AT 01-01), sizes 1x/2x/LFL as configured. CLOSED FEATURE.
DLA8 (dla8.json): T8R HOLD (vol targeting absorbs regimes; engine3 history spent), LV3 HOLD (right tail pays the lowvol short back). CLOSED DEAD.
