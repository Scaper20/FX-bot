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

### Check 1: the block, like for like (8 live pairs, 1 Jan 2025 - 18 Nov 2026, engine v2.5, only the block differs)
| Strategy | Ore's block | Smart Risk (live in v2.4/v2.5) |
|---|---|---|
| Order block | -0.40R over 39 trades (-15.4R) | -0.54R over 91 (-49.2R) |
| Lingard | +0.13R over 34 (+4.5R) | +0.06R over 40 (+2.3R) |
Both differences exceed the 0.05R tie band -> **both back to Ore's block**. (Backtest sets, spec v38: Smart Risk was
better there; those were the markets it was chosen on.) CRT keeps Smart Risk + checks (better on 6 of 8 pairs, v41).

### Check 2: D1 ADX(14) < 20 (`python -m backtest.adx_check_v43 current|ore`, `backtest/out/adx43_check_*.csv`)
a. No look-ahead: decision times are decision-candle closes in every source; only D1 candles closed by then are used.
   Independent ADX (pandas EWM) agrees on 100% of D1 candles (GBP/USD 1,479, AUD/JPY 1,481).
b. Thresholds (kept beats all on all three sets): on the v2.5 trades Ore's model and Lingard pass at 18 and 20 but
   fail at 25 (Ore's model main +0.34 vs +0.36; Lingard main -0.10); the order block fails at 18 (+0.051 vs +0.053).
   On Ore's-block trades (the chosen blocks) the order block and Lingard fail at every threshold.
c. Luck (random removal of the same size, all three sets): p = 0.002 (Lingard), 0.007 (order block), 0.018 (Ore's
   model) on v2.5 trades; on Ore's-block trades 0.046 (Lingard), 0.215 (order block), 0.018 (Ore's model).
**Verdict: no strategy gets the ADX filter** (it fails b everywhere). The effect is real enough to beat chance for Ore's
model, but it depends on the exact threshold; watch it in the live record.

### Applied (engine v2.6, 30 Nov 2026)
- `LIVE_OB = {"crt": "srq"}`: order block and Lingard back to Ore's block (card history and practice restored to
  their pre-v2.4 Ore's-block versions; the Smart Risk practice items are kept as retired).
- Ore's model: `POI_BREAK` default "m15" (spec v44; same trades).
- No ADX filter.
