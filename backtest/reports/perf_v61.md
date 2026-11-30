# Performance of every strategy under the current live rules (engine v2.13)

Replay of the live scanner, every 15 minutes, 8 live pairs, 02 Jan 2025 - 18 Nov 2026; same tracker as live, after spreads. Old rules = the spec v47 replay (before spec v60) over the same dates.

## Now (engine v2.13)

| Strategy | Trades | Win | Avg R | Total R | Worst drawdown (R) | Worst losing run |
|---|---|---|---|---|---|---|
| Ore's model | 38 | 32% | +0.26 | +10.0 | 6.0 | 6 |
| IRL/ERL | 51 | 35% | +0.34 | +17.3 | 7.0 | 7 |
| Lingard | 22 | 23% | +0.32 | +7.1 | 10.0 | 10 |
| CRT | 183 | 30% | +0.51 | +92.7 | 17.5 | 8 |
| Toni (paused) | 446 | 29% | -0.12 | -51.9 | 64.1 | 19 |
| Order block (paused) | 34 | 18% | -0.31 | -10.4 | 15.4 | 14 |
| **All active strategies** | 294 | 31% | +0.43 | +127.2 | 12.1 | 12 |
| Prop plan (Ore's model + IRL/ERL) | 89 | 34% | +0.31 | +27.3 | 9.0 | 8 |

## Before spec v60 (old rules, same dates)

| Strategy | Trades | Win | Avg R | Total R | Worst drawdown (R) | Worst losing run |
|---|---|---|---|---|---|---|
| Ore's model | 38 | 32% | +0.26 | +10.0 | 6.0 | 6 |
| IRL/ERL | 51 | 35% | +0.34 | +17.3 | 7.0 | 7 |
| Lingard | 22 | 23% | +0.32 | +7.1 | 10.0 | 10 |
| CRT | 595 | 24% | +0.07 | +40.2 | 79.6 | 18 |
| Toni | 445 | 29% | -0.11 | -50.9 | 64.1 | 19 |
| Order block | 34 | 18% | -0.31 | -10.4 | 15.4 | 14 |
| **All six strategies (as live before)** | 1185 | 26% | +0.01 | +13.3 | 82.1 | 25 |

## Active strategies by year

| Year | Ore's model | IRL/ERL | Lingard | CRT | All active |
|---|---|---|---|---|---|
| 2025 | 23 · +0.22 · +5.0 | 27 · +0.47 · +12.7 | 14 · +0.29 · +4.0 | 93 · +0.66 · +61.4 | 157 · +0.53 · +83.1 |
| 2026 | 15 · +0.33 · +5.0 | 24 · +0.19 · +4.6 | 8 · +0.39 · +3.1 | 90 · +0.35 · +31.4 | 137 · +0.32 · +44.1 |

## Active strategies by pair

| Pair | Ore's model | IRL/ERL | Lingard | CRT | All active |
|---|---|---|---|---|---|
| GBPUSD | 5 · +0.60 · +3.0 | 8 · +1.00 · +8.0 | 3 · +1.00 · +3.0 | 31 · +0.41 · +12.7 | 47 · +0.57 · +26.7 |
| XAUUSD | 6 · +0.33 · +2.0 | 3 · -1.00 · -3.0 | 2 · +1.57 · +3.1 | 45 · +1.60 · +72.0 | 56 · +1.32 · +74.1 |
| EURUSD | 3 · +0.33 · +1.0 | 7 · +0.14 · +1.0 | 6 · +0.00 · +0.0 | 26 · -0.25 · -6.5 | 42 · -0.11 · -4.5 |
| USDCHF | 9 · +0.33 · +3.0 | 8 · +0.39 · +3.1 | 3 · -1.00 · -3.0 | 18 · -0.59 · -10.7 | 38 · -0.20 · -7.6 |
| GBPAUD | 5 · -1.00 · -5.0 | 5 · +0.80 · +4.0 | 1 · -1.00 · -1.0 | — | 11 · -0.18 · -2.0 |
| AUDJPY | 3 · +0.33 · +1.0 | 4 · -1.00 · -4.0 | 1 · -1.00 · -1.0 | 24 · +0.78 · +18.8 | 32 · +0.46 · +14.8 |
| EURNZD | 2 · +1.00 · +2.0 | 9 · +0.89 · +8.0 | 4 · +2.00 · +8.0 | 17 · -0.32 · -5.4 | 32 · +0.40 · +12.7 |
| EURCAD | 5 · +0.60 · +3.0 | 7 · +0.03 · +0.2 | 2 · -1.00 · -2.0 | 22 · +0.54 · +11.8 | 36 · +0.36 · +13.0 |

Biggest 5 winners of the active strategies: +31.1R, +26.6R, +12.4R, +11.4R, +10.4R; without them: +0.12R a trade, +35.2R total.
