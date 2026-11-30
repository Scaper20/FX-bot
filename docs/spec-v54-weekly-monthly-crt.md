# Spec v54: CRT on weekly and monthly candles

Pre-registered 30 Nov 2026, before any result was looked at. Ore: "test the CRT candle logic on the weekly and monthly
TF with expectations, so that takes the previous 2 candles into consideration for the next week or month, you can even
do another variation that the peak or bottom of the swing has tapped into a FVG or OB or BB from the left hand side."

## Pattern (Ore's CRT rules, same as the live D1/H4 CRT)
Weekly and monthly candles as in spec v53 (`engine/htf_bias.weekly/monthly`, GMT+0 daily candles, Sunday joins Monday).
- **C1** = a finished week (month): its high, low and 50%.
- **C2** = the next week (month): trades beyond one side of C1 (above the high -> sell setup; below the low -> buy
  setup) and **closes back inside C1's body** (between C1's open and close). If C2 swept both sides, both setups count
  (as the live CRT scanner does).
- Known when C2 closes; the **expectation** is for **C3**, the next week (month).

## Expectations measured on C3
- **Closes the expected way**: C3 closes below C2's close (sell) / above (buy).
- **T50**: price reaches C1's 50% before going beyond C2's extreme.
- **Opposite side**: price reaches C1's other extreme before going beyond C2's extreme.
Each against its chance rate (50% for the close; risk / (risk + reward) for the targets).

## As a trade
Market entry at C3's open (C2's close), stop beyond C2's extreme plus 2 spreads, target the 50% or the opposite side,
time exit at C3's close; second version holding to C4's close. R after spread, on the finest data (M1, or M5 for the
Twelve Data pairs).

## Variation: the sweep tapped a zone on the left
C2's extreme (the swing peak for a sell, bottom for a buy) sits inside an order block, breaker or FVG pointing the
trade's way that existed before C2 opened (`engine/smc_poi.htf_zones`, the zones Ore's model uses, here with breakers
included). Two zone timeframes: the CRT's own (weekly zones for a weekly CRT, monthly for monthly) and one lower
(daily for weekly, weekly for monthly). Rows: all, tapped a zone (own TF), tapped (lower TF), tapped either, tapped
neither.

## Markets and period
Nine markets (GBP/USD, gold, EUR/USD, silver, USD/CHF, GBP/AUD, AUD/JPY, EUR/NZD, EUR/CAD), Nov 2021 / mid-2022 to
Nov 2026. Samples will be small (roughly 40-60 weekly setups per market, 5-15 monthly).

## Decision rule
A version **works** if, pooled over the nine markets: its target is hit more often than chance with z >= 2, its
average R after spread is above 0, and it is positive in both halves (before 2024 / from 2024). Primary (named in
advance): **weekly CRT, all setups, T50, hold one week**. The rest are leads. Nothing goes live without Ore's decision;
a version that works would be offered as a weekly/monthly bias or a new strategy.

## Result (run 30 Nov 2026; `backtest/reports/htf_crt_v54.md`, `backtest/htf_crt_v54.py`, `backtest/out/v54_*.csv`)
**Primary (weekly CRT, all setups, T50, one week) meets the rule, but the edge is small**: 472 weekly setups on 9
markets; the 50% was reached before C2's extreme in 76% vs a 70% chance rate (z +2.3); average +0.03R per trade after
spread (+0.01R before 2024, +0.05R from 2024). The opposite side of C1: 53% vs 52% (chance). C3 closed the expected way
52% of the time. Zone variation (C2's extreme in an OB/BB/FVG on the left): no improvement on weekly (own TF +0.02R,
202; lower TF +0.03R, 334). Monthly: 93 setups, T50 77% vs 71% (z +1.1), +0.07R, fails the halves; monthly CRTs whose
extreme tapped a zone did best (41 setups, 84% vs 66%, +0.24R) but negative before 2024 (-0.07R) - a lead only.
Nothing live. Read: a weekly CRT tells you price will more often than chance come back to C1's 50% the next week, but
the target is close to the entry (chance already 70%), so the trade itself earns almost nothing; the opposite side is
a coin flip.
