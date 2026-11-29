# fspread_hold@pair: full findings detail (moved from findings.md 2026-11-29 to keep entries <= 5 lines)

### fspread_hold: funding capture with hysteresis (X1b, 2026-11-10) → ALIVE (incubation 2026-11-27, main@pair; edge decaying)
**X1e 2026-11-27 (same 6-config grid, pair 1d --since 2023-05-12): WF OOS 5.66 / 2.85 y, grid avg 5.66, DSR 1.00, worst 5.08, 2× cost 5.61, $200 7.09 → passes every clause.** But net by year
21% / 19% / 6% / 1.9% (2023–26 YTD, gross ~1.9; funding 22 / 20 / 9.5 / 6.6%): the HL−BN gap is closing. Live 15 d: price-P&L vol 3.2%/yr at gross ~1.2 vs backtest 1.4% at 1.9, and the 11-10 WF had vol 6.5%
on overlapping dates (cause unknown, X1f): the DSR pass rests on the backtest's low vol; at live-like vol SR ≈ 1.5–2. Trades in the new two-account book main@pair at alloc 0.5 (gross 1.0, X1c): ≈ 1–4%/yr.
New angle vs X1: fixed 10% legs, open at |14d mean HL−BN spread| > enter, HOLD until it flips. **pair 1d WF OOS 1.26 / 1.66y (cagr 8.4%,
mdd −1.7%), grid med 2.22, 6/6 >0, worst 1.43 (2× costs), corr BTC −0.03.** Turnover 10–50× (X1: 70–410×): funding +3–10%/yr vs costs
1–4%/yr. 40–52 pairs, top coin ≈ 20% of P&L, every year +; short the HL leg 95% of pair-days (HL longs pay). ~⅓ of P&L is premium
convergence (price legs), not funding. Fails DSR (0.006: 1.66 y, fat tails). Not modelled: margin split across two venues (≈2× per venue). Daily basis risk small (worst pair-day −0.41%, max basis 95 bp).
**X1c margin (2026-11-12, descriptive, research/studies/x1c_pair_margin.py): the −1.7% mdd assumes ONE margin account; real money
sits in two.** At gross 2.0 each venue account is 2× one-directional (HL ≈ all short alts): worst account P&L without transfers
HL −37% (1 d) / −68% (3 d) / −86% (7 d), BN −50% / −68% / −73%; worst single held HL leg +384% in 7 d (TNSR). Basis itself is calm
(worst daily change 351 bp, p99 29 bp). Verdict for deployment: total gross ≤ 1.0 (≈1× per venue) + daily collateral re-split, ≈ 4%/yr.
Paper book stays at 2.0 (signal measurement). Live since 2026-11-12 (8 pairs, all short HL / long BN).
**Unseen-history replication (2026-11-27, FC1C c, frozen config lb14/enter 0.1, HL funding backfilled): 2023-05-15..2024-06 SR 14.2, 26.6%/yr net at gross 2.0, mdd −0.6%** (9.7/10 slots, 66 trips ~70 d).
**X1d two-account sim (2026-11-12, pre-registered rule, descriptive, research/studies/x1d_pair_accounts.py):** both legs at their
adverse intraday extreme, maintenance 5/10%. Gross 2.0 is liquidated 1–2× (2025-10-10 cascade: BN long legs −45…−81% intraday,
account −133%); gross 1.0 and 0.5: 0 liquidations, min buffer 5.6× / 14× (weekly re-split, 10% mm), but a −67…−72% intraday account
day. **Deployable size = gross 1.0 ≈ +4.8%/yr before costs (~$40/yr on $1,000).** Not modelled: ADL closing the winning leg mid-crash.
