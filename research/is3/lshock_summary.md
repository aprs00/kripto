# lshock, second pass: full findings detail (moved from findings.md 2026-11-29 to keep entries <= 5 lines)

### lshock, second pass (InSilico R5, 2026-11-15) → OPEN (tail-event; unchanged verdict, better understood)
**Correction 11-22:** of L1–L6 only L1 (+ a z dose-response) has code. L2 premium, L3 cascade-only, L4 wait-for-end, L5 risk filter, L6 pessimistic fills were NOT run; E1's live book was never started. → IS3
Dose-response on 2021–23 is monotonic (z=4 +6 bp, 5 +28, 6 +70, 8 +150, 10 +194 net per trade; short side negative; half engulf ≈ 0): what
forced selling predicts. But held-out, z=8: original coins 2024–26 +219 bp of which −3 bp without the three best days; 20 unseen coins +188 bp,
+30 without them, days with 1–2 triggers −6 bp. Open-interest split fails (5-min OI too coarse, missing in the wildest minutes). The pattern
exists only on 1-minute bars (5-min: 21 trades, negative). **Pre-registered test on 53 unseen coins, z=8: +44.8 bp net (n=387), both periods
and 1–2-trigger days positive, but t on daily sums 1.57 → NOT confirmed.** All 73 never-selected coins, z=8: +91 bp (n=571, 181 days), every year
positive, 64% of trade-days profitable, t 1.9 on daily sums / 2.4 with one vote per day; three days = 73% of P&L, the rest +27 bp. → E1 (live book, z=8).
