# Spec v56 result: weekly / monthly CRT as a direction bias for the third candle

Spec: `docs/spec-v56-crt-htf-bias.md` (written before the run). After spread.

A weekly CRT bias was active for 19% of replay trades, a monthly one for 17%.

## Live-scanner replay (Jun 2022 - Nov 2026, 8 pairs; sets main GBP/USD + gold, fresh EUR/USD, other five pairs)

Cells: trades · win rate · avg R · total R (all sets together).

| Strategy | Filter | All | Kept | Skipped | Passes |
|---|---|---|---|---|---|
| CRT | weekly CRT, not against | 1285 · 26% · +0.05 · +67.3R | 1165 · 26% · +0.06 · +64.3R | 120 · 27% · +0.02 · +3.0R | no |
| CRT | weekly CRT, with only | 1285 · 26% · +0.05 · +67.3R | 128 · 26% · +0.28 · +36.2R | 1157 · 26% · +0.03 · +31.1R | no |
| CRT | monthly CRT, not against | 1285 · 26% · +0.05 · +67.3R | 1161 · 26% · +0.08 · +95.1R | 124 · 23% · -0.22 · -27.8R | no |
| CRT | monthly CRT, with only | 1285 · 26% · +0.05 · +67.3R | 117 · 21% · -0.19 · -22.5R | 1168 · 26% · +0.08 · +89.8R | no |
| CRT | weekly + monthly CRT agree, with only | 1285 · 26% · +0.05 · +67.3R | 11 · 9% · -0.84 · -9.3R | 1274 · 26% · +0.06 · +76.6R | no |
| Order block | weekly CRT, not against | 92 · 24% · -0.07 · -6.4R | 78 · 23% · -0.11 · -8.4R | 14 · 29% · +0.14 · +2.0R | no |
| Order block | weekly CRT, with only | 92 · 24% · -0.07 · -6.4R | 7 · 14% · -0.43 · -3.0R | 85 · 25% · -0.04 · -3.4R | no |
| Order block | monthly CRT, not against | 92 · 24% · -0.07 · -6.4R | 84 · 24% · -0.07 · -6.0R | 8 · 25% · -0.05 · -0.4R | **YES** |
| Order block | monthly CRT, with only | 92 · 24% · -0.07 · -6.4R | 4 · 25% · +0.00 · +0.0R | 88 · 24% · -0.07 · -6.4R | no |
| Order block | weekly + monthly CRT agree, with only | 92 · 24% · -0.07 · -6.4R | 1 · 0% · -1.00 · -1.0R | 91 · 24% · -0.06 · -5.4R | no |
| IRL/ERL | weekly CRT, not against | 108 · 38% · +0.45 · +48.2R | 97 · 36% · +0.36 · +35.2R | 11 · 55% · +1.18 · +13.0R | no |
| IRL/ERL | weekly CRT, with only | 108 · 38% · +0.45 · +48.2R | 8 · 50% · +0.68 · +5.5R | 100 · 37% · +0.43 · +42.8R | no |
| IRL/ERL | monthly CRT, not against | 108 · 38% · +0.45 · +48.2R | 95 · 37% · +0.39 · +37.5R | 13 · 46% · +0.83 · +10.8R | no |
| IRL/ERL | monthly CRT, with only | 108 · 38% · +0.45 · +48.2R | 7 · 29% · +0.14 · +1.0R | 101 · 39% · +0.47 · +47.2R | no |
| IRL/ERL | weekly + monthly CRT agree, with only | 108 · 38% · +0.45 · +48.2R | 1 · 0% · -1.00 · -1.0R | 107 · 38% · +0.46 · +49.2R | no |
| Toni | weekly CRT, not against | 1048 · 29% · -0.10 · -101.1R | 942 · 29% · -0.10 · -91.6R | 106 · 33% · -0.09 · -9.5R | no |
| Toni | weekly CRT, with only | 1048 · 29% · -0.10 · -101.1R | 82 · 29% · -0.12 · -9.8R | 966 · 29% · -0.09 · -91.3R | no |
| Toni | monthly CRT, not against | 1048 · 29% · -0.10 · -101.1R | 932 · 29% · -0.12 · -108.1R | 116 · 30% · +0.06 · +7.0R | no |
| Toni | monthly CRT, with only | 1048 · 29% · -0.10 · -101.1R | 53 · 23% · -0.31 · -16.4R | 995 · 30% · -0.09 · -84.7R | no |
| Toni | weekly + monthly CRT agree, with only | 1048 · 29% · -0.10 · -101.1R | 5 · 20% · -0.68 · -3.4R | 1043 · 29% · -0.09 · -97.7R | no |
| Lingard | weekly CRT, not against | 56 · 27% · +0.42 · +23.7R | 51 · 29% · +0.56 · +28.7R | 5 · 0% · -1.00 · -5.0R | **YES** |
| Lingard | weekly CRT, with only | 56 · 27% · +0.42 · +23.7R | 3 · 0% · -1.00 · -3.0R | 53 · 28% · +0.50 · +26.7R | no |
| Lingard | monthly CRT, not against | 56 · 27% · +0.42 · +23.7R | 55 · 27% · +0.45 · +24.7R | 1 · 0% · -1.00 · -1.0R | **YES** |
| Lingard | monthly CRT, with only | 56 · 27% · +0.42 · +23.7R | 3 · 33% · +0.64 · +1.9R | 53 · 26% · +0.41 · +21.7R | no |
| Lingard | weekly + monthly CRT agree, with only | 56 · 27% · +0.42 · +23.7R | 0 | 56 · 27% · +0.42 · +23.7R | no |
| Ore's model | weekly CRT, not against | 75 · 32% · +0.28 · +21.0R | 66 · 32% · +0.27 · +18.0R | 9 · 33% · +0.33 · +3.0R | no |
| Ore's model | weekly CRT, with only | 75 · 32% · +0.28 · +21.0R | 10 · 30% · +0.20 · +2.0R | 65 · 32% · +0.29 · +19.0R | no |
| Ore's model | monthly CRT, not against | 75 · 32% · +0.28 · +21.0R | 71 · 34% · +0.35 · +25.0R | 4 · 0% · -1.00 · -4.0R | **YES** |
| Ore's model | monthly CRT, with only | 75 · 32% · +0.28 · +21.0R | 7 · 29% · +0.14 · +1.0R | 68 · 32% · +0.29 · +20.0R | no |
| Ore's model | weekly + monthly CRT agree, with only | 75 · 32% · +0.28 · +21.0R | 1 · 0% · -1.00 · -1.0R | 74 · 32% · +0.30 · +22.0R | no |

