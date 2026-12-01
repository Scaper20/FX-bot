# Pack 4: Craig Percoco, "I Finally Reveal My Most EFFECTIVE Day Trading Strategy"

Source: [I Finally Reveal My Most EFFECTIVE Day Trading Strategy](https://www.youtube.com/watch?v=WZ2DSpOSXgQ), Craig Percoco, 24 min. Free video on the creator's own channel. I read the full transcript and captured 11 frames. Examples are on ETH and BTC perpetuals.

A **15m context + 1m entry** scalping model. He holds back his trailing-stop method for a paid boot camp. Everything below is from the free video.

> He says he was **wrong on ~75% of trades** in the month shown and made money through high R:R (1:4 base, runners up to ~19R). His $53k month isn't verified. A bot with this win-rate profile needs strict fixed risk and can go through long losing streaks. Backtest first. This is not financial advice.

---

## 1. Chart setup
- **Two charts side by side: 15m (context/guide) and 1m (entry).** About 15 one-minute candles make one 15m candle.
- Neutral candle colours (no red/green) to cut emotional reactions.
- Tools:
  - session markers (New York, London, Asia opens) and volume;
  - LuxAlgo Smart Money Concepts (BOS/CHOCH labels);
  - previous day high/low (PDH/PDL);
  - an FVG indicator;
  - the long/short position tool to read R.
- One market, one model. He mostly trades a few crypto pairs.

## 2. Reading the chart (definitions)
| Concept | Definition | Image |
|---|---|---|
| **BOS** | In an uptrend, a new high breaks over the prior high (higher high/higher low continuation). Two BOS = buyers in control. | 01 |
| **CHOCH** | Price closes past the **last swing against the trend** (e.g. above the last lower high in a downtrend). The first sign of a reversal. **This is his main signal.** | 02 |
| **PDH / PDL** | Previous day high/low. A rejection at one often runs to the other. | 04 |
| **FVG** | 3 candles where the wick of candle 1 and the wick of candle 3 don't overlap. Price likes to return to the **middle** of it. | 03, 05 |
| **Liquidity inflection level (LIL)** | A trendline that price respects repeatedly. Once broken, price often retests the other side and then continues the other way. | 01, 04 |
| **Premium / discount** | Split the fresh move in half with a Fib. Buy at or below 0.5 (ideally 0.618). Above 0.5 (0.382, 0.236) = premium. | 06 |
| **Sweep** | Price pushes through a level and immediately displaces the opposite way, a sign of large players. | 07 |
| **Order block** | The **last opposite-direction candle before the displacement**. | 07 |

## 3. Opportunity-zone filter (on the 15m)
Stack as many of these as possible:
1. A **CHOCH** (a potential trend change).
2. The displacement **leaves an FVG**.
3. The FVG sits in **discount** (≤0.5, ideally overlapping **0.618**).
4. A **LIL** touch at the same place.
5. A **sweep + order block** overlapping the FVG.

An FVG in premium is ignored unless it lines up exactly with a LIL touch at its midpoint.

## 4. The 1m entry model (bullish; bearish = mirror) *(img 08–10)*
1. A **15m POI is responding** (e.g. price trading in/out of a 15m bullish FVG) **while** the **1m prints a CHOCH**.
2. The 1m CHOCH leg leaves a **1m FVG** below 0.5 of the leg, ideally at **0.618**. Add the 1m LIL.
3. **Entry: limit just above the FVG's 50% level** (the "consequent encroachment"). If price responds at the midpoint without closing below it, the reaction is often explosive.
4. **Stop:** under the **sweep low**, or under the **order block** (he puts it under the OB when one exists, "outside high-potential areas").
5. **Management:** when the 1m makes a **BOS** in the trade direction (low → high → higher low → close above the high), **move the stop to break-even**.
6. **Targets:** a preliminary **1:4**, extended to the **next unmitigated 15m FVG** in the trade direction.

## 5. Live examples
| Image | Example |
|---|---|
| 04 | ETH 15m context: PDH/PDL, bearish FVGs, trendline (LIL) |
| 08 | ETH 1m: sweep → CHOCH → FVG at the 0.618 Fib in discount |
| 09 | Entry at the FVG 50%, stop below the sweep/OB, 1:3 and 1:4 levels, target an unmitigated 15m FVG |
| 10 | Side by side: the 1m entry and the 15m context. BOS above the displacement high → stop to break-even |
| 11 | His BTC live trade (~$10k), entry at the FVG midpoint inside a 15m bearish candle context, TP at the 15m FVG |

## 6. Bot logic
```
ctx_tf = 15m ; entry_tf = 1m
poi_15m = unmitigated 15m FVG (discount side for longs) | PDH/PDL | LIL touch | OB after sweep
trigger when price reacts at poi_15m AND 1m CHOCH occurs in the opposite direction of the prior 1m leg
leg = (CHOCH swing extreme -> CHOCH displacement extreme); require 1m FVG with midpoint <= fib 0.5 (pref ~0.618)
entry = limit at FVG midpoint (+ tiny offset toward price)
stop  = below sweep low or below OB low (whichever is further / the OB if present)
on 1m BOS in trade direction -> stop to breakeven
tp = max(entry + 4R, next unmitigated 15m FVG in direction)   # base 1:4, extend to FVG
risk = fixed small fraction ; expect ~25% win rate in his stats -> size accordingly
```

## 7. Overlap with the other packs
- CHOCH + FVG + discount + OB = the same building blocks as TTrades' checklist and Smart Risk.
- His **FVG-midpoint limit** and **BOS → break-even** rules are concrete management rules the other packs lack.
- The CISD (Pack 3) is a stricter version of his 1m CHOCH trigger. You can test both.

## Image index (visuals/)
01 BOS uptrend + trendline break · 02 CHOCH definition · 03 FVGs open/respected · 04 ETH 15m context map · 05 displacement → FVG · 06 premium/discount · 07 sweep + order block · 08 ETH 1m sweep → CHOCH → FVG at 0.618 · 09 entry/stop/target layout · 10 1m + 15m BOS → break-even · 11 BTC live trade
