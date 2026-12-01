# Spec v71: Ore's H4 leg-origin sweep (M15 sweep order block to the H4 low)

Pre-registered 1 Dec 2026, before any backtest result was looked at. Source: Ore's EUR/USD chart and voice note of
1 Dec 2026 ("the last leg downwards on the 4 hours ... came from the order block and there was a sweep of liquidity
... on the 15 minutes there's an order block, and that order block has already swept a previous high ... a trade I
will take to the low"). Replication: `backtest/chart_ore_trade.py` -> `docs/ore_trade_eurusd_2026-12-01/`.

## Ore's trade, as read from the candles (EUR/USD, GMT+0)
- H = 1.09255, the H4 high of 30 Nov 08:00 (3-candle swing high; the H4 high before it was 1.09252, equal highs).
- The leg from H fell to L = 1.08643 (30 Nov 16:00-17:15) with no H4 swing high in between.
- 1 Dec: price rallied back; the M15 up-close run 10:15-10:30 (1.09179-1.09259) traded above H at 10:30 and that
  candle closed back below H (1.09245).
- Sell limit in the middle of that M15 block 1.09219, stop above the sweep 1.09259 + 2 spreads, target L 1.08643
  (10.3R before spread). Filled 10:45, target reached 15:00 (low 1.08527); the stop was never touched.

## Rule (sell; buy is the mirror)
1. **H**: an H4 3-candle swing high (high above the candle before and the candle after), known when the next H4
   candle closes.
2. **The leg**: L = the lowest price after H's candle, up to the sweep. No H4 swing high between H and L (H is the
   last swing high before the low). Leg size H - L >= 1.0 x H4 ATR(14) at H's candle.
3. **Sweep**: the first M15 candle after H is confirmed whose high is above H, within 30 H4 candles of H. One setup per H.
4. **Back below**: an M15 candle closes below H within 4 M15 candles of the sweep (the sweep candle itself counts).
   Order placed at that close.
5. **M15 order block**: the up-close M15 run that made the highest point between the sweep and the close back below
   (the `engine.structure.cisd_level` run: the last up-close candle at or before the top, back to the first of its
   run, at most 10 candles). Zone = lowest low to highest high of the run (top included).
6. **Order**: sell limit at the zone middle; stop = the highest point (step 5) + 2 spreads; target = L. Skip if the
   reward is below 3 x the risk (Ore's minimum, before spread). Valid 16 M15 candles (4 hours); cancelled if price
   reaches L first. Hold up to 3 days after the fill, then close at market.
Scored on 1-minute candles (5-minute for the 15 Twelve Data pairs) with the spread on entry and exit (`backtest.advanced.Outcome`).

## Variants (one change at a time; leads only)
entry at the zone's near edge (bottom for a sell); market at the close back below; leg >= 0 ATR; leg >= 2 ATR;
sweep >= 1 spread above H; H = 5-candle swing high; max age 15 / 60 H4 candles; D1 trend agrees; H4 trend agrees
(external structure, close); fixed 3R target instead of L.

## Markets and sets
main GBP/USD + gold; fresh EUR/USD + silver (Dukascopy 1-minute, Nov 2021 - Nov 2026); other USD/CHF, GBP/AUD,
AUD/JPY, EUR/NZD, EUR/CAD; new 15 (Twelve Data 5-minute, mid-2022 - Nov 2026). Trades from 2022.

## Judging (the base rule "works" only if ALL hold)
- average R after spread > 0 on every set (main, fresh, other, new 15) and in both halves (before 2024 / from 2024);
- at least 30 trades on main;
- pooled t-statistic >= 2.5 (12 versions are looked at);
- wins (R > 0) above chance (risk / (risk + reward)) with z >= 2.
If the base works it goes live as a new strategy (Ore's standing instruction), labelled with its evidence. A variant
that meets every condition is a lead only (chosen after seeing results).

## Code checks (before results are read)
Unit tests: Ore's EUR/USD trade is found with the exact levels from the live candles; the mirrored candles give the
same trade as a buy; no setup when the sweep candle closes above H and the next 3 do too, when an H4 swing high sits
between H and L, or when the reward is under 3R. Look-ahead: the same setup is found when every candle after the
order time is removed. Independent audit of 100 random trades from the raw candles (rules re-checked by separate
code), checked against deliberately corrupted rows.

## Results (run 1 Dec 2026; `backtest/legsweep_v71.py PAIR` then no args, report `backtest/reports/legsweep_v71.md`,
unit tests `tests/test_legsweep_v71.py`, audit `backtest/out/v71_audit.csv`)
**Code checks:** 7 unit tests pass on Ore's real EUR/USD candles (the trade is found with his levels: H 1.09255, L
1.08643, block 1.09179-1.09259, entry 1.09219, stop 1.09275, 10.3R; mirrored as a buy; the three no-setup cases; no
look-ahead). The look-ahead unit test caught one bug before the run: the "within 30 H4 candles" limit was cut at the
last H4 candle in the data, so with fewer candles (live) a sweep could be missed - fixed (the limit only applies once
those candles exist). Audit: 0 problems in 100 random base trades (independent re-derivation from the raw candles +
cut-after-the-order look-ahead check); 16 of 16 deliberately corrupted rows flagged.
**The base rule FAILS.** 9,977 trades on 24 markets, -0.39R a trade after spread (main -0.43R / fresh -0.28R / other
-0.34R / new 15 -0.41R; before 2024 -0.44R, from 2024 -0.35R; every year and every market negative; t -22.6). Wins
13% vs 18% chance (z -12.4); target reached 12.3% vs 17.7% chance. Before spread (main + fresh, same setups) -0.26R,
target 11.7% vs 17.2% chance (t -5.4): the loss is not only the spread - after a small M15 sweep of the H4 leg high,
price more often carries on through the stop than turns to the low. Every variant loses (-0.06 to -0.65R); the least
bad is market entry at the close back below (-0.22R overall, fresh -0.06R). Not live.
