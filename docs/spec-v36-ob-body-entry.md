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
Run 29 Nov 2026 (`python -m backtest.ob_body_v36 PAIR` x 4, then no args). Average R after spread (trades):

| TF | Filter | Set | Edge (live) | Body (Ore's drawing) |
|---|---|---|---|---|
| H4 | D1 + H4 | main | -0.59 (11) | -0.49 (10) |
| H4 | D1 + H4 | fresh | -0.22 (10) | -0.32 (8) |
| H1 | D1 + H4 | main | -0.59 (28) | -0.37 (24) |
| H1 | D1 + H4 | fresh | -0.37 (29) | -0.28 (25) |
| H1 | D1 | main | +0.06 (51) | +0.05 (42) |
| H1 | D1 | fresh | -0.14 (65) | -0.11 (54) |
| M15 | D1 + H4 | main | -0.15 (123) | -0.18 (102) |
| M15 | D1 + H4 | fresh | -0.15 (105) | -0.17 (81) |
| M15 | D1 | main | -0.03 (191) | -0.07 (155) |
| M15 | D1 | fresh | -0.11 (189) | -0.23 (148) |

Rule: H1 with D1 + H4: body better on both sets (-0.59 -> -0.37, -0.37 -> -0.28); all timeframes with D1: body
worse on both (-0.03 -> -0.06, -0.12 -> -0.20). **Rule not met: live entry unchanged; Ore decides.** Every row is
negative or near zero either way. H4 has only ~10 trades per set and none reached 3R inside the 3-day hold
(v21's hold, too short for H4), so H4 says little.