## Backtest trades, smart-money strategies (main GBP/USD + gold, fresh EUR/USD + silver, other five pairs)

Cells: trades · win rate · avg R · total R (all sets together).

| Strategy | Filter | All | Kept | Skipped | Passes |
|---|---|---|---|---|---|
| Order block | weekly CRT, not against | 120 · 27% · -0.05 · -6.2R | 103 · 26% · -0.06 · -6.2R | 17 · 29% · +0.01 · +0.1R | no |
| Order block | weekly CRT, with only | 120 · 27% · -0.05 · -6.2R | 10 · 20% · -0.20 · -2.0R | 110 · 27% · -0.04 · -4.2R | no |
| Order block | monthly CRT, not against | 120 · 27% · -0.05 · -6.2R | 110 · 26% · -0.06 · -6.4R | 10 · 30% · +0.02 · +0.2R | **YES** |
| Order block | monthly CRT, with only | 120 · 27% · -0.05 · -6.2R | 7 · 14% · -0.47 · -3.3R | 113 · 27% · -0.03 · -2.9R | no |
| Order block | weekly + monthly CRT agree, with only | 120 · 27% · -0.05 · -6.2R | 1 · 0% · -1.00 · -1.0R | 119 · 27% · -0.04 · -5.2R | no |
| IRL/ERL | weekly CRT, not against | 137 · 39% · +0.37 · +50.3R | 123 · 37% · +0.27 · +32.8R | 14 · 57% · +1.25 · +17.5R | no |
| IRL/ERL | weekly CRT, with only | 137 · 39% · +0.37 · +50.3R | 10 · 50% · +0.76 · +7.6R | 127 · 38% · +0.34 · +42.7R | no |
| IRL/ERL | monthly CRT, not against | 137 · 39% · +0.37 · +50.3R | 123 · 37% · +0.32 · +39.0R | 14 · 57% · +0.81 · +11.3R | no |
| IRL/ERL | monthly CRT, with only | 137 · 39% · +0.37 · +50.3R | 9 · 22% · -0.19 · -1.7R | 128 · 40% · +0.41 · +52.0R | no |
| IRL/ERL | weekly + monthly CRT agree, with only | 137 · 39% · +0.37 · +50.3R | 1 · 0% · -1.00 · -1.0R | 136 · 39% · +0.38 · +51.3R | no |
| Toni | weekly CRT, not against | 1399 · 32% · -0.07 · -93.8R | 1271 · 31% · -0.07 · -91.6R | 128 · 38% · -0.02 · -2.2R | no |
| Toni | weekly CRT, with only | 1399 · 32% · -0.07 · -93.8R | 111 · 34% · -0.05 · -6.1R | 1288 · 32% · -0.07 · -87.7R | no |
| Toni | monthly CRT, not against | 1399 · 32% · -0.07 · -93.8R | 1245 · 32% · -0.07 · -91.4R | 154 · 32% · -0.02 · -2.4R | no |
| Toni | monthly CRT, with only | 1399 · 32% · -0.07 · -93.8R | 70 · 26% · -0.21 · -14.4R | 1329 · 32% · -0.06 · -79.4R | no |
| Toni | weekly + monthly CRT agree, with only | 1399 · 32% · -0.07 · -93.8R | 8 · 25% · -0.52 · -4.1R | 1391 · 32% · -0.06 · -89.7R | no |
| Lingard | weekly CRT, not against | 78 · 27% · +0.28 · +21.8R | 72 · 28% · +0.35 · +25.3R | 6 · 17% · -0.58 · -3.5R | **YES** |
| Lingard | weekly CRT, with only | 78 · 27% · +0.28 · +21.8R | 5 · 20% · +0.13 · +0.7R | 73 · 27% · +0.29 · +21.1R | no |
| Lingard | monthly CRT, not against | 78 · 27% · +0.28 · +21.8R | 74 · 27% · +0.27 · +20.3R | 4 · 25% · +0.38 · +1.5R | no |
| Lingard | monthly CRT, with only | 78 · 27% · +0.28 · +21.8R | 5 · 20% · -0.57 · -2.8R | 73 · 27% · +0.34 · +24.6R | no |
| Lingard | weekly + monthly CRT agree, with only | 78 · 27% · +0.28 · +21.8R | 1 · 0% · -1.00 · -1.0R | 77 · 27% · +0.30 · +22.8R | no |
| Ore's model | weekly CRT, not against | 106 · 38% · +0.40 · +42.0R | 94 · 36% · +0.34 · +31.5R | 12 · 50% · +0.88 · +10.5R | no |
| Ore's model | weekly CRT, with only | 106 · 38% · +0.40 · +42.0R | 11 · 36% · +0.36 · +4.0R | 95 · 38% · +0.40 · +38.0R | no |
| Ore's model | monthly CRT, not against | 106 · 38% · +0.40 · +42.0R | 100 · 39% · +0.44 · +44.3R | 6 · 17% · -0.38 · -2.3R | **YES** |
| Ore's model | monthly CRT, with only | 106 · 38% · +0.40 · +42.0R | 8 · 50% · +0.78 · +6.3R | 98 · 37% · +0.36 · +35.7R | no |
| Ore's model | weekly + monthly CRT agree, with only | 106 · 38% · +0.40 · +42.0R | 1 · 0% · -1.00 · -1.0R | 105 · 38% · +0.41 · +43.0R | no |

