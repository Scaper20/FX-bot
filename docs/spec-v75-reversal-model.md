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
