# Spec v73: a setup on every leg of the trend; premium/discount pullbacks

Spec: `docs/spec-v73-every-leg-pd.md` (written before the run). After spread. Cells: trades · avg R · total R · win rate. z = wins (R > 0) vs chance (risk / (risk + reward)). t = pooled t-statistic.

| Version | main | fresh | other | new 15 | all | t | z |
|---|---|---|---|---|---|---|---|
| A-all H1 (every BOS) | 128 · +0.01 · +0.9 · 20% | 87 · -0.20 · -17.7 · 16% | 192 · -0.33 · -62.4 · 17% | 564 · -0.10 · -57.7 · 19% | 971 · -0.14 · -137.0 · 18% | -2.28 | -0.5 |
| **A-discount H1 (primary)** | 59 · -0.18 · -10.3 · 17% | 44 · -0.06 · -2.7 · 18% | 112 · -0.22 · -24.5 · 20% | 318 · -0.27 · -85.5 · 16% | 533 · -0.23 · -122.9 · 17% | -2.96 | -1.0 |
| A-premium H1 (inducement) | 69 · +0.16 · +11.2 · 23% | 43 · -0.35 · -15.0 · 14% | 80 · -0.47 · -38.0 · 12% | 246 · +0.11 · +27.7 · 22% | 438 · -0.03 · -14.0 · 20% | -0.32 | +0.3 |
| B H1 (premium = inducement) | 72 · -0.32 · -22.9 · 15% | 61 · -0.30 · -18.5 · 13% | 152 · -0.10 · -15.8 · 20% | 433 · -0.21 · -88.9 · 19% | 718 · -0.20 · -146.1 · 18% | -2.88 | +0.6 |
| A-discount H1 without same-candle legs (check) | 52 · -0.16 · -8.5 · 17% | 39 · -0.04 · -1.5 · 18% | 95 · -0.27 · -25.9 · 19% | 298 · -0.27 · -80.4 · 16% | 484 · -0.24 · -116.4 · 17% | -2.94 | -1.1 |
| A-premium H1 without same-candle legs (check) | 64 · +0.25 · +16.2 · 25% | 41 · -0.32 · -13.0 · 15% | 74 · -0.54 · -40.3 · 11% | 221 · +0.13 · +28.4 · 22% | 400 · -0.02 · -8.7 · 20% | -0.21 | +0.3 |
| A-all H4 | 20 · +0.55 · +11.0 · 35% | 21 · -0.00 · -0.1 · 29% | 39 · -0.18 · -7.2 · 26% | 140 · +0.06 · +8.3 · 28% | 220 · +0.05 · +12.0 · 28% | +0.44 | +3.2 |
| A-discount H4 | 13 · +0.34 · +4.4 · 31% | 7 · -0.34 · -2.4 · 14% | 25 · -0.37 · -9.2 · 24% | 77 · +0.24 · +18.2 · 34% | 122 · +0.09 · +11.0 · 30% | +0.54 | +3.0 |
| A-premium H4 | 7 · +0.93 · +6.5 · 43% | 14 · +0.16 · +2.3 · 36% | 14 · +0.14 · +2.0 · 29% | 63 · -0.16 · -9.8 · 21% | 98 · +0.01 · +1.0 · 26% | +0.05 | +1.5 |
| B H4 | 16 · +0.40 · +6.4 · 31% | 3 · -1.00 · -3.0 · 0% | 18 · -0.05 · -1.0 · 33% | 74 · +0.20 · +14.8 · 34% | 111 · +0.16 · +17.2 · 32% | +0.83 | +3.9 |

**Primary A-discount H1 FAILS.** Before 2024 228 · -0.24 · -55.7 · 17%; from 2024 305 · -0.22 · -67.3 · 17%; average reward:risk 4.6; target hit 15.5% vs chance 19.0%.

**Does premium/discount separate valid from invalid pullbacks?** Discount minus premium, average R: main -0.34, fresh +0.29, other +0.26, new -0.38 -> **no** (needs all four > 0).

