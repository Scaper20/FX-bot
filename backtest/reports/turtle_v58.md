# Spec v58 result: turtle soup alone and inside every strategy

Spec: `docs/spec-v58-turtle-soup.md` (written before the run). After spread. Main = GBP/USD + gold, fresh = EUR/USD + silver (Dukascopy M1, Nov 2021 - Nov 2026); other = USD/CHF, GBP/AUD, AUD/JPY, EUR/NZD, EUR/CAD (Twelve Data M5, mid-2022 - Nov 2026).

## Part A: turtle soup on its own

Cells: trades · avg R · total R. Halves pooled (before 2024 / from 2024); z = target hits vs chance, pooled.

| TF | Entry | Target | Main | Fresh | Other | Win | Worst run | Halves | z | Passes |
|---|---|---|---|---|---|---|---|---|---|---|
| D1 | TS (primary) | 2R | 210 · +0.15 · +32.1R | 203 · -0.11 · -23.3R | 507 · +0.02 · +8.6R | 38% | 11 | +0.04 / +0.01 | +4.8 | no |
| D1 | TS | 3R | 210 · +0.09 · +19.2R | 203 · -0.16 · -31.9R | 507 · +0.05 · +24.6R | 29% | 15 | +0.08 / -0.04 | +4.2 | no |
| D1 | TS+1 | 2R | 62 · +0.07 · +4.1R | 68 · -0.19 · -12.8R | 154 · -0.09 · -13.4R | 34% | 11 | -0.07 / -0.08 | -3.0 | no |
| D1 | TS+1 | 3R | 62 · -0.00 · -0.1R | 68 · -0.27 · -18.5R | 154 · -0.09 · -13.3R | 30% | 14 | -0.12 / -0.11 | -5.1 | no |
| D1 | TS-mss | 2R | 125 · +0.05 · +6.6R | 115 · +0.00 · +0.4R | 366 · -0.07 · -27.0R | 36% | 12 | -0.06 / -0.01 | -3.5 | no |
| D1 | TS-mss | 3R | 125 · +0.00 · +0.2R | 115 · +0.06 · +6.4R | 366 · -0.02 · -7.9R | 32% | 12 | -0.01 / +0.00 | -4.5 | no |
| H4 | TS | 2R | 1059 · +0.14 · +147.8R | 1093 · -0.10 · -113.2R | 2609 · +0.05 · +131.5R | 39% | 15 | +0.04 / +0.03 | +13.1 | no |
| H4 | TS | 3R | 1059 · +0.17 · +182.5R | 1093 · -0.08 · -90.4R | 2609 · +0.05 · +131.9R | 31% | 23 | +0.06 / +0.04 | +9.5 | no |
| H4 | TS+1 | 2R | 309 · +0.00 · +1.4R | 309 · -0.19 · -59.4R | 781 · -0.05 · -39.0R | 37% | 20 | -0.05 / -0.09 | -7.3 | no |
| H4 | TS+1 | 3R | 309 · -0.01 · -3.1R | 309 · -0.21 · -63.5R | 781 · -0.07 · -57.8R | 33% | 23 | -0.06 / -0.11 | -10.5 | no |
| H4 | TS-mss | 2R | 424 · -0.06 · -24.7R | 395 · -0.04 · -14.1R | 1127 · -0.09 · -95.9R | 39% | 12 | -0.03 / -0.10 | -15.7 | no |
| H4 | TS-mss | 3R | 424 · -0.09 · -37.0R | 395 · -0.06 · -21.8R | 1127 · -0.08 · -90.9R | 37% | 13 | -0.05 / -0.10 | -17.5 | no |
| H1 | TS | 2R | 3564 · +0.09 · +319.7R | 3718 · -0.05 · -179.9R | 8938 · +0.05 · +463.8R | 40% | 16 | +0.05 / +0.03 | +22.0 | no |
| H1 | TS | 3R | 3564 · +0.12 · +430.3R | 3718 · -0.04 · -164.8R | 8938 · +0.05 · +459.6R | 33% | 21 | +0.06 / +0.03 | +12.1 | no |
| H1 | TS+1 | 2R | 1189 · -0.00 · -0.7R | 1186 · -0.06 · -74.1R | 2946 · -0.15 · -443.7R | 37% | 18 | -0.08 / -0.11 | -16.1 | no |
| H1 | TS+1 | 3R | 1189 · +0.01 · +10.6R | 1186 · -0.03 · -36.1R | 2946 · -0.14 · -424.8R | 35% | 19 | -0.07 / -0.10 | -20.1 | no |
| H1 | TS-mss | 2R | 540 · -0.10 · -53.4R | 546 · -0.08 · -43.8R | 1238 · -0.11 · -140.5R | 41% | 12 | -0.13 / -0.08 | -25.8 | no |
| H1 | TS-mss | 3R | 540 · -0.09 · -48.5R | 546 · -0.08 · -43.9R | 1238 · -0.11 · -139.0R | 40% | 12 | -0.12 / -0.08 | -25.0 | no |

