# Spec v81: candle stories on every timeframe as context for every strategy

Pre-registered 3 Dec 2026, before any result was run. Research: `docs/candle_stories/README.md` section 8. Classifier `engine/candle_story.py` (v80).

## Question
Ore: candle reading is not a strategy, it adds confidence, confluence and context on every timeframe. At the moment a live-strategy setup is decided, do the candle stories on M15, H1, H4, D1 and W1 agree with the trade, and do trades whose candles agree do better than trades whose candles disagree?

## Trades
The engine v2.13 live-scanner replay (spec v61), Jun 2022 - Nov 2026, 8 live pairs, every filled trade: active CRT 408, IRL/ERL 108, Lingard 56, Ore's model 75 (647), paused Toni 1,049 and order block 92 (reported separately). Decision moment = `first_seen` (when the scanner first showed the card). Pair sets: A = GBP/USD, gold, EUR/USD (Dukascopy data); B = USD/CHF, GBP/AUD, AUD/JPY, EUR/NZD, EUR/CAD (Twelve Data). Halves: before / from 1 May 2024.

## Candles
Built from the same M1/M5 files as v80: M15, H1, H4 (GMT+0), D1 (GMT+0, Sunday joins Monday), W1 (Monday-Friday GMT+0 weeks, Sunday joins Monday). "Last" = the latest candle fully closed at the decision. "Forming" = the candle containing the decision, from its open to the last M5 bar closed by then (H1, H4, D1, W1 only). ATR = 20 candles before, per timeframe.

## Votes (d = +1 buy, -1 sell; each vote +1 agrees with the trade, -1 against, 0 none)
On the last closed candle of each of the 5 timeframes:
- L1 close location: CL >= 0.67 votes up, CL <= 0.33 votes down.
- L2 rejection wick: lower wick >= 40% of range and >= 2x the upper wick votes up (lower prices rejected); mirror votes down.
- L3 named patterns: sign of the sum of claimed directions of the v80 stories on that candle.
- L4 against the previous candle: close above its high up / below its low down; else swept its low and closed back inside up / swept its high and closed back inside down.
- L5 displacement: body >= 60% of range and range >= 1.2 ATR votes the body's way.
- L6 failed pattern: the candle before had a directional story X and the last candle closed beyond that candle's far extreme the other way (below its low when X is up) -> votes -X.
On the forming candle of H1, H4, D1, W1:
- N1 power of three: price at the decision below the forming candle's open by >= 0.1 ATR votes for a buy (buying under the open), above votes for a sell.
- N2 sweep in progress: forming candle took the previous candle's low and price is back above it votes up; took its high and back below votes down (if both, none).
Each vote is multiplied by d. Context score S = sum of all 38 votes (5 x 6 + 4 x 2).

## Primary tests (fixed now)
1. Filter, per active strategy: skip trades with S < 0 ("the candles are against the trade"). Pass = kept trades' avg R beats all trades' avg R in both halves and in both pair sets, skipped trades negative in total R, and a random-removal check (remove the same number of trades at random, 2,000 draws) puts the real kept avg R in the top 5% (p < 0.05). This is the v53c rule plus the pair-set split.
2. Confidence, pooled over the four active strategies: trades split into thirds by S. Pass = top third avg R above the bottom third in both halves and both pair sets, and the regression of R on S (trades clustered by decision day) has t >= 2.
The same tests on paused Toni and order block are reported, not used for decisions.

## Report only (post-hoc, flagged)
- Each timeframe's own sub-score, and each of the 38 single votes as an "against" filter, pooled over the active four: a lead needs t >= 3 (38 tries).
- Size context (from v80): trades decided after a small / NR7 D1 vs a big / WR7 D1 - avg R and how often the target was reached.
- Example cards with the plain-words story of each timeframe (`narrate`).

## What would change live
Nothing automatically. A passing filter is offered to Ore as a rule; a passing confidence test is offered as a "candle context" line on every card (score + each timeframe's story). Whatever the result, the per-timeframe candle story can be shown on cards as information if Ore wants it.
