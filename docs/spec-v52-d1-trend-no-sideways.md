# Spec v52: daily bias from swings, without the sideways guardrail

Pre-registered 30 Nov 2026, before any result was looked at. Ore after spec v51: "Retest it again, but this
time without sideways guardrails."

## Definitions (every day gets a direction once the first pattern has formed)
- **HOLD** (v51's swing rule, sideways removed): HH + HL turns it up, LH + LL turns it down; a mixed state
  keeps the last trend until the opposite pattern forms. Closes through the last swing count (as v51 SC).
- **BRK**: the side of the last daily close through the latest confirmed swing: a close above the last
  swing high = up, below the last swing low = down; it stays until the other side is closed through.
Swing sizes 5 and 7 candles: HOLD5, HOLD7, BRK5, BRK7. Primary (named in advance): **HOLD5**.

## Test and decision rule
Exactly as spec v51 (`backtest/d1_hhll_v51.py`, run as `python -m backtest.d1_hhll_v51 v52 PAIR`, then
`python -m backtest.d1_hhll_v51 v52`): the D1 part of each smart-money strategy's bias is replaced; live
entries, targets and ranging filters; main GBP/USD + gold, fresh EUR/USD + silver, other = the five newer
live pairs. Per strategy it passes if its average R is at least the current rule's on all counted sets.
Site-wide: the primary replaces the live D1 trend if it passes for at least 3 of 5 strategies and the total R
over all strategies and sets is not lower than the current rule's; any other definition doing that is a
candidate only (chosen after seeing eight definitions across v51 and v52).

## Result (run 30 Nov 2026; `backtest/reports/d1_trend_v52.md`)
**Primary HOLD5 fails: 1 of 5 strategies (order block), total -70.2R vs current +14.1R.** HOLD7 1/5
(-10.2R), BRK5 0/5 (-27.9R), BRK7 1/5 (-90.8R). Every version helps the order block (still negative on the
main set) and hurts Ore's model on both main and fresh (+0.66/+0.60R -> +0.06 to +0.37 / +0.22 to +0.33R).
IRL/ERL: better on main with HOLD7 / BRK7 but worse on fresh with all. The swing trends agree with the
current D1 trend 61-68% of the time. Live D1 trend unchanged.
