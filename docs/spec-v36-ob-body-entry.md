# Spec v36: order-block entry at the body, H4 and lower timeframes (pre-registered 29 Nov 2026)

## Why
Ore sent a chart of how he draws an order block (H4, buy): the box is the down candle before the engulfing move;
the **entry is the top of that candle's body** (its open) and the **stop is under the candle's low** ("Order Block
Low"). The code enters at the first candle's wick edge (its high, for a buy). Ore: "test this one, this was gotten
from the H4 TF, test it on lower TF also".

## Test (same machinery as spec v21, `backtest/ob_v21.py`)
- Order block: Ore's 2/3-candle block at the origin of every external-structure MSS on the timeframe, complete by
  the MSS candle (unchanged).
- **edge** (live now): limit at the first candle's near edge (buy: its high). **body** (Ore's drawing): limit at the
  first candle's body edge (buy: the higher of its open and close). Stop for both: beyond the formation's extreme
  (Ore's "Order Block Low") or the move's extreme, whichever is further, + 2 spreads. Target 3R. Order valid 12
  candles of the timeframe; 3-day hold (v21).
- Timeframes: H4, H1, M15. Direction filters reported: D1 + H4 trend (the live order-block strategy), D1 trend only,
  none.
- Data: GBP/USD + gold (main) and EUR/USD + silver (fresh), Nov 2021 - Nov 2026, Ore's spreads, 1-minute scoring.

## Rule
The live entry changes from edge to body (in the order-block, IRL/ERL and Lingard strategies, which use the same
block entry) only if, at H1 with the D1 + H4 filter **and** pooled over all three timeframes with the D1 filter,
body has a higher average R after spread than edge on **both** the main and the fresh set. Otherwise Ore is shown
the numbers and decides.

## Results
(appended after the run)
