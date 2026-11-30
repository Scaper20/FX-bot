# Spec v50: IRL/ERL H1 FVG pullback in premium/discount; best entry and best wait

Pre-registered 30 Nov 2026, before any result was looked at. Ore (after v49): "Try using FVG in the proper
zones of a swing so for sell we use Premium zone FVG and vice versa. Test the best entry. Test the best time
to wait."

## Base (unchanged from spec v49)
Bias A (H4 IRL/ERL + D1 trend, live) or B (D1 + H4 trend), checked at the decision; first tap of an unfilled
H1 FVG pointing the bias way; the gap is dead if an H1 candle closes through it before the entry trigger
(the next gap tapped is a new candidate); first M5/M15 MSS (external structure, body close) in the bias
direction after the tap; 3R target, 5-day time stop, Ore's/assumed spreads, one setup per MSS.

## New 1: premium / discount
The swing = the dealing range known when the gap is tapped (its high and low, from the same external
structure every strategy uses). Equilibrium = the middle. A sell needs the gap's middle **above** equilibrium
(premium); a buy needs it **below** (discount). Two readings of "the swing": the **H1** dealing range and the
**H4** dealing range. Rows without the filter are shown for comparison.

## New 2: entries
- **E1** market at the MSS candle's close, stop beyond the pullback extreme the MSS launched from.
- **OB** limit at the near edge of Ore's 2/3-candle order block at that extreme (valid 12 entry candles).
- **LFVG** limit at the near edge of the last entry-timeframe FVG made by the MSS move (between the
  pullback extreme and the MSS candle), stop beyond the pullback extreme (valid 12 entry candles).
- **H1FVG** no lower-timeframe trigger: limit at the H1 gap's near edge when it is tapped, stop beyond the
  dealing range extreme on the far side (the swing high for a sell). One per gap.
Stops all have 2 spreads added.

## New 3: how long to wait for the MSS after the tap
1, 2, 4, 8 or 24 hours, or **until the gap is closed through** (at most 5 days).

## Sets
Main GBP/USD + gold, fresh EUR/USD + silver (Dukascopy M1, Nov 2021 - Nov 2026); other = USD/CHF, GBP/AUD,
AUD/JPY, EUR/NZD, EUR/CAD (Twelve Data M5, mid-2022 - Nov 2026).

## Decision rule
Same as v49: a row is a **candidate** if its average R after spread is above 0 on all three sets, it has at
least 30 trades on the main set, and its average R is at least the live IRL/ERL's on both main and fresh.
Among candidates the best pooled average R is proposed. Because many rows are tried (2 biases x 3 zone
choices x 2 timeframes x 3 entries x 6 waits + H1FVG rows), the report also gives how many rows pass and
the best row's result on each set separately; a lone pass among ~200 rows is treated as a possible fluke.
"Best entry" and "best wait" are reported as the averages over all rows sharing that entry / wait.

## Result (run 30 Nov 2026; `backtest/reports/irl_fvg_pd_v50.md`, grid `backtest/out/v50_grid.csv`)
**0 of 222 rows meet the rule; the live IRL/ERL stays as it is** (main +0.46R/24, fresh +0.10R/32, other
+0.45R/81). Premium/discount: no consistent help (median row main -0.05 none / -0.07 H1 / -0.10 H4; fresh
-0.09 / -0.04 / -0.01; other -0.15 all). Entries: none wins on all sets (order block best on main +0.10,
worst on fresh -0.36; market best on fresh +0.04). Wait: an MSS within 2 hours of the tap is best on main
(+0.39) and fresh (+0.02) but negative on the other pairs (-0.17); longer waits are all slightly negative.
The best main rows (+0.6R on 30-39 trades) all fail on fresh or the other pairs.
