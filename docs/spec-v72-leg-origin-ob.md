# Spec v72: return to the order block that started the leg (the block swept liquidity first)

Pre-registered 1 Dec 2026, before any result was looked at. Source: Ore's two charts after v71 (TradingView M30 with
the position tool and his MT5 M30 with the trade: sell limit 1.09136, stop 1.09273, target 1.08577, closed at about
1.08587). v71 tested the wrong reading (a new sweep on the way back up). Ore's entry was at the order block where the
leg STARTED, and that block had swept an earlier high.

## Ore's trade, read from the M15 candles (EUR/USD, GMT+0)
- 30 Nov 04:45: M15 swing high 1.09252 (liquidity).
- 30 Nov 09:00: up-close candle 1.09143-1.09251 = the order block; the next candle (09:15) made 1.09255 and swept
  1.09252 by 0.3 pips.
- 30 Nov 09:45: candle closed at 1.09015, below the 08:00 swing low (1.09108) = the break; the leg ran to 1.08643
  (30 Nov 17:00).
- 1 Dec 08:00: the rally reached the block's low (1.09144): sell limit filled. High afterwards 1.09259 (stop not hit),
  target reached 15:00 (low 1.08527).

## Rule (sell; buy is the mirror), M15
1. **Top**: an M15 5-candle swing high (two lower highs each side).
2. **Liquidity swept**: the top is above an earlier M15 5-candle swing high from the previous 40 candles, and nothing
   between that swing and the top went above it (the top is the first to take it).
3. **Order block**: the up-close run that made the top (`engine.structure.cisd_level` run: the last up-close candle at
   or before the top, back to the first of its run, at most 10 candles). Zone = lowest low of the run to the top's high.
4. **Break**: within 20 candles after the top, an M15 candle closes below the latest 5-candle swing low confirmed before
   the top. The order is placed at that close.
5. **Order**: sell limit at the zone's low (near edge); stop = the top + 2 spreads. Valid 5 days; only the first return
   to the zone counts.
6. **At the fill**: target L = the lowest price between the top and the fill candle (candles already closed). Trade
   only if the leg (top - L) is at least 1.0 x H4 ATR(14) and the reward is at least 3 x the risk; otherwise the block
   is used up and nothing is traded. Hold up to 3 days, then close at market.
Scored on 1-minute candles (5-minute for the 15 Twelve Data pairs) with the spread on entry and exit.

## Variants (one change at a time; leads only)
no sweep required (measures the sweep); M30 instead of M15; entry at the zone middle; fixed 3R target; leg >= 2 ATR;
valid 2 days; a bearish FVG between the top and the break required; 3-candle swings; D1 trend agrees; H4 trend agrees
(external structure, close); target L minus 0.1 H4 ATR (just beyond the low, like Ore's 1.08577).

## Markets, sets, judging, code checks
Same as v71: main GBP/USD + gold, fresh EUR/USD + silver, other 5 live pairs, new 15; trades from 2022. Works only if
average R after spread > 0 on every set and both halves (before 2024 / from 2024), >= 30 main trades, pooled t >= 2.5,
wins above chance z >= 2. If it works it goes live, labelled with its evidence; a passing variant is a lead only.
Code checks: unit tests on Ore's real candles (finds his trade at his levels, mirrored buy, no-trade cases, no
look-ahead), an independent audit of 100 trades with a cut-after-the-decision look-ahead check, corrupted-row check.

## Results (run 1 Dec 2026; `backtest/obreturn_v72.py PAIR` then no args, report `backtest/reports/obreturn_v72.md`,
unit tests `tests/test_obreturn_v72.py`, audit `backtest/out/v72_audit.csv`)
**Code checks:** 6 unit tests pass on Ore's real candles (his trade found: block 30 Nov 09:00 1.09143-1.09251, top
09:15 1.09255 sweeping the 04:45 high 1.09252, break 09:45 below the 1.09108 swing low, fill 1 Dec 08:00, entry
1.09143, stop 1.09275, target 1.08643, 3.8R; mirrored buy; no trade without the sweep, without the break or under 3R;
no look-ahead). Audit 0 problems in 100 random base trades; 16 of 16 corrupted rows flagged.
**The base rule FAILS.** 4,095 trades, -0.08R a trade after spread (main -0.03R / fresh -0.12R / other -0.12R / new
15 -0.07R; before 2024 -0.07R, from 2024 -0.09R; t -2.7). Wins 20% vs 18% chance (z +3.3, includes time exits) but
the target is reached 16.4% vs 17.6% chance. Before spread (main + fresh, same trades) +0.03R, t +0.4: about zero, so
the spread decides the sign. The swept-liquidity condition helps a little (no-sweep version -0.12R on 22,194 trades).
No variant meets every test; best: M30 (-0.07R overall, main +0.02R, fresh -0.14R), target just beyond L (main +0.03R,
fresh -0.11R). Much better than v71 (-0.39R) but no edge. Not live.