## Filters that pass

| Trades | Strategy | Filter | Main avg R (n) | Fresh | Other |
|---|---|---|---|---|---|
| replay | Order block | monthly CRT, not against | -0.62 → -0.62 (21→21) | +0.06 → +0.06 (8→8) | +0.10 → +0.12 (63→55) |
| replay | Lingard | weekly CRT, not against | +0.03 → +0.12 (13→12) | +1.00 → +1.00 (12→12) | +0.36 → +0.57 (31→27) |
| replay | Lingard | monthly CRT, not against | +0.03 → +0.03 (13→13) | +1.00 → +1.18 (12→11) | +0.36 → +0.36 (31→31) |
| replay | Ore's model | monthly CRT, not against | +0.60 → +0.60 (20→20) | -0.08 → +0.00 (13→12) | +0.24 → +0.33 (42→39) |
| backtest | Order block | monthly CRT, not against | -0.52 → -0.52 (24→24) | -0.13 → -0.13 (23→23) | +0.13 → +0.15 (73→63) |
| backtest | Lingard | weekly CRT, not against | -0.31 → -0.26 (15→14) | +0.49 → +0.49 (27→27) | +0.37 → +0.51 (36→31) |
| backtest | Ore's model | monthly CRT, not against | +0.66 → +0.66 (25→25) | +0.60 → +0.68 (23→22) | +0.20 → +0.24 (58→53) |

**Primary (weekly CRT, not against, replay): passes for Lingard.**