## Part B: a recent turtle soup as a filter

Cells: trades · avg R · total R. 'not against' skips trades with a recent turtle soup the other way; 'with only' keeps trades with one their way.

### Live-scanner replay (8 pairs, Jun 2022 - Nov 2026)

| Strategy | Filter | Main | Fresh | Other | Passes |
|---|---|---|---|---|---|
| CRT | current | 344 · +0.15 · +51.5R | 180 · +0.18 · +31.8R | 761 · -0.02 · -16.0R | |
| | D1 not against | 319 · +0.16 · +51.1R | 164 · +0.14 · +23.0R | 708 · -0.00 · -1.1R | no |
| | D1 with only | 20 · -0.32 · -6.5R | 9 · +0.75 · +6.8R | 45 · +0.35 · +15.6R | no |
| | H4 not against | 314 · +0.16 · +49.5R | 166 · +0.24 · +39.8R | 692 · -0.02 · -15.7R | no |
| | H4 with only | 21 · -0.55 · -11.5R | 14 · -0.10 · -1.4R | 95 · -0.14 · -13.4R | no |
| Order block | current | 21 · -0.62 · -13.0R | 8 · +0.06 · +0.5R | 63 · +0.10 · +6.2R | |
| | D1 not against | 16 · -0.50 · -8.0R | 4 · +0.00 · +0.0R | 52 · +0.18 · +9.2R | no |
| | D1 with only | 1 · -1.00 · -1.0R | 0 | 1 · -1.00 · -1.0R | no |
| | H4 not against | 18 · -0.56 · -10.0R | 7 · +0.21 · +1.5R | 62 · +0.12 · +7.2R | **YES** |
| | H4 with only | 2 · -1.00 · -2.0R | 0 | 2 · -1.00 · -2.0R | no |
| IRL/ERL | current | 21 · +0.52 · +11.0R | 13 · +0.23 · +3.0R | 74 · +0.46 · +34.2R | |
| | D1 not against | 18 · +0.56 · +10.0R | 11 · +0.09 · +1.0R | 67 · +0.44 · +29.2R | no |
| | D1 with only | 0 | 1 · -1.00 · -1.0R | 1 · +3.00 · +3.0R | no |
| | H4 not against | 20 · +0.60 · +12.0R | 12 · +0.00 · +0.0R | 74 · +0.46 · +34.2R | no |
| | H4 with only | 5 · +1.40 · +7.0R | 1 · +3.00 · +3.0R | 12 · +0.27 · +3.2R | no |
| Toni | current | 269 · -0.07 · -20.1R | 132 · -0.39 · -51.8R | 647 · -0.05 · -29.2R | |
| | D1 not against | 243 · -0.15 · -35.9R | 123 · -0.45 · -55.5R | 599 · -0.02 · -13.3R | no |
| | D1 with only | 8 · +1.23 · +9.8R | 6 · -1.00 · -6.0R | 38 · -0.01 · -0.4R | no |
| | H4 not against | 239 · -0.12 · -29.0R | 116 · -0.41 · -47.4R | 561 · -0.05 · -25.6R | no |
| | H4 with only | 14 · -0.25 · -3.6R | 5 · +0.14 · +0.7R | 26 · -0.05 · -1.2R | no |
| Lingard | current | 13 · +0.03 · +0.4R | 12 · +1.00 · +12.0R | 31 · +0.36 · +11.3R | |
| | D1 not against | 11 · -0.25 · -2.8R | 11 · +1.18 · +13.0R | 26 · +0.11 · +2.9R | no |
| | D1 with only | 0 | 1 · -1.00 · -1.0R | 1 · -1.00 · -1.0R | no |
| | H4 not against | 5 · +0.65 · +3.2R | 8 · +2.00 · +16.0R | 18 · +0.68 · +12.3R | no |
| | H4 with only | 0 | 0 | 0 | no |
| Ore's model | current | 20 · +0.60 · +12.0R | 13 · -0.08 · -1.0R | 42 · +0.24 · +10.0R | |
| | D1 not against | 18 · +0.56 · +10.0R | 13 · -0.08 · -1.0R | 39 · +0.33 · +13.0R | no |
| | D1 with only | 0 | 2 · +1.00 · +2.0R | 4 · +0.00 · +0.0R | no |
| | H4 not against | 17 · +0.65 · +11.0R | 13 · -0.08 · -1.0R | 41 · +0.27 · +11.0R | **YES** |
| | H4 with only | 1 · +3.00 · +3.0R | 1 · -1.00 · -1.0R | 1 · +3.00 · +3.0R | no |

