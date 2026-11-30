# Spec v58: turtle soup, alone and inside every strategy

Pre-registered 30 Nov 2026, before any result was looked at. Ore: "Have you heard of turtle soup, try combining it
with all the strategies and replacing it with some concepts in each strategy." Nothing goes live without Ore's decision.

## Turtle soup (Connors & Raschke, *Street Smarts*, 1995; ICT uses the name for the same stop-run idea)
On a timeframe X (D1 = the original; H4 and H1 also tested), N = 20, sell side shown (buy = mirror):
- **Level**: the highest high of the previous 20 candles, made **at least 4 candles earlier** (known at candle k's
  open). Each level is used once (its first run).
- **TS**: during candle k price trades above the level, then trades back below it **within the same candle**.
  Entry = sell stop at the level (filled when price comes back to it; M5/M1 data), stop = the highest price so far
  + 2 spreads.
- **TS+1**: candle k **closes** above the level; during candle k+1 price trades back below the level -> sell stop at
  the level, stop = highest price of candles k and k+1 so far + 2 spreads.
- **TS-mss** (the ICT/CRT way): after the run above the level, the first M5 market structure shift down (shared
  engine rule) while still within candle k or k+1, closing back below the level; market at its close, stop = the
  highest price since the run + 2 spreads.
- Exits: target **2R** (primary) or 3R; time stop 5 candles of X. No breakeven, no partials. After spread.

## Part A: turtle soup on its own
3 timeframes x 3 entries x 2 targets. **Primary: D1 TS, 2R.** Passes if average R after spread > 0 on all three
sets, at least 30 trades on the main set, positive in both halves (before 2024 / from 2024, pooled) and the target
hit more often than chance (z >= 2, pooled). Part A with TS-mss on H4/D1 is also **CRT with its one-candle range
replaced by the 20-candle turtle-soup level** (the CRT replacement).

## Part B: turtle soup as a filter for all six strategies
A **recent turtle soup** in direction d on X (D1: within the last 5 candles; H4: last 6): a candle ran the 20-candle
low (level at least 4 candles old) and a candle has since **closed** back above the level, and no later close below
the run's low. Known at that close (no look-ahead). Filters on each strategy's current trades:
- **not against**: skip trades with a recent TS the other way (D1 or H4, tested separately);
- **with only**: keep only trades with a recent TS their way.
Trades: the spec v47 live-scanner replay (all six incl. CRT, 8 pairs, Jun 2022 - Nov 2026) and the spec v51 backtest
trades of the five smart-money strategies (current rules incl. ranging filters; 9 markets).

## Part C: turtle soup replacing a concept
- **Ore's model**: the H4 POI (fresh H4 order block / FVG, first tap) is replaced by a **turtle-soup run**: zone =
  from the level to level + 1 x ATR(14) of X, first touch = the run; same M15 reversal pattern, entries, 3R, ranging
  filter. X = H4 (primary) and D1. Also "POI or turtle soup" (either counts).
- **IRL/ERL**: the H4 IRL/ERL draw is replaced by a recent H4 turtle soup in the trade's direction (D1 trend kept).
- **Order block**: the H4 trend is replaced by a recent H4 turtle soup (D1 trend kept).
- **CRT**: Part A TS-mss (above).
- Toni and Lingard already use a liquidity sweep inside their entries; for them the D1 trend is replaced by a recent
  D1 turtle soup.
Smart-money parts use the spec v51 backtest machinery (same setups, entries, stops, targets, ranging filters).

## Decision rule (Parts B and C, per strategy)
A change **passes** if its average R after spread is at least the current rule's on every set where both have trades
(at least two sets counted); "not against" must also keep at least half of the main-set trades, and a replacement must
also not lower the total R over all sets. A pass is offered to Ore; nothing goes live without his decision.
Sets: main GBP/USD + gold, fresh EUR/USD + silver (Dukascopy M1, Nov 2021 - Nov 2026), other = USD/CHF, GBP/AUD,
AUD/JPY, EUR/NZD, EUR/CAD (Twelve Data M5, mid-2022 - Nov 2026); replay sets without silver.
