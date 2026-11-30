# Spec v60: deep review of every live strategy and every live instrument

Pre-registered 30 Nov 2026, before any of the new results below were looked at. Ore: "we are trying to tighten
things ... look deeper into all the current strategies, one by one ... suspicious activities, rules that might be
causing losses ... study the pairs ... run iterations of different definitions, see which one is working best."
Nothing goes live without Ore's decision.

## Honest warning, written first
Every year of data on every market has already been looked at many times (specs v1-v59). Running many variations on
the same data will always turn up some that look better by luck. So this review is judged by the strict rule below,
reports how many variations were tried, and treats a pass as "worth a live forward test", not as proof.

## Phase 1: instruments (8 live pairs + silver)
Per market: spread as a share of ATR on M5/M15/H1/H4/D1; typical stop size of each strategy vs spread; how much of
the day it moves (volatility by hour, London/NY/Asia); how often it trends vs ranges (Ore's D1 rule, D1 external
trend flips a year); each strategy's results on it (live-scanner replay, Jun 2022 - Nov 2026, and the v51 backtest).
Output: a fit table (which strategy suits which market) with sample sizes. A market is called a misfit for a strategy
only if that strategy loses on it in **both** halves (before 2024 / from 2024) with at least 15 trades in each.

## Phase 2: audit and loss anatomy, strategy by strategy
For each of the six strategies (Ore's model, IRL/ERL, CRT, Toni, Lingard, order block):
1. Code vs the written rule (Strategy page / rulebook); look-ahead; fills, stops, targets, validity, time stop.
2. Suspicious patterns: duplicate or overlapping trades, same-candle fills and exits, stops a few spreads wide,
   trades bunched on a few days, results carried by a few big winners, live vs backtest disagreements.
3. Where the losses come from: stop size vs ATR and spread, how far trades went our way before the stop (MFE),
   time to fill, session/hour/day, with or against D1/H4, ranging, by market.

## Phase 3: definition iterations (one change at a time from the live rule)
Same setups, entries, scoring code as live (engine functions), 9 markets, Nov 2021 - Nov 2026, after spread.
Smart-money strategies (each change applied to all five where it makes sense):
- **Structure**: swing confirmation (CONFIRM) 1 / 2 (live) / 3 candles; break by close vs wick (flip of the live mode).
- **Entry**: zone near edge (live) vs zone middle.
- **Stop**: zone/swing extreme + 2 spreads (live) vs + 0.25 x ATR more.
- **Target**: 2R / 3R / 4R / 5R (Toni: liquidity (live) vs 3R; Lingard 5R (live) vs 3R).
- **Order life**: half / live / double the candles a limit stays valid.
- **Time stop**: 3 / 5 (live; Lingard 10) / 10 days.
- **Session**: any (live, except Lingard) vs London/NY decisions only.
- **Bias**: as live vs D1 only vs D1 + H4 trend (diagnostic).
- Strategy-specific: Ore's model - pattern within 15 / 30 (live) / 45 candles of the top, tap window 10 / 20 (live) /
  40, POI OB only / FVG only / both (live), breaker-only vs order-block-only entry; IRL/ERL - cancel the pending order
  if the ERL is taken before the fill; Toni - MSS only / multiple BOS only / both (live), inducement window 15 / 30
  (live) / 45; Lingard - POI within 1.0 / 1.5 (live) / 2.0 ATR of the liquidity.
CRT (its own engine): the live recommended options and rules on the existing CRT trade files (2021-26, 8 markets) and
the live-scanner replay: range TF, entry TF, entry type, stop type, management, sweep depth, close position in the
range, range size, session, weekly/monthly rules already live.

## Judging rule (per strategy, per change)
A change **passes** if, compared with the live rule on the same data:
1. average R after spread is at least as high on all three sets (main GBP/USD + gold, fresh EUR/USD + silver, other
   USD/CHF, GBP/AUD, AUD/JPY, EUR/NZD, EUR/CAD) and in both halves (before 2024 / from 2024, all sets pooled);
2. pooled average R rises by at least 0.05R and pooled total R does not fall (a filter must keep at least half the
   trades);
3. it still has at least 20 trades on each set.
Reported for every change: trades, win rate, average and total R, worst losing run, Welch t of the difference. Passes
are then combined one at a time (greedy, best first) and the combination is checked with the same rule. Expected luck:
with ~30 changes per strategy, about one may pass by chance; a pass with a clear reason and t >= 2 is "strong".

## Output
One report per phase, a summary of suggested changes with numbers, and the decision left to Ore. Live-forward results
remain the real test.

## Addendum 1 (30 Nov 2026, written after Phase 1/2 trend-power numbers, before any Phase 3 result was read)
Phase 2 (`backtest/reports/trend_power_v60.md`): the D1 / H4 external trend predicts the next 1-20 days on gold and
silver (54-57%) but not on any currency pair (44-51%; D1 + H4 agreeing on GBP/AUD and AUD/JPY even 39-41% at 20 days).
Added to Phase 3, judged on the currency pairs only (sets: GBP/USD; EUR/USD; the five other pairs) with the same rule:
- **FX: no trend bias** - on currency pairs drop the D1 / H4 trend part of each strategy's bias (IRL/ERL keeps its
  H4 IRL/ERL draw; ranging and session filters stay); metals unchanged.
