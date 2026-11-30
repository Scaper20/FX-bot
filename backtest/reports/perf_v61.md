# Performance of every strategy under the current live rules (engine v2.13)

Replay of the live scanner, every 15 minutes, 8 live pairs, 01 Jun 2022 - 18 Nov 2026; same tracker as live, after spreads. Old rules = the spec v47 replay (before spec v60) over the same dates.

## Now (engine v2.13)

| Strategy | Trades | Win | Avg R | Total R | Worst drawdown (R) | Worst losing run |
|---|---|---|---|---|---|---|
| Ore's model | 75 | 32% | +0.28 | +21.0 | 6.0 | 6 |
| IRL/ERL | 108 | 38% | +0.45 | +48.2 | 8.0 | 7 |
| Lingard | 56 | 27% | +0.42 | +23.7 | 10.0 | 10 |
| CRT | 408 | 30% | +0.46 | +188.8 | 17.8 | 11 |
| Toni (paused) | 1049 | 29% | -0.10 | -102.1 | 104.6 | 19 |
| Order block (paused) | 92 | 24% | -0.07 | -6.4 | 15.4 | 14 |
| **All active strategies** | 647 | 31% | +0.44 | +281.7 | 18.6 | 12 |
| Prop plan (Ore's model + IRL/ERL) | 183 | 36% | +0.38 | +69.2 | 9.0 | 8 |

## Before spec v60 (old rules, same dates)

| Strategy | Trades | Win | Avg R | Total R | Worst drawdown (R) | Worst losing run |
|---|---|---|---|---|---|---|
| Ore's model | 75 | 32% | +0.28 | +21.0 | 6.0 | 6 |
| IRL/ERL | 108 | 38% | +0.45 | +48.2 | 8.0 | 7 |
| Lingard | 56 | 27% | +0.42 | +23.7 | 10.0 | 10 |
| CRT | 1285 | 26% | +0.05 | +67.3 | 78.6 | 18 |
| Toni | 1048 | 29% | -0.10 | -101.1 | 104.6 | 19 |
| Order block | 92 | 24% | -0.07 | -6.4 | 15.4 | 14 |
| **All six strategies (as live before)** | 2664 | 28% | +0.02 | +52.8 | 82.1 | 25 |

## Active strategies by year

| Year | Ore's model | IRL/ERL | Lingard | CRT | All active |
|---|---|---|---|---|---|
| 2022 | 9 · -0.56 · -5.0 | 17 · +0.18 · +3.0 | 6 · -1.00 · -6.0 | 45 · +0.32 · +14.2 | 77 · +0.08 · +6.2 |
| 2023 | 12 · +0.33 · +4.0 | 20 · +1.00 · +20.0 | 15 · +1.02 · +15.3 | 79 · +0.68 · +54.1 | 126 · +0.74 · +93.4 |
| 2024 | 16 · +0.75 · +12.0 | 20 · +0.40 · +7.9 | 13 · +0.56 · +7.2 | 101 · +0.27 · +27.8 | 150 · +0.37 · +54.9 |
| 2025 | 23 · +0.22 · +5.0 | 27 · +0.47 · +12.7 | 14 · +0.29 · +4.0 | 93 · +0.66 · +61.4 | 157 · +0.53 · +83.1 |
| 2026 | 15 · +0.33 · +5.0 | 24 · +0.19 · +4.6 | 8 · +0.39 · +3.1 | 90 · +0.35 · +31.4 | 137 · +0.32 · +44.1 |

## Active strategies by pair

| Pair | Ore's model | IRL/ERL | Lingard | CRT | All active |
|---|---|---|---|---|---|
| GBPUSD | 7 · +0.71 · +5.0 | 15 · +0.87 · +13.0 | 7 · +0.18 · +1.2 | 62 · +0.09 · +5.8 | 91 · +0.27 · +25.0 |
| XAUUSD | 13 · +0.54 · +7.0 | 6 · -0.33 · -2.0 | 6 · -0.14 · -0.9 | 76 · +0.85 · +64.5 | 101 · +0.68 · +68.7 |
| EURUSD | 13 · -0.08 · -1.0 | 13 · +0.23 · +3.0 | 12 · +1.00 · +12.0 | 66 · +0.44 · +29.3 | 104 · +0.42 · +43.3 |
| USDCHF | 10 · +0.20 · +2.0 | 16 · +0.53 · +8.5 | 9 · +1.03 · +9.3 | 49 · +0.37 · +18.3 | 84 · +0.45 · +38.1 |
| GBPAUD | 10 · -0.60 · -6.0 | 10 · +1.10 · +11.0 | 4 · +0.50 · +2.0 | — | 24 · +0.29 · +7.0 |
| AUDJPY | 9 · +0.78 · +7.0 | 12 · +0.33 · +4.0 | 3 · -1.00 · -3.0 | 65 · +0.43 · +27.9 | 89 · +0.40 · +35.9 |
| EURNZD | 5 · +0.60 · +3.0 | 19 · +0.45 · +8.5 | 6 · +2.00 · +12.0 | 46 · +0.53 · +24.2 | 76 · +0.63 · +47.7 |
| EURCAD | 8 · +0.50 · +4.0 | 17 · +0.13 · +2.2 | 9 · -1.00 · -9.0 | 44 · +0.43 · +18.9 | 78 · +0.21 · +16.1 |

Biggest 5 winners of the active strategies: +31.1R, +26.6R, +14.9R, +12.8R, +12.4R; without them: +0.29R a trade, +184.0R total.
