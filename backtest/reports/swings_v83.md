# Spec v83: Ore's swing rules and HTF pullbacks

Live-scanner replay, every 15 minutes, 8 live pairs, Jun 2022 - 18 Nov 2026, live tracker, R after spreads. Live = the spec v61 replay. Pass (per strategy): average R higher than live in both halves (split 1 May 2024) and both pair sets (A = GBP/USD, gold, EUR/USD; B = the other 5), and total R not lower.

| Strategy | Version | Trades | Win | Avg R | Total R | Worst drawdown | Pass |
|---|---|---|---|---|---|---|---|
| Ore's model | live | 75 | 32% | +0.28 | +21.0 | 6.0 | |
| Ore's model | A: 3 candles each side | 4 | 75% | +2.00 | +8.0 | 1.0 | fail |
| Ore's model | B: A + leg >= 1x ATR | 4 | 75% | +2.00 | +8.0 | 1.0 | fail |
| Ore's model | C: B + H4 pullback only at an H4 zone | 4 | 75% | +2.00 | +8.0 | 1.0 | fail |
| Ore's model | C0: H4 pullback rule on today's swings | 68 | 31% | +0.24 | +16.0 | 5.0 | fail |
| IRL/ERL | live | 108 | 38% | +0.45 | +48.2 | 8.0 | |
| IRL/ERL | A: 3 candles each side | 23 | 35% | +0.22 | +5.0 | 5.8 | fail |
| IRL/ERL | B: A + leg >= 1x ATR | 23 | 35% | +0.22 | +5.0 | 5.8 | fail |
| IRL/ERL | C: B + H4 pullback only at an H4 zone | 16 | 50% | +0.75 | +12.0 | 3.0 | fail |
| IRL/ERL | C0: H4 pullback rule on today's swings | 94 | 40% | +0.53 | +50.2 | 7.0 | fail |
| Lingard | live | 56 | 27% | +0.42 | +23.7 | 10.0 | |
| Lingard | A: 3 candles each side | 10 | 30% | +0.11 | +1.1 | 5.0 | fail |
| Lingard | B: A + leg >= 1x ATR | 10 | 30% | +0.11 | +1.1 | 5.0 | fail |
| Lingard | C: B + H4 pullback only at an H4 zone | 10 | 30% | +0.11 | +1.1 | 5.0 | fail |
| Lingard | C0: H4 pullback rule on today's swings | 54 | 28% | +0.48 | +25.7 | 10.0 | fail |

Average R (trades) live -> rule, by part:

| Strategy | Version | 2022 - Apr 2024 | May 2024 - 2026 | Set A | Set B |
|---|---|---|---|---|---|
| Ore's model | A | +0.22 (23) -> +3.00 (1) | +0.31 (52) -> +1.67 (3) | +0.33 (33) -> +nan (0) | +0.24 (42) -> +2.00 (4) |
| Ore's model | B | +0.22 (23) -> +3.00 (1) | +0.31 (52) -> +1.67 (3) | +0.33 (33) -> +nan (0) | +0.24 (42) -> +2.00 (4) |
| Ore's model | C | +0.22 (23) -> +3.00 (1) | +0.31 (52) -> +1.67 (3) | +0.33 (33) -> +nan (0) | +0.24 (42) -> +2.00 (4) |
| Ore's model | C0 | +0.22 (23) -> +0.14 (21) | +0.31 (52) -> +0.28 (47) | +0.33 (33) -> +0.24 (29) | +0.24 (42) -> +0.23 (39) |
| IRL/ERL | A | +0.55 (43) -> +0.45 (11) | +0.38 (65) -> -0.00 (12) | +0.41 (34) -> +0.20 (11) | +0.46 (74) -> +0.23 (12) |
| IRL/ERL | B | +0.55 (43) -> +0.45 (11) | +0.38 (65) -> -0.00 (12) | +0.41 (34) -> +0.20 (11) | +0.46 (74) -> +0.23 (12) |
| IRL/ERL | C | +0.55 (43) -> +1.29 (7) | +0.38 (65) -> +0.33 (9) | +0.41 (34) -> +1.20 (6) | +0.46 (74) -> +0.48 (10) |
| IRL/ERL | C0 | +0.55 (43) -> +0.64 (38) | +0.38 (65) -> +0.46 (56) | +0.41 (34) -> +0.38 (29) | +0.46 (74) -> +0.60 (65) |
| Lingard | A | +0.76 (24) -> -0.34 (6) | +0.17 (32) -> +0.77 (4) | +0.50 (25) -> +0.33 (3) | +0.36 (31) -> +0.01 (7) |
| Lingard | B | +0.76 (24) -> -0.34 (6) | +0.17 (32) -> +0.77 (4) | +0.50 (25) -> +0.33 (3) | +0.36 (31) -> +0.01 (7) |
| Lingard | C | +0.76 (24) -> -0.34 (6) | +0.17 (32) -> +0.77 (4) | +0.50 (25) -> +0.33 (3) | +0.36 (31) -> +0.01 (7) |
| Lingard | C0 | +0.76 (24) -> +0.84 (23) | +0.17 (32) -> +0.21 (31) | +0.50 (25) -> +0.50 (25) | +0.36 (31) -> +0.46 (29) |

