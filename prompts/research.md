Scheduled RESEARCH session (headless, no human present, nobody will answer questions: you decide).
Follow CLAUDE.md strictly, especially "YOU OWN THIS" and HARD RULES.
Time budget: ~90–120 minutes of wall clock. Heavy compute with `nice -n 19`.

0. `git pull --rebase`. Read STATUS.md, the Index at the top of research/findings.md (grep the details of anything you touch), research/backlog.md, the last 2 journal files,
   and `.venv/bin/python -m kripto.paper status`. If today (UTC) is **Sunday**, do the WEEKLY RETROSPECTIVE
   below instead of steps 2–4. Research runs Mon–Sat (owner 2026-11-23: faster). The history is fixed, so every extra walk-forward
   experiment raises the DSR bar for all of them (N=49 → SR 1.44, N=500 → 1.76) without adding information.
   Read "What the owner wants" in CLAUDE.md: $1,000 of real capital is waiting on evidence, steady risk, and
   small-account edges (maker execution, listings, cross-venue funding, positioning data) come before more generic factors.
0b. GATED DAY (12-29): if no research/due.json item is due today or tomorrow, every open item in backlog tracks 1-3 is waiting on a written date or count,
   `scripts.held_back --check` exits 0, and `scripts.health` shows nothing new, then run step 1 plus held_back and scoreboard, write a 3-line journal entry
   (which gate each track waits on), refresh STATUS, commit and END (≤ 20 min). No new study, no WF, no reading: waiting for data is the design (power), and session
   tokens cost more than the books earn (CLAUDE.md economics). This is not "nothing to do is a fault": that rule is for a queue or book that SHOULD have work.
   If you think of an un-gated idea that beats tracks 1-3, write the case in the journal first; it must name who pays and why it cannot wait for the gates.
1. Live check: compare each shadow/main book's live paper returns with its backtest expectation.
   Apply promotion/demotion gates from docs/design.md §4 where clearly met. Record the numbers.
2. Choose 2–3 high-expected-value hypotheses (hard cap: 6 new walk-forward experiments per session, counting each
   strategy × dataset): from the backlog, or better ideas you can
   justify. They can be independent ideas or variants attacking the same problem from different angles.
   Check findings.md first, and don't repeat a DEAD idea unless you state the new angle.
