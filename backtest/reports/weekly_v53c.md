# Spec v53 Part C: weekly / monthly direction on the live-scanner replay, incl. CRT

Trades: live-scanner replay (spec v47), orders placed and filled, Jun 2022 - Nov 2026. Sets: main GBP/USD + gold, fresh EUR/USD, other = USD/CHF, GBP/AUD, AUD/JPY, EUR/NZD, EUR/CAD. After spread.

## The primary (weekly structure) and monthly structure, 'not against': what is kept and what is skipped

Cells: trades · win rate · avg R · total R (all sets together).

| Strategy | Filter | All trades | Kept | **Skipped** | Passes (per-set rule) |
|---|---|---|---|---|---|
| CRT | Weekly structure | 1285 · 26% · +0.05 · +67.3R | 697 · 27% · +0.17 · +119.1R | **588 · 24% · -0.09 · -51.8R** | **YES** |
| CRT | Monthly structure | 1285 · 26% · +0.05 · +67.3R | 672 · 28% · +0.15 · +102.8R | **613 · 24% · -0.06 · -35.5R** | no |
| Order block | Weekly structure | 92 · 24% · -0.07 · -6.4R | 55 · 22% · -0.17 · -9.4R | **37 · 27% · +0.08 · +3.0R** | no |
| Order block | Monthly structure | 92 · 24% · -0.07 · -6.4R | 56 · 25% · -0.05 · -2.8R | **36 · 22% · -0.10 · -3.5R** | no |
| IRL/ERL | Weekly structure | 108 · 38% · +0.45 · +48.2R | 70 · 39% · +0.42 · +29.3R | **38 · 37% · +0.50 · +19.0R** | no |
| IRL/ERL | Monthly structure | 108 · 38% · +0.45 · +48.2R | 69 · 39% · +0.49 · +33.6R | **39 · 36% · +0.37 · +14.6R** | no |
| Toni | Weekly structure | 1048 · 29% · -0.10 · -101.1R | 696 · 28% · -0.10 · -69.6R | **352 · 32% · -0.09 · -31.5R** | no |
| Toni | Monthly structure | 1048 · 29% · -0.10 · -101.1R | 673 · 29% · -0.08 · -52.4R | **375 · 30% · -0.13 · -48.7R** | no |
| Lingard | Weekly structure | 56 · 27% · +0.42 · +23.7R | 36 · 22% · +0.31 · +11.1R | **20 · 35% · +0.63 · +12.5R** | no |
| Lingard | Monthly structure | 56 · 27% · +0.42 · +23.7R | 33 · 24% · +0.31 · +10.2R | **23 · 30% · +0.59 · +13.5R** | no |
| Ore's model | Weekly structure | 75 · 32% · +0.28 · +21.0R | 53 · 32% · +0.28 · +15.0R | **22 · 32% · +0.27 · +6.0R** | no |
| Ore's model | Monthly structure | 75 · 32% · +0.28 · +21.0R | 40 · 28% · +0.10 · +4.0R | **35 · 37% · +0.49 · +17.0R** | no |

## Every filter that passes the per-set rule

| Strategy | Filter | Main avg R | Fresh | Other | Skipped trades (n · win · avg · total) |
|---|---|---|---|---|---|
| CRT | Weekly last candle up/down, not against | +0.15 → +0.43 (344→192) | +0.18 → +0.24 (180→102) | -0.02 → -0.01 (761→421) | 570 · 24% · -0.06 · -35.3R |
| CRT | Weekly last candle up/down, with only | +0.15 → +0.44 (344→191) | +0.18 → +0.24 (180→102) | -0.02 → -0.00 (761→418) | 574 · 24% · -0.07 · -39.3R |
| CRT | Weekly structure trend, not against | +0.15 → +0.27 (344→178) | +0.18 → +0.36 (180→98) | -0.02 → +0.08 (761→421) | 588 · 24% · -0.09 · -51.8R |
| CRT | Weekly structure trend, with only | +0.15 → +0.27 (344→178) | +0.18 → +0.36 (180→98) | -0.02 → +0.08 (761→414) | 595 · 24% · -0.08 · -49.1R |
| CRT | Monthly HH/HL swings (no sideways), not against | +0.15 → +0.29 (344→220) | +0.18 → +0.37 (180→113) | -0.02 → +0.01 (761→486) | 466 · 23% · -0.09 · -41.4R |
| Order block | Weekly last candle up/down, not against | -0.62 → -0.50 (21→16) | +0.06 → +0.21 (8→7) | +0.10 → +0.20 (63→41) | 28 · 18% · -0.29 · -8.0R |
| Order block | Weekly last candle up/down, with only | -0.62 → -0.50 (21→16) | +0.06 → +0.21 (8→7) | +0.10 → +0.20 (63→41) | 28 · 18% · -0.29 · -8.0R |
| Order block | Weekly closed beyond the previous candle's range, not against | -0.62 → -0.60 (21→20) | +0.06 → +0.06 (8→8) | +0.10 → +0.11 (63→55) | 9 · 22% · -0.11 · -1.0R |
