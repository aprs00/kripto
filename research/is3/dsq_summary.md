# DSQ delisting short: full findings detail (moved from findings.md 2026-11-29 to keep entries <= 5 lines)

### DSQ scheduled-delisting endgame on Binance (2026-11-28 insilico, research/studies/is3_dsq.py, is3_dsq2.py, prereg DSQ_post_announcement_short) → OPEN (big on both samples, one written clause failed; forward ledger)
- Long into settlement = lottery (crowded-short bucket median −1.9 %, ALPACA 155 % of the sum). T-7d short = look-ahead (holds the announcement crash).
- Post-announcement short (first hour > 5x median $vol in the final 10 d, enter +1 h, cover S−24 h, funding [−10, 5) bp/d): explore n 38 median +14 %, t 3.25; CONFIRM n 54 mean +17.4 / median +20.0 %, t 3.05,
  both halves +; placebo median 2.31 % > the written 2 % → not CONFIRMED. History cannot time the announcement: scripts/delist_ledger.py (live deliveryDate) decides at ≥ 20 traded.
- DSV (is3_dsv.py): HL's OWN delistings (independent events), uncrowded n 13 median +14.6 %, hit .85, settle-day clustered t 5.9; HL-only n 11 t 4.5; placebo −0.7 %. Mechanism supported; HL not actionable (no announcement data).
- DSY (is3_dsq2.py --young, unseen coins listed < 200 d): uncrowded n 13 median +21 % vs placebo +4 %, but MEMEFI −131 % → clustered t .72: direction holds, tail fatter.
- DSC (is3_dsc.py): the squeeze tail (9/145 < −30 %) is not predictable at entry (funding, run-up flat; spike size helps on BN, reverses on HL): only sizing protects. DSO (OI fetched for the events): OI rising into entry holds 5/9 tails, 0/48 with OI falling; misses the written 2/3 bar: an observation, not a guard.
- DSS (is3_dss.py): a ×1.5 stop doubles the tail share on BN (6/8 stop-outs retraced), never triggers on HL → DEAD as a squeeze control.
- DSB (is3_dsb.py, descriptive): as a book (10 %/event, ≤ 4 open) SR 1.83, +33 %/yr, max DD −15 %, 2024 +3 %, corr with main_bn ≈ 0, capacity ~$10–30k.
- DSF (is3_dsf.py): as a filter on the main books nothing (they hold almost none of the announced coins; the SR gain is LUNA 2022 alone).
- DSH (is3_dsh.py): frozen rule on unseen HL prices, uncrowded n 7 median +14.5 %, t 1.79; HL moves 1:1 with BN over the hold (coin-level drift).
- DSP (is3_dsp.py): the placebo-clause miss was alt beta: confirm market-relative median +15.5 % vs placebo +0.66 %, 5 matched live coins +0.55 % (explore 2024 weaker: matched +7.6 %). Ledger look adds a veto: raw pass with market-relative median ≤ 0 = NOT CONFIRMED.
- DSK (is3_dsk.py): hedging the short (alt-100, top-10, BTC×β) lowers book SR 1.75 → 1.50–1.65 in both samples and does not cut DD; the $200 twin cannot place one. Event book stays single-leg.
- DSN (is3_dsn.py): predicting delistings 14–104 d ahead from low $vol: AUC .62, bottom-decile precision 3.8 % (2.3× base); shorting it loses −3.9 %/month rel (illiquid coins outperform); + volume decay nothing. Oracle bound ~+5 %/month rel → DEAD with price/volume selectors (OI untested).
- DSN2 (is3_dsn2.py): OI / long-short ratios as delisting selectors (metrics cover 17 % of labels): best lift 3.1× (top-trader account L/S), OI 1.9×; need ~10× more precision → OPEN (coverage-limited), not worth a backfill; with DSN the trade starts only at the announcement.
- DSL (is3_dsl.py): spillover of a delisting notice to OTHER small coins: mild relief (+44–60 bp rel over 72 h, t 1.1–2.3; look-alikes no worse), not fear; below a small-basket round trip → OPEN, not tradeable.
- DSW (is3_dsw.py, seen events): drift front-loaded (≥ .9 of the S−24h drift in by S−48h, median); the last day adds a small median, mean −3 %, min −348 %; tails start at entry (4/8) or mid-hold (4/8). S−24h exit stays; no alternative-exit prereg.
- DQH (dqh_abc.json): delist_ledger scores each event on HL prices too (report only, same hours, HL costs/funding); IP 06-28 HL +7.8 % vs BN +7.2 %; ~13 % of past delisted coins had an HL perp.
- DQB (dqb_b.json): only 4/92 seen events were inside the live Binance top-60 at entry (median rank 320, $3M/day): an engine must add scheduled coins to the refresh; checklist in backlog DSQ.
