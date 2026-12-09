# Spec v83: Ore's swing rules and HTF pullbacks

Pre-registered 9 Dec 2026, before any result was run.

## Where it comes from
Ore's review of the GBP/USD IRL/ERL short on 9 Dec 2026 (filled 07:45, stopped 07:50, -1R):
- "D1 is still very clearly bearish. 2 short successive candles does not mean it changed direction, it can just be a pullback."
- "On the H4, yes that is bullish, there was a clear MSS and BOS after, but since we haven't confirmed a MSS on the daily we know it's just a pullback until proven wrong."
- "2 up or down candles in a row does not mean a swing ... 3 is the minimum, and size and TF matters. 2 short candles on a lower TF is a big NO."

His answers (9 Dec 2026): swings need **3 candles on each side**; a swing counts only if **the move into or out of it is at least 1x ATR** of that timeframe; while D1 and H4 disagree (H4 = pullback), the smart-money H1 setups with the D1 are allowed **only at an H4 POI**.

What the code does today (`engine/smc_structure.external_structure`): a leg high is fixed after 2 lower highs; the protected low after a BOS is the lowest low between the broken high and the break, whatever its size or shape. The card's "D1 bullish" pill was the D1 liquidity draw, not the trend (fixed on the card, display only, 6828e76).

## Rules tested
- **A, swing shape:** a leg high becomes the external high only when the 3 candles before it and the 3 after it all have lower highs (mirror for lows). After a BOS, the new protected low (the lowest low between the broken high and the break candle) counts only if the 3 candles before it and the 3 after it, up to the break candle, all have higher lows; otherwise the previous protected low stays. Mirror for sells.
- **B, swing size:** as A, and the swing also needs the move into it or out of it to be at least 1x ATR(14) of that timeframe, ATR known at the swing candle. High: into = high minus the lowest low since the leg's origin; out = high minus the lowest low after it, up to now. Protected low: into = the broken high minus the low; out = the highest high after it, up to the break, minus the low.
- **C, HTF pullback:** as B, and for the smart-money H1 strategies (Ore's model, IRL/ERL, Lingard; paused Toni and order block reported only): when the D1 trend agrees with the trade but the H4 trend is against it, the setup counts only if its entry zone overlaps an H4 zone of the trade's direction (Ore's 2/3-candle order block or FVG from `engine/smc_poi.htf_zones`, created before the decision, not closed through by an H4 candle before the decision). Otherwise unchanged.
- **C0, HTF pullback on today's swings:** rule C alone, with the current swing rule (no A/B). Added before any run,
  after a check of the 9 Dec chart (below).

A and B change the shared structure code, so they also change every D1/H4 trend, the IRL/ERL dealing range and CRT's weekly-structure filter. All of that is part of the test.

## Pre-run check of the 9 Dec chart (H1/H4 rebuilt from the live candles, 26 Nov - 9 Dec)
- H1: the 22:00 low (1.30082) passes A and B (3 higher lows each side; the dip into it was 11.1 pips < ATR 12.4,
  the rally out 13.3 pips > ATR). So the 06:00 H1 MSS stands under every variant.
- H4: today the 4 Dec 12:00 candle is an MSS up (close 1.29988 above the 3 Dec 12:00 high 1.29922), then a BOS on
  8 Dec 16:00. Under A that 3 Dec 12:00 high is **not** a swing: only 2 lower highs before it (the 3 Dec 00:00 candle
  is higher). So under A/B the H4 stays bearish and rule C would not apply on this card. C0 covers Ore's own reading
  (H4 bullish = pullback). To ask Ore: is a high with 2 lower candles before it and 3 after a swing on H4?

## Data and method
The live-scanner replay (`backtest/replay_live.py`, as spec v61): 8 live pairs, Jun 2022 - Nov 2026, every 15 minutes on the candles that existed then, scored with the live 5-minute tracker, R after Ore's spreads. Run once per variant (A, B, C, C0) with the switch set (`SWING_RULE`, `PULLBACK_POI`); live = the v61 replay. Primary = C (Ore's full answer).
Scope set before the runs (a full replay with CRT takes ~3 hours per variant here): the replay covers the three
active smart-money strategies (Ore's model, IRL/ERL, Lingard); Toni and the order block are paused and left out.
CRT is touched only through its weekly-structure rule, so for A/B its v61 placed trades are re-checked: the weekly
structure is recomputed with the rule at each decision, and trades the rule now puts against the weekly direction
are dropped (CRT setups the change would newly allow are not counted; said in the report). The baseline is checked
first: a current-code replay of GBP/USD 2025 must give the same smart-money trades as v61.

## Pass (per active strategy: CRT, Ore's model, IRL/ERL, Lingard)
Average R higher than live in both halves (split 2024-05-01) and both pair sets (A = GBP/USD, gold, EUR/USD; B = the other 5), and total R not lower than live. Trade counts, win rate and the worst losing run are reported. Paused strategies are reported only.

## What would change live
Nothing automatically. A pass is offered to Ore as a live change for that strategy. Whatever the result, the GU case is replayed under C and shown (did the 9 Dec short still appear?).

## Checks
Unit tests on hand-made candles for A, B and C (including a 2-candle dip that must not become a protected low), the 9 Dec GU H1 candles, an independent re-check of the swings on random candles, and a corrupted-copy check.

## Results (9 Dec 2026, run once per variant)
Report: `backtest/reports/swings_v83.md`; trades `backtest/out/v83_{A,B,C,C0}.csv`, `v83_crt_weekly.csv`; audit `backtest/out/v83_audit.md`.

| Strategy | Live | A = B | C | C0 |
|---|---|---|---|---|
| Ore's model | 75, +0.28R, +21.0R | 4, +2.00R, +8.0R | 4, +2.00R, +8.0R | 68, +0.24R, +16.0R |
| IRL/ERL | 108, +0.45R, +48.2R | 23, +0.22R, +5.0R | 16, +0.75R, +12.0R | 94, +0.53R, +50.2R |
| Lingard | 56, +0.42R, +23.7R | 10, +0.11R, +1.1R | 10, +0.11R, +1.1R | 54, +0.48R, +25.7R |
| CRT (weekly rule re-check) | 408, +0.46R | keeps 357 +0.48R (+172.2R), drops 51 that made +0.33R (+16.6R) | - | - |

**No strategy passes in any version.** A and B are identical (the size rule never removed a swing the shape rule kept). C0 is closest (IRL/ERL and Lingard up on average and total) but both miss on pair set A (IRL/ERL +0.41 -> +0.38R, Lingard tie +0.50R); Ore's model is worse. Audit: 2,326 swings, 0 problems; all 2,326 corrupted copies flagged. Live unchanged.
GU 9 Dec: under A the H4 stays bearish (the 4 Dec 12:00 high has only 2 lower candles before it), so the short is with D1 and H4; C0 would drop it (no H4 sell zone at the entry).
Ore's answer (9 Dec): a high needs 3 smaller candles before it to be a swing, so by his reading the 4 Dec move was not an H4 MSS.
