# Pack 2: TTrades, "A+ ICT Entry Checklist"

Source: [A+ ICT Entry Checklist - ICT Concepts](https://www.youtube.com/watch?v=0xygpCMwxbQ), TTrades, 11 min. Free video on the creator's own channel. I read the full transcript and captured 9 frames. Examples are on NQ and ES futures (1m, 5m, 15m).

He uses this checklist **after he already has a daily bias**. It's a short, mechanical entry filter.

> One educator's rules, no win rate given. Backtest before risking money. This is not financial advice.

---

## 1. The checklist (in order) *(img 01)*
1. **Stop raid:** a low (or high) is formed and then **raided/broken**, taking the liquidity resting there (SSL or BSL).
2. **Market structure shift / displacement:** price then **aggressively breaks a previous high** (bullish) or low (bearish).
3. **Return to discount / premium:** price retraces into the **discount** of the displacement range (below 0.5) for longs, or the premium for shorts. Preferably into the **OTE** (0.62–0.79).
4. **PD array** in that area: preferably an **FVG** or **order block**, also a **breaker block** or the **box setup**.
5. **Solid R:R:** pick the entry that balances R:R against the chance of being filled.

> **Hard rule:** no stop raid before the displacement = **not a valid setup**. In one NQ example price went a tick below a low; he didn't count that as a raid, so he didn't count the displacement either.

## 2. Entry-model menu (each can be used alone; he blends 1–3) *(img 02–03)*
| Model | Bullish definition |
|---|---|
| **FVG** | A gap left inside the displacement leg. Enter on the retrace into it. |
| **Discount/premium** | Only long below 0.5 of the displacement range. |
| **Breaker block** | The up-close candles **before** the raid on liquidity (the old high zone that failed and was then broken through). |
| **Order block** | The last **down-close candle** before the displacement up. |
| **OTE** | The Fib 0.62 / 0.705 / 0.79 zone of the displacement leg. |
| **Box setup** | A range: accumulation → manipulation (a raid out of the range) → retest of the range edge (the highest/lowest **body** of the accumulation) → distribution. |

**Blending:** e.g. "FVG inside the OTE", "FVG nested inside an OB that lines up with the box". The more of these overlap, the better.

## 3. Entry / stop / targets
- Entry: the PD array inside the discount/OTE. A closer-to-stop entry gives better R:R but a higher chance of no fill.
- Stop: the swing low that was raided (longs), or the order-block high/low.
- Partial at the first internal high, then target the **buy-side liquidity** (old highs). Optionally move the stop to break-even and let runners run.

## 4. Worked examples
| Image | Example |
|---|---|
| 04–05 | NQ 15m: price reaches a **daily FVG** → sell-side liquidity raided → structure shift → long from an FVG nested in an OB inside the OTE (also a box setup) → partial, then BSL hit |
| 06 | NQ 5m: BSL raid → displacement down → short from a **breaker containing an FVG** → reaches the equal lows |
| 07 | ES 1m: high raided, body closes back inside → shift → short from a breaker + FVG inside the OTE |
| 08 | NQ 1m: no lower-TF raid, so the displacement doesn't count. Then a **box setup** (deviation below the range, retest of the manipulation) → long |
| 09 | ES top-down: daily volume imbalance → hourly raid + displacement → 15m SSL swept into the POI → the 15m FVG was in **premium, so skipped** → 5m OB + FVG in discount → long, stop under the OB, target the morning highs |

## 5. Bot logic
```
require daily_bias
stop_raid   = swept prior swing low (long) / high (short) BEFORE displacement   # a 1-tick poke may not count
mss         = displacement leg closes beyond prior opposite swing
range       = fib(raid_extreme -> displacement_extreme)
zone        = discount (<0.5, ideally 0.62-0.79) for long ; premium for short
pd_arrays   = [FVG, OB, breaker, box_edge] intersecting zone ; score by overlap count
entry       = best-scoring PD array level ; stop = raid extreme / OB extreme
tp1         = first internal opposite swing ; tp2 = external liquidity (BSL/SSL)
reject if no stop_raid, or PD array only in the wrong half
```

## Image index (visuals/)
01 checklist diagram · 02–03 the six entry models (FVG, discount/premium, breaker, OB, OTE, box) · 04–05 NQ 15m long · 06 NQ 5m short · 07 ES 1m short · 08 NQ 1m box setup · 09 ES 5m long in discount only
