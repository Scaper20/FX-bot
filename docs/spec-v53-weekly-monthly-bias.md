# Spec v53: weekly and monthly direction

Pre-registered 30 Nov 2026, before any result was looked at. Ore: "implement the weekly time frame direction ... if you
can get weekly direction, it is very strong ... almost like predicting where the market is headed for the next week ...
and what price has done in previous week. And then ... also check for monthly directions ... just check and see if it
improves anything."

## Candles
Weekly and monthly candles built from the GMT+0 daily candles (the same D1 the strategies use). A week runs from the
Sunday open to the Friday close (the short Sunday candle belongs to the week it opens); a month is the calendar month.
A weekly/monthly candle is only used once it has closed (no look-ahead).

## Direction signals (each on W1 and on MN), known at the last closed candle
1. **Candle**: the last closed candle closed up (close > open) or down.
2. **Range break** ("what price did last week"): the last candle closed above the previous candle's high (up), below its
   low (down), otherwise no direction.
3. **Structure** (primary): external structure trend on that timeframe, the same rule as the live D1 trend (last break
   of the protected swing by a close). Warm-up: 20 weekly / 6 monthly candles.
4. **Swings**: Ore's HH/HL rule from spec v51/v52 without sideways (HOLD, 5-candle swings).
Named in advance as primary: **weekly structure (W1-3)**, the weekly version of the rule the site already uses.

## Part A: does it predict the next week / month?
For every closed week (month) on the nine markets (GBP/USD, gold, EUR/USD, silver, USD/CHF, GBP/AUD, AUD/JPY,
EUR/NZD, EUR/CAD; Nov 2021 / mid-2022 - Nov 2026): did the next week (month) close in the signal's direction? Reported:
hit rate with the number of weeks, z against 50%, and the average next-period move in the signal's direction in units
of the period's average range. A signal "predicts" if the hit rate is above 50% with z >= 2 on the pooled markets and
above 50% in both halves (before / from 2024).

## Part B: does it improve the strategies?
On the spec v51 trades (all five smart-money strategies, live entries, targets, bias and ranging filters; main GBP/USD +
gold, fresh EUR/USD + silver, other = the five newer live pairs), two filters per signal:
- **not against**: skip a trade whose direction is opposite to the weekly (monthly) signal; keep it when the signal
  agrees or has no direction.
- **with only**: keep only trades the signal agrees with.
A filter **passes for a strategy** if its average R after spread is at least the current rule's on every set where both
have trades (at least two sets counted) and it keeps at least half of the main-set trades. A signal is proposed to Ore
as a filter for the strategies where it passes; nothing goes live without his decision. The primary (W1 structure) is
the main test; passes of the other 15 signal/filter pairs are reported as leads (many tries, weaker evidence).

## Result (run 30 Nov 2026; `backtest/reports/weekly_v53.md`, `backtest/weekly_v53.py`, candles/signals `engine/htf_bias.py`)
**Part A: no signal predicts the next week or month.** Weekly: next close in the signal's direction 49.0-51.3% of
1,136-2,349 weeks (z -1.0 to +1.2); the primary (weekly structure) 51.3%, z +1.2, 49% before 2024 / 53% from 2024.
Monthly: 46.1-52.0% of 241-522 months (z <= +0.7).
**Part B: the primary (weekly structure) passes for no strategy**, nor does any weekly signal. Leads (picked from 16
filters x 5 strategies, weaker evidence): monthly structure "not against" for IRL/ERL (avg +0.46 -> +0.54 main,
+0.10 -> +0.23 fresh, +0.45 -> +0.48 other, but a third fewer trades and less total R: 11.0 -> 8.1, 3.1 -> 5.1,
36.5 -> 25.9), and two near-zero Toni passes. Nothing live.
Built while testing: a month-grouping bug (last trading day of some months fell into the next month) found and fixed
before the run; test in `tests/test_hhll.py`.
