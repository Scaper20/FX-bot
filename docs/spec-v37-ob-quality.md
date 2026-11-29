# Spec v37: Smart Risk order-block quality model (pre-registered 29 Nov 2026)

## Why
Ore, 29 Nov 2026: "let's try this OB definitions and properties", with `OrderBlock_Quality_Strategy_Notes.md` and
the image pack (Smart Risk, "How to Trade Order Blocks Like a PRO"). The notes give an order-block definition, four
quality checks (Q1-Q4), two market conditions (C1-C2), an A+ grade and two entry models. One educator's rules; no
win rate given.

## Detector (coded exactly as below; bullish shown, bearish is the mirror)
- **Swings:** 5-bar fractals (2 candles each side), confirmed 2 candles later.
- **BOS (body):** a candle closes above the latest confirmed, not yet broken swing high.
- **Order block:** the displacement starts at the lowest low between that swing high and the BOS candle. Walking
  back from there (up to 3 candles), the last down-close candle, extended back over consecutive down-close candles
  = the OB run. Zone = the run's highest high to lowest low ("full"); variant "body" = highest body to lowest body.
- **Wick-only control:** a candle's high goes above the swing high but it closes below, and no candle closes above
  it within the next 3 candles. Its origin "OB" is built the same way. The notes say these are invalid.
- **Q1 imbalance:** a bullish FVG (candle 3 low > candle 1 high) between the OB run and the BOS candle.
- **Q2 sweep:** the run's lowest low is below the low of the candle just before the run.
- **Q3 real break:** body close (true by construction; the wick-only control fails it).
- **Q4 room to a target:** buy-side liquidity above the entry that is still untaken at the BOS close: the previous
  day's high, the previous session's high (sessions in London time: Asia 00-07, London 07-12, New York 12-20), and
  equal highs (2+ swing highs within 0.1 ATR(14), last 150 candles). Q4 passes if the nearest such level is at least
  2.5R above the entry.
- **C1 HTF delivery:** the OB's lowest low sits inside a bullish HTF zone (order block or FVG from
  `engine.smc_poi.htf_zones`) made before the OB, on the next timeframe up (M15/M30/H1 -> H4, H4 -> D1), or the run
  swept the previous day's low or the previous session's low.
- **C2 front liquidity swept:** a swing low formed after the BOS and before price first returns to the zone (so price
  took it on the way in).
- **C2 beyond (avoid):** untaken equal lows below the zone, within 2 ATR of its bottom, when price returns.
- **Grades:** all = every body-BOS OB; tradable = Q1 + Q2 + Q4; **A+** = tradable + C1 + C2 front + no C2 beyond.

## Entry models
- **Direct (step 1 zones):** on M15, H1 and H4. Buy limit at the zone's top (near edge) from the BOS close; valid 50
  candles; stop under the zone + 2 spreads; target 3R, and variant "liquidity" = the Q4 level (only when Q4 passes).
  Hold 5 days.
- **Model B (zone -> LTF OB):** zones = A+ (and tradable) OBs on M30 and H1. After the first touch of the zone, on M5:
  an MSS (body-close external structure) whose bottom lies inside the zone within 20 M5 candles of the touch; the M5
  OB that caused the shift (same definition, at the bottom); buy limit at its top, stop under it + 2 spreads, 3R;
  valid 12 M5 candles; hold 2 days.
- Direction filters reported: none and D1 trend (external structure, close breaks).

## Data and costs
GBP/USD + gold (main) and EUR/USD + silver (fresh), Nov 2021 - Nov 2026, Dukascopy 1-minute, Ore's spreads, the
stop-first convention, 1-minute scoring.

## Rule
1. **The quality filter works** if, in the direct model pooled over M15/H1/H4 at 3R, A+ has a higher average R
   after spread than all OBs on **both** sets, and the wick-only control is not better than all OBs on either set.
2. **A live candidate** only if, in addition, some pre-listed row (direct A+ per timeframe, or model B A+ per zone
   timeframe; filter none or D1) has 30+ trades on main, average R > 0 on **both** sets, and is positive in at least
   4 of the 5 years on main. Ore then decides whether it goes live.
3. Otherwise: no live change; Ore gets the numbers.

## Warning, stated before the run
- Many rows (3 timeframes x 2 zone types x grades x filters x 2 models): the best one will partly be luck.
- Some definitions above are my coding of words in the notes (session times, equal-high tolerance, "room").
- A+ setups will be rare; small samples mean little.

## Results
(appended after the run)
