# Spec v46: a ranging-market rule fitted to Ore's eye (pre-registered 30 Nov 2026, before any labels)

## Why
Ore on the spec v45 examples: "Only image 1 was a correct range, image 2 was partially ranging until after the
halfway mark where it began a down trend. The remaining images where trending." The v45 box rule (two visits to each
end of the box) also catches drifts and channels. Ore's eye is the definition; this spec fits a rule to it.

## Labels
Labelling page: https://claude.ai/artifact/6JhXJS7LhsLAnkGDXGRCX7 (`backtest/range_label_v46.py sample`, seed 46).
40 windows (D1 = last 20 candles, H4 = last 30; 25 earlier candles shown as context, nothing after): 12 the v45 rule
calls ranging, 12 it does not but with little drift, 12 random, plus Ore's 4 chat answers (w37-w40, pre-filled).
Ore labels each Range / Partly / Trending. Windows and their measured features: `backtest/out/rl46_windows.csv`,
all candidate windows `backtest/out/rl46_features.csv`.

## Features (measured on the window only)
alternations (v45), drift (regression move over the window / box height), half_shift (middle of 2nd half vs 1st /
box), net_move (|last close - first close| / box), hs_spread / ls_spread (range of the swing highs / lows / box),
hs_slope / ls_slope (slope of swing highs / lows over the window / box), box_atr (box height / ATR14).

## Fitting (fixed now)
- Target: **Range** vs not (Partly and Trending = not). Reported too: Partly counted as half a range.
- Candidates: every rule of the form "feature A <= a (or >= a)" and "A <= a and B <= b" over the features above, with
  thresholds at the 10th-90th percentiles (steps of 10) of the labelled windows; the v45 alternations >= 4 may be
  one of them.
- Split: windows shuffled with seed 46, two thirds to fit, one third held out. The rule with the best balanced accuracy
  on the fit part (ties: fewer features, then the looser threshold) is chosen, then scored once on the held-out part.
- **Accepted** if held-out balanced accuracy >= 0.75 and it gets at least 3 of Ore's 4 chat windows right. If fewer
  than 6 windows are labelled Range, or the rule is not accepted, a second batch of 30 windows (half that the best
  rule calls Range) goes to Ore before any strategy test.

## Then (only with an accepted rule)
The spec v45 part 2 test, unchanged, with the fitted rule in place of the box rule: skip ranging / only ranging per
strategy, three sets, other window lengths (D1 15/30, H4 22/45), random-removal luck test. Nothing goes live without
passing it and Ore's decision.

## Addendum (30 Nov 2026, after Ore labelled, before anything was computed on the labels)
Ore with his labels: "check if it is creating equal lows and equal highs, and then if it breaks out of that ... trending
is going to keep breaking structure. So if it doesn't break structure and create an equal low or equal high, the market
is ranging ... also check the volume. If the volume is very small ... it also contributes to market ranging."

**Ore's rule, coded with settings fixed now (scored on all 40 labels; not fitted, so no split is needed):**
- *No break of structure:* no BOS or MSS (external structure, close breaks, same timeframe, the code all smart-money
  strategies use) inside the window.
- *Equal highs or lows:* two swing highs (5-candle swings) inside the window within 0.1 x ATR(14) of each other (the
  equal-highs tolerance used in spec v37), or two swing lows likewise. Variant: 0.25 x ATR(14).
- *Not broken out:* no close beyond those equal highs (above) or equal lows (below) after the second swing formed.
- Ranging = all three. Also reported: each part alone, and "no break of structure" alone.
**Volume:** tick volume exists only in the Dukascopy data (GBP/USD, gold, EUR/USD, silver); the 5 Twelve Data pairs and
the live Twelve Data forex feed have none. Reported for those 4 markets: window volume relative to the 100 candles
before it, Range vs Trending labels. Descriptive only: it cannot be used live as things stand.
The pre-registered fit (above) runs unchanged; Ore's rule is reported beside it, and its features are not added to the
fit's candidate list (that would be choosing after seeing the answers).

## Results, batch 1 (40 windows: 12 Range, 4 Partly, 24 Trending; `python -m backtest.range_fit_v46`)
- **Pre-registered fit**: drift <= 0.195 and swing-low slope >= -0.636; balanced accuracy 0.79 on the fit part but
  **0.57 held out** (13 windows), 3/4 chat windows -> **not accepted** (it learned the 27 windows, not the idea).
- **Ore's rule** (no BOS/MSS in the window + intact equal highs or lows), scored on all 40 (not fitted): 0.25 ATR
  tolerance balanced accuracy **0.71** (catches 6 of 12 ranges, wrongly calls 2 of 24 trends a range, 0 of 4 partly;
  3/4 chat windows); 0.10 ATR 0.67. Of the 6 ranges it missed, 5 had a BOS/MSS inside the window (fake breaks or
  sweeps of the range edge?) and 2 had no equal highs/lows within 0.25 ATR (one had both).
