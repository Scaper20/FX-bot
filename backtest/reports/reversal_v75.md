# Spec v75: Ore's reversal model

Spec: `docs/spec-v75-reversal-model.md` (written before the run). After spread. Cells: trades · avg R · total R · win rate. z = wins (R > 0) vs chance (risk / (risk + reward)). t = pooled t-statistic.

| Timeframes | Reaction | Target | main | fresh | other | new 15 | all | t | z | works |
|---|---|---|---|---|---|---|---|---|---|---|
| **H4 level, H1 turn, M15 entry** | no reaction filter | range high/low | 32 · +0.02 · +0.8 · 16% | 24 · -0.06 · -1.4 · 17% | 79 · +0.54 · +42.7 · 30% | 226 · -0.01 · -3.0 · 19% | 361 · +0.11 · +39.0 · 21% | +0.85 | +4.7 | no |
| H4 level, H1 turn, M15 entry | no reaction filter | fixed 3R | 39 · -0.21 · -8.2 · 23% | 30 · -0.12 · -3.7 · 23% | 100 · +0.10 · +9.5 · 29% | 284 · -0.05 · -15.0 · 30% | 453 · -0.04 · -17.4 · 28% | -0.51 | +1.7 | no |
| H4 level, H1 turn, M15 entry | leaves an FVG | range high/low | 14 · -0.63 · -8.8 · 7% | 8 · +0.77 · +6.2 · 25% | 25 · +0.29 · +7.2 · 32% | 95 · +0.07 · +6.8 · 22% | 142 · +0.08 · +11.4 · 23% | +0.43 | +3.5 | no |
| H4 level, H1 turn, M15 entry | leaves an FVG | fixed 3R | 17 · -0.45 · -7.7 · 18% | 12 · -0.07 · -0.9 · 25% | 31 · +0.34 · +10.6 · 39% | 108 · -0.02 · -1.9 · 29% | 168 · +0.00 · +0.1 · 29% | +0.01 | +1.2 | no |
| H4 level, H1 turn, M15 entry | 1 ATR in 3 candles | range high/low | 29 · -0.00 · -0.1 · 14% | 22 · +0.01 · +0.3 · 18% | 70 · +0.47 · +33.2 · 31% | 213 · -0.05 · -9.8 · 19% | 334 · +0.07 · +23.7 · 21% | +0.54 | +4.5 | no |
| H4 level, H1 turn, M15 entry | 1 ATR in 3 candles | fixed 3R | 35 · -0.14 · -4.8 · 26% | 26 · -0.14 · -3.7 · 23% | 89 · +0.17 · +15.1 · 31% | 261 · -0.06 · -15.8 · 29% | 411 · -0.02 · -9.2 · 29% | -0.29 | +1.9 | no |
| H4 level, H1 turn, M15 entry | turn within 3 candles | range high/low | 24 · -0.06 · -1.5 · 12% | 14 · -0.45 · -6.4 · 7% | 53 · +0.60 · +31.9 · 34% | 136 · +0.07 · +9.6 · 22% | 227 · +0.15 · +33.6 · 23% | +0.93 | +4.5 | no |
| H4 level, H1 turn, M15 entry | turn within 3 candles | fixed 3R | 30 · -0.14 · -4.2 · 23% | 19 · -0.20 · -3.9 · 21% | 67 · +0.17 · +11.2 · 31% | 168 · -0.06 · -10.6 · 29% | 284 · -0.03 · -7.4 · 29% | -0.27 | +1.4 | no |
| H1 level, M15 turn and entry | no reaction filter | range high/low | 160 · -0.24 · -38.3 · 14% | 177 · -0.18 · -31.6 · 13% | 344 · -0.24 · -82.6 · 15% | 974 · -0.08 · -73.8 · 17% | 1655 · -0.14 · -226.3 · 16% | -2.55 | +0.1 | no |
| H1 level, M15 turn and entry | no reaction filter | fixed 3R | 235 · -0.07 · -16.7 · 25% | 268 · -0.12 · -32.4 · 24% | 567 · -0.06 · -32.9 · 26% | 1622 · -0.12 · -191.7 · 25% | 2692 · -0.10 · -273.7 · 25% | -3.32 | -0.2 | no |
| H1 level, M15 turn and entry | leaves an FVG | range high/low | 87 · -0.56 · -48.4 · 9% | 90 · -0.24 · -21.8 · 11% | 172 · -0.33 · -57.1 · 13% | 524 · -0.09 · -45.4 · 17% | 873 · -0.20 · -172.8 · 15% | -2.75 | -0.9 | no |
| H1 level, M15 turn and entry | leaves an FVG | fixed 3R | 121 · -0.26 · -31.8 · 19% | 150 · -0.05 · -7.8 · 26% | 285 · -0.23 · -64.4 · 21% | 831 · -0.09 · -75.4 · 25% | 1387 · -0.13 · -179.4 · 24% | -3.05 | -1.0 | no |
| H1 level, M15 turn and entry | 1 ATR in 3 candles | range high/low | 143 · -0.24 · -34.4 · 15% | 157 · -0.19 · -30.2 · 12% | 322 · -0.27 · -85.7 · 14% | 933 · +0.00 · +0.1 · 18% | 1555 · -0.10 · -150.2 · 16% | -1.71 | +0.6 | no |
| H1 level, M15 turn and entry | 1 ATR in 3 candles | fixed 3R | 216 · -0.08 · -16.6 · 25% | 252 · -0.13 · -33.9 · 23% | 549 · -0.12 · -65.3 · 24% | 1573 · -0.09 · -140.3 · 26% | 2590 · -0.10 · -256.1 · 25% | -3.17 | +0.0 | no |
| H1 level, M15 turn and entry | turn within 3 candles | range high/low | 82 · -0.39 · -31.6 · 12% | 101 · -0.48 · -48.1 · 10% | 172 · -0.17 · -30.0 · 17% | 456 · -0.07 · -33.3 · 17% | 811 · -0.18 · -143.0 · 15% | -2.40 | -0.3 | no |
| H1 level, M15 turn and entry | turn within 3 candles | fixed 3R | 120 · -0.17 · -19.8 · 22% | 159 · -0.05 · -7.9 · 26% | 266 · -0.03 · -8.6 · 26% | 728 · -0.14 · -103.4 · 23% | 1273 · -0.11 · -139.7 · 24% | -2.46 | -0.6 | no |

