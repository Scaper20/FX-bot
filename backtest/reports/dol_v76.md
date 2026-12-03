# Spec v76: draw on liquidity (the X post's model, DOL targets, DOL map)

Spec: `docs/spec-v76-draw-on-liquidity.md` (written before the run). After spread. Cells: trades · avg R · total R · win rate. z = wins vs chance (risk / (risk + reward)). t = pooled t-statistic.

## Part A: the model as written (primary: market at the M5 close, nearest DOL >= 3R, D1 + H4 bias)

| Set | Trades · avg R · total · win |
|---|---|
| main | 172 · +0.15 · +25.5 · 27% |
| fresh | 147 · -0.01 · -2.0 · 24% |
| other | 459 · -0.12 · -56.9 · 22% |
| new | 1236 · -0.08 · -93.7 · 22% |
| all 24 markets | 2014 · -0.06 · -127.1 · 23% |

Before 2024 759 · -0.01 · -7.1 · 24%; from 2024 1255 · -0.10 · -120.0 · 22%; t -1.59; z +1.2; average reward:risk 3.7; target hit 21.4% vs chance 21.6%.

**Primary FAILS** (pre-registered test).

By year:

| Year | Trades · avg R · total · win |
|---|---|
| 2022 | 417 · -0.06 · -24.3 · 22% |
| 2023 | 342 · +0.05 · +17.2 · 26% |
| 2024 | 467 · -0.04 · -19.8 · 24% |
| 2025 | 501 · -0.02 · -10.8 · 24% |
| 2026 | 287 · -0.31 · -89.4 · 16% |

By killzone and by target kind:

| Group | Trades · avg R · total · win |
|---|---|
| killzone london | 1096 · -0.09 · -101.6 · 21% |
| killzone newyork | 918 · -0.03 · -25.5 · 25% |
| target Asia | 88 · -0.05 · -4.4 · 23% |
| target Data | 17 · +0.34 · +5.8 · 29% |
| target EQ D1 | 25 · +0.82 · +20.5 · 40% |
| target EQ H1 | 126 · +0.05 · +5.8 · 26% |
| target EQ H4 | 34 · +0.12 · +4.2 · 35% |
| target EQ M15 | 518 · -0.26 · -136.3 · 18% |
| target EQ W1 | 8 · +0.85 · +6.8 · 38% |
| target FVG D1 | 62 · -0.23 · -14.6 · 21% |
| target FVG H1 | 249 · -0.02 · -5.4 · 24% |
| target FVG H4 | 99 · -0.05 · -4.8 · 20% |
| target FVG M15 | 408 · +0.03 · +11.2 · 26% |
| target FVG W1 | 7 · -0.34 · -2.3 · 14% |
| target London | 84 · -0.25 · -20.6 · 19% |
| target NWOG | 1 · -1.00 · -1.0 · 0% |
| target NY | 96 · -0.11 · -10.4 · 21% |
| target PD | 72 · +0.12 · +8.6 · 26% |
| target PW | 120 · +0.08 · +10.0 · 24% |

By market:

| Market | Set | Trades · avg R · total · win |
|---|---|---|
| GBPUSD | main | 87 · +0.16 · +13.5 · 29% |
| XAUUSD | main | 85 · +0.14 · +12.0 · 25% |
| EURUSD | fresh | 88 · +0.07 · +5.9 · 24% |
| XAGUSD | fresh | 59 · -0.13 · -7.9 · 25% |
| USDCHF | other | 81 · +0.21 · +17.1 · 28% |
| GBPAUD | other | 62 · -0.31 · -19.4 · 18% |
| AUDJPY | other | 79 · -0.19 · -14.7 · 20% |
| EURNZD | other | 139 · -0.32 · -44.5 · 18% |
| EURCAD | other | 98 · +0.05 · +4.6 · 27% |
| USDJPY | new | 88 · -0.06 · -5.2 · 20% |
| AUDUSD | new | 60 · -0.46 · -27.8 · 12% |
| GBPJPY | new | 126 · -0.31 · -39.1 · 16% |
| EURJPY | new | 114 · -0.08 · -9.2 · 21% |
| USDCAD | new | 64 · -0.14 · -8.7 · 22% |
| NZDUSD | new | 41 · -0.52 · -21.5 · 12% |
| EURGBP | new | 97 · -0.09 · -8.8 · 25% |
| GBPCHF | new | 77 · +0.06 · +4.4 · 25% |
| GBPNZD | new | 81 · +0.26 · +21.0 · 31% |
| AUDCHF | new | 82 · -0.24 · -20.1 · 17% |
| NZDCHF | new | 47 · +0.21 · +10.1 · 30% |
| GBPCAD | new | 118 · -0.14 · -16.5 · 21% |
| CADJPY | new | 118 · +0.17 · +19.7 · 27% |
| CADCHF | new | 81 · +0.08 · +6.7 · 28% |
| AUDCAD | new | 42 · +0.03 · +1.3 · 26% |

