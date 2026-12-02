# Spec v75: Ore's reversal model - range extreme swept, close through the last small swing, enter the new leg

Pre-registered 2 Dec 2026, before any result was looked at. Source: Concept Lab round 1
(`docs/concept_lab/findings_round1.md`) and Ore's answers (built-in options, 2 Dec):
- a new leg is confirmed when a candle BODY closes through the last small swing before the high / low;
- the level that must be swept is the range high / low;
- "immediate reaction away": test my measures as variants;
- timeframes: test both (H4 level / H1 turn / M15 entry, and H1 level / M15 turn and entry).
Ore wants to trade reversals - the start of a new leg - and know he is wrong when the stop is hit.

## Rule (turn up shown; turn down = the same code on mirrored prices)
1. **Range:** the engine's external dealing range on the level timeframe (H4 or H1;
   `engine.smc_structure.external_structure(track=True)`), as known at the last level candle closed before each
   turn-timeframe candle opens. Range low = the swept level, range high = the target.
2. **Sweep:** the first turn-timeframe candle whose low trades below the range low. One setup per range low.
3. **Still a sweep, not a break:** if a level-timeframe candle CLOSES below the range low before the confirmation, the
   setup is void.
4. **Confirmation (Ore's rule):** within 24 turn-timeframe candles of the sweep, a candle body closes above the last
   small swing high (3-candle swing: a high above the candle before and after it) that formed before the lowest point
   of the sweep. The lowest point is the running low from the sweep to that candle.
5. **Entry (M15):** the M15 candle with the lowest low of the sweep; Ore's 2/3-candle block at it (complete by the
   decision), else the first bullish M15 FVG of the move up. Buy limit at its near edge, placed at the decision close.
   Stop = the sweep low - 2 spreads. Valid 16 M15 candles. Hold up to 5 days.
6. **Target:** the range high (at least 3 x the risk, else no trade). Variant: fixed 3R.
Scored on 1-minute candles (5-minute for the 15 Twelve Data pairs), spread on entry and exit.

## Versions
Timeframes: **A = H4 level, H1 turn, M15 entry (primary)**; B = H1 level, M15 turn, M15 entry.
Reaction away from the low (variants, measured on the turn timeframe; when they need later candles the decision waits
for them to close): none (primary); R1 the move leaves an FVG within 3 candles of the low; R2 price rises at least 1
ATR(14) above the low within 3 candles; R3 the confirmation itself comes within 3 candles of the low.
Targets: range high (primary); fixed 3R. Daily trend recorded as context (with / against), not a rule.

## Markets and judging
24 markets as v71-v74, trades from 2022. The **primary** (A, no reaction filter, range-high target) works only if:
average R after spread > 0 on every set (main, fresh, other, new 15) and both halves (before 2024 / from 2024),
>= 30 main trades, pooled t >= 2.5, wins above chance z >= 2. If it works it goes live as a strategy, labelled with
its evidence. Any other version that meets every test is a lead only (15 others are looked at).

## Code checks (before results are read)
Unit tests on hand-built candles (sweep of the H4 range low, close through the last small swing high, entry, stop,
target; no setup when an H4 candle closes below the range low first; no setup without the close through; mirrored
sell; no look-ahead). Independent audit of 100 random trades from the raw candles with a cut-after-the-decision
look-ahead check; corrupted-row check.

## Clarification (2 Dec 2026, while coding, before any result)
In a downtrend the engine's range low is the running leg low, so trading below it is the trend continuing, not a
sweep. The swept level must be a fixed range low: the same range low for at least 3 consecutive level candles (the
engine fixes a leg low after 2 higher lows). Same for range highs (mirror).