- No BOS alone 0.68; BOS count per window: Range 0.50, Trending 1.12, Partly 2.25.
- **Volume** (tick volume, 4 Dukascopy markets): window vs previous 100 candles, Range 0.96 vs Trending 1.06 (9 and
  10 windows): a small difference, and no forex volume in the live feed. Not used.

## Batch 2 (pre-registered 30 Nov 2026, before Ore labels it)
30 new windows w41-w70 (`python -m backtest.range_label_v46 sample2`, seed 47; at least one window length away from
batch 1): 15 that Ore's rule (0.25 ATR) calls ranging, 15 random from the rest. On these unseen windows:
- **Ore's rule (0.25 ATR) is accepted** if its balanced accuracy is >= 0.75 (Range vs not). Also reported: 0.10 ATR,
  and the batch-1 fitted rule (drift <= 0.195 and swing-low slope >= -0.636).
- If Ore's rule is not accepted: the pre-registered fit is re-run on all 70 labels (same method, seed 46 split) and
  accepted only on the same held-out bar; otherwise no rule, and Ore is shown where his eye and the rules disagree.
- An accepted rule then goes into the spec v45 strategy test unchanged (three sets, other window lengths, luck test).

## Results, batch 2 (30 unseen windows: 8 Range, 6 Partly, 16 Trending; `backtest/out/rl46_labelled2.csv`)
- **Ore's rule (0.25 ATR): balanced accuracy 0.67 -> not accepted** (catches 6 of 8 ranges, but of its 15 "range"
  calls 6 were Trending and 3 Partly). 0.10 ATR 0.61; batch-1 fitted rule 0.58; no BOS alone 0.62.
- **Refit on all 70 (pre-registered fallback, seed 46 split): drift <= 0.504 and swing-high spread <= 0.297; held-out
  0.81 (23 windows), all 70 0.81 -> accepted by the rule.** In words: price drifted less than half the box height
  over the window, and the swing highs sit within 30% of the box height of each other (flat highs, Ore's equal-highs
  idea, loosely).
- **Accuracy check (not part of the rule):** the same fit over 30 other random splits gives held-out balanced
  accuracy median **0.70** (middle half 0.66-0.74; 23% of splits reach 0.75). The seed-46 split was a lucky one; the
  honest agreement with Ore's eye is about 0.70, the same as his own rule. The pair "drift + swing-high spread" is
  picked in 17 of 30 splits, so the shape is stable even if the accuracy is modest.

## Strategy test (pre-registered 30 Nov 2026, before running)
Both definitions go through the spec v45 part 2 test, unchanged (three sets: GBP/USD + gold and EUR/USD + silver
2021-26 backtest, 8-pair live replay 2025-26; skip ranging for every strategy, only ranging for IRL/ERL and CRT; must
hold at the other window lengths D1 15/30, H4 22/45; random-removal luck p < 0.05):
- **Fitted:** drift <= 0.504 and swing-high spread <= 0.297 over the window (thresholds fixed, window N varies).
- **Ore's rule:** no BOS/MSS in the window and intact equal highs or lows within 0.25 ATR(14).
Code: `backtest/range_test_v46.py`. Nothing goes live without passing and Ore's decision.

## Results, strategy test (`python -m backtest.range_test_v46`, `backtest/out/rt46_part2.csv`)
Flags checked against the scored windows first: both rules match all 70 labelled windows. Trades taken while ranging:
fitted D1 25%, Ore's rule D1 14%, H4 18-20%.
**Two filters pass every check (all three sets, every window length, luck p < 0.05), both with Ore's rule:**
| Strategy | Filter | Avg R all -> kept (main / fresh / live replay) | Trades removed | Luck p |
|---|---|---|---|---|
| Lingard | skip D1 ranging (Ore's rule) | -0.39 -> -0.31 / +0.38 -> +0.49 / +0.13 -> +0.32 | 2, 6, 12 | 0.036 |
| Order block | skip H4 ranging (Ore's rule) | -0.59 -> -0.52 / -0.31 -> -0.13 / -0.40 -> -0.31 | 4, 6, 5 (all -1R) | 0.025 |
The order block stays negative on every set; the filter makes it lose less.
**Near miss:** Ore's model, skip D1 ranging (fitted rule): +0.32 -> +0.66 / +0.50 -> +0.60 / +0.06 -> +0.26 at N = 20
(luck p 0.002), also good at N = 30, but at N = 15 the live replay goes +0.06 -> +0.04 -> fails the robustness rule.
Everything else fails (CRT, IRL/ERL, Toni; both directions). Per the spec, the two passes go to Ore to decide.
