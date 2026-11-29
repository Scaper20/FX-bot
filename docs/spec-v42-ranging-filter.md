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
Run 30 Nov 2026: `python -m backtest.range_v42 PAIR` for 9 markets, then no args (`backtest/out/rg42_summary.csv`,
`rg42_verdict.csv`). How often each measure says "ranging" (GBP/USD H4 / D1): ADX 33% / 34%, choppiness 7% / 9%,
efficiency ratio 67% / 68% (too broad: it can never keep half the trades), structure flips 34% / 50%, EMA crossings
26% / 22%, 3-of-5 25% / 25%.

**15 of 72 checks pass on all three sets** (about 2 would be expected by luck if the measures meant nothing).

| Strategy | Filters that help (of 12) | Best one: avg R all -> kept (trades kept), main / fresh / live replay |
|---|---|---|
| Order block | 8 | D1 3-of-5: +0.06 -> +0.17 (51) / -0.07 -> +0.09 (58) / -0.54 -> -0.46 (59) |
| Lingard | 4 | D1 ADX < 20: +0.22 -> +0.68 (14) / +0.53 -> +0.55 (21) / +0.06 -> +0.52 (26) |
| Ore's model | 2 | D1 ADX < 20: +0.36 -> +0.46 (28) / +0.42 -> +0.60 (19) / +0.06 -> +0.21 (33) |
| Toni | 1 | H4 EMA crossings: -0.06 -> -0.04 / -0.17 -> -0.07 / -0.11 -> -0.08 |
| IRL/ERL | 0 | removing ranging trades hurts it (D1 ADX: +0.46 -> -0.04 on main) |
| CRT | 0 | no filter lifts it above zero on any set except one |

**D1 ADX(14) < 20** (skip when the daily trend strength is weak) is the one filter that helps three strategies
(order block, Lingard, Ore's model) on all three sets. It removes about 15-40% of their trades. IRL/ERL and CRT,
which are built around ranges, do worse without their ranging trades.

**Read with care.** The order block stays negative on the live replay even after the filter (it loses less). Lingard
and Ore's model keep 14-33 trades per set. The live replay overlaps the backtest on GBP/USD, gold and EUR/USD in
2025-26 (the other 5 pairs are new). Nothing changes live without Ore's decision.
