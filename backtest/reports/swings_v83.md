# Spec v83: Ore's swing rules and HTF pullbacks

**Interim (9 Dec 2026): only version C has run; C0, B and A are still running. Rows marked "not run" are pending.**

Live-scanner replay, every 15 minutes, 8 live pairs, Jun 2022 - 18 Nov 2026, live tracker, R after spreads. Live = the spec v61 replay. Pass (per strategy): average R higher than live in both halves (split 1 May 2024) and both pair sets (A = GBP/USD, gold, EUR/USD; B = the other 5), and total R not lower.

| Strategy | Version | Trades | Win | Avg R | Total R | Worst drawdown | Pass |
|---|---|---|---|---|---|---|---|
| Ore's model | live | 75 | 32% | +0.28 | +21.0 | 6.0 | |
| Ore's model | A: 3 candles each side | not run | | | | | |
| Ore's model | B: A + leg >= 1x ATR | not run | | | | | |
| Ore's model | C: B + H4 pullback only at an H4 zone | 4 | 75% | +2.00 | +8.0 | 1.0 | fail |
| Ore's model | C0: H4 pullback rule on today's swings | not run | | | | | |
| IRL/ERL | live | 108 | 38% | +0.45 | +48.2 | 8.0 | |
| IRL/ERL | A: 3 candles each side | not run | | | | | |
| IRL/ERL | B: A + leg >= 1x ATR | not run | | | | | |
| IRL/ERL | C: B + H4 pullback only at an H4 zone | 16 | 50% | +0.75 | +12.0 | 3.0 | fail |
| IRL/ERL | C0: H4 pullback rule on today's swings | not run | | | | | |
| Lingard | live | 56 | 27% | +0.42 | +23.7 | 10.0 | |
| Lingard | A: 3 candles each side | not run | | | | | |
| Lingard | B: A + leg >= 1x ATR | not run | | | | | |
| Lingard | C: B + H4 pullback only at an H4 zone | 10 | 30% | +0.11 | +1.1 | 5.0 | fail |
| Lingard | C0: H4 pullback rule on today's swings | not run | | | | | |

Average R (trades) live -> rule, by part:

| Strategy | Version | 2022 - Apr 2024 | May 2024 - 2026 | Set A | Set B |
|---|---|---|---|---|---|
| Ore's model | C | +0.22 (23) -> +3.00 (1) | +0.31 (52) -> +1.67 (3) | +0.33 (33) -> +nan (0) | +0.24 (42) -> +2.00 (4) |
| IRL/ERL | C | +0.55 (43) -> +1.29 (7) | +0.38 (65) -> +0.33 (9) | +0.41 (34) -> +1.20 (6) | +0.46 (74) -> +0.48 (10) |
| Lingard | C | +0.76 (24) -> -0.34 (6) | +0.17 (32) -> +0.77 (4) | +0.50 (25) -> +0.33 (3) | +0.36 (31) -> +0.01 (7) |

## CRT: weekly-structure rule re-checked on its live trades

408 CRT trades of the live replay. With a rule, a trade is dropped when the weekly structure now points against it (CRT setups the rule would newly allow are not counted).

| Version | Kept | Avg R kept | Total R kept | Dropped | Avg R dropped | Total R dropped |
|---|---|---|---|---|---|---|
| A | 357 | +0.48 | +172.2 | 51 | +0.33 | +16.6 |
| B | 357 | +0.48 | +172.2 | 51 | +0.33 | +16.6 |

Weekly structure differs from live at 51 (A) / 51 (B) of these trades.
