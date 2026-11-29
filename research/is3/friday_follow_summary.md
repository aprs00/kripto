# friday_follow: Friday: full findings detail (moved from findings.md 2026-11-29 to keep entries <= 5 lines)

### friday_follow: Friday's move continues into Saturday (opposite of InSilico R21; bn 1h, 2026-11-15) → OPEN (passes the walk-forward; survivorship check before candidate)
Follow each liquid coin's ≥ 2–4% move of the 24 h before Friday 17:00 New York for 24 h. Event study +88 bp (2020–23, t 2.8) and +104 bp
(2024–26, t 2.7); no other weekday does this (Saturday's move reverses). WF bn_1h OOS 1.21 (8/8 >0, worst 1.02); with the clock time traded
as four tranches (12/15/17/20 h) **OOS 1.06, grid med 0.98, 4/4 >0, worst 0.78, $200 0.84, corr BTC −0.03, cagr 20%, mdd −30%; 2021 negative.**
Weak points: the 82 coins are hand-picked survivors; on the full top-100 at the UTC-day cut it is +46 / +47 bp (t 1.0 / 1.5), top-30: nothing. → FF1.
**FF1(a) survivorship check (2026-11-19, pre-registered 11-17, bn100 = all 698 perps ever in the point-in-time top 100, hourly, delisted incl.) → stays
OPEN (weaker than thought), no book.** WF OOS pick 0.78 / 6.1y, **grid avg 0.61**, med 0.47, 4/4 >0, worst 0.43 (2× costs), $200 −0.11, DSR 0.30; rule
needed min(pick, avg) > 0.8. Decomposition (research/studies/ff1_decomp.py): +42 bp gross per Friday (t 2.7; top-3 weeks 25%), costs ≈ 11 bp/week
(turnover 82×); the P&L is the long leg of the hand-picked 82 (+1.11 of +1.55); coins outside them +14 bp/week 2020–23 and **+0.8 bp 2024–26**; 2026 −13%.
Diagnosis: on survivors "follow the move" is partly "be long what later survived". Untried: market-relative move (excess over the universe), shorts only.
FF2 (insilico 11-26, research/studies/is3_ff2.py, bn100 1h, tranches 12/15/17/20 NY): no coin-specific part (follow the excess over the top-30 universe −3 bp t 0.6; shorts-only hedged −5..−10).
It is the UNIVERSE's Friday move continuing: explore 2020–23 +65 bp/24 h t 3.1 (Thu +10, Sat −27; up-Fridays +111), preregistered confirm 2024–26 **+32 bp t 1.2 (fail), 2026 ≈ 0**. Fading weekend drift; no book.
