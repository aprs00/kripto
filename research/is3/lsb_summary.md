# LSB new-listing shorts on Binance: full findings detail (moved from findings.md 2026-11-29 to keep entries <= 5 lines)

### LSB new-listing shorts on Binance by year, HL-listed vs BN-only (2026-11-27 insilico, research/studies/is3_lsb.py, not registered) → OPEN (alive in the median; backlog LSB2)
bnall listings reaching $1M 7-d volume, short-vs-BTC d2→d61 incl. funding: per month 7 / 5 / 3 / 8 / 11 / 20 / 5.7 (2020–26); median +36 / +22 / +24 / +35 / +41 / +35 / +23 %, win 69–85 %
every year; mean +38 / −79 / +7 / +14 / +25 / +4 / +9 % (a squeezed minority; month-clustered t ≤ 3.1). Shorts pay 6–7 % funding per event in 2025–26. HL-listed vs BN-only flips sign by year.
Binance still lists ~5× HL's 2026 rate: a candidate to refill the listing leg (LSB2).
LSP precheck (is3_lsp.py): as an equal-weight book (bnall, band .005) SR .18, by year −1.64 / .42 / 1.49 / 1.22 / −.40 / −.33; alt shorts −44 / +41 / +9 / −12 / −7 / +2 %, the 2023–24 profit is
the BTC hedge leg; worst days are single-name squeezes (MARSCOIN −11 % of equity 2026-09-03); w/o worst 10 days .66. The median event's decay does not survive equal weighting: LSB2 needs a squeeze control.
SQZ (is3_sqz.py): the squeeze state is 'far above the post-listing low' (top quintile P(7-d loss > 20 %) 17 % vs 7–10 %, every 2021–23 year), but blocking it on the bnall book = random masks
(dSR +.32 vs random median +.25, 60th pct): no squeeze control yet, LSB2 parked.
LSW (is3_lsw.py, 11-28): inverse own-days vol weights SR .24 vs .18 but 73rd pct of permuted weights, 2023 −.25; worst days unchanged. 3rd failed squeeze control (SQZ, LSV, LSW): listing shorts stay HL-only.