## Are premium (inducement) higher lows taken out later more often?

Every BOS 2022-26 (bull and bear), share whose HL / LH was traded through within 20 and 50 candles after the BOS.

| TF | Pullback | BOS | swept in 20 | swept in 50 |
|---|---|---|---|---|
| H1 | discount | 9545 | 24% | 43% |
| H1 | premium | 9815 | 44% | 63% |
| H4 | discount | 2706 | 27% | 46% |
| H4 | premium | 2713 | 45% | 62% |

Check added after seeing the table above (not pre-registered): a premium HL sits closer to price, so it is hit more often for that reason alone. Same comparison within bands of distance from the BOS close to the HL, in ATR(14) of that timeframe (swept within 20 candles):

| TF | distance | discount: BOS · swept | premium: BOS · swept |
|---|---|---|---|
| H1 | 0-1 ATR | 6 · 83% | 185 · 76% |
| H1 | 1-2 ATR | 640 · 57% | 3638 · 58% |
| H1 | 2-3 ATR | 2602 · 37% | 3561 · 42% |
| H1 | 3-5 ATR | 4061 · 20% | 2096 · 26% |
| H1 | 5-+ ATR | 2235 · 6% | 335 · 10% |
| H4 | 0-1 ATR | 0 | 33 · 76% |
| H4 | 1-2 ATR | 194 · 59% | 1029 · 60% |
| H4 | 2-3 ATR | 822 · 37% | 1075 · 43% |
| H4 | 3-5 ATR | 1201 · 22% | 513 · 22% |
| H4 | 5-+ ATR | 489 · 8% | 63 · 10% |

By year (primary):

| Year | Trades · avg R · total · win |
|---|---|
| 2022 | 119 · -0.28 · -33.3 · 17% |
| 2023 | 109 · -0.20 · -22.3 · 17% |
| 2024 | 95 · -0.10 · -9.9 · 20% |
| 2025 | 118 · -0.40 · -47.5 · 14% |
| 2026 | 92 · -0.11 · -9.8 · 18% |

By market (primary):

| Market | Set | Trades · avg R · total · win |
|---|---|---|
| GBPUSD | main | 25 · +0.42 · +10.5 · 28% |
| XAUUSD | main | 34 · -0.61 · -20.8 · 9% |
| EURUSD | fresh | 32 · +0.17 · +5.6 · 22% |
| XAGUSD | fresh | 12 · -0.69 · -8.3 · 8% |
| USDCHF | other | 20 · -0.41 · -8.1 · 15% |
| GBPAUD | other | 26 · +0.00 · +0.1 · 27% |
| AUDJPY | other | 27 · -0.68 · -18.4 · 7% |
| EURNZD | other | 23 · +0.32 · +7.5 · 30% |
| EURCAD | other | 16 · -0.34 · -5.5 · 19% |
| USDJPY | new | 26 · -0.85 · -22.0 · 4% |
| AUDUSD | new | 31 · +0.05 · +1.7 · 23% |
| GBPJPY | new | 19 · -0.34 · -6.5 · 16% |
| EURJPY | new | 22 · -0.81 · -17.9 · 5% |
| USDCAD | new | 27 · -0.64 · -17.3 · 7% |
| NZDUSD | new | 24 · -0.57 · -13.7 · 8% |
| EURGBP | new | 14 · -0.32 · -4.5 · 14% |
| GBPCHF | new | 24 · +0.92 · +22.1 · 42% |
| GBPNZD | new | 23 · -0.58 · -13.3 · 13% |
| AUDCHF | new | 15 · -0.87 · -13.0 · 7% |
| NZDCHF | new | 11 · +0.41 · +4.5 · 27% |
| GBPCAD | new | 20 · +0.47 · +9.4 · 30% |
| CADJPY | new | 23 · -0.84 · -19.3 · 4% |
| CADCHF | new | 17 · +0.08 · +1.3 · 29% |
| AUDCAD | new | 22 · +0.15 · +3.3 · 23% |