## CRT: weekly-structure rule re-checked on its live trades

408 CRT trades of the live replay. With a rule, a trade is dropped when the weekly structure now points against it (CRT setups the rule would newly allow are not counted).

| Version | Kept | Avg R kept | Total R kept | Dropped | Avg R dropped | Total R dropped |
|---|---|---|---|---|---|---|
| A | 357 | +0.48 | +172.2 | 51 | +0.33 | +16.6 |
| B | 357 | +0.48 | +172.2 | 51 | +0.33 | +16.6 |

Weekly structure differs from live at 51 (A) / 51 (B) of these trades.

## In plain words

- **No version passes for any strategy.** Live rules stay as they are.
- **A (3 candles each side) and B (A + leg at least 1x ATR) give identical results.** Every swing with 3 smaller candles on each side already had a leg of at least one ATR, so the size rule never removed anything extra (GBP/USD event counts: H1 241 -> 150, M15 208 -> 147, D1 49 -> 30 under both).
- **Stricter swings cut the trades hard and lower the result.** Ore's model 75 -> 4 trades (none on GBP/USD, gold or EUR/USD), IRL/ERL 108 -> 23 (+0.45R -> +0.22R), Lingard 56 -> 10 (+0.42R -> +0.11R).
- **C (H4 pullback trades only at an H4 zone)** lifts IRL/ERL's average (+0.75R) but on 16 trades and +12R in total vs +48R live; weaker in May 2024 - 2026 (+0.33R vs +0.38R).
- **C0 (the H4 pullback rule on today's swings)** is the closest: IRL/ERL +0.45R -> +0.53R and total +48.2R -> +50.2R, Lingard +0.42R -> +0.48R and +23.7R -> +25.7R, but both miss on pair set A (IRL/ERL +0.41R -> +0.38R; Lingard tie +0.50R). Ore's model gets worse (+0.28R -> +0.24R). Trades C0 skipped: Ore's model 7 (+5.0R), IRL/ERL 14 (-2.0R), Lingard 2 (-2.0R).
- **CRT weekly structure with the stricter swings** drops 51 of 408 trades, and those made +0.33R each (+16.6R): the rule would throw away winners.

## Swing re-check (audit)

An independent check (`python -m backtest.swings_v83 audit`, `backtest/out/v83_audit.md`) re-tested every broken and protected swing behind every event, GBP/USD and gold H1 and H4 from 2024, both rules: 2,326 swings, **0 problems**; a corrupted copy of each swing (one neighbouring candle pushed past it) was flagged 2,326 of 2,326 times.

## The 9 Dec GBP/USD short

D1 bearish (the label is fixed). Live H4 reads bullish after the 4 Dec break; under 3 candles each side the 4 Dec 12:00 H4 high (1.29922) has only 2 lower candles before it, so H4 stays bearish and the trade is with both. The H1 MSS at 06:00 stands under every rule. C0 would have dropped the card: no fresh H4 sell zone overlapped the entry area (1.30169-1.30248).
