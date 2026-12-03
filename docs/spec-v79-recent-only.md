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

## Results (3 Dec 2026; report `backtest/reports/recent_v79.md`, script `backtest/recent_v79.py`)
**Part A (live strategies, 1 Jan 2024 - 18 Nov 2026, 8 live pairs, after spread):** the four active strategies 444
trades +0.41R (+182.1R, worst drawdown 14.0R, wins 31% vs 18% by chance, z +7.5); every year positive (2024 +0.37,
2025 +0.53, 2026 +0.32); 2022-23 +0.49R. CRT 284 +0.42R (z +7.2), IRL/ERL 71 +0.36R (z +2.3), Lingard 35 +0.41R
(z +1.4), Ore's model 54 +0.41R (z +1.7; was -0.05R in 2022-23). Without the top 5 winners: all four +0.20R, CRT +0.09,
IRL/ERL +0.15, Lingard -0.35, Ore's model +0.14. Reversal (watch only) 38 +0.70R (-0.26R without the top 5). Toni -0.12R
(646), order block -0.15R (53). Weak: EUR/USD -0.07R (CRT -0.11R), GBP/AUD -0.06R; gold CRT +0.99R (65). Prop plan
(Ore's model + IRL/ERL) 125 trades +0.38R; accounts started from 2024 pass 37% / 52% / 72% / 82% on the four presets
(before 2024 26% / 59% / 78% / 86%); every other strategy set lower.

**Part B (37 headline rules with saved trades):** 15 positive from 2024; 6 positive on every set they used with 30+
trades, none strong: D1 head-and-shoulders 2R (v19) 43 trades +0.41R t 2.2; old tiny-swing SMC H1 OB (v16) 259 +0.13R
t 1.2; H4 flag (v19) 282 +0.11R t 1.0; Ore's model backtest (v26) 35 +0.33R t 1.1; weekly CRT 50% (v54) 185 +0.05R
t 1.1; IE sniper H4 (v14, GBP/USD + gold only) 70 +0.07R t 0.4. Every failed model of v67-v78 is still negative from
2024 except the reversal lead (v75 against D1: 102 trades +0.39R). No rule meets the v71 judging rule on 2024+ alone.
Not repeated (old CRT rule sets, filters, prop sizing, labelling) listed in the report. **No live change.**
