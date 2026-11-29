# Spec v43: accuracy checks and the decisions they settle (pre-registered 30 Nov 2026)

## Why
Ore, 30 Nov 2026: "make sure your test are accurate at this point because it is critical. So do what is the best
decision by results." Two open choices: (1) the order block used by the order-block strategy and Lingard (Smart Risk
since v2.4, or Ore's block again); (2) skipping setups when D1 ADX(14) < 20 (spec v42).

## Check 1: the block, like for like
The v41 cross-check compared replays made with older engines (v2.3 vs v2.4). Re-run the live-scanner replay,
1 Jan 2025 - 18 Nov 2026, all 8 live pairs, order-block strategy and Lingard only, with `OB_STYLE=ore` on the current
engine (v2.5), so the block is the only difference from spec v41 part B.
**Rule:** for each of the two strategies, the block with the higher average R on this 8-pair replay is kept (it is the
only set that includes pairs and years not used to choose); on a tie (within 0.05R) Ore's block, being his and
simpler. The backtest sets (v38: main, fresh) are reported alongside.

## Check 2: the ranging filter (D1 ADX < 20) is real, not an artefact
For each strategy the filter passed in v42 (order block, Lingard, Ore's model; re-measured on the chosen block's
trades if check 1 changes it):
a. **Look-ahead:** decision times are decision-candle closes; only H4/D1 candles closed by then are used (verified in
   code). ADX recomputed independently (pandas EWM, alpha 1/14) must agree on > 98% of D1 candles.
b. **Threshold:** the kept trades must also beat all trades on all three sets at ADX 18 and at 25 (not only 20).
c. **Luck:** remove the same number of trades at random, 2,000 times per set; the share of random removals whose kept
   average is at least as high as the filter's, on all three sets at once, must be below 5%.
d. Reported, not a gate: the result by year.
**Rule:** the filter goes live for a strategy only if it passes v42 (on the chosen block's trades) and a, b and c.
Strategies where it failed v42 (IRL/ERL, CRT, Toni) do not get it.

## Then
Whatever passes goes live; card history, practice and site text are rebuilt for any strategy that changes; tests run
before pushing.

## Results
(appended after the run)