## Addendum v72b (pre-registered 1 Dec 2026, before the filtered numbers were computed): daily trend + London/NY
Ore: "test it with the daily trend and London/NY session only". Applied to the v72 trades already produced:
- **Primary (v72b):** the "D1 trend agrees" trades (live D1 external trend, close mode, at the order time) whose FILL
  time is inside London (07:00-16:00 London time) or New York (08:00-17:00 New York time) and not Friday from 15:00
  New York (the live CRT session rule, `engine.sessions.session_flags` + `friday_late`).
- Also shown, not judged: session only (base trades), and the primary with the block (the top) also formed in
  London/NY.
Same judging as v72 (every set and both halves positive, >= 30 main trades, t >= 2.5, wins z >= 2). If it works it
goes live labelled with its evidence. The D1-trend rule on its own was already seen (-0.12R), so this test is not blind.
**v72b result (`python -c "from backtest.obreturn_v72 import report_b; report_b()"`, section in
`backtest/reports/obreturn_v72.md`): FAILS.** D1 trend + London/NY fill: 1,554 trades -0.14R (main -0.14 / fresh
-0.13 / other -0.16 / new 15 -0.14; before 2024 -0.19, from 2024 -0.10; t -2.9), target 16.2% vs 17.7% chance; worse
than no filter (-0.08R). Session only -0.08R; D1 trend only -0.12R. With the block also formed in London/NY: 788
trades -0.10R (main +0.10R on 116, fresh -0.11R, other -0.05R, new 15 -0.17R). Not live.

## Addendum v72c (pre-registered 1 Dec 2026, before any FVG result was computed): fair value gap entry
Ore: "test it with fair value gap entry rather than the OB entry. Then also a variation with the daily trend and
sessions." Everything as v72 (top that swept liquidity, block, break, stop = top + 2 spreads, first return within 5
days, target = leg low at the fill, leg >= 1 H4 ATR, >= 3R, 3-day hold) except the entry:
- **FVG** = a bearish M15 fair value gap in the leg: candles x, x+1, x+2 with high[x+2] < low[x], x at or after the
  top, x+2 at or before the order candle; untouched up to the order time (no later high reaching its low edge).
- **Primary (v72c):** the first such gap after the top (nearest the block); sell limit at its near edge (the gap's
  low, first touched on the way back up). No gap -> no trade.
- Variants: gap middle (consequent encroachment); the last gap of the leg (nearest the price) at its near edge.
- **Primary with daily trend + sessions (v72d):** the v72c trades with the live D1 trend agreeing at the order time
  and the fill inside London/NY (the v72b rule). Also shown: the block formed in London/NY too.
Judging as v72 (every set and both halves positive, >= 30 main trades, t >= 2.5, wins z >= 2). Ore's trade with this
entry: gap 1.09157-1.09192, sell limit 1.09157, fills 1 Dec 08:15, about 4.4R. Unit tests + audit as v72.
**v72c / v72d results (`python -m backtest.obreturn_v72 PAIR fvg`, `report_c()`, audit `audit-fvg`): both FAIL.**
Unit tests: Ore's trade with the FVG entry = gap 30 Nov 09:15 (1.09157-1.09192), sell limit 1.09157, fill 1 Dec 08:15,
4.4R; mirrored buy; no gap -> no trade. Audit 0 problems in 100 FVG trades; 16 of 16 corrupted rows flagged.
- v72c FVG near edge: 2,695 trades -0.08R (main +0.11R on 407 - gold +0.18R, GBP/USD +0.05R; fresh -0.15R, other
  -0.12R, new 15 -0.10R; before 2024 -0.07R, from 2024 -0.09R; t -1.95); target 16.2% vs 17.6% chance. Same average
  as the block entry.
- v72d FVG + D1 trend + London/NY fill: 1,067 trades -0.18R (main +0.10R on 179, fresh -0.18R, other -0.32R, new 15
  -0.23R; both halves negative); target 14.0% vs 17.7% chance. The filters make it worse again.
- Others: FVG middle -0.11R; last FVG near edge -0.04R (main +0.16R, fresh -0.08R, other -0.11R, new 15 -0.06R);
  FVG + London/NY -0.09R; FVG + D1 trend -0.15R. The positive GBP/USD + gold numbers do not repeat on any other set.
Not live.
