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

## Result (run 30 Nov 2026; `backtest/reports/turtle_v58.md`, `backtest/turtle_v58.py`, audit `backtest/audit_turtle_v58.py`)
Audit: 1,200 sampled Part A trades (GBP/USD, gold, AUD/JPY) re-checked from the candles, 0 problems. Ore's-model
baseline reproduces spec v51 exactly (GBP/USD 11 trades +0.39R).
- **Part A: no version passes; primary D1 TS 2R fails** (main +0.15R/210, fresh -0.11R/203, other +0.02R/507).
  But the plain turtle soup (TS, stop entry back at the level) **hits its target far more often than chance before
  costs on every market** (pooled z +4.8 D1, +13 H4, +22 H1; per market H1 z +6 to +9, silver +2). After spread it is
  small: H4 2R main +0.14R (1,059), other +0.05R (2,609), fresh -0.10R (1,093) - silver -0.22R, EUR/USD +0.01R;
  gold best (+0.23R H4, +0.17R H1). The spread is 12-36% of the risk (stops sit just beyond the run), so costs take most
  of the edge. TS+1 and TS-mss (incl. CRT with a 20-candle range and M5 MSS entry) are negative, targets below chance.
- **Part B passes**: order block "not against a recent H4 TS" (replay and backtest; still negative overall), Ore's
  model "not against H4 TS" on the replay only (fails on the backtest: fresh +0.60 -> +0.49R) and "with H4 TS only"
  on the backtest (5 trades). Nothing for CRT, IRL/ERL, Toni, Lingard.
- **Part C**: order block with its H4 trend replaced by a recent H4 TS passes (29 trades +0.39R vs 120 trades -0.05R;
  6/4/19 trades per set - small). Ore's model POI -> TS: worse (POI or TS: more trades, lower average); IRL/ERL, Toni,
  Lingard replacements fail.
Nothing live. Lead for a pre-registered follow-up: the H1/H4 turtle soup with wider stops / a cap on spread vs risk.
