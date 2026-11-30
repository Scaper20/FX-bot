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

## Results
(appended after Ore's labels)