### Backtest, current rules (9 markets)

| Strategy | Filter | Main | Fresh | Other | Passes |
|---|---|---|---|---|---|
| Order block | current | 24 · -0.52 · -12.6R | 23 · -0.13 · -3.1R | 73 · +0.13 · +9.5R | |
| | D1 not against | 19 · -0.40 · -7.6R | 18 · -0.18 · -3.3R | 59 · +0.27 · +15.8R | no |
| | D1 with only | 1 · -1.00 · -1.0R | 0 | 2 · -1.00 · -2.0R | no |
| | H4 not against | 21 · -0.46 · -9.6R | 18 · +0.06 · +1.0R | 72 · +0.15 · +10.5R | **YES** |
| | H4 with only | 2 · -1.00 · -2.0R | 0 | 2 · -1.00 · -2.0R | no |
| IRL/ERL | current | 24 · +0.46 · +11.0R | 32 · +0.10 · +3.1R | 81 · +0.45 · +36.2R | |
| | D1 not against | 21 · +0.48 · +10.2R | 29 · +0.08 · +2.2R | 74 · +0.43 · +31.7R | no |
| | D1 with only | 0 | 1 · -1.00 · -1.0R | 1 · +3.00 · +3.0R | no |
| | H4 not against | 23 · +0.52 · +12.0R | 29 · +0.04 · +1.1R | 81 · +0.45 · +36.2R | no |
| | H4 with only | 5 · +1.23 · +6.2R | 4 · +0.92 · +3.7R | 13 · +0.09 · +1.1R | no |
| Toni | current | 303 · -0.06 · -18.0R | 333 · -0.17 · -57.5R | 763 · -0.02 · -18.3R | |
| | D1 not against | 275 · -0.12 · -32.3R | 311 · -0.21 · -64.1R | 710 · +0.01 · +4.7R | no |
| | D1 with only | 10 · +0.51 · +5.1R | 16 · -0.15 · -2.4R | 44 · -0.08 · -3.7R | no |
| | H4 not against | 272 · -0.09 · -25.3R | 292 · -0.24 · -71.5R | 653 · -0.04 · -25.0R | no |
| | H4 with only | 16 · -0.21 · -3.4R | 15 · +0.41 · +6.2R | 36 · +0.09 · +3.3R | no |
| Lingard | current | 15 · -0.31 · -4.6R | 27 · +0.49 · +13.3R | 36 · +0.37 · +13.2R | |
| | D1 not against | 13 · -0.40 · -5.2R | 26 · +0.55 · +14.3R | 31 · +0.11 · +3.5R | no |
| | D1 with only | 0 | 1 · -1.00 · -1.0R | 0 | no |
| | H4 not against | 5 · +0.57 · +2.8R | 14 · +1.08 · +15.1R | 19 · +0.44 · +8.4R | no |
| | H4 with only | 0 | 0 | 0 | no |
| Ore's model | current | 25 · +0.66 · +16.4R | 23 · +0.60 · +13.9R | 58 · +0.20 · +11.7R | |
| | D1 not against | 23 · +0.48 · +11.1R | 23 · +0.60 · +13.9R | 54 · +0.29 · +15.7R | no |
| | D1 with only | 1 · +2.58 · +2.6R | 2 · +0.79 · +1.6R | 4 · +0.00 · +0.0R | no |
| | H4 not against | 22 · +0.70 · +15.4R | 20 · +0.49 · +9.9R | 55 · +0.27 · +14.7R | no |
| | H4 with only | 2 · +2.79 · +5.6R | 2 · +0.88 · +1.8R | 1 · +3.00 · +3.0R | **YES** |

