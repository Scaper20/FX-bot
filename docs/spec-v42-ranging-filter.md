# Spec v42: skip trades in ranging markets (pre-registered 30 Nov 2026)

## Why
Ore, 29 Nov 2026: "test for ranging market conditions, when a market has not clear direction a trade should not be
taken. I don't know the full concept yet but run series of test on it and also how it affects each existing
strategy."

## What "ranging" means here
Ore has not defined it, so this tests five standard, objective measures of "no clear direction", each on H4 and on
D1, using only candles closed before the setup's decision time (no look-ahead). Thresholds are the usual textbook
values, fixed before the run; none is tuned.
1. **ADX(14) < 20** (Wilder): trend strength weak.
2. **Choppiness Index(14) > 61.8**: 100 * log10(sum of true range / (highest high - lowest low)) / log10(14).
3. **Efficiency ratio(20) < 0.30** (Kaufman): |close - close 20 candles ago| / sum of |close-to-close moves|.
4. **Structure flips**: among the last 4 external-structure events (BOS/MSS, close breaks, the code every
   smart-money strategy uses), the direction changed at least twice.
5. **EMA(50) crossings**: closes crossed the 50-period EMA at least 4 times in the last 30 candles.
6. **Composite**: at least 3 of the 5 measures say ranging (H4, and separately D1).
That is 12 filters. A filter removes the trades whose setup came while it said "ranging".

## Trades tested (the live settings, engine v2.5, already scored in spec v41)
- **Set 1, main:** backtest Nov 2021 - Nov 2026, GBP/USD + gold (spec v41 part A).
- **Set 2, fresh:** the same on EUR/USD + silver.
- **Set 3, live replay:** the live scanner replayed 1 Jan 2025 - 18 Nov 2026 on all 8 live pairs (spec v41 part B);
  6 of those pairs were never used to pick any rule.
Strategies: Order block, IRL/ERL, Toni, Lingard, Ore's model, CRT (part A: every option matching Ore's rules; part
B: the option ranked first).

## Rule (per strategy and filter)
A filter **helps** a strategy only if, on **all three sets**: the trades it keeps average more R than all trades,
the trades it removes average less than the ones it keeps, and it keeps at least half of the trades. Otherwise it does
not help. Anything that helps is reported to Ore; nothing goes live without his decision.

## Warning, stated before the run
12 filters x 6 strategies = 72 checks, so a few will pass by luck; requiring all three sets cuts that a lot. Small
strategies (IRL/ERL, Lingard, Ore's model: 24-53 trades per set) can swing on a few trades.

## Results
(appended after the run)
