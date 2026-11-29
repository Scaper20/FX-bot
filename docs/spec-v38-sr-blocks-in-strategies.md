# Spec v38: Smart Risk order blocks inside every strategy (pre-registered 29 Nov 2026)

## Why
Ore, 29 Nov 2026: the Smart Risk notes are "for how to draw and detect order blocks, not that you want to trade
only order blocks alone ... use it to test all the strategies that include order block formations".

## What changes (only the order block; every other rule of each strategy stays as live)
- **ore** (live now): Ore's 2/3-candle block (engulfing, or candle + pin bar + engulfing), box from the first candle.
- **sr**: Smart Risk block: the last opposite-close candle, or run of them, at or up to 3 candles before the move's
  origin; zone = the run's high to low; entry at the near edge (buy: the run's high; sell: its low).
- **srq**: sr + Smart Risk Q1 (an FVG in the move away, complete by the break) and Q2 (the run took the previous
  candle's high/low).
- Switch: `engine.smc_structure.OB_STYLE` (env `OB_STYLE`), default `ore`; one function `zone_block` used by every
  strategy and by the H4 zones of Ore's model. CRT's order-block entries (E4 open/edge, E5 middle) switch too.

## Strategies and the row that is compared (the live settings)
| Strategy | Where the block is used | Row |
|---|---|---|
| Order block | block at the H1 MSS origin | H1, 3R, D1 + H4 trend (spec v22 script) |
| IRL/ERL | same block | H1, 3R, H4 IRL/ERL + D1 trend (spec v23 script) |
| Toni | block at the origin as a POI choice | H1, liquidity target, D1 trend (v22) |
| Lingard | block beyond the first-pullback liquidity | H4, 5R, D1 trend, London/NY (v22) |
| Ore's model | H4 zones + M15 block / breaker | M15, 3R, D1 trend (spec v26 script) |
| CRT | E4/E5 order-block entries | design + check + final periods, options with E4/E5 that match Ore's rules (session, direction) |

Data: GBP/USD + gold (main), EUR/USD + silver (fresh), Nov 2021 - Nov 2026, Ore's spreads, 1-minute scoring.

## Rule (per strategy)
The live block for a strategy switches to sr or srq only if that style's average R after spread is higher than ore's
on **both** sets **and** its total R is not lower on the main set. If both sr and srq qualify, the one with the higher
main-set average. Otherwise the strategy keeps ore. Ore decides on any change before it goes live.

## Results
(appended after the run)