- **FX: trend bias reversed** - on currency pairs keep only setups whose direction is against the D1 trend
  (diagnostic: a pass here would mean the strategies work as counter-trend trades on FX).
Phase 2 audit finding already recorded: CRT shows the same order twice when a 1-candle and a 2-candle range give the
identical entry/stop (24 pairs of duplicate trades in the 2022-26 replay, all lost) -> show each order once.

## Results (30 Nov 2026)
Reports: `backtest/reports/instruments_v60.md` (Phase 1), `trend_power_v60.md`, `loss_anatomy_v60.md`,
`fx_bias_v60.md`, `deep_v60.md` (Phase 3 smart money), `crt_deep_v60.md` and `crt_features_v60.md` (CRT).
Scripts: `backtest/instruments_v60.py`, `trend_power_v60.py`, `deep_v60.py` (reproduces v51 exactly on GBP/USD for all
five strategies), `fx_bias_v60.py`, `loss_anatomy_v60.py`, `crt_deep_v60.py`, `crt_features_v60.py`.

**Instruments.** Spread as a share of an H1 candle: gold 4%, GBP/USD 6%, EUR/USD 8%, GBP/AUD 10%, AUD/JPY 11%,
USD/CHF 13%, EUR/NZD 14%, EUR/CAD 15%, silver 17%. Every market snaps back slightly at M15-H1 (variance ratio
0.90-0.98); gold and silver trend a little on H4. The D1 / H4 trend does not predict price on any currency pair
(44-51%), only on metals (54-57%) - but as a setup filter it still helps (dropping or reversing it on FX is worse for
every strategy: `fx_bias_v60.md`), so it stays. Most movement is in New York (38-47% of the day), the Australasian
crosses move most in Asia (28-31%). Misfits by the pre-registered rule: Toni on gold and EUR/USD (replay and backtest),
CRT on GBP/AUD (still with the spread cap), CRT on GBP/USD (not with the spread cap).

**Smart-money strategies (Phase 3).** 0 of ~110 one-at-a-time changes pass (structure confirmation 1/3, close vs
wick, targets 2-5R, order life, time stop, stop buffer, zone-middle entry, bias, session, strategy-specific). The live
definitions are at or near the best of what was tried. Near misses: IRL/ERL with 3-candle swing confirmation (better
on every set and half but 19 fresh trades); order block with the D1 trend only (-0.05 -> +0.08R, 229 trades, other set
-0.02R). Toni is negative in every variant (best -0.02R); order block about zero. Losers went a median +0.7-0.8R our
way first (36-42% reached +1R); earlier tests showed breakeven/partials make the total worse.

**CRT.** Audit: the same order was shown twice when a 1-candle and a 2-candle range gave the identical entry/stop
(24 pairs in the 2022-26 replay, all lost) -> **fixed, engine v2.12** (`live.dedupe_cards`, keeps the 1-candle card).
Passes (both found after looking, so weaker evidence; both have a clear cause):
- **Skip options whose spread is more than 30% of the risk**: replay +0.05 -> +0.12R, total +67 -> +136R, better on
  all sets and both halves; backtest options with spread > 30% of risk averaged -0.63R (23,871 options, every pair,
  both halves).
- **Require a fair value gap in the entry-timeframe move (has_fvg)**: backtest setups +0.14 -> +0.24R (1,781 -> 1,053
  setups), every set and half; holds with the same entry types only (E1/E4/E5: main +0.23 vs -0.13R, fresh +0.46 vs
  +0.08R, other +0.08 vs +0.02R).
Not passing: 1-candle ranges only, M1 management only (both close), entry TF, stop type, sweep depth / ratio, close
position, killzone, HTF backing, MSnR.
Live rule changes other than the duplicate fix wait for Ore's decision.

## Decisions (30 Nov 2026, Ore: "do what is necessary ... put live what the performance needs") -> engine v2.13
- CRT: options with spread > 30% of the risk no longer match the rules (`live.CRT_MAX_COST_SHARE`, rule `cost_ok`).
- CRT: the entry-timeframe move must have left a fair value gap (rule `fvg_ok`).
- CRT: off on GBP/AUD (`config.CRT_OFF_PAIRS`, rule `pair_ok`).
- Toni and the order-block strategy paused (`strategies.STRATEGIES[...]["paused"]`): setups still shown for
  information, never recommended (no alerts, not in "matches your rules").
- Kept: Ore's model, IRL/ERL, Lingard unchanged (no change passed); the D1 trend bias everywhere; prop plan unchanged.
- Setup page lists every rule an option fails (`live.rules_failed`). CRT card history (pattern_stats.json) is still the
  2021-24 option history without the new rules.
