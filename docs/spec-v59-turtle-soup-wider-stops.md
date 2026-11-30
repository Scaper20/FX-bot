# Spec v59: turtle soup with wider stops

Pre-registered 30 Nov 2026, before any result was looked at. Follows spec v58, where the plain turtle soup hit its
target far more often than chance before costs on every market, but the stop sat just past the run so the spread was
12-36% of the risk and took most of the edge. Ore: "Yes, test turtle soup with wider stops". The idea for this test
was chosen after seeing v58, so a pass here is weaker evidence than a first-time pass.

## Setup (unchanged from v58, entry "TS")
Level = the previous 20-candle high (low), made at least 4 candles earlier. Price runs past it during candle k and
comes back through it later in the same candle -> stop entry at the level. Timeframes D1, H4, H1. Targets 2R and 3R
(R = the risk of that variant). Time stop 5 candles of the timeframe. After spread. Same data and sets as v58.

## Stop variants
- **base**: the run's extreme + 2 spreads (v58).
- **ATR buffer**: the run's extreme + 2 spreads + k x ATR(14) of the setup timeframe (known at candle k's open),
  k = 0.25, **0.5**, 1.0.
- **Minimum risk**: as base, but the stop is at least 10 (or 20) spreads from the entry.
- **Spread cap** (filters, stop as base): skip trades where the spread is more than 10% (or 15%) of the risk.

## Primary (named in advance)
**H4, ATR buffer 0.5, 2R.**

## Decision rule (as v58 Part A)
A version **passes** if its average R after spread is above 0 on all three sets (main GBP/USD + gold, fresh EUR/USD +
silver, other USD/CHF, GBP/AUD, AUD/JPY, EUR/NZD, EUR/CAD), it has at least 30 trades on the main set, it is positive
in both halves (before 2024 / from 2024, pooled) and its target is hit more often than chance (z >= 2, pooled). If the
primary passes it is proposed to Ore as a live strategy (forward test). If only other versions pass, the best by pooled
average R is a candidate, chosen after the fact. Reported with trades, win rate, average and total R, worst losing run
and by year. Nothing goes live without Ore's decision.

## Result (run 30 Nov 2026; `backtest/reports/turtle_stops_v59.md`, `backtest/turtle_stops_v59.py`)
Base stop reproduces spec v58 exactly (GBP/USD 114 / 554 / 1,805 trades, same R). **No version passes; primary
H4 ATR 0.5 2R fails** (-0.02 / -0.08 / +0.01R, z -11). Every wider stop is worse than the base stop on GBP/USD + gold
and its target is hit **less** often than chance (H4 z: base +13, ATR 0.25 +0.7, ATR 0.5 -11, ATR 1.0 -33). The
spread caps (keep only trades whose stop is >= 7-10x the spread) are also negative with z below 0. So v58's
before-cost edge lives only in the trades with very tight stops (a few spreads past the run) - exactly where the
backtest is least trustworthy (a real stop-entry fills with slippage; bid-only data at that scale). Turtle soup is
not worth trading on these markets with these rules. Nothing live.
