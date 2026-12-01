# Pack 3: TTrades, "Change In State Of Delivery (CISD): Order Block Formation"

Source: [Change In State Of Delivery [CISD] - Orderblock Formation - ICT Concepts](https://www.youtube.com/watch?v=CHIK5oBRKiw), TTrades, 16 min. Free video on the creator's own channel. I read the full transcript and captured 9 frames. Examples are on ES/NQ.

CISD is the trigger the earlier SMC packs mention but never define precisely. It's very easy to code.

> One educator's rules, no win rate given. Backtest before risking money. This is not financial advice.

---

## 1. Definition *(img 01–02)*
**CISD = price changes from bullish delivery to bearish delivery (or back), confirmed by a candle CLOSE through the opening price of the candle(s) that made the extreme.**

- **Bearish CISD:** price rallies into an HTF PD array or key level and makes a high. Take the **up-close candle (or series of consecutive up-close candles) that made the high**. A candle **closes below the OPEN of the FIRST candle in that series** → CISD. Expect lower prices, and a retrace into that series acts as an **order block** (resistance).
- **Bullish CISD:** price sweeps a low (sell stops). Take the down-close candle(s) that made the low. A **close above the OPEN of the first down-close candle** → CISD. Expect higher prices.
- It's validated only by a **close**, not a wick.
- Once the CISD happens, the candle series becomes a **validated order block**.

## 2. Context requirements
- It must happen **after engaging an HTF PD array** (daily FVG, key level) or **after a liquidity sweep** (old high/low, session high/low, the 9:30 open manipulation).
- He prefers a **lower-timeframe sweep** right before the CISD. In his first example, the first displacement down didn't close below the series (no CISD), so he waited for a new sweep of a high and then the CISD.
- **Bearish bias:** a run of an old high is the place to look for shorts.

## 3. Targets: standard deviation projections
- Project the **manipulation leg** (the sweep extreme to the opposite end of the move that created the CISD) with a Fib.
- Targets at **−2 to −2.5** standard deviations, with an extended target at **−4 to −4.5**.
- Combine these with liquidity (equal lows, session lows such as the London low, hourly targets).
- If the plain liquidity target gives under **2R**, use the −2 projection to justify it, or skip the trade.

## 4. Entry model: manipulation → CISD → OB/FVG *(img 07)*
1. **Manipulation:** a sweep of an old high/low (or a range deviation).
2. **CISD:** a close through the opening price of the candle series that made the extreme.
3. Project the manipulation leg → targets at −2 / −2.5 (−4).
4. **Entry:** at the CISD close, **or** on the retest of the CISD order block / an FVG inside it.
5. **Stop:** at the manipulation extreme (the sweep high/low).
6. Extra entries: each new up-close series that gets closed below forms a new OB to re-enter on. **Only take entries in the premium of the current dealing range** (for shorts).
7. Reversal: when price reaches −2/−2.5 and below the lows, watch for a **bullish CISD** (a close above the down-close series) → a long with the same mechanics.

## 5. Box setup (AMD) + CISD *(img 08–09)*
- Mark the **accumulation range**. Its edge is the highest body (shorts) or lowest body (longs) in the range.
- **Manipulation** = an aggressive move out of the range, then back in.
- Plain box setup: enter on the retest of the range edge, stop at the manipulation extreme, target the projected manipulation leg.
- **Confirmed version:** when price retests the box edge, wait for a **CISD there** (a sweep of a small high, then a close below the up-close series). Enter on that, with the stop at the small sweep high (tighter) or the manipulation high.

## 6. Worked examples
| Image | Example |
|---|---|
| 03–04 | ES 5m pre-NY: BSL swept → the first drop fails to close below the series → a new high sweep → close below the up-close series = CISD → short on the OB retest, stop at the high, target the London lows / −2 to −2.5 (hit) |
| 05 | Hourly: daily FVG engaged → hourly CISD → next-day bearish bias, target projection from the week high |
| 06 | 2m: the 9:30 open manipulates up → close below the up-close series = CISD → short, stop at the high, targets the equal lows, −2, −4, the hourly target (all hit) |
| 07 | Manipulation → CISD → OB entries → −2 to −2.5, then a bullish CISD at the lows → long to the old high / −4 |
| 08–09 | Box setup + CISD confirmation, short and long |

## 7. Code definition (detector-ready)
```
# bearish CISD at bar t
series = maximal run of consecutive up-close candles (close>open) ending at the swing-high bar
level  = open[first candle of series]
cisd_bear = close[t] < level  and  t > series_end  and  (prior sweep of a high or HTF PD array touched)
# bullish CISD: series of down-close candles ending at swing-low ; level = open[first] ; close[t] > level

manip_leg = (sweep_extreme, extreme of the displacement that produced the CISD)
targets   = fib_extension(manip_leg, [-2, -2.5, -4, -4.5])
entry     = close[t]  OR  limit at OB (series range) / FVG inside it
stop      = sweep_extreme
```

## Image index (visuals/)
01–02 CISD definitions (single candle and series; uses the first candle's open) · 03–04 ES 5m CISD short to the −2 projection · 05 hourly CISD after a daily FVG · 06 2m 9:30-open CISD short · 07 full entry model · 08–09 box setup + CISD short/long
