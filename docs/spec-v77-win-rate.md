# Spec v77: raising the win rate

Pre-registered 3 Dec 2026, before any result. Ore: "find a way to increase the win rate".

A win rate can always be raised by moving the target closer, so a higher win rate is only worth having if it
(a) makes at least as much per trade, or (b) passes the prop account more often (fewer losses in a row against the 5%
trailing limit). Both are measured. Nothing changes live without Ore's decision.

## Trades
Every filled trade of the active strategies in the spec v61 live-scanner replay (engine v2.13 rules, 8 live pairs,
Jun 2022 - Nov 2026): CRT, IRL/ERL, Lingard, Ore's model (647 trades). Same fill time, entry and stop as the replay.
Re-scored on 1-minute candles (5-minute where 1-minute is missing) by one simulator for every scheme: stop checked
first inside a candle, one spread charged per trade (spread / risk), closed at the hold limit (5 days; Lingard 10).
The "current" row is the replay's own target re-scored by this simulator (single exit, no 50% management), so it can
differ from the replay's R.

## Part A: exits (same trades, same entries)
current target; fixed 1R, 1.5R, 2R; breakeven (stop to entry after +1R, current target); half off at 1R + breakeven,
rest at the current target; half off at 2R + breakeven, rest at the current target.
- **Per trade**: a scheme beats the current one if its win rate is higher AND its average R is not lower in either half
  (2022-23 / 2024-26), per strategy and for the four together.
- **Prop**: the spec v64 prop simulator (Equity Edge rules, Monday starts, the four Prop-page presets) on the current
  plan (Ore's model + IRL/ERL) and on all four active strategies. A scheme helps the prop plan if pass rate is higher
  in both halves and value per account is higher on >= 3 of the 4 presets (the v64 rule).

## Part B: picking trades that win more often (target unchanged)
Filters, each judged alone: (1) another strategy (any of the six, shown or not) had a setup on the same pair and
direction within 24 hours before the fill (agreement); (2) the target sits at or before the nearest untaken draw on
liquidity beyond the entry (engine/dol.py, known at the fill), i.e. price is drawn through the target;
(3) both together. A filter passes if the kept trades beat the skipped ones on win rate vs chance and average R in both
halves, kept average R is higher than all trades in both halves, and fewer than 5% of random removals of the same size
do as well (10,000 draws).

## Report
`backtest/reports/winrate_v77.md`, script `backtest/winrate_v77.py`, unit test of the exit simulator on hand-built
candles.