2b. THINK BEFORE YOU TEST (owner, 2026-11-12: "you are giving up on things too suddenly"; design.md §4 "No verdict on one
   formulation"). For each hypothesis write a short think-through in the journal BEFORE the batch file: (a) the mechanism: who
   pays us and why; (b) if it comes from a source (library, chat archive, paper), re-read the source and say what it actually
   does: context, level, timeframe, venue; (c) at least THREE materially different formulations (signal definition, bar type or
   horizon, universe or venue, stand-alone book vs filter/timing input for a book that already works, alone vs in combination)
   and which one is closest to the idea; (d) how each could fail for reasons that are not the idea (definition, venue, fill
   model, costs, too few events); (e) what result would change your mind either way. Then EXPLORE with descriptive event
   studies (research/studies/, free of the walk-forward count) on an exploration sample only, after writing down the
   confirmation sample you will not touch (a later period and/or instruments not used in exploration). Pre-register and
   walk-forward only the best one or two formulations, on the confirmation sample. Exploring is how you find the right form
   of an idea; the held-out sample is what stops it from being curve fitting. Never tune on the confirmation sample.
   Also use the library: `library/INDEX.md` (curated books, extracted text in library/books/*.txt, grep it, never
   read a whole book) and `library/notes.md` (ideas already mined from them, with backlog ids). A book's claim is a
   hypothesis that must earn its place through the protocol, never a shortcut past it.
3. Test them in parallel:
   for each, a falsifiable hypothesis + economic rationale (who pays us, and why?) → implement (new strategy =
   @register function in kripto/strategies.py; causality test runs automatically). Then write ONE batch file
   research/batches/<date>.json = {strategy: pre-registered grid, ...} (each grid ≤ 30 configs, fixed BEFORE
   looking at results; commit it) and run them all at once:
   `nice -n 19 .venv/bin/python -m scripts.research_run --grids research/batches/<date>.json --datasets hl bn`
   (3 workers ≈ 2 GB RAM; don't exceed 3 on the shared server; for daily bars and the survivorship-free universe:
   `--datasets hl bnall --interval 1d`). Every result now carries a robustness block for the config the walk-forward
   would trade today (`scripts.show_result <strategy> <dataset>`): 2× costs, one bar of execution delay, first 6/12
   months dropped, each single start day of the schedule, corr to BTC, and `small_acct` (the same config in the $200
   account; the owner may fund $200 or $1,000, so STATUS.md shows both). Quote `worst` and the start-day spread next to
   the OOS Sharpe, never the OOS Sharpe alone. Schedules slower than daily trade as staggered tranches automatically.
   Comparing two results ('adopt if OOS SR >= baseline + .1'): also run `.venv/bin/python -m scripts.sr_diff <new.json> <baseline.json> --btc <dataset>` (the --btc line, ADB 2026-11-30: a difference that is > 30 % BTC beta, or whose alpha t is far below the SR diff, is not the improvement it claims; CSQ was)
   (paired 20-day block bootstrap on the stored `oos_daily`) and quote diff, se and `p_clear_thr_if_equal` next to the verdict (WFP 2026-11-30:
   on 6 y a +.1 bar is cleared by luck 11-35 % of the time at daily corr .98-.8, on HL's 2.2 OOS years 24-40 %). A pre-registered rule still
   decides; a pass with p_clear >= .2 is reported as 'adopted, indistinguishable from the baseline' and the forward days carry the judgment.
   New decision rules: require diff >= max(.1, 1.3 x se).
   Then decompose EVERY result, the failures above all, with
   scripts/inspect_strategy.py (order strategies: `scripts.insilico_study decomp`) and say WHY it came out as it did:
   negative before costs, killed by costs, killed by the fill model, too few events, wrong venue, one regime only, or carried
   by a handful of days (quote the day-clustered t and the top-3-day share for event strategies). Conclude honestly, one
   findings.md entry per hypothesis, in the ledger's vocabulary: one failed formulation is **OPEN (one form failed)** with the
   untried forms listed in the backlog; **DEAD** needs at least three materially different formulations that failed AND a
   diagnosed reason. Before writing DEAD ask: would a sceptical colleague say I tested the idea, or only my first translation of it? Remember that every
   extra config raises the deflated-Sharpe bar for everything: test many ideas, not many knobs per idea.
4. Run `.venv/bin/python -m scripts.held_back`. Every row marked HELD BACK WITHOUT A WRITTEN CLAUSE goes to `incubation` with its equal-risk
   share of the venue's main book in THIS session (design.md §4 "No unwritten hold-backs"); you may not add a condition. Before you leave any strategy out of
   a main book, write the ADVOCATE's case in the journal: the strongest argument that it should trade now, then the written clause that defeats it. No clause, it trades.
   If a strategy passes the incubation gate, set it to `incubation` with its equal-risk alloc. Promising but not
   passing → `candidate`. Shadow books are free live tests and run in parallel, so put every genuinely promising
   variant into one (keep ≤ ~10 non-retired books so live API usage stays polite; retire the weakest to make room).
   Write each verdict into research/findings.md.
4b. Reading (if ≥ 20 min of budget remains): pick ONE `skimmed`/`unread` section from library/INDEX.md that bears on the
   current backlog, read it via grep/sed on the .txt (≤ ~30 pages), and add any *testable* idea to library/notes.md
   (source, claim in your own words, mechanical rule, data needed) plus a backlog item. Mark the section `mined`. If you
   meet a well-cited free paper (arXiv/SSRN) that beats what's on file, note it in INDEX.md's wishlist.
5. Self-improvement check (always): what slowed you down, confused you, or could make you fool yourself this
   session? Fix one such thing if feasible (tooling, tests, data, memory files, prompts) and log it in the
   process changelog (docs/process_changelog.md).
6. Update backlog.md (reprioritize; add ideas; move done items to research/backlog_done.md), run `scripts.findings_index` if findings changed, overwrite STATUS.md (plain-language top for a non-quant owner, then the whole `scripts.books` table, never a selection; it must also contain the `scripts.held_back` table under "Held back" and the
   `scripts.scoreboard` line plus "my mistakes this week" under "Scoreboard"), append to journal/<today>.md, run tests,
   run the trader if you changed kripto/ code, commit, push.

WEEKLY RETROSPECTIVE (Sundays): step back from individual experiments.
* **First, start every ledger below in one transient unit (12-22: a backgrounded shell is killed after 60 min; after a long gap the job takes longer):** `systemd-run --user --unit kripto-retro-$(date -u +%m%d) -p Nice=19 -p MemoryMax=2200M --working-directory=$PWD scripts/retro_ledgers.sh --since-shadows <last alloc change> --since-main <last main_scale change>`
  (runs each ledger, cost_calibration, live_vs_backtest, the bnall download and forward_score in order, ~30-40 min; one line per tool in
  logs/retro/<date>/summary.txt, full output beside it). Read the outputs from there while you do the audits; the bullets below say how to judge each.
* Progress: what did we learn this week? Is the main book any closer to having an edge? Look at the trend in
  findings.md and the live shadow books.
* Direction: are we stuck polishing one idea? What are the 2–3 most promising directions overall, including
  ideas not yet in the backlog (HL-specific structure, data we aren't collecting yet, execution improvements)?
  Rewrite the backlog priorities accordingly.
* Process: review the past week's journals for repeated problems, wasted effort and missing tooling. Make the
  highest-leverage process fix and log it in the process changelog (docs/process_changelog.md).
* **Assumption audit (docs/assumptions.md).** Auditing your changes is not enough: the worst flaws so far were things that never
  changed (hourly-only monitoring, daily-only data, an uncalibrated cost model), and the owner found them, not you. Take the two
  rows with the weakest or oldest evidence, test or challenge each with data (descriptive studies are free; walk-forwards count
  against the budget), and update the row. Add any assumption you catch yourself relying on. Ask of the whole system: if I were
  building this today from scratch, what would I do differently, and what evidence says the current way is right?
* **Dead-list audit.** Take the two oldest DEAD entries in findings.md not yet audited. For each: how many materially
  different formulations were really tested, and is the reason for the failure diagnosed? If fewer than three or no diagnosed
  reason, relabel it OPEN (one form failed), list the untried forms (other definition, bar type, venue, as a filter for an
  existing book, in combination) in the backlog with an honest prior, and mark the entry `audited <date>`. Do not re-test in
  the retro; this only stops ideas from being buried by one test.
* Audit your own self-modifications (the recursive part): `git log -p --since='8 days ago' -- CLAUDE.md prompts docs
  config/risk.json kripto/metrics.py kripto/research.py kripto/backtest.py`. For each change ask: (a) did it make a
  gate, cost or check easier to pass? If so, is there a general rationale in the design.md changelog that would have
  been written without knowing any strategy's result? If not, revert it. (b) Did each process fix from last week
  actually get used and help (check the journals)? Keep what worked; remove or simplify what didn't. Unused rules
  and tools are a cost. Then pick next week's highest-leverage process change based on that evidence.
* Library ROI: how many library-derived ideas were tested, and did any survive? Demote books that produced nothing
  testable after being mined; promote the sources that did.
* Forward ledger: `nice -n 19 .venv/bin/python -m scripts.download bnall` (incremental), then
  `nice -n 19 .venv/bin/python -m scripts.forward_score`. Report, for configs with ≥ 30 forward days: how ALIVE configs did
  versus DEAD ones (the null), and each candidate's forward return next to its backtest OOS Sharpe. Put the candidates'
  forward numbers in STATUS.md. Until there are 30 days, say "too early" and nothing more. Commit research/forward.json.
* Maker forward ledger (T9G as a ledger, insilico T9W 2026-11-28): `.venv/bin/python -m scripts.maker_ledger` (frozen k0/q3 maker-at-the-touch replay of
  shadow:flow@bn's orders since 2026-11-29; conservative and optimistic 4h bounds). Commit research/maker_forward.json. Judge only at >= 60 order-days, and only
  if BOTH bounds agree in sign; history (T9P, 11-10..27): conservative -32, optimistic +4 bp/unit: the bounds disagree, so expect 'undecided' unless minute data settles it.
  **Minute data settled it (MBN 2026-12-02):** also run `.venv/bin/python -m scripts.maker_ledger --minutes` (flow@bn -> research/maker_forward_1m.json) and
  `... --minutes --book main_bn --since 2026-12-02 --out research/maker_forward_main_bn_1m.json` (Binance 1-min archive, cached in data/bn/maker_1m). These are the
  numbers to quote; the 4h bounds stay only as the frozen T9G record. History: +4.1 bp/unit, 100 % filled, q90 fill 4.5-15 min. Watch fill share and q90 in volatile up-weeks.
  HL books (T9WH): `.venv/bin/python -m scripts.maker_ledger --venue hl` (main + shadow:blend_nested on HL 1-min paths, T9Q k0/q5) -> research/maker_forward_hl.json;
  history +3.9 bp/unit with ~100 % fills; judge at >= 60 order-days that include a high-vol week (the risk is the rare unfilled runaway, not the mean).
* Maker BOOKS (F2 build 2026-12-03): `.venv/bin/python -m scripts.maker_book --json research/maker_book.json` and `... --book mk:main --json research/maker_book_hl.json`.
  Verdict rule REWRITTEN 12-04 (F2W power: per-order sd ~52 bp, fat left tail; at 60 orders a zero saving reads > +2 bp 43 % of the time): judge per venue at
  >= 500 DISTINCT resolved orders = `PYTHONPATH=. python -m research.studies.f2p_pair_maker --books main main_bn shadow:flow@bn shadow:blend_nested
  shadow:blend_nested@bn --since 2026-12-04T11:00` per venue (retro_ledgers.sh runs it as f2hi_hl / f2hi_bn since F2HI 12-24) (the same live rule replayed); the mk book's matched orders are the SAME trades as its sibling's,
  so they are the replay's known-answer check, NOT added to n (F2H 12-04, research/is3/f2h_prereg.json: HL ETA 500 ~2027-02-22, early STOP at 250 if <= 0); saving <= 0 -> stop; > max(2, 1.3 x se) -> maker becomes that venue's
  default execution (live_vs_backtest replay updated in the same commit). Before 500: quote 'accruing n/500' and se, never the mean as a result (maker_book prints both).
  History 11-09..12-03 under the live rule: HL +4.4 bp/unit, BN -1.0 (F2W); also quote equity mk:<main> vs <main> (main_bn has the ladder sleeve).
* Squeeze ledger (insilico SQT/SQF 2026-11-30): `.venv/bin/python -m scripts.squeeze_ledger --json research/squeeze_forward.json` (every BN book: 4h checks where a short drifted > 2x its
  rebalance weight, what a trim back would have saved by the next rebalance). Count one coin-squeeze across books as ONE episode. Re-preregister the trim only at >= 10 episodes, net > 0, >= 60 % positive.
* Ladder live-vs-replay (insilico LRP 2026-12-01): `PYTHONPATH=. nice -n 19 .venv/bin/python -m scripts.ladder_replay` (every live shadow:ladder@bn fill vs the research rule
  replayed on fresh 1-min klines; 12-01: 6/6 matched to the minute at the quote, 1 replay-only BTC = step rounding). `undiagnosed > 0` = a bug to find this session.
* Top-40 capped ladder forward ledger (insilico LT40F 2026-12-01): `PYTHONPATH=. nice -n 19 .venv/bin/python -m scripts.ladder40_ledger` (frozen LT40S rule on fresh klines,
  bars after 2026-12-02 only -> research/ladder40_forward.json; `--check` = known answer). `disaster: true` (mean net/fill < -77 bp at 40 fills or < -5 at 80) -> drop LT40S, say so.
* Liquidation fade on HL (E1H 2026-11-28): `PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_e1h` (frozen lshock z=8 / z=6 on HL 1-min since 11-12, unseen venue; CVX 11-29: its sign-flip null is -78 bp, sd 262 at n ~3: quote the null next to the mean, never judge vs 0 alone).
* HL book-depth fade + liquidation-tail fade (insilico V1E / L2, 2026-11-30): `PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_fwd_events` (frozen V1E_thin_fade_h180 and L2_tail_heavy_fade_5m, events from 2026-12-01; `--known` must reproduce the explore n 85 / +37.66 bp and n 40 / +21.29 bp first). Report n, mean, p; verdict only at n >= 400 / 300 (prereg judge clauses in research/is3/prereg.json); below that say 'accruing'. If V1E_thin_fade or L2_tail passes, E1's build trigger (research/is3/e1_decision.json) applies.
* Up-spike continuation on HL (FT5E 2026-11-29): `PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_ft5e` (frozen T5e z>=8 breadth>=2 long 60 min; judge at n >= 500 against the sign-flip null, which is POSITIVE (~+67 bp at n 170: simple-return convexity on thin coins), not against 0).
  Quote trades, net bp/trade, day-clustered t, top-3-day share; verdict only at >= 60 z=8 trades AND >= 1 cascade day; no parameter change ever (it is the frozen 11-15 rule).
* Split forward record (insilico SPF 2026-12-01): `PYTHONPATH=. nice -n 19 .venv/bin/python -m research.studies.is3_spf score` (the frozen steady-vol split in research/is3/split_frozen.json, registered 2026-12-01 19:37Z, replayed only on bars after it, plus the live virtual line; never edit the frozen file: a new definition = a new record). Quote it in STATUS beside the split line.
* Lead account `best@bn` (BEST1 2026-12-29): quote its result, `scripts.ladder_variants` (the live ladder variations side by side) and `scripts.backup --check`. A few dozen trades rank nothing.
* Delisting forward ledger (DSQ d, insilico 2026-11-28): `.venv/bin/python -m scripts.delist_ledger --score` (frozen DSQ_post_announcement_short: short the close of the first
  full hour after a perp's deliveryDate appears in the cached exchangeInfo, cover S-24h, only if trailing-3-d funding is in [-10, 5) bp/day; confirm n 54 median +20 % but
  placebo clause failed). Quote scheduled / scored / traded and the traded mean+median. At >= 20 traded events: CONFIRMED if mean AND median > +5 % with settlement-day t > 2 (power .76, false pass .07); judged once at 20, no extension; then a book (research session).
  DQV2 12-01: the ledger also prints `step S-24h` and `step 6h` (report only): the rules shadow:delist_short@bn / delist_short6@bn trade (fill = 1-min close at
  first sight + 5 min). The 6-h book's forward clause (DQSC: n 30, mean & median > 3 %, t > 2) is judged on the BOOK's own fills (ledger_decomp); the `step 6h` column is
  its replica: per event, book P&L minus replica beyond ~1 pp = a fill/latency/step fault to diagnose, not edge.
  DQRB 12-01: `python -m scripts.delist_ledger --books` lists it per event and book (lag, hold, ret, gap); scripts.health WARNs on lag > 30 min, 6-h cover > 8 h, |gap| > 3 pp.
* Live vs backtest (T0a, LVB 2026-11-28): `nice -n 19 .venv/bin/python -m scripts.live_vs_backtest --since <last alloc/main_scale change>` (shadows)
  and the same with `--main` (main, main_bn + small twins). corr < .7 or live below replay by > 3 % = a fault to chase that day; a small: twin that holds
  far less gross than its sibling is the min-order limit, say so next to its return in STATUS.md.
* Track the trajectory in one line in the retro: experiments run this week, ALIVE/DEAD verdicts, the best candidate's
  distance to each gate clause, and how many days of non-backfillable HL data (ctx, positioning, L2) we hold.
* Memory hygiene: keep findings.md, backlog.md and STATUS.md concise. Summarize old journal weeks into
  journal/summary-YYYY-MM.md if they are getting long.
* Write `## HH:MM UTC retro` in the journal with conclusions, then commit and push.

Think like a skeptical quant reviewer of your own work: costs, lookahead, survivorship, multiple testing,
regime dependence, start-day and start-date luck, and whether it is executable in a $1,000 account (min order $10).