## Part A variants (shown, not judged: a pass here is only a lead)

| Variant | main | fresh | other | new 15 | all | t | z | meets every test |
|---|---|---|---|---|---|---|---|---|
| primary | 172 · +0.15 · +25.5 · 27% | 147 · -0.01 · -2.0 · 24% | 459 · -0.12 · -56.9 · 22% | 1236 · -0.08 · -93.7 · 22% | 2014 · -0.06 · -127.1 · 23% | -1.59 | +1.2 | no |
| E2 FVG limit | 54 · -0.20 · -10.6 · 19% | 45 · -0.09 · -4.0 · 20% | 135 · +0.08 · +10.3 · 24% | 342 · -0.08 · -27.3 · 21% | 576 · -0.05 · -31.6 · 21% | -0.71 | +0.3 | no |
| target fixed 3R | 187 · +0.23 · +42.8 · 32% | 156 · -0.01 · -1.1 · 28% | 487 · -0.10 · -50.7 · 25% | 1327 · -0.08 · -101.1 · 25% | 2157 · -0.05 · -110.0 · 26% | -1.45 | +0.8 | no |
| target DOL >= 1R | 182 · +0.00 · +0.7 · 42% | 152 · -0.00 · -0.4 · 41% | 480 · -0.12 · -57.4 · 37% | 1306 · -0.11 · -141.9 · 38% | 2120 · -0.09 · -199.0 · 38% | -3.62 | -1.8 | no |
| DOLs W1/D1/H4 + timed + gaps | 168 · +0.20 · +33.2 · 26% | 144 · -0.06 · -8.9 · 22% | 447 · -0.03 · -11.5 · 21% | 1184 · -0.08 · -96.6 · 20% | 1943 · -0.04 · -83.7 · 21% | -0.96 | +2.7 | no |
| bias D1 only | 665 · +0.04 · +27.3 · 24% | 936 · -0.05 · -44.6 · 23% | 2392 · -0.11 · -262.8 · 22% | 5774 · -0.08 · -435.0 · 22% | 9767 · -0.07 · -715.0 · 22% | -4.06 | +1.6 | no |
| no bias (control) | 6772 · -0.05 · -324.1 · 22% | 6644 · -0.11 · -704.2 · 22% | 16162 · -0.11 · -1782.2 · 22% | 47205 · -0.14 · -6685.1 · 21% | 76783 · -0.12 · -9495.6 · 21% | -19.74 | -1.9 | no |

## Part B: live strategies, own target vs nearest DOL >= 3R (v61 replay fills, same simulator)

1788 filled trades, 76 with no DOL >= 3R (kept their own target). Own-target R here is re-scored with the backtest simulator (single target, no 50% management), so it can differ from the replay's R; both columns use the same simulator.

| Strategy | Trades | own target 2022-23 | DOL 2022-23 | own 2024-26 | DOL 2024-26 | own total R | DOL total R | DOL target passes |
|---|---|---|---|---|---|---|---|---|
| crt | 408 | +0.22 (124) | +0.08 | +0.32 (284) | +0.15 | +119.6 | +52.5 | no |
| irl_erl | 108 | +0.55 (37) | +0.59 | +0.29 (71) | +0.29 | +41.4 | +42.6 | no |
| lingard | 56 | +0.29 (21) | +0.50 | +0.48 (35) | +0.62 | +22.7 | +32.3 | yes |
| ore_poi | 75 | +0.07 (21) | -0.21 | +0.31 (54) | +0.55 | +18.4 | +25.4 | no |
| smc_ob | 92 | +0.02 (39) | +0.00 | -0.20 (53) | -0.15 | -10.0 | -7.7 | no |
| toni | 1049 | -0.09 (403) | -0.11 | -0.13 (646) | -0.14 | -118.8 | -138.1 | no |

Median reward:risk own 3.0, DOL 3.6. DOL kinds used: FVG M15 433, EQ M15 404, FVG H1 179, London 136, NY 123, Asia 90, FVG H4 75, EQ H1 74.
