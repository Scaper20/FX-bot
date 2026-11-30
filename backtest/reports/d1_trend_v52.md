# Spec v52 result: daily bias from swings, no sideways

Spec: `docs/spec-v52-d1-trend-no-sideways.md` (written before the run). After spread; live entries, targets and ranging filters; only the D1 part of each bias changes. Cells: trades · avg R · total R.

## HOLD5 (primary)

| Strategy | Rule | Main | Fresh | Other | Passes |
|---|---|---|---|---|---|
| Order block | current | 24 · -0.52 · -12.6R | 23 · -0.13 · -3.1R | 73 · +0.13 · +9.5R | |
| | HOLD5 | 26 · -0.15 · -4.0R | 27 · -0.09 · -2.5R | 70 · +0.16 · +11.4R | **YES** |
| IRL/ERL | current | 24 · +0.46 · +11.0R | 32 · +0.10 · +3.1R | 81 · +0.45 · +36.2R | |
| | HOLD5 | 22 · +0.25 · +5.5R | 37 · -0.35 · -12.9R | 78 · +0.14 · +10.9R | no |
| Toni | current | 303 · -0.06 · -18.0R | 333 · -0.17 · -57.5R | 763 · -0.02 · -18.3R | |
| | HOLD5 | 315 · -0.05 · -14.3R | 303 · -0.22 · -66.0R | 766 · -0.05 · -34.9R | no |
| Lingard | current | 15 · -0.31 · -4.6R | 27 · +0.49 · +13.3R | 36 · +0.37 · +13.2R | |
| | HOLD5 | 21 · -0.08 · -1.8R | 24 · +0.10 · +2.4R | 43 · +0.34 · +14.5R | no |
| Ore's model | current | 25 · +0.66 · +16.4R | 23 · +0.60 · +13.9R | 58 · +0.20 · +11.7R | |
| | HOLD5 | 26 · +0.17 · +4.5R | 21 · +0.22 · +4.6R | 57 · +0.22 · +12.4R | no |

## HOLD7

| Strategy | Rule | Main | Fresh | Other | Passes |
|---|---|---|---|---|---|
| Order block | current | 24 · -0.52 · -12.6R | 23 · -0.13 · -3.1R | 73 · +0.13 · +9.5R | |
| | HOLD7 | 23 · -0.21 · -4.9R | 27 · -0.09 · -2.5R | 60 · +0.38 · +22.5R | **YES** |
| IRL/ERL | current | 24 · +0.46 · +11.0R | 32 · +0.10 · +3.1R | 81 · +0.45 · +36.2R | |
| | HOLD7 | 24 · +0.63 · +15.0R | 34 · -0.25 · -8.6R | 78 · +0.25 · +19.8R | no |
| Toni | current | 303 · -0.06 · -18.0R | 333 · -0.17 · -57.5R | 763 · -0.02 · -18.3R | |
| | HOLD7 | 314 · -0.07 · -23.4R | 305 · -0.11 · -34.5R | 760 · -0.05 · -36.0R | no |
| Lingard | current | 15 · -0.31 · -4.6R | 27 · +0.49 · +13.3R | 36 · +0.37 · +13.2R | |
| | HOLD7 | 20 · +0.26 · +5.2R | 20 · +0.33 · +6.6R | 38 · +0.19 · +7.3R | no |
| Ore's model | current | 25 · +0.66 · +16.4R | 23 · +0.60 · +13.9R | 58 · +0.20 · +11.7R | |
| | HOLD7 | 28 · +0.37 · +10.5R | 19 · +0.33 · +6.3R | 52 · +0.13 · +6.5R | no |

## BRK5

| Strategy | Rule | Main | Fresh | Other | Passes |
|---|---|---|---|---|---|
| Order block | current | 24 · -0.52 · -12.6R | 23 · -0.13 · -3.1R | 73 · +0.13 · +9.5R | |
| | BRK5 | 29 · -0.20 · -5.9R | 29 · -0.27 · -7.9R | 74 · +0.43 · +31.7R | no |
| IRL/ERL | current | 24 · +0.46 · +11.0R | 32 · +0.10 · +3.1R | 81 · +0.45 · +36.2R | |
| | BRK5 | 22 · +0.25 · +5.5R | 28 · +0.14 · +3.9R | 62 · +0.63 · +39.3R | no |
| Toni | current | 303 · -0.06 · -18.0R | 333 · -0.17 · -57.5R | 763 · -0.02 · -18.3R | |
| | BRK5 | 327 · -0.09 · -30.6R | 331 · -0.17 · -56.1R | 788 · -0.02 · -15.1R | no |
| Lingard | current | 15 · -0.31 · -4.6R | 27 · +0.49 · +13.3R | 36 · +0.37 · +13.2R | |
| | BRK5 | 21 · -0.77 · -16.1R | 29 · -0.09 · -2.7R | 48 · +0.21 · +10.0R | no |
| Ore's model | current | 25 · +0.66 · +16.4R | 23 · +0.60 · +13.9R | 58 · +0.20 · +11.7R | |
| | BRK5 | 27 · +0.10 · +2.7R | 21 · +0.22 · +4.6R | 61 · +0.14 · +8.7R | no |

## BRK7

| Strategy | Rule | Main | Fresh | Other | Passes |
|---|---|---|---|---|---|
| Order block | current | 24 · -0.52 · -12.6R | 23 · -0.13 · -3.1R | 73 · +0.13 · +9.5R | |
| | BRK7 | 27 · -0.28 · -7.6R | 28 · -0.13 · -3.5R | 70 · +0.34 · +23.7R | **YES** |
| IRL/ERL | current | 24 · +0.46 · +11.0R | 32 · +0.10 · +3.1R | 81 · +0.45 · +36.2R | |
| | BRK7 | 22 · +0.60 · +13.1R | 28 · -0.09 · -2.4R | 67 · +0.40 · +26.6R | no |
| Toni | current | 303 · -0.06 · -18.0R | 333 · -0.17 · -57.5R | 763 · -0.02 · -18.3R | |
| | BRK7 | 308 · -0.10 · -29.7R | 321 · -0.20 · -62.6R | 787 · -0.06 · -45.5R | no |
| Lingard | current | 15 · -0.31 · -4.6R | 27 · +0.49 · +13.3R | 36 · +0.37 · +13.2R | |
| | BRK7 | 19 · -0.59 · -11.3R | 28 · -0.06 · -1.7R | 46 · -0.17 · -7.7R | no |
| Ore's model | current | 25 · +0.66 · +16.4R | 23 · +0.60 · +13.9R | 58 · +0.20 · +11.7R | |
| | BRK7 | 25 · +0.06 · +1.5R | 20 · +0.28 · +5.6R | 59 · +0.18 · +10.7R | no |

## Summary

| Definition | Strategies passing | Total R, all strategies and sets | Agrees with current D1 | Sideways |
|---|---|---|---|---|
| current (external structure) | — | +14.1 | — | — |
| HOLD5 | 1 of 5 | -70.2 | 63% | 1% |
| HOLD7 | 1 of 5 | -10.2 | 61% | 2% |
| BRK5 | 0 of 5 | -27.9 | 66% | 1% |
| BRK7 | 1 of 5 | -90.8 | 68% | 1% |

**Verdict: primary HOLD5 does not pass (1 of 5 strategies, total -70.2R vs current +14.1R).**
