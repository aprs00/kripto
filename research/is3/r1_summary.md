# R1 squeeze tail of the Binance x-sec books + LV1(c) high-vol shorts (bnall 1d; explore ≤ 2023-06, confirm 2023-07+; 2026-11-17) → small fix adopted
(moved from research/findings.md 2026-11-30, FCMP; verbatim)

Leg sums (explore, before funding): alt shorts lose (xsmom −0.59 vs longs +1.83; flow −0.70 vs +2.35); the worst 1% short coin-days (WAVES, FTT,
DOGE 2021…) cost more than the other 99% earn. But removing alt shorts collapses the books (SR 1.23 → 0.33, mdd −23 → −41%): **they hedge the alt
factor; a leg's P&L sum is not its value.** No-short filters fail on explore (r7 top-20% 7-d risers, liq less-liquid half: lower SR); high-vol shorts are
NOT the losers (median +31–39 bp), so **LV1(c) is answered: no**. Symmetric 5% per-name cap after vol targeting (pre-registered, research/batches/
2026-11-17_r1.json): confirm xsmom 1.61 vs 1.69 (mdd −14.4 vs −16.0), flow 1.24 vs 1.19 (−21.2 vs −21.8), xsmom_k 1.23 vs 1.37 → 2/3 pass → `cap: 0.05`
on xsmom@bn, flow@bn, xsmom_k@bn. A risk limit, not edge. Untried: intraday stop via the live watcher (hourly data needed).
