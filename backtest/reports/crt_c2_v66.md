# Spec v66: CRT entries and the second candle (C2) range

C2 = the sweep candle. Position 0 = at C2's sweep extreme, 1 = at C2's other end. Replay = the CRT trades the live rules placed (spec v61, 8 pairs, Jun 2022 - Nov 2026). Backtest = 2021-24 options with the current CRT option rules (session, D1 trend or HTF-backed, FVG, spread cap). After spread.

## Part A: where the entries sit

| Entry | Replay trades | C2 sweep wick beyond C1 | C2 body | C2 range, other | outside C2 | Backtest options | C2 sweep wick beyond C1 | C2 body | C2 range, other | outside C2 |
|---|---|---|---|---|---|---|---|---|---|---|
| E1 market (CISD/MSS close) | 1 | 0% | 0% | 100% | 0% | 7757 | 0% | 94% | 3% | 3% |
| E2 FVG edge | 87 | 7% | 54% | 39% | 0% | 7278 | 17% | 49% | 33% | 0% |
| E3 FVG middle | 121 | 26% | 40% | 34% | 0% | 8033 | 22% | 42% | 36% | 0% |
| E4 order block near edge | 62 | 42% | 26% | 32% | 0% | 8056 | 38% | 29% | 33% | 0% |
| E5 order block middle | 137 | 66% | 6% | 28% | 0% | 8773 | 61% | 11% | 29% | 0% |
| all | 408 | 38% | 29% | 33% | 0% | 39897 | 29% | 44% | 27% | 1% |

By trigger and range timeframe (share of entries inside C2's range: replay / backtest):

- trigger CISD: 100% of 406 / 100% of 24241
- trigger MSS: 100% of 2 / 99% of 15656
- range_tf D1: 100% of 2 / 95% of 289
- range_tf H4: 100% of 406 / 99% of 39608

## Part B: result by zone

Cells: trades · avg R · total R. Backtest = each setup once (average of its options in that zone).

| Zone | Replay | Backtest |
|---|---|---|
| C2 sweep wick beyond C1 | 154 · +0.47 · +72.2 | 320 · +0.11 · +34.1 |
| C2 body | 120 · +0.50 · +59.4 | 686 · -0.02 · -10.5 |
| C2 range, other | 134 · +0.43 · +57.2 | 418 · +0.13 · +55.7 |
| outside C2 | 0 | 46 · +0.03 · +1.6 |

Position inside C2 (thirds from the sweep extreme), replay / backtest options:

- beyond the sweep extreme: replay 0; backtest 0
- first third (near the extreme): replay 188 · +0.44 · +83.2; backtest 13314 · -0.02 · -284.1
- middle third: replay 182 · +0.39 · +70.2; backtest 19685 · +0.04 · +868.2
- last third: replay 38 · +0.93 · +35.4; backtest 6674 · +0.16 · +1044.1
- past C2's other end: replay 0; backtest 224 · +0.13 · +29.6

| Filter | Replay kept | Replay pass | Backtest setups kept | Backtest pass | Verdict |
|---|---|---|---|---|---|
| F1 inside C2's range only | 408 · +0.46 · +188.8 (all 408 · +0.46 · +188.8) | no | 940 · +0.12 · +117.2 (all 950 · +0.12 · +112.9) | no | no |
| F2 inside C2's body only | 120 · +0.50 · +59.4 (all 408 · +0.46 · +188.8) | no | 686 · -0.02 · -10.5 (all 950 · +0.12 · +112.9) | no | no |
| F3 in C2's sweep wick beyond C1 only | 154 · +0.47 · +72.2 (all 408 · +0.46 · +188.8) | no | 320 · +0.11 · +34.1 (all 950 · +0.12 · +112.9) | no | no |
| F4 skip entries in the sweep wick | 254 · +0.46 · +116.6 (all 408 · +0.46 · +188.8) | no | 846 · +0.05 · +44.8 (all 950 · +0.12 · +112.9) | no | no |

## Part C: limit at a C2 level instead of the live choice (same cards)

| Entry | Valid on | Filled | Main | Fresh | Other | Before 2024 | From 2024 | All filled | Live on the same cards | Pass |
|---|---|---|---|---|---|---|---|---|---|---|
| X1 C2's 50% | 213 | 180 | 62 · -0.13 · -8.0 | 37 · -0.35 · -13.0 | 81 · +0.28 · +22.6 | 59 · +0.15 · +9.1 | 121 · -0.06 · -7.6 | 180 · +0.01 · +1.5 | 213 · +0.47 · +99.2 | no |
| X2 C2's close | 187 | 186 | 65 · -0.13 · -8.7 | 32 · -0.02 · -0.6 | 89 · +0.01 · +0.9 | 62 · +0.11 · +7.0 | 124 · -0.12 · -15.4 | 186 · -0.05 · -8.4 | 187 · +0.58 · +107.8 | no |
| X3 C1's swept side | 251 | 197 | 67 · -0.14 · -9.4 | 40 · +0.19 · +7.5 | 90 · +0.06 · +5.2 | 54 · +0.17 · +9.1 | 143 · -0.04 · -5.7 | 197 · +0.02 · +3.4 | 251 · +0.42 · +106.3 | no |

Passes: none.
