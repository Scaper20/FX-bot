# Spec v39: Ore's body entry inside every strategy (pre-registered 29 Nov 2026)

## Why
Ore, 29 Nov 2026, after spec v38: "try to enter from the body and let's see the result ... make the H4 entry from
the body for the order block and then test it out." Spec v36 tested his drawing (H4 chart: entry at the top of the
down candle's body, stop under the Order Block Low) only in the order-block strategy.

## What changes (`OB_STYLE=body`; every other rule stays as live)
- Ore's 2/3-candle block as live, but its near edge (the entry) is the first candle's **body** edge (buy: the higher
  of its open and close; sell: the lower) instead of its wick. The far edge and the stops are unchanged.
- **Order block, IRL/ERL, Lingard, Ore's model (M15 OB entry):** limit at the body edge.
- **Toni:** the order-block POI entry is always the body edge (live: the wick edge unless the wick is longer than
  the body).
- **Ore's model H4 zones:** H4 order-block zones are drawn from the body edge to the far edge, so price must reach
  the body to touch them.
- **Breakers stay as live** (Ore's model BB entries and H4 breaker zones keep the wick box). Ore asked about order
  blocks only.
- **CRT is not run:** its order-block entry E4 already sits at the block candle's open, i.e. the body.

## Rows compared (the live settings, same as spec v38)
Order block H1 3R D1+H4; IRL/ERL H1 3R H4 IRL/ERL + D1; Toni H1 liquidity target D1; Lingard H4 5R D1 London/NY;
Ore's model M15 3R D1. Baseline = spec v38's "ore" runs (live code, wick edge).
Data: GBP/USD + gold (main), EUR/USD + silver (fresh), Nov 2021 - Nov 2026, Ore's spreads, 1-minute scoring.

## Rule (per strategy)
A strategy switches to the body entry only if its average R after spread is higher than the wick edge's on **both**
sets **and** its total R on the main set is not lower. Ore decides before anything changes live.

## Warning, stated before the run
Several rows have 20-50 trades per set; differences of 0.1-0.2R there can be luck. A body entry fills less often
(price has to come further), so trade counts will drop.

## Results
(appended after the run)
