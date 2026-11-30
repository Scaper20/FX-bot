# Spec v53 result: weekly and monthly direction

Spec: `docs/spec-v53-weekly-monthly-bias.md` (written before the run). Nine markets, Nov 2021 / mid-2022 - Nov 2026.

## Part A: does the direction predict the next week / month's close?

| Timeframe | Signal | Periods with a direction | Next close the same way | z | Before 2024 | From 2024 | Avg move (x avg range) | Predicts |
|---|---|---|---|---|---|---|---|---|
| Weekly | last candle up/down | 2349 | 49.0% | -1.0 | 50% | 48% | +0.00 | no |
| Weekly | closed beyond the previous candle's range | 1136 | 49.3% | -0.5 | 50% | 49% | +0.01 | no |
| Weekly | structure trend | 2118 | 51.3% | +1.2 | 49% | 53% | +0.02 | no |
| Weekly | HH/HL swings (no sideways) | 2173 | 49.9% | -0.1 | 50% | 50% | +0.02 | no |
| Monthly | last candle up/down | 522 | 49.6% | -0.2 | 49% | 50% | +0.03 | no |
| Monthly | closed beyond the previous candle's range | 241 | 46.1% | -1.2 | 41% | 49% | +0.03 | no |
| Monthly | structure trend | 435 | 51.7% | +0.7 | 44% | 55% | +0.05 | no |
| Monthly | HH/HL swings (no sideways) | 329 | 52.0% | +0.7 | 54% | 52% | +0.06 | no |

## Part B: as a filter on the five smart-money strategies

Cells: trades · avg R after spread (main / fresh / other). Pass = avg R at least the current rule's on every counted set and at least half the main trades kept.

| Strategy | Current | Weekly structure, not against | Weekly structure, with only |
|---|---|---|---|
| Order block | 24 · -0.52 / 23 · -0.13 / 73 · +0.13 | 16 · -0.52 / 17 · -0.52 / 47 · +0.18 | 14 · -0.45 / 12 · -0.66 / 36 · +0.06 |
| IRL/ERL | 24 · +0.46 / 32 · +0.10 / 81 · +0.45 | 15 · +0.07 / 21 · +0.11 / 56 · +0.59 | 11 · -0.27 / 19 · -0.13 / 49 · +0.60 |
| Toni | 303 · -0.06 / 333 · -0.17 / 763 · -0.02 | 175 · -0.08 / 234 · -0.16 / 572 · -0.02 | 144 · -0.07 / 207 · -0.13 / 486 · -0.06 |
| Lingard | 15 · -0.31 / 27 · +0.49 / 36 · +0.37 | 9 · -0.05 / 21 · +0.36 / 24 · +0.35 | 8 · +0.07 / 17 · +0.34 / 21 · +0.29 |
| Ore's model | 25 · +0.66 / 23 · +0.60 / 58 · +0.20 | 16 · +0.63 / 13 · +0.72 / 48 · +0.23 | 14 · +0.61 / 12 · +0.55 / 37 · +0.19 |

| Filter | Strategies it passes for (of 5) |
|---|---|
| Weekly last candle up/down, not against | 0 |
| Weekly last candle up/down, with only | 0 |
| Weekly closed beyond the previous candle's range, not against | 0 |
| Weekly closed beyond the previous candle's range, with only | 0 |
| Weekly structure trend, not against | 0 |
| Weekly structure trend, with only | 0 |
| Weekly HH/HL swings (no sideways), not against | 0 |
| Weekly HH/HL swings (no sideways), with only | 0 |
| Monthly last candle up/down, not against | 0 |
| Monthly last candle up/down, with only | 0 |
| Monthly closed beyond the previous candle's range, not against | 1 |
| Monthly closed beyond the previous candle's range, with only | 0 |
| Monthly structure trend, not against | 2 |
| Monthly structure trend, with only | 0 |
| Monthly HH/HL swings (no sideways), not against | 0 |
| Monthly HH/HL swings (no sideways), with only | 0 |

## Filters that pass

| Strategy | Filter | Main | Fresh | Other | Primary? |
|---|---|---|---|---|---|
| IRL/ERL | Monthly structure trend, not against | +0.46 → +0.54 (24→15) | +0.10 → +0.23 (32→22) | +0.45 → +0.48 (81→54) | lead |
| Toni | Monthly closed beyond the previous candle's range, not against | -0.06 → -0.05 (303→256) | -0.17 → -0.17 (333→292) | -0.02 → -0.02 (763→655) | lead |
| Toni | Monthly structure trend, not against | -0.06 → -0.05 (303→199) | -0.17 → -0.16 (333→206) | -0.02 → -0.00 (763→548) | lead |
