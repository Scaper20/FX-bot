# Spec v74: H4 leg, H1 inducement swept, H1 zone beyond it, M15 entry

Spec: `docs/spec-v74-inducement-zone.md` (written before the run). After spread. Cells: trades · avg R · total R · win rate. z = wins (R > 0) vs chance (risk / (risk + reward)). t = pooled t-statistic.

## The six versions (all trades; direction is context only)

| Entry | Target | main | fresh | other | new 15 | all | t | z | works |
|---|---|---|---|---|---|---|---|---|---|
| limit at the H1 zone | H4 leg high | 228 · -0.54 · -122.3 · 5% | 182 · -0.21 · -37.8 · 12% | 416 · -0.02 · -8.9 · 13% | 1295 · -0.10 · -134.8 · 12% | 2121 · -0.14 · -303.7 · 12% | -2.31 | +1.3 | no |
| limit at the H1 zone | fixed 3R | 241 · -0.28 · -67.7 · 20% | 198 · -0.23 · -45.4 · 21% | 445 · -0.14 · -62.5 · 24% | 1426 · -0.16 · -229.8 · 24% | 2310 · -0.18 · -405.4 · 23% | -5.58 | -1.8 | no |
| M15 shift, then its OB/FVG | H4 leg high | 19 · -1.00 · -19.0 · 0% | 10 · +1.01 · +10.1 · 20% | 33 · +0.31 · +10.2 · 27% | 108 · -0.02 · -1.7 · 15% | 170 · -0.00 · -0.5 · 16% | -0.01 | +0.8 | no |
| M15 shift, then its OB/FVG | fixed 3R | 20 · -0.81 · -16.3 · 5% | 14 · +0.25 · +3.5 · 36% | 42 · +0.05 · +2.1 · 29% | 137 · -0.18 · -25.2 · 23% | 213 · -0.17 · -35.8 · 23% | -1.58 | -0.7 | no |
| M15 block inside zone | H4 leg high | 32 · -0.32 · -10.4 · 6% | 32 · -0.68 · -21.6 · 6% | 80 · -0.26 · -20.5 · 11% | 202 · -0.40 · -80.9 · 13% | 346 · -0.39 · -133.3 · 11% | -3.49 | -0.7 | no |
| M15 block inside zone | fixed 3R | 35 · -0.02 · -0.8 · 26% | 33 · -0.40 · -13.4 · 15% | 82 · -0.01 · -0.8 · 27% | 218 · -0.19 · -41.2 · 23% | 368 · -0.15 · -56.1 · 23% | -1.88 | -0.7 | no |

## Direction as context (all six versions pooled per row)

| Context | Trades · avg R · total · win | target hit vs chance |
|---|---|---|
| all trades | 5528 · -0.17 · -934.8 · 18% | 18.0% vs 18.5% |
| D1 agrees | 3267 · -0.14 · -472.8 · 18% | 17.8% vs 18.3% |
| D1 agrees + weekly not against | 2175 · -0.11 · -243.1 · 18% | 17.9% vs 18.2% |
| D1 and weekly both agree | 1881 · -0.11 · -212.8 · 18% | 18.3% vs 18.2% |
| D1 against | 2249 · -0.20 · -456.0 · 18% | 18.1% vs 18.7% |

Per version, D1 + weekly not against:

| Entry | Target | main | fresh | other | new 15 | all |
|---|---|---|---|---|---|---|
| limit at the H1 zone | H4 leg high | 81 · -0.01 · -1.1 · 11% | 74 · -0.45 · -33.6 · 8% | 175 · +0.11 · +18.4 · 13% | 507 · -0.06 · -29.6 · 12% | 837 · -0.06 · -46.0 · 12% |
| limit at the H1 zone | fixed 3R | 88 · -0.03 · -2.9 · 26% | 78 · -0.36 · -27.7 · 19% | 186 · -0.15 · -27.3 · 25% | 562 · -0.14 · -80.8 · 24% | 914 · -0.15 · -138.7 · 24% |
| M15 shift, then its OB/FVG | H4 leg high | 10 · -1.00 · -10.0 · 0% | 2 · -1.00 · -2.0 · 0% | 15 · +0.62 · +9.3 · 33% | 41 · +0.40 · +16.4 · 15% | 68 · +0.20 · +13.6 · 16% |
| M15 shift, then its OB/FVG | fixed 3R | 11 · -1.00 · -11.0 · 0% | 4 · -0.54 · -2.2 · 25% | 16 · +0.33 · +5.2 · 38% | 57 · -0.18 · -10.2 · 23% | 88 · -0.21 · -18.1 · 23% |
| M15 block inside zone | H4 leg high | 13 · -0.03 · -0.4 · 8% | 10 · -0.52 · -5.2 · 10% | 34 · +0.22 · +7.6 · 15% | 73 · -0.33 · -23.8 · 12% | 130 · -0.17 · -21.8 · 12% |
| M15 block inside zone | fixed 3R | 14 · +0.36 · +5.1 · 36% | 11 · -0.27 · -3.0 · 18% | 35 · -0.17 · -6.0 · 23% | 78 · -0.36 · -28.2 · 18% | 138 · -0.23 · -32.1 · 21% |

## By year and zone type (limit at the H1 zone, H4 leg target)

| Year | Trades · avg R · total · win |
|---|---|
| 2022 | 446 · -0.08 · -34.5 · 11% |
| 2023 | 422 · -0.09 · -39.7 · 13% |
| 2024 | 379 · -0.15 · -55.3 · 12% |
| 2025 | 456 · -0.20 · -92.1 · 11% |
| 2026 | 418 · -0.20 · -82.2 · 12% |

| Zone | Trades · avg R · total · win |
|---|---|
| FVG | 1840 · -0.17 · -319.8 · 10% |
| OB | 281 · +0.06 · +16.1 · 20% |
