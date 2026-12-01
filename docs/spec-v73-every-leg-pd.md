# Spec v73: a setup on every leg of the trend, and premium/discount as the test of a valid pullback

Pre-registered 1 Dec 2026, before any result was looked at. Ore:
1. "When price is trending it creates higher low, higher high ... and keeps breaking structure. For every break of
   structure there's a tendency that another setup is forming ... for every price leg the market is creating another
   opportunity."
2. "To buy in a bullish market price has to come to a discount zone. Any pullback that is not in the discount zone is
   counted as inducement, and we will want to take that out later ... use it to differentiate a valid pullback from
   an invalid pullback that needs to be taken out."

## Definitions (bullish; bearish is the mirror)
- **Structure:** the engine's external structure on H1 (`engine.smc_structure.external_structure`, close mode, the same
  code that draws the live BOS/MSS). A bullish **BOS** = a close above the last fixed high while the trend is up. Its
  `protected` candle = the higher low (HL) that launched the break.
- **Previous leg:** from the previous bullish event's protected low (the HL before, or the MSS low that started the
  trend) to the high this BOS broke. **Equilibrium** = its 50% level.
- **Discount pullback** = the HL went below the previous leg's equilibrium (a valid pullback). **Premium pullback** =
  it stayed above (inducement, in Ore's terms). Known at the BOS close (no look-ahead).

## Trade at each BOS (every leg)
- Zone: Ore's 2/3-candle order block at the HL (`ore_order_block`, complete by the BOS candle).
- Buy limit at the block's near edge (top), placed at the BOS close. Stop = the HL's low - 2 spreads.
- The order is cancelled by the next event (a new BOS replaces it with the new leg's setup; an MSS ends the trend) or
  after 5 days. One trade per zone.
- At the fill: target = the leg high (highest high from the BOS candle to the candle before the fill). Trade only if
  reward >= 3 x risk (before spread). Hold up to 5 days, then close at market. Scored on 1-minute candles (5-minute for
  the 15 Twelve Data pairs), spread on entry and exit.

## Versions
- **A-all:** every BOS.
- **A-discount (primary, Ore's rule):** only BOS legs whose HL was a discount pullback.
- **A-premium:** only premium-pullback legs (Ore expects these to be worse).
- **B (premium = inducement, structure follows Ore):** the protected low moves up only on a discount pullback; a
  premium pullback leaves the last valid HL in place (the range keeps its old low and the new high). At every BOS the
  setup is the block at the current valid HL (one trade per zone), so after a premium pullback the trade waits for
  price to take the inducement and come back to the valid zone.
- Same on H4: A-discount H4, B H4.

## Also measured (Ore's "taken out later")
For each BOS: is the HL's low traded through within 20 / 50 H1 candles after the BOS? Premium HLs vs discount HLs.

## Markets and judging
24 markets as v71/v72 (main GBP/USD + gold; fresh EUR/USD + silver; other 5 live pairs; new 15), trades from 2022.
- **Primary A-discount "works"** only if: average R after spread > 0 on every set and both halves (before 2024 / from
  2024), >= 30 main trades, pooled t >= 2.5, wins above chance z >= 2. If it works it goes live, labelled with its
  evidence.
- **Premium/discount "differentiates pullbacks"** if A-discount beats A-premium on average R in all four sets.
- B and H4 are leads only.

## Code checks (before results are read)
Unit tests on hand-built candles (a discount and a premium pullback in one trend: classification, zone, entry, stop,
target, fill, B keeping the valid HL after a premium pullback, mirrored sell); look-ahead test (same setups when all
candles after the decision are removed); independent audit of 100 random trades from the raw candles; corrupted-row
check.

## Amendment (1 Dec 2026, after a trade-count check on GBP/USD, before any trade result was read)
As first written, B measured each pullback against the range from the last VALID higher low to the high being broken.
In a long trend that range grows without limit: on GBP/USD H1 the 2022 downtrend's protected high was never retaken,
so B stayed bearish for years (12 bullish breaks in 5 years, 1 trade). B now measures each pullback against its own
leg (the swing that launched the leg -> the high being broken), exactly like A; Ore's rule still decides the protected
low (a premium pullback does not move it) and therefore the MSS (only a close beyond the last valid swing). GBP/USD H1
then has 304 bullish BOS (152 moved the protected low, 152 kept it) and 92 MSS each way vs 234 in the engine structure.
No average R, win rate or target hit had been looked at.

## Results (run 1 Dec 2026; `backtest/everyleg_v73.py PAIR` then no args, report `backtest/reports/everyleg_v73.md`,
unit tests `tests/test_everyleg_v73.py` + `tests/v73_synth.py`, audit `backtest/out/v73_audit.csv`)
**Code checks:** 6 unit tests on a hand-built trend pass (they showed the engine structure calls the sweep of a premium
HL a trend change while B stays bullish, as Ore describes). Audit: the first run flagged 1 of 100 trades - one H1
candle that made the previous leg's low, the broken high and the HL (a same-candle leg; 124 of 1,191 A trades);
the rule handles it as written, the checker had assumed three different candles. Checker corrected, audit re-run:
0 problems in 100, 16 of 16 corrupted rows flagged.
**Primary A-discount H1 FAILS:** 533 trades -0.23R (main -0.18 / fresh -0.06 / other -0.22 / new 15 -0.27; before
2024 -0.24, from 2024 -0.22); target 15.5% vs 19.0% chance. Every BOS (A-all H1) 971 trades -0.14R.
**Premium/discount does not separate good from bad pullbacks:** discount minus premium = main -0.34R, fresh +0.29R,
other +0.26R, new 15 -0.38R (needs all four > 0). A-premium H1 -0.03R (438). B H1 -0.20R (718).
H4 (leads only): A-all +0.05R (220), A-discount +0.09R (122), B +0.16R (111, fresh 3 trades -1.0R).
**Ore's "taken out later":** premium HLs are traded through more often (H1 44% vs 24% within 20 candles, 9,815 vs 9,545
BOS; H4 45% vs 27%), but mostly because they sit closer to price: at the same distance (in ATR) the gap is 0-6 points
(check added after seeing the first table). Not live.
