# Spec v76: draw on liquidity (DOL) - an X post's top-down method, tested, and DOLs shown on the site

Pre-registered 3 Dec 2026, before any result was looked at. Source: an X post Ore shared (screenshot, 3 Dec):
"Is price delivering from liquidity or a FVG? Is price trending towards liquidity or a FVG? (order flow tells you)
What DOLs are available? Unmitigated FVGs, relatively equal H/L, LRLR, timed liquidity (PDH/PDL/session H/L), data
wick H/Ls, NWOG/NDOG. Look top down W -> D -> 4h -> 1h -> 15m. Entries on 1-5 min inside a killzone."
Ore chose (built-in options): test it AND show the DOLs on the site.

## DOLs (engine/dol.py, shared by the backtest and the live site; buys shown, sells mirrored)
Only candles closed by the decision. A DOL above price for a buy (below for a sell) that price has not reached since
it formed:
1. **Unmitigated FVG** on W1, D1, H4, H1, M15: a bearish gap (candle x high-to-low gap: high[x+2] < low[x]) above
   price; level = its near edge high[x+2]; mitigated (gone) once any later candle trades up to that edge.
2. **Relatively equal highs** on the same five timeframes: two 3-candle swing highs within 0.1 ATR(14) of that
   timeframe; level = the higher one; gone once traded through.
3. **Timed liquidity**: previous day high (PDH, GMT+0 day), previous week high, and the high of each Asia (00:00-07:00
   London), London (07:00-12:00 London) and New York (08:00-12:00 New York) session that ended in the last 24 hours;
   gone once traded through.
4. **Data wick**: the high of the H1 candle holding a high-impact USD release (FOMC, NFP, CPI;
   `data/news/high_impact_2022_2026.csv`) in the last 30 days, for USD pairs, gold and silver; gone once traded through.
   Backtest only (the live site has no stored history of releases).
5. **NWOG / NDOG**: the gap between the last price before the weekly close and the first price of the new week (NWOG,
   last 5 weeks), and between the last price before 17:00 New York and the first at or after 18:00 New York on weekdays
   (NDOG, last 5 days); gaps smaller than 1 spread ignored; level = the near edge; gone once price trades into it.
**LRLR is not coded**: "low resistance liquidity run" has no definition precise enough to compute (stated, not guessed).

## Part A: the post's model as a strategy
- **Bias ("delivering from ... trending towards ...")**: on D1 and on H4, the engine's IRL/ERL draw (`irl_erl_bias`:
  last event took sell-side range liquidity or traded into a bullish FVG = +1) AND the external structure trend (order
  flow) both point up; the weekly structure (finished weeks) not down.
- **Killzone entry on M5** (`engine.sessions.in_killzone`: London 07:00-10:00 London, New York 08:30-11:00 New York):
  an M5 candle in the killzone trades below the lowest low of the 12 M5 candles before it (sell-side liquidity taken);
  within 12 M5 candles of the running low, an M5 candle BODY closes above the last 3-candle swing high made before that
  low (within 24 candles). One setup per pair, killzone and direction (the first).
- **Entry E1 (primary)**: market at that M5 close. Stop: the low - 2 spreads. **Target: the nearest DOL (any list,
  any timeframe) at least 3R away**; none -> no trade. Hold up to 5 days.
- Scored on 1-minute candles (5-minute for the 15 Twelve Data pairs), spread on entry and exit, trades from 2022.
- Shown, not judged (leads only): E2 limit at the near edge of the first bullish M5 FVG of the move up (valid 12 M5
  candles); target fixed 3R; target the nearest DOL >= 1R; DOLs from W1/D1/H4 + timed + gaps only; bias D1 only;
  **no bias** (control: does the bias help?).
- **Judging (as v71-v75)**: the primary works only if average R after spread > 0 on every set (main GBP/USD + gold,
  fresh EUR/USD + silver, the other 5 live pairs, the 15 new pairs) and both halves (before 2024 / from 2024), >= 30 main
  trades, pooled t >= 2.5, targets hit above chance z >= 2. If it works it goes live as a strategy labelled with its
  evidence; otherwise a lead at most.