## Part C: turtle soup replacing a concept

| Strategy | Rule | Main | Fresh | Other | Passes |
|---|---|---|---|---|---|
| Ore's model | current (H4 OB/FVG POI) | 25 · +0.66 · +16.4R | 23 · +0.60 · +13.9R | 58 · +0.20 · +11.7R | |
| | POI replaced: TS-H4 | 10 · -0.22 · -2.2R | 6 · +0.79 · +4.7R | 26 · +0.02 · +0.5R | no |
| | POI replaced: TS-D1 | 6 · +0.24 · +1.4R | 0 | 3 · -1.00 · -3.0R | no |
| | POI replaced: POI or TS-H4 | 34 · +0.33 · +11.2R | 27 · +0.63 · +16.9R | 83 · +0.11 · +9.2R | no |
| IRL/ERL | current | 24 · +0.46 · +11.0R | 32 · +0.10 · +3.1R | 81 · +0.45 · +36.2R | |
| | H4 IRL/ERL draw -> recent H4 turtle soup | 6 · +0.86 · +5.2R | 5 · +0.54 · +2.7R | 19 · +0.15 · +2.8R | no |
| Order block | current | 24 · -0.52 · -12.6R | 23 · -0.13 · -3.1R | 73 · +0.13 · +9.5R | |
| | H4 trend -> recent H4 turtle soup | 6 · +0.86 · +5.2R | 4 · +0.92 · +3.7R | 19 · +0.15 · +2.8R | **YES** |
| Toni | current | 303 · -0.06 · -18.0R | 333 · -0.17 · -57.5R | 763 · -0.02 · -18.3R | |
| | D1 trend -> recent D1 turtle soup | 32 · +0.17 · +5.6R | 35 · -0.32 · -11.1R | 117 · -0.05 · -5.5R | no |
| Lingard | current | 15 · -0.31 · -4.6R | 27 · +0.49 · +13.3R | 36 · +0.37 · +13.2R | |
| | D1 trend -> recent D1 turtle soup | 5 · +2.99 · +15.0R | 2 · +1.92 · +3.8R | 3 · -1.00 · -3.0R | no |

CRT's replacement (one-candle range -> 20-candle turtle-soup level, M5 MSS entry) = Part A TS-mss on H4/D1.

## Passes

- Part B Live-scanner replay: Order block H4 not against
- Part B Live-scanner replay: Ore's model H4 not against
- Part B Backtest: Order block H4 not against
- Part B Backtest: Ore's model H4 with only
- Part C Order block H4 trend -> recent H4 turtle soup