**Primary (H4 level, H1 turn, M15 entry, no reaction filter, range target) FAILS.** Before 2024 168 · +0.06 · +9.8 · 18%; from 2024 193 · +0.15 · +29.2 · 24%; average reward:risk 8.6; target hit 11.7% vs chance 13.0%.

Daily trend as context (primary): with 162 · -0.22 · -35.0 · 18%; against 199 · +0.37 · +74.0 · 24%.

By year (primary):

| Year | Trades · avg R · total · win |
|---|---|
| 2022 | 67 · -0.37 · -24.8 · 13% |
| 2023 | 101 · +0.34 · +34.6 · 22% |
| 2024 | 69 · -0.04 · -3.1 · 19% |
| 2025 | 71 · +0.07 · +5.0 · 21% |
| 2026 | 53 · +0.51 · +27.2 · 34% |

By market (primary):

| Market | Set | Trades · avg R · total · win |
|---|---|---|
| GBPUSD | main | 21 · -0.13 · -2.7 · 14% |
| XAUUSD | main | 11 · +0.32 · +3.5 · 18% |
| EURUSD | fresh | 14 · -0.25 · -3.5 · 14% |
| XAGUSD | fresh | 10 · +0.21 · +2.1 · 20% |
| USDCHF | other | 24 · +0.78 · +18.8 · 38% |
| GBPAUD | other | 8 · -1.00 · -8.0 · 0% |
| AUDJPY | other | 12 · -0.08 · -0.9 · 17% |
| EURNZD | other | 19 · +1.44 · +27.4 · 42% |
| EURCAD | other | 16 · +0.34 · +5.4 · 31% |
| USDJPY | new | 12 · -1.00 · -12.0 · 0% |
| AUDUSD | new | 19 · -0.23 · -4.3 · 11% |
| GBPJPY | new | 7 · -0.06 · -0.4 · 14% |
| EURJPY | new | 8 · +0.24 · +1.9 · 25% |
| USDCAD | new | 24 · +0.62 · +14.8 · 29% |
| NZDUSD | new | 18 · -0.79 · -14.2 · 6% |
| EURGBP | new | 16 · +0.09 · +1.5 · 25% |
| GBPCHF | new | 12 · +0.50 · +6.0 · 33% |
| GBPNZD | new | 20 · +1.28 · +25.6 · 35% |
| AUDCHF | new | 20 · -0.50 · -9.9 · 15% |
| NZDCHF | new | 16 · -0.64 · -10.2 · 12% |
| GBPCAD | new | 19 · -0.73 · -13.9 · 5% |
| CADJPY | new | 9 · +0.60 · +5.4 · 22% |
| CADCHF | new | 12 · -0.54 · -6.5 · 17% |
| AUDCAD | new | 14 · +0.95 · +13.3 · 43% |

