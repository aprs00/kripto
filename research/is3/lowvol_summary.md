# lowvol: betting against volatility: full findings detail (moved from findings.md 2026-11-29 to keep entries <= 5 lines)

### lowvol: betting against volatility, beta-hedged (2026-11-08, re-run 11-09) → OPEN, 4 forms failed on Binance with a diagnosis (LV1 2026-11-26); HL blend leg
HL WF −0.24; BN-82 0.44 (med −0.01); default config HL full-sample 0.90 → picked by blend_nested on HL. LV1 (PC, bnall 1d survivorship-free, explore 2020–23 / confirm 2024+,
rank-hedged net of funding, before costs; no WF by the pre-written rule): total top-30 −0.06/−0.06, idio vol −0.06/−0.09, top-100 0.02/0.01, idio top-100 0.11/−0.08.
**Why:** price-only is positive (0.17–0.31 / 0.69–0.92) but the high-vol shorts are crowded (confirm Q5 funding mean −102%/yr, median +9.7%: RIVER, LAB, PIPPIN, MYX), so the
short leg pays its price gain back in funding; delistings few (9/15 in top-100), not survivorship; 2021 −0.9 every form. Its HL 0.90 rests on ~2 y: a warning for the HL main
book's blend leg (refit 2027-01-02 decides by rule). Untried: short leg excluding negative-funding names (shaped after confirm: needs HL/forward as its confirm). R1 = (c).
LV2 (2026-11-27, is3_lv2.py): dropping negative-funding shorts = random drops (2020-23), funding-adjusted vol ranks = price ranks. HL leg check (funding backfilled to 2023-05): SR 0.70, 2023 −0.01 / 2024 0.50 / **2025 2.36** / 2026 −0.11, without its best 10 days 0.23, pays 4–5 %/yr funding every year: **FRAGILE**, the HL main book's lowvol leg is one year deep (input for the 2027-01-02 refit and the next research session). **Research 11-27:** the HL panel already holds that funding; nested_choice hl still picks lowvol at every 2026 refit (expanding SR 0.73): no change by rule.