## Results (run 2 Dec 2026; `backtest/reversal_v75.py PAIR` then no args, report `backtest/reports/reversal_v75.md`,
unit tests `tests/test_reversal_v75.py` + `tests/v75_synth.py`, audit `backtest/out/v75_audit.csv`)
**Code checks:** 6 unit tests pass; audit 0 problems in 100 random trades, 16 of 16 corrupted rows flagged.
**The primary FAILS.** H4 level / H1 turn / M15 entry, range target: 361 trades +0.11R (main +0.02R on 32, fresh
-0.06R on 24, other +0.54R on 79, new 15 -0.01R on 226; before 2024 +0.06R, from 2024 +0.15R; t +0.85); target hit
11.7% vs 13.0% chance; without the 5 biggest winners -0.04R. Every other H4 version -0.04R to +0.15R, none passes;
the H1 level / M15 version loses in every form (-0.10R to -0.20R, 811-2,692 trades).
**Lead (found after seeing the results, not a rule):** the H4 version against the daily trend - a true reversal of the
daily direction - 199 trades +0.37R (main +0.47R on 19, fresh -0.31R on 14, other +0.87R on 45, new 15 +0.25R on 121;
both halves +0.36R / +0.39R; t 1.90); with the daily trend 162 trades -0.22R. The M15 version shows the same order
(against -0.06R vs with -0.23R) but both negative. Not live.

## Addendum v75b (pre-registered 2 Dec 2026, before running): fair test of the "against the daily trend" lead
Ore chose a fair test one timeframe up. Same rule and code, **D1 level / H4 turn / H1 entry** (zone = Ore's block at the
H1 candle with the sweep low, else the first H1 FVG of the move up; valid 16 H1 candles; hold 5 days), range target,
no reaction filter. **Primary: only trades against the daily trend** (live D1 external trend at the decision points
the other way). These are new trades: the lead was found on H4/H1/M15. D1 range extremes are swept rarely, so the
30-main-trades bar cannot be met; this single pre-specified test is judged on all 24 markets pooled:
average R after spread > 0 on every market set that has at least 10 trades and in both halves (before 2024 / from 2024),
pooled t >= 2.0, wins above chance z >= 2. Shown too, not judged: all D1/H4 trades and those with the daily trend.
If it holds, the H4 version against the daily trend goes to Ore as a candidate strategy (watch only first).
**v75b result (`python -m backtest.reversal_v75 PAIR b`, report `... b`; every one of the 172 order rows audited, 0
problems): FAILS.** Against the daily trend 58 trades -0.09R (main +0.52R on 5, fresh -1.00R on 3, other +0.40R on 10,
new 15 -0.22R on 40; before 2024 -0.12R, from 2024 -0.05R; t -0.46). With the daily trend 25 trades -0.33R; all 83
trades -0.16R. **Design flaw in my test, noted after the run:** 0 of 58 trades reached the target - the far side of a
daily range is usually more than the 5-day hold away, so every trade ended on time. The test could not show the rule's
intended win; a fair version needs a hold long enough for daily targets (to be pre-registered if Ore wants it).

## Addendum v75c (pre-registered 2 Dec 2026, before running): the same daily test with a long enough hold
Ore chose to re-test v75b without the 5-day cap. Identical to v75b (D1 level / H4 turn / H1 entry, range target, no
reaction filter, primary = against the daily trend, same judging) except the hold: up to 28 calendar days (about 20
trading days) before closing at market. Same orders as v75b; only the exit changes. Ore also chose to add the H4
version (against the daily trend) to the scanner as watch only, whatever this shows.
**v75c result (`python -m backtest.reversal_v75 PAIR c`, report `... c`): FAILS.** Against the daily trend 58 trades
-0.26R (main +1.81R on 5, fresh -1.00R on 3, other +0.78R on 10, new 15 -0.72R on 40; before 2024 -0.45R, from 2024
+0.04R; t -0.89); target 9.1% vs 11.5% chance; with the daily trend 25 trades -0.12R. With room to reach the target,
the daily version still loses. The H4 lead stays unconfirmed; Ore chose to add it as watch only anyway (forward record).

## Live, watch only (2 Dec 2026, engine v2.14)
The H4 version against the daily trend runs on the scanner as the **Reversal** strategy, watch only (Ore's choice):
version A, no reaction filter, range-high target, only against the live D1 trend; never recommended, never emailed.
The rule now lives in `engine/reversal.py` and the backtest imports it (GBP/USD re-run identical). The live scanner,
replayed at every backtest trade against the D1 trend, gave the same entry, stop and target on 12/12 GBP/USD and 7/7
gold trades (`scripts/check_reversal_live.py`). The forward record on the site is the test.
