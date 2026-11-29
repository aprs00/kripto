# Weekend fades, second pass: full findings detail (moved from findings.md 2026-11-29 to keep entries <= 5 lines)

### Weekend fades, second pass (InSilico R21, 82 coins 1h, 2026-11-15) → gap fade DEAD; Sunday-move fade OPEN
Fading the Friday→Sunday gap: −8 / +33 bp (n.s.), with the first pass's six walk-forward configs that form is dead; fading Friday's own move
loses (−88 / −104 bp: it continues, see friday_follow). Fading the Sunday 12:00→18:00 New York move for 24 h: +20 bp (t 1.1) / +105 bp (t 2.6),
positive in both samples but not pre-registered: one confirmation on new coins before it counts.
**W3 replication (2026-11-19, pre-registered rule, research/studies/w3_sunday_fade.py) → CONFIRMED; OPEN pending its walk-forward.** 616 bn100 coins NOT in the
82, point-in-time top 100: +61.9 bp per event in SIMPLE returns (median +51.5, n 9,398, 343 Sundays, t 2.32 on event-day means), ≤ 2023 +28 bp (t 1.2),
≥ 2024 +88 bp (t 2.3), every year + (2023 only +8). Plumbing check reproduces 11-15 on the 82 (+19.7 / +106 bp log). Caveats: most of it may be a
market-wide Sunday fade (one bet per Sunday, ≈ 50 a year), fades of down moves are skewed (mean 77, median 33 bp). Next: pre-registered WF (backlog W3).
**W3 walk-forward (2026-11-25, pre-registered raw per-coin fade, bn100 1h 6.1 y, 4 configs, tranches 17/18/19 NY) → OPEN (weaker than thought), no book.**
Pick 0.44 / grid avg 0.23 / worst 0.30 (2× costs) / $200 −0.86 / mdd −35% / DSR 0.08 (rule needed > 0.8). Before costs SR 0.79; costs 5.1%/yr at 69× turnover. By year:
2020 +1.37, 2021–23 ≈ 0 (0.06 / 0.09 / −0.32), 2024–26 +1.65 / +0.62 / +0.80: a 2024+ effect. Explore decomposition (≤ 2023, w3_decomp.py): it is ~all market-wide
(raw +36 bp of which market +33; excess-only +10 bp t 1.0; one market bet t 0.6, median −24 bp). Untried as WF: BTC+ETH-only (cheap overlay), prior low.
W3B (insilico 11-26, is3_w3b.py): BTC+ETH-only overlay, explore 2020–23: Sunday fade −13 bp per Sunday (t −0.3, MDE 109), no dose → no confirm; the fade is an alt / 2024+ effect.
