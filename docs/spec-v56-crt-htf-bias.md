# Spec v56: weekly / monthly CRT as a direction bias for the third candle

Pre-registered 30 Nov 2026, before any result was looked at. Ore: "use CRT on the weekly and monthly time frame to know
where the third candle is going ... just like the daily trend or the H4 trend."

## Bias
Weekly and monthly candles as in spec v53/v54. When C2 closes back inside C1's body after sweeping one side of C1
(Ore's CRT rules), the bias for the whole of **C3** (the next week / month) is the CRT's direction: sweep of C1's high ->
**down**, sweep of C1's low -> **up**. If C2 swept both sides, no bias. Outside such weeks (months) there is no CRT bias.
Known from C2's close (no look-ahead).

## Part A (already measured in spec v54)
C3 closed in the CRT direction 52% of 472 weekly / 51% of 93 monthly setups; reached C1's 50% first 76% vs 70% chance.

## Part B: as a bias for the strategies
For every trade shown while a weekly (monthly) CRT bias is active, does it go with the bias or against it? Filters:
- **not against** (primary): skip trades against an active CRT bias; keep the rest (with it, or no active CRT).
- **with only**: keep only trades in the direction of an active CRT bias.
- **both agree**: weekly and monthly CRT both active and pointing the same way, trades with it only.
Trades: (1) the spec v47 live-scanner replay, all six strategies incl. CRT, 8 live pairs, Jun 2022 - Nov 2026, sets
main GBP/USD + gold / fresh EUR/USD / other five pairs; (2) for the five smart-money strategies also the spec v51
backtest trades (main GBP/USD + gold, fresh EUR/USD + silver, other five pairs). For each strategy and filter: kept and
skipped trades (count, win rate, average R, total R).

## Decision rule
As spec v53: a filter **passes for a strategy** if its average R after spread is at least the current rule's on every
set where both have trades (at least two sets counted); "not against" must also keep at least half the main-set trades.
Primary: **weekly CRT, not against**, on the live-scanner replay. A pass is offered to Ore as a rule for that strategy;
nothing goes live without his decision. "With only" and "both agree" keep few trades: reported as leads.

## Result (run 30 Nov 2026; `backtest/reports/crt_bias_v56.md`, `backtest/crt_bias_v56.py`)
A weekly CRT bias is active for 19% of replay trades, a monthly one for 17%. **Primary (weekly CRT, not against,
replay) passes for Lingard only** (skips 5 trades, all losers; backtest agrees: 6 skipped, -0.58R) - too few trades to
act on. Other passes, all small: monthly CRT "not against" for Ore's model (replay skips 4, all lost; backtest skips 6,
-0.38R) and for the order block (no real change). Not passing but worth noting for CRT: trades against an active
**monthly** CRT lost in every year 2022-26 (124 trades, -0.22R, -27.8R) - fails the rule only because the 23 EUR/USD
ones made +0.22R; on top of the live weekly-structure rule it would skip 94 more CRT trades at -0.13R (kept +0.17R ->
+0.22R). Weekly CRT "with only" for CRT: +0.28R on 128 trades but -0.03R without its 3 biggest winners. IRL/ERL and
Ore's model on the backtest: the trades against a weekly CRT bias were their best (+1.25R / +0.88R). Nothing live.
