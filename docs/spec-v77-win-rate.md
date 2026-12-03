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

## Results (3 Dec 2026; report `backtest/reports/winrate_v77.md`)
Exit simulator unit-tested (3 tests; my first breakeven test expected the wrong bar, the simulator was right). A bug in
the Part B agreement filter (setup times in microseconds vs fills in nanoseconds: 0 trades matched) was fixed before
reading that filter's results.

**Nothing passes.** 647 trades, current exits +0.31R a trade, 26% wins (re-scored with one simulator; the replay's own
management gives +0.44R).
- **Exits:** every exit that raises the win rate lowers the money: 1R target 53% wins -0.05R; 1.5R 44% -0.02R; 2R 38%
  +0.02R; half at 1R + breakeven 53% -0.02R; half at 2R + breakeven 38% +0.05R. Breakeven at 1R lowers the win rate
  (15%) and makes +0.01R. CRT loses with every alternative exit; IRL/ERL holds up best (1R: 59% wins, +0.11R).
- **Prop:** no exit beats the current one on the current plan (34 / 40 / 52 / 83% pass on the four presets); 1R
  targets pass 0-16%, half at 1R 18-19%. Breakeven at 1R is closest (33 / 44 / 51 / 67%): better from 2024 on three presets (e.g. 1-Step 1.5% 38% vs 35%) but worse before 2024 on all four, and much worse on 2-Step (67% vs 83%).
- **Picking trades:** another strategy agreeing (209 trades) wins more often (30% vs 24%) but makes less (+0.23R vs
  +0.36R); no liquidity between entry and target (31 trades) +0.35R vs +0.31R, luck 42%; both 18 trades -0.01R. None pass.
No live change.
