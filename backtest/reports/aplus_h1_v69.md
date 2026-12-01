# Spec v69: TTrades' A+ checklist on H1, tested properly

Spec: `docs/spec-v69-aplus-h1.md` (written before the run). The v67 rule frozen (reproduced exactly). After spread. Cells: trades · avg R · total R · win rate. z = wins (R > 0) vs chance.

## Test 1: 15 fresh markets (never used for this rule)

All 15: 159 · -0.31 · -49.1 · 18%; before 2024 68 · -0.04 · -2.6 · 25%; from 2024 91 · -0.51 · -46.5 · 12%; z -0.8; worst losing run 22. **Test 1 FAILS.**

| Pair | Trades · avg R · total · win |
|---|---|
| AUDCAD | 10 · -0.58 · -5.8 · 10% |
| AUDCHF | 16 · -0.50 · -8.0 · 19% |
| AUDUSD | 12 · -1.00 · -12.0 · 0% |
| CADCHF | 5 · +0.42 · +2.1 · 40% |
| CADJPY | 11 · -1.00 · -11.0 · 0% |
| EURGBP | 3 · +0.58 · +1.7 · 33% |
| EURJPY | 17 · +0.04 · +0.6 · 24% |
| GBPCAD | 7 · -1.00 · -7.0 · 0% |
| GBPCHF | 3 · +2.71 · +8.1 · 100% |
| GBPJPY | 12 · +0.06 · +0.7 · 25% |
| GBPNZD | 15 · +0.29 · +4.3 · 33% |
| NZDCHF | 4 · +0.91 · +3.6 · 50% |
| NZDUSD | 11 · -1.00 · -11.0 · 0% |
| USDCAD | 18 · -0.13 · -2.3 · 22% |
| USDJPY | 15 · -0.88 · -13.2 · 0% |

For reference, the original 9 markets (where the lead was found):

| Set | Trades · avg R · total · win |
|---|---|
| main | 54 · +0.76 · +41.3 · 39% |
| fresh | 37 · -0.12 · -4.5 · 22% |
| other | 58 · +0.37 · +21.7 · 33% |

## Test 2: robustness (all 24 markets pooled, one setting changed at a time)

| Variant | All markets | z |
|---|---|---|
| base (frozen rule) | 308 · +0.03 · +9.4 · 25% | +2.1 |
| band 0.5-0.79 | 324 · -0.08 · -24.8 · 23% | +1.4 |
| band 0.62-0.705 | 230 · +0.04 · +10.1 · 25% | +1.9 |
| band 0.705-0.79 | 230 · +0.01 · +2.3 · 24% | +1.7 |
| window 10 | 143 · +0.22 · +31.6 · 30% | +3.2 |
| window 30 | 456 · +0.06 · +28.4 · 26% | +3.5 |
| raid 0 spreads | 339 · +0.00 · +1.4 · 24% | +2.1 |
| raid 2 spreads | 287 · +0.10 · +29.5 · 26% | +2.7 |
| valid 10 | 219 · -0.02 · -3.9 · 23% | +1.4 |
| valid 40 | 407 · -0.02 · -10.1 · 24% | +2.1 |
| half at the leg low, rest to target (M2) | 308 · +0.10 · +32.1 · 44% | +10.9 |
| without the D1 trend | 703 · -0.03 · -19.4 · 24% | +2.8 |

Positive variants: 7 of 11. **Test 2 PASSES** (needs 7).

## Test 3: audit

100 random trades re-checked from the candles by separate code (swing, raid size, raid/top/break order, leg, FVG and band, entry, stop, target untaken, 1:3, fill time) and re-found with every candle after the decision replaced: 0 with problems. The checker was itself tested by corrupting GBP/USD entries and targets: it flagged every corrupted trade. **Test 3 PASSES.**

**Verdict: does not go live.**
