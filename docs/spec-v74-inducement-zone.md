# Spec v74: H4 leg, H1 inducement swept, H1 zone beyond it, M15 entry

Pre-registered 1 Dec 2026, before any result was looked at. Ore, after the v73 examples:
"Why are you trading the inducement as an order block? The inducement is supposed to be swept and use the order block or
FVG on top of the inducement on the left hand side ... the leg should be counted from the H4 time frame (beginning of
the leg to the end of the leg) ... move down to H1 to annotate, and enter on M15 ... after getting your direction on the
D1 and even weekly." His answers (1 Dec): test all three M15 entries; the zone is the nearest untouched H1 order block /
FVG beyond the inducement, in discount; direction "can vary, it's just to give context and add more confidence"; compare
the H4 leg target with a fixed 1:3.

## Rule (buy shown; sell = the same code on mirrored prices)
1. **H4 leg:** the engine's H4 external structure (close mode) is bullish (last event a bullish BOS or MSS). The leg =
   the H4 dealing range known at the last closed H4 candle (`engine.smc_structure.dealing_range`): from the protected
   low (leg start) to the leg high. Equilibrium (EQ) = its 50%; below EQ = discount.
2. **Inducement (H1):** an H1 5-candle swing low (`structure.swing_flags`, known 2 candles later) made after the H1
   candle that printed the leg high, sitting in **premium** (its low above EQ). It is liquidity, not an entry.
3. **Zone (H1):** the nearest H1 zone below the inducement low, formed after the leg start and before the inducement,
   whose top is in discount (below EQ) and that no H1 candle has traded into from its formation to the inducement's
   confirmation. Zones = bullish H1 FVGs (low[x+2] > high[x]; top = low[x+2], bottom = high[x]) and Ore's 2/3-candle
   order blocks at H1 5-candle swing lows (`ore_order_block`, top = near edge, bottom = far edge). Nearest = highest top.
4. **Armed** at the inducement's confirmation. Cancelled by the next H4 structure event, by an H1 close below the
   zone's bottom before an entry, or after 5 days. One setup per zone.
5. **Entries (three versions):**
   - **E-zone:** buy limit at the zone top, placed when armed; stop = zone bottom - 2 spreads.
   - **E-shift:** after price trades into the zone (M15 low <= top; this also sweeps the inducement), wait for an M15
     shift: a close above the latest M15 5-candle swing high that formed before the lowest M15 low since the touch,
     within 24 hours of the touch, with no M15 close below the zone bottom first. Then a buy limit at the shift's
     origin - Ore's M15 block at that lowest point, else the first bullish M15 FVG in the shift move; stop = that
     lowest low - 2 spreads; valid 16 M15 candles.
   - **E-m15ob:** after the touch, the first M15 5-candle swing low inside the zone (low between bottom and top) with
     Ore's block at it; buy limit at the block's near edge, stop = block far edge - 2 spreads; valid 16 M15 candles.
6. **Targets (each entry run with both):** T-leg = the H4 leg high (trade only if >= 3R before spread); T-3R = 3 x risk.
7. Hold up to 5 days, then close at market. Scored on 1-minute candles (5-minute for the 15 Twelve Data pairs), spread
   on entry and exit.

## Direction (context, not a rule)
Each trade records the live D1 trend (external structure, close) and the weekly structure (`engine.htf_bias.sentiment`,
finished weeks) at the decision. Reported splits: all trades; D1 agrees; D1 agrees + weekly not against; D1 + weekly
both agree. Judging uses all trades (Ore: direction only adds context).

## Markets and judging
24 markets as v71-v73 (main GBP/USD + gold; fresh EUR/USD + silver; other 5 live pairs; new 15), trades from 2022.
Six versions (3 entries x 2 targets). A version **works** only if: average R after spread > 0 on every set and both
halves (before 2024 / from 2024), >= 30 main trades, pooled t >= 2.5, wins above chance z >= 2. A working version goes
live, labelled with its evidence. Direction splits are information only.

## Code checks (before results are read)
Unit tests on hand-built candles (H4 leg, premium inducement, zone below it in discount, sweep, M15 shift; no setup when
the inducement is in discount or the zone is in premium or already touched; mirrored sell; no look-ahead). Independent
audit of 100 random trades from the raw candles with a cut-after-the-decision look-ahead check, corrupted-row check.
