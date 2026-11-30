# Spec v44: Ore's model, the H4 POI must hold (pre-registered 30 Nov 2026)

## Why
Ore, 30 Nov 2026: "from the H4 Point of Interest eg OB BB FVG once price reaches there, the whole point is to see a
reaction from it, so if price breaks through it, then it's invalid and the whole setup is reanalysed from Daily
again. Please test this out and also confirm that is what we have."

## What the live code does now (engine v2.5)
- H4 zones: fresh order blocks (Ore's block) and FVGs; H4 breakers ignored (Ore, 27 Nov; spec v31 tested them back in
  and they did worse).
- The M15 top (bottom) of the move must lie inside the zone, within 20 M15 candles after price first touched it, and
  the M15 MSS -> BOS must follow within 30 candles. So a wick beyond the zone at the top already rules a setup out.
- Not checked: (1) a candle **closing through** the zone between the first touch and the order (price can close
  through, come back and make a lower top inside it); (2) a close through the zone **after** the order is placed and
  before it fills (the order stays). After a zone is used, the next setup always needs a new fresh zone that agrees
  with the D1 trend (that part is "re-analysed from Daily" already).

## Rules compared ("through" = a close beyond the zone's far side: above its high for a sell zone, below its low for
## a buy zone; everything else as live)
- **live:** as now.
- **m15:** the setup is invalid if any M15 candle closed through the zone from the first touch to the order candle.
- **h4:** the same, counting only H4 candle closes.
- **m15+cancel / h4+cancel:** as m15 / h4, and a pending order is cancelled when such a close comes before the fill.
Switches: env `ORE_POI_BREAK` = m15 | h4 (engine, default off), `ORE_POI_CANCEL` = m15 | h4 (backtest order window).

## Data and rule
`backtest/ore_v26.py` (the live function), GBP/USD + gold (main) and EUR/USD + silver (fresh), Nov 2021 - Nov 2026,
Ore's spreads, 1-minute scoring, D1 trend, 3R.
- If a rule gives **exactly the same trades** as live, it is adopted (it is Ore's rule and costs nothing).
- Otherwise a rule replaces live only if its average R after spread is higher on **both** sets and its total R on the
  main set is not lower; then it is confirmed on the 2025-26 live-scanner replay of all 8 live pairs (average R not
  lower than live's +0.06R from spec v41). If several pass, the one with the higher main average.
- Ore's description is the reason for the test; the numbers decide whether the stricter version goes live.

## Results
(appended after the run)
Run 30 Nov 2026: `python -m backtest.poi_break_v44 MODE PAIR` x 20, then no args (`backtest/out/pb44_summary.csv`).
**All four rules give exactly the same trades as live** (main 34 trades +0.32R, fresh 30 trades +0.50R; 0 trades
removed or added).

Why (checked directly on GBP/USD and gold, 173 setups):
- **Before the order:** 0 setups had an M15 candle close through the zone between the first touch and the order.
  The live rule (the top must lie inside the zone, within 20 M15 candles of the first touch) already rules it out.
- **After the order:** a close through the zone comes later in 157 setups (median 200-300 M15 candles), but in
  none of them before price reached the entry. For a sell, price has to rise through the entry (inside the zone)
  before it can close above the zone, so the order fills first, and the stop (beyond the top, which is inside the
  zone) takes the trade out.

**Verdict:** the live model already does what Ore describes: a break through the H4 POI means no setup, or a stopped
trade; the next setup needs a new fresh zone that agrees with the D1 trend. By the rule, the explicit check is adopted
(no change to any trade): `ORE_POI_BREAK` default becomes "m15". No pending-order cancel is needed (it can never
trigger before the fill).
