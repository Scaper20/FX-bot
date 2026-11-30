# Spec v60 Phase 1: the instruments

Spec: `docs/spec-v60-deep-review.md`. Nov 2021 - Nov 2026 (Twelve Data pairs from mid-2022), GMT+0 candles. Spread = the cost assumption used in every backtest.

## How expensive and how 'trendy' each market is

Spread as % of a typical candle (median ATR 14). Variance ratio: above 1 = moves tend to continue, below 1 = they tend to snap back (6-candle returns vs 1-candle).

| Market | Spread % of M5 / M15 / H1 / H4 candle | Variance ratio M15 / H1 / H4 / D1 | D1 range % of price | D1 MSS a year | D1 trend follows through 5 days | D1 ranging (Ore's rule) |
|---|---|---|---|---|---|---|
| GBPUSD | 24 / 13 / 6 / 3.0 | 0.94 / 0.96 / 0.97 / 0.92 | 0.59 | 7.3 | 48% | 12% |
| XAUUSD | 15 / 8 / 4 / 2.1 | 0.98 / 0.98 / 1.07 / 0.90 | 1.22 | 6.1 | 56% | 11% |
| EURUSD | 31 / 17 / 8 / 3.8 | 0.95 / 0.96 / 0.97 / 0.94 | 0.55 | 5.9 | 48% | 14% |
| XAGUSD | 61 / 35 / 17 / 9.0 | 0.98 / 0.95 / 1.05 / 0.89 | 2.42 | 4.0 | 55% | 17% |
| USDCHF | 43 / 26 / 13 / 6.4 | 0.94 / 0.96 / 1.00 / 0.98 | 0.60 | 5.5 | 47% | 9% |
| GBPAUD | 34 / 19 / 10 / 4.9 | 0.92 / 0.98 / 0.96 / 0.89 | 0.58 | 5.9 | 46% | 21% |
| AUDJPY | 40 / 23 / 11 / 5.5 | 0.98 / 0.98 / 0.95 / 0.90 | 0.80 | 3.2 | 49% | 21% |
| EURNZD | 46 / 27 / 14 / 6.9 | 0.90 / 0.94 / 0.97 / 0.90 | 0.59 | 1.4 | 49% | 32% |
| EURCAD | 51 / 30 / 15 / 7.7 | 0.90 / 0.94 / 0.95 / 0.90 | 0.48 | 4.9 | 47% | 20% |

## When each market moves (share of the average day's H1 range)

| Market | Asia 00-07 UTC | London 07-12 | New York 12-21 | Late 21-24 | Busiest hour (UTC) |
|---|---|---|---|---|---|
| GBPUSD | 21% | 26% | 45% | 7% | 14:00 |
| XAUUSD | 27% | 19% | 44% | 10% | 13:00 |
| EURUSD | 22% | 25% | 46% | 7% | 14:00 |
| XAGUSD | 28% | 19% | 44% | 10% | 13:00 |
| USDCHF | 22% | 25% | 45% | 9% | 14:00 |
| GBPAUD | 28% | 23% | 38% | 11% | 14:00 |
| AUDJPY | 31% | 21% | 38% | 10% | 14:00 |
| EURNZD | 28% | 22% | 38% | 12% | 14:00 |
| EURCAD | 20% | 24% | 47% | 9% | 14:00 |

## Each strategy on each market: live-scanner replay (Jun 2022 - Nov 2026, live rules)

Cells: trades · avg R after spread, before 2024 / from 2024. **Misfit** = loses in both halves with at least 15 trades in each (the pre-registered rule).

| Market | CRT | Ore's model | IRL/ERL | Toni | Lingard | Order block |
|---|---|---|---|---|---|---|
| GBPUSD | 57 · -0.00 / 107 · -0.22 **misfit** | — / 7 · +0.71 | 6 · +1.00 / 9 · +0.78 | 57 · +0.22 / 84 · +0.08 | 3 · -1.00 / 4 · +1.06 | 8 · -1.00 / 5 · -0.20 |
| XAUUSD | 50 · -0.00 / 130 · +0.58 | 6 · +0.33 / 7 · +0.71 | 2 · +1.00 / 4 · -1.00 | 57 · -0.33 / 71 · -0.28 **misfit** | 3 · -1.00 / 3 · +0.71 | 3 · +0.33 / 5 · -1.00 |
| EURUSD | 49 · +0.74 / 131 · -0.03 | 7 · -0.43 / 6 · +0.33 | 4 · +1.00 / 9 · -0.11 | 51 · -0.43 / 81 · -0.37 **misfit** | 5 · +2.60 / 7 · -0.14 | 6 · +0.41 / 2 · -1.00 |
| USDCHF | 39 · +0.18 / 93 · -0.03 | — / 10 · +0.20 | 7 · +0.71 / 9 · +0.39 | 37 · +0.01 / 70 · -0.56 | 2 · +2.15 / 7 · +0.71 | 8 · +0.50 / 9 · -0.56 |
| GBPAUD | 54 · -0.19 / 117 · -0.10 **misfit** | 3 · +0.33 / 7 · -1.00 | 1 · +3.00 / 9 · +0.89 | 47 · +0.06 / 80 · +0.02 | 2 · +2.00 / 2 · -1.00 | 4 · +0.00 / 5 · +0.60 |
| AUDJPY | 63 · -0.43 / 110 · +0.35 | 2 · -1.00 / 7 · +1.29 | 4 · +1.00 / 8 · +0.00 | 51 · +0.40 / 79 · -0.07 | 2 · -1.00 / 1 · -1.00 | 3 · +1.67 / 11 · -0.64 |
| EURNZD | 47 · +0.11 / 92 · -0.21 | 1 · -1.00 / 4 · +1.00 | 7 · +0.14 / 12 · +0.63 | 55 · -0.36 / 94 · +0.18 | — / 6 · +2.00 | 3 · +0.33 / 10 · +0.72 |
| EURCAD | 50 · +0.06 / 96 · +0.02 | 2 · +1.00 / 6 · +0.33 | 6 · -0.33 / 11 · +0.38 | 48 · +0.03 / 86 · -0.09 | 4 · -1.00 / 5 · -1.00 | 4 · -1.00 / 6 · +0.33 |

## Each smart-money strategy on each market: backtest (Nov 2021 - Nov 2026, live rules)

Cells: trades · avg R, before 2024 / from 2024; then the median stop in spreads and in ATRs of the entry timeframe.

| Market | Ore's model | IRL/ERL | Toni | Lingard | Order block |
|---|---|---|---|---|---|
| GBPUSD | 4 · -0.19 / 7 · +0.71<br>stop 8 spreads, 1.0 ATR | 9 · +0.72 / 9 · +0.72<br>stop 26 spreads, 1.5 ATR | 69 · +0.09 / 86 · +0.13<br>stop 16 spreads, 0.8 ATR | 5 · -1.00 / 4 · +0.96<br>stop 33 spreads, 1.0 ATR | 10 · -1.00 / 5 · -0.25<br>stop 38 spreads, 1.9 ATR |
| XAUUSD | 7 · +1.07 / 7 · +0.67<br>stop 11 spreads, 1.2 ATR | 2 · +1.00 / 4 · -1.00<br>stop 36 spreads, 1.4 ATR | 72 · -0.24 / 76 · -0.23 **misfit**<br>stop 21 spreads, 0.7 ATR | 3 · -1.00 / 3 · -0.16<br>stop 34 spreads, 0.8 ATR | 3 · +0.29 / 6 · -0.36<br>stop 35 spreads, 1.2 ATR |
| EURUSD | 9 · -0.14 / 6 · +0.26<br>stop 13 spreads, 1.5 ATR | 5 · +1.37 / 9 · -0.11<br>stop 21 spreads, 1.4 ATR | 65 · -0.43 / 82 · -0.25 **misfit**<br>stop 11 spreads, 0.8 ATR | 7 · +2.31 / 8 · -0.25<br>stop 22 spreads, 0.9 ATR | 9 · +0.47 / 2 · -1.00<br>stop 23 spreads, 1.6 ATR |
| XAGUSD | 4 · +1.55 / 4 · +1.86<br>stop 10 spreads, 1.8 ATR | 10 · +0.06 / 8 · -0.43<br>stop 7 spreads, 1.8 ATR | 79 · -0.17 / 107 · +0.04<br>stop 7 spreads, 1.2 ATR | 7 · -1.00 / 5 · +1.22<br>stop 10 spreads, 1.0 ATR | 8 · -0.28 / 4 · -0.77<br>stop 8 spreads, 1.9 ATR |
| USDCHF | — / 11 · +0.33<br>stop 5 spreads, 1.8 ATR | 8 · +0.96 / 9 · +0.43<br>stop 9 spreads, 1.4 ATR | 51 · +0.08 / 76 · -0.40<br>stop 8 spreads, 0.9 ATR | 3 · +0.87 / 7 · +0.96<br>stop 16 spreads, 1.2 ATR | 10 · +0.73 / 9 · -0.56<br>stop 13 spreads, 1.7 ATR |
| GBPAUD | 7 · +0.67 / 7 · -1.00<br>stop 8 spreads, 1.6 ATR | 4 · +1.72 / 9 · +0.79<br>stop 18 spreads, 1.6 ATR | 67 · +0.13 / 84 · +0.01<br>stop 10 spreads, 1.0 ATR | 3 · +0.88 / 2 · -1.00<br>stop 15 spreads, 0.9 ATR | 4 · -0.05 / 5 · +0.50<br>stop 18 spreads, 1.5 ATR |
| AUDJPY | 5 · -0.31 / 7 · +1.13<br>stop 7 spreads, 1.9 ATR | 4 · +0.84 / 8 · +0.00<br>stop 13 spreads, 1.4 ATR | 74 · +0.25 / 82 · -0.07<br>stop 9 spreads, 0.9 ATR | 3 · -0.06 / 1 · -1.00<br>stop 24 spreads, 1.1 ATR | 5 · +0.50 / 11 · -0.64<br>stop 12 spreads, 1.3 ATR |
| EURNZD | 5 · -1.00 / 5 · +0.38<br>stop 6 spreads, 1.5 ATR | 10 · +0.08 / 12 · +0.50<br>stop 11 spreads, 1.6 ATR | 73 · -0.44 / 99 · +0.04<br>stop 6 spreads, 0.9 ATR | — / 6 · +1.55<br>stop 17 spreads, 1.4 ATR | 8 · +0.91 / 10 · +0.56<br>stop 13 spreads, 1.7 ATR |
| EURCAD | 5 · +1.25 / 6 · +0.14<br>stop 7 spreads, 1.8 ATR | 6 · -0.33 / 11 · +0.22<br>stop 14 spreads, 2.1 ATR | 68 · +0.37 / 89 · -0.13<br>stop 7 spreads, 1.0 ATR | 6 · +0.01 / 5 · -1.00<br>stop 17 spreads, 1.1 ATR | 5 · -1.00 / 6 · +0.26<br>stop 11 spreads, 1.9 ATR |

## Misfits (pre-registered rule)

- GBPUSD · CRT: before 2024 57 · -0.00, from 2024 107 · -0.22
- XAUUSD · Toni: before 2024 57 · -0.33, from 2024 71 · -0.28
- EURUSD · Toni: before 2024 51 · -0.43, from 2024 81 · -0.37
- GBPAUD · CRT: before 2024 54 · -0.19, from 2024 117 · -0.10
- XAUUSD · Toni (backtest): before 2024 72 · -0.24, from 2024 76 · -0.23
- EURUSD · Toni (backtest): before 2024 65 · -0.43, from 2024 82 · -0.25
