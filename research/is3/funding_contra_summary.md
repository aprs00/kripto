# funding_contra: fade funding spikes: full findings detail (moved from findings.md 2026-11-29 to keep entries <= 5 lines)

### funding_contra: fade funding spikes vs own history (2026-11-08, re-run 11-09) → DEAD as crowding reversal (FC1 2026-11-26, 4 forms); HL-vs-BN gap OPEN (T3)
FC1C (2026-11-27, HL funding backfilled to 2023-05, is3_fc1c*.py): gap top-10% short 2023-05..2024-06 +39 bp net, t_price 1.4, 2023 −175 / 2024 +189, U-shaped dose: FAIL. As a listing_short filter (exit gap≤0 shorts) dSR −0.13; the
dose was REVERSED (high-gap shorts −106 bp next day): blocking high-gap shorts explore +0.74 SR (lag-robust) → frozen confirm 2025-07+ +0.08 at 92nd pct: FAIL. (c) gap SLOPE (|7d|≥|14d|) as fspread_hold entry gate: dSR +0.45 (97th pct) but ann 26.6→25.0%, 2024 half down,
per-trip dose reversed: FAIL (book slot-bound, P&L all funding). Gap = carry, not a crowding/price signal.
WF HL −0.81, BN −0.42. FC1 (PC, research/studies/fc1_funding_contra.py, bnall top-100 explore 2020–23, rule: price leg t>2 every year, corr carry<0.5; nothing passed → no confirm, no WF):
(a) long funding < −0.3%/d: price leg t −2.4..0.4; new listings −84..−96 bp/d (hedged supply, = listing_short); seasoned top-30 SR 1.63 is funding (+100 bp/d), top-10 days 104% of net
(TRB/AXS/BLZ), corr carry 0.46 = carry's long tail. (b) short funding > 0.1%/d after a 1–7 d stall: −35..−60 bp/d whatever the stall; loss = worst 1% (squeezes); the working filter is
carry_trend's 14–56 d trend. (c) short top-10% HL−BN gap +122..148 bp/7 d, t 1.1–1.5, only 12 mo (local HL funding from 2024-07), corr listing_short 0.49 → re-explore pre-2024-07 on the server.
