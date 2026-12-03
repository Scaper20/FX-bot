# Spec v79: every strategy on recent data only (1 Jan 2024 - Nov 2026)

Written 3 Dec 2026 before the cut was computed. Ore: "rerun all strategy test but on only 2024-till date"; built-in
answer: **both** (the live strategies first, then every idea tested since v1).

This is a re-cut of existing tests, not a new rule. Every strategy here was already chosen or rejected on the full
2021/22-2026 history, so a good 2024+ number is not new evidence on its own; a rule change would need its own test.

## Part A: the live strategies (today)
- **Trades:** the spec v61 live-scanner replay (engine v2.13 rules, unchanged for trading since; 8 live pairs, every
  15 minutes, same tracker as live, after spreads), fills from 1 Jan 2024. CRT, IRL/ERL, Lingard, Ore's model, and the
  paused Toni and order block (orders they would have placed). Reversal (watch only): the spec v75 backtest rows of
  the live version (A: H4 level / H1 turn / M15 entry, no reaction filter, range target, against the D1 trend) on the
  8 live pairs, from 2024.
- **Reported per strategy:** trades, win rate vs chance (risk / (risk + reward)), average and total R, worst drawdown,
  worst losing run, by year (2024 / 2025 / 2026), by pair, without the top 5 winners; the 2022-23 numbers beside them.
- **Prop:** the spec v64 simulator results for accounts started from 1 Jan 2024 (`pass_h2`), current plan and every
  strategy set, four Prop-page presets.

## Part B: every idea tested (v1 - v78)
For each spec: its headline rule as stated in its report (the primary, or the best row when there was no primary),
cut to trades with a decision/entry time from 1 Jan 2024, from the saved trade files in `backtest/out/`. Specs with no
saved trade file are re-run with their own script where it still runs, then cut the same way. Specs that are not a
trading rule (data checks, labelling, display, prop sizing, pair selection) are listed as not applicable. One table:
spec, rule, all-years result, 2024+ result (trades, average R, win rate), and whether 2024+ is positive on each market
group the spec used.