## Part B: DOL targets for the live strategies
Every filled trade of the spec v61 live-scanner replay (engine v2.13 rules, 8 live pairs, Jun 2022 - Nov 2026, active
and paused strategies), re-scored twice from its fill with the same simulator and hold (5 days; Lingard 10): (1) its own
target, (2) **the nearest DOL at least 3R away** (DOLs known at the fill). A strategy's DOL target passes only if its
average R is higher in both halves (2022-23 / 2024-26) and in total. Passing does not change the live site by itself:
Ore decides.

## Part C: DOL map on the site (information, whatever A and B show)
Find a setup gets a "Draws on liquidity" table per pair: the nearest untaken DOL above and below price on W1, D1, H4,
H1, M15, plus timed liquidity and opening gaps, each with its kind and distance. Same engine code as the backtest.

## Code checks (before results are read)
Unit tests on hand-built candles: FVG mitigation, equal highs, PDH and session highs, NWOG/NDOG, nothing from candles
after the decision; the killzone trigger; mirrored sell. Independent audit of 100 random Part A trades from the raw
candles with a cut-after-the-decision look-ahead check; corrupted-row check.

## Results (3 Dec 2026; report `backtest/reports/dol_v76.md`)
Code checks first: 10 unit tests (`tests/test_dol.py`) and the audit of 100 random Part A trades. The first audit run
flagged 2 trades: on a Monday before the day closed, the short Sunday candle was counted as a finished week, so the
"previous week" high/low became Sunday's range on cut (live-style) data. Fixed (`finished_weeks`), test added; the full
backtest was not affected (its last week is always unfinished). Re-run: **0 of 100 problems, 16 of 16 corrupted rows
flagged.** GBP/USD's Part A file was looked at once while checking that the script ran (before the other 23 markets).

**Part A FAILS.** Primary (market at the M5 close, nearest DOL >= 3R, D1 + H4 bias): 2,014 trades, -0.06R after
spread (-127R); main +0.15R (172), fresh -0.01R (147), other 5 live -0.12R (459), new 15 -0.08R (1,236); before 2024
-0.01R, from 2024 -0.10R (2026 -0.31R); t -1.59; target reached 21.4% vs 21.6% by chance. London killzone -0.09R, New
York -0.03R. No variant meets every test: E2 FVG limit -0.05R (576), fixed 3R -0.05R, DOL >= 1R -0.09R, W1/D1/H4 +
timed + gaps only -0.04R (z +2.7, t -0.96), bias D1 only -0.07R (9,767), no bias -0.12R (76,783): the bias makes it
less bad, not positive. Targets that did best (leads only, small): equal highs on D1 (+0.82R, 25) and W1 (+0.85R, 8);
equal highs on M15 the worst (-0.26R, 518).

**Part B: one strategy passes the rule - Lingard** (56 fills): own target +0.29R 2022-23 / +0.48R 2024-26 (+22.7R) vs
nearest DOL >= 3R +0.50R / +0.62R (+32.3R). Weak: 55 of 56 targets changed (median reward:risk 5.0 -> 3.3), the gain is
+0.17R a trade with t 0.87, 2026 worse (-0.13R vs +0.07R, 8 trades), and it is 1 of 6 strategies tried. Others fail:
CRT +119.6R -> +52.5R (worse in both halves), IRL/ERL +41.4R -> +42.6R (2024-26 equal, so fails), Ore's model +18.4R ->
+25.4R (2022-23 worse), order block and Toni negative either way. Own-target R here is re-scored with the backtest
simulator (single target, no 50% management), so it differs from the replay's R; both columns use the same simulator.

**Part C live** (engine v2.15): "Draws on liquidity" table per pair on Find a setup, information only.
Nothing else on the live site changed. Lingard's target: Ore decides.