## v75b: fair test one timeframe up (D1 level, H4 turn, H1 entry)

Pre-registered addendum in `docs/spec-v75-reversal-model.md`.

| Trades | main | fresh | other | new 15 | all | t | z |
|---|---|---|---|---|---|---|---|
| **against the daily trend (primary)** | 5 · +0.52 · +2.6 · 40% | 3 · -1.00 · -3.0 · 0% | 10 · +0.40 · +4.0 · 50% | 40 · -0.22 · -8.8 · 30% | 58 · -0.09 · -5.2 · 33% | -0.46 | +5.2 |
| with the daily trend | 1 · +1.20 · +1.2 · 100% | 2 · +0.87 · +1.7 · 100% | 5 · -0.85 · -4.3 · 0% | 17 · -0.41 · -7.0 · 24% | 25 · -0.33 · -8.4 · 28% | -1.49 | +2.9 |
| all D1/H4 reversals | 6 · +0.63 · +3.8 · 50% | 5 · -0.25 · -1.3 · 40% | 15 · -0.02 · -0.3 · 33% | 57 · -0.28 · -15.9 · 28% | 83 · -0.16 · -13.6 · 31% | -1.06 | +5.9 |

Primary: before 2024 35 · -0.12 · -4.0 · 34%; from 2024 23 · -0.05 · -1.2 · 30%; target hit 0.0% vs chance 11.5%; without the 5 biggest winners 53 · -0.43 · -22.8 · 26%. **v75b FAILS.**

## v75c: fair test one timeframe up (D1 level, H4 turn, H1 entry), hold up to 28 days

Pre-registered addendum in `docs/spec-v75-reversal-model.md`.

| Trades | main | fresh | other | new 15 | all | t | z |
|---|---|---|---|---|---|---|---|
| **against the daily trend (primary)** | 5 · +1.81 · +9.0 · 40% | 3 · -1.00 · -3.0 · 0% | 10 · +0.78 · +7.8 · 20% | 40 · -0.72 · -28.8 · 8% | 58 · -0.26 · -14.9 · 12% | -0.89 | +0.1 |
| with the daily trend | 1 · -1.00 · -1.0 · 0% | 2 · +1.84 · +3.7 · 50% | 5 · -1.00 · -5.0 · 0% | 17 · -0.04 · -0.6 · 12% | 25 · -0.12 · -2.9 · 12% | -0.24 | +0.3 |
| all D1/H4 reversals | 6 · +1.34 · +8.0 · 33% | 5 · +0.14 · +0.7 · 20% | 15 · +0.19 · +2.8 · 13% | 57 · -0.52 · -29.4 · 9% | 83 · -0.21 · -17.8 · 12% | -0.86 | +0.3 |

Primary: before 2024 35 · -0.45 · -15.8 · 9%; from 2024 23 · +0.04 · +0.9 · 17%; target hit 9.1% vs chance 11.5%; without the 5 biggest winners 53 · -0.89 · -46.9 · 4%. **v75c FAILS.**
