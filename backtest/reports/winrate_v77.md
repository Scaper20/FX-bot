# Spec v77: raising the win rate

Spec: `docs/spec-v77-win-rate.md` (written before the run). Active strategies' fills from the v61 live-scanner replay (647 trades with candles to the end of their hold), re-scored by one simulator. Cells: trades · avg R · total R · win rate (R > 0 after spread; a breakeven exit counts as a loss).

## Part A: exits, all four active strategies

| Exit | All | 2022-23 | 2024-26 | beats current |
|---|---|---|---|---|
| current | 647 · +0.31 · +203.3 · 26% | 203 · +0.32 · +64.1 · 28% | 444 · +0.31 · +139.2 · 25% | — |
| 1R | 647 · -0.05 · -34.4 · 53% | 203 · +0.02 · +4.5 · 57% | 444 · -0.09 · -38.9 · 52% | no |
| 1.5R | 647 · -0.02 · -11.9 · 44% | 203 · +0.02 · +4.5 · 45% | 444 · -0.04 · -16.4 · 43% | no |
| 2R | 647 · +0.02 · +11.0 · 38% | 203 · +0.09 · +17.5 · 40% | 444 · -0.01 · -6.5 · 37% | no |
| breakeven at 1R | 647 · +0.01 · +5.6 · 15% | 203 · +0.10 · +21.2 · 15% | 444 · -0.04 · -15.6 · 15% | no |
| half at 1R + BE | 647 · -0.02 · -14.4 · 53% | 203 · +0.06 · +12.8 · 57% | 444 · -0.06 · -27.3 · 52% | no |
| half at 2R + BE | 647 · +0.05 · +34.5 · 38% | 203 · +0.19 · +38.0 · 40% | 444 · -0.01 · -3.5 · 37% | no |

By strategy (avg R · win rate):

| Exit | CRT | IRL/ERL | Lingard | Ore's model |
|---|---|---|---|---|
| current | +0.30 · 20% | +0.36 · 39% | +0.40 · 30% | +0.26 · 35% |
| 1R | -0.11 · 51% | +0.11 · 59% | +0.01 · 54% | -0.04 · 55% |
| 1.5R | -0.10 · 41% | +0.20 · 51% | +0.10 · 46% | +0.04 · 47% |
| 2R | -0.08 · 35% | +0.20 · 44% | +0.23 · 43% | +0.11 · 41% |
| breakeven at 1R | -0.15 · 9% | +0.28 · 26% | +0.31 · 20% | +0.26 · 28% |
| half at 1R + BE | -0.13 · 51% | +0.19 · 59% | +0.16 · 54% | +0.11 · 55% |
| half at 2R + BE | -0.05 · 35% | +0.26 · 44% | +0.26 · 43% | +0.16 · 41% |

✓ = higher win rate and average R not lower in either half (the pre-registered test).

## Part A: prop (Equity Edge, the four Prop-page presets)

| Exit | Set | 1-Step 1.5% | 1-Step 1.5% protect | 1-Step 1.0% safe | 2-Step 1.5% one trade | presets better |
|---|---|---|---|---|---|---|
| current | Current plan (Ore's model + IRL/ERL) | 34% · $+29 | 40% · $+50 | 52% · $+82 | 83% · $+240 | — |
| 1R | Current plan (Ore's model + IRL/ERL) | 16% · $+1 | 6% · $-13 | 0% · $-19 | 0% · $-22 | 0 |
| 1.5R | Current plan (Ore's model + IRL/ERL) | 21% · $+8 | 22% · $+9 | 27% · $+21 | 19% · $+14 | 0 |
| 2R | Current plan (Ore's model + IRL/ERL) | 19% · $+2 | 36% · $+33 | 32% · $+32 | 57% · $+132 | 0 |
| breakeven at 1R | Current plan (Ore's model + IRL/ERL) | 33% · $+38 | 44% · $+62 | 51% · $+77 | 67% · $+160 | 0 |
| half at 1R + BE | Current plan (Ore's model + IRL/ERL) | 18% · $+4 | 18% · $+3 | 19% · $+9 | 18% · $+17 | 0 |
| half at 2R + BE | Current plan (Ore's model + IRL/ERL) | 28% · $+13 | 42% · $+48 | 46% · $+67 | 61% · $+161 | 0 |
| current | All four active | 13% · $-13 | 19% · $-2 | 22% · $+5 | 54% · $+147 | — |
| 1R | All four active | 8% · $-12 | 10% · $-11 | 10% · $-11 | 12% · $-7 | 0 |
| 1.5R | All four active | 7% · $-15 | 9% · $-14 | 3% · $-17 | 18% · $+2 | 0 |
| 2R | All four active | 17% · $-9 | 23% · $-2 | 17% · $-4 | 21% · $+12 | 0 |
| breakeven at 1R | All four active | 12% · $-12 | 16% · $-7 | 12% · $-7 | 21% · $+16 | 0 |
| half at 1R + BE | All four active | 8% · $-15 | 4% · $-17 | 1% · $-18 | 17% · $+8 | 0 |
| half at 2R + BE | All four active | 10% · $-15 | 14% · $-11 | 10% · $-12 | 33% · $+48 | 0 |

Cells: pass rate · value per account (pass rate x funded payout - fee). ✓ = pass rate higher in both halves and value higher; a scheme helps the prop plan on >= 3 of 4.

## Part B: picking trades (current exit)

| Filter | Kept | Skipped | kept 2022-23 | kept 2024-26 | all 2022-23 / 2024-26 | luck | passes |
|---|---|---|---|---|---|---|---|
| another strategy agrees (24 h) | 209 · +0.23 · +47.2 · 30% | 438 · +0.36 · +156.0 · 24% | 70 · +0.31 · +21.5 · 31% | 139 · +0.19 · +25.7 · 29% | +0.32 / +0.31 | 0.691 | no |
| no liquidity between entry and target | 31 · +0.35 · +11.0 · 32% | 616 · +0.31 · +192.3 · 25% | 15 · +0.46 · +7.0 · 33% | 16 · +0.25 · +4.0 · 31% | +0.32 / +0.31 | 0.422 | no |
| both | 18 · -0.01 · -0.1 · 28% | 629 · +0.32 · +203.4 · 26% | 7 · +0.06 · +0.4 · 29% | 11 · -0.05 · -0.5 · 27% | +0.32 / +0.31 | 0.625 | no |

By strategy, kept vs skipped avg R:

| Filter | CRT | IRL/ERL | Lingard | Ore's model |
|---|---|---|---|---|
| agree | -0.01 (59) vs +0.35 (349) | +0.41 (76) vs +0.25 (32) | +0.29 (28) vs +0.52 (28) | +0.19 (46) vs +0.36 (29) |
| dol_ok | +0.67 (10) vs +0.29 (398) | +0.22 (6) vs +0.37 (102) | +nan (0) vs +0.40 (56) | +0.19 (15) vs +0.27 (60) |
| both | -1.16 (3) vs +0.31 (405) | +0.49 (5) vs +0.35 (103) | +nan (0) vs +0.40 (56) | +0.09 (10) vs +0.28 (65) |
