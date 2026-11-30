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

## Part C (added 30 Nov 2026 before running it; Ore: "run it on CRT ... check whether the trades skipped were losses")
- Trades: the live-scanner replay used for the prop rerun (spec v47, `backtest/out/v47_trades_replay.csv`: orders placed
  and filled, all six strategies, 8 live pairs, Jun 2022 - Nov 2026). Sets: main GBP/USD + gold, fresh EUR/USD, other =
  the five newer live pairs.
- Same 16 filters and the same pass rule as Part B; for CRT the primary is again the weekly structure, "not against".
- For every strategy and filter, the skipped trades are reported on their own: count, win rate, average R, total R
  (a filter helps only if what it skips loses more than what it keeps).

## Part C result (run 30 Nov 2026; `backtest/reports/weekly_v53c.md`, `backtest/weekly_v53c.py`, `backtest/out/v53c_trades.csv`)
**CRT: the primary (weekly structure, not against) passes.** All CRT trades 1,285 · 26% win · +0.05R · +67.3R; kept 697 ·
27% · +0.17R · +119.1R; **skipped 588 · 24% · -0.09R · -51.8R**. Per set: main +0.15 -> +0.27R, EUR/USD +0.18 -> +0.36R,
other -0.02 -> +0.08R. Checks: skipped trades worse than kept in every year 2022-26 (2022 both positive) and on all 8
pairs; without the 10 biggest winners kept -0.035R vs skipped -0.122R; random removal of 588 trades reaches the kept
average in 2.8% of 5,000 draws. Also passing for CRT: weekly last candle, monthly HH/HL swings (leads).
**Smart-money strategies on the replay: the weekly structure passes for none, and what it skips is not losers**:
IRL/ERL skipped 38 · +0.50R, Lingard 20 · +0.63R, Ore's model 22 · +0.27R (same as kept), Toni 352 · -0.09R (same as
kept), order block 37 · +0.08R (better than kept). Monthly structure: Ore's model skipped 35 · +0.49R (kept +0.10R).
**Decision: no rule change.** Weekly / monthly direction shown on the site as information (engine v2.9, Ore 30 Nov:
"just add a sentimental value"); the CRT weekly filter is proposed to Ore as an optional rule.
