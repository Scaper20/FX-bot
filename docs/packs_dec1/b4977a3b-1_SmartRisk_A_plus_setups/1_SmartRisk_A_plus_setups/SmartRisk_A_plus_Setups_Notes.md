# Pack 1: Smart Risk, "How to Only Trade A+ Setups"

Source: [How to Only Trade A+ Setups | Smart Money Trading](https://www.youtube.com/watch?v=UX3mY_u-7-g), Smart Risk, 12 min. Free video on the creator's own channel. I read the full transcript and captured 12 frames.

This is a **setup filter (5 checks) plus 3 entry styles**. It pairs with the earlier Smart Risk order-block pack: that one grades the order block, this one grades the whole setup.

> One educator's rules, no win rate given. Backtest before risking money. This is not financial advice.

---

## 1. The 5 checks (all must pass = A+)

| # | Check | Rule for the bot | Image |
|---|---|---|---|
| H1 | **Origin from HTF supply/demand** | Price must come from an **unmitigated** 1H or 4H supply zone (to sell) or demand zone (to buy). | 01 |
| — | **Who's in control** | The side whose fresh zone price most recently reacted from is in control. Supply stays in control until price reaches a **fresh demand** zone and reacts up, and then you stop looking for sells (and vice versa). **A fresh HTF zone outranks the timeframe you're analysing.** | 02 |
| H2 | **POI created by a liquidity sweep** | Buy- or sell-side liquidity swept → a fast reversal → a BOS. The **origin** of that move is the POI. | 03 |
| H3 | **Inefficiency** | The move away from the POI leaves an **imbalance / FVG**, which works as a magnet. | 04 |
| H4 | **Premium / discount** | Draw a Fib over the dealing range. **Buys only in discount (below 0.5)**, sells only in premium. A POI in the wrong half is rejected. | 05 |
| H5 | **HTF liquidity target with room** | There must be an HTF liquidity level ahead as the TP, far enough for a worthwhile R:R. Otherwise stay out. | 06 |

---

## 2. Three entry styles (bearish shown; bullish = mirror)

### A. Aggressive: analysis TF = entry TF *(img 07–08)*
- **Sell limit at the bottom edge of the supply zone.** Stop a few pips above the zone high.
- Refined version: limit at the **midpoint** of the POI. That roughly halves the stop and doubles the R:R, at the risk of more missed fills.
- TP: the nearest external liquidity on the same timeframe, or a bigger HTF liquidity level.
- Pros: rarely misses trades, no screen time needed. Cons: no confirmation of the reaction.

### B. Conservative: 2 timeframes, analysis TF ≥ 2× entry TF *(img 09–10)*
- Pairs: **15m→1m** (his choice), 1H→5m, or 4H→15m.
- Price taps the HTF POI and rejects → drop to the LTF → wait for a **CHOCH/MSS** → mark the **LTF order block** created by that move → **sell limit at its low edge**, stop a few pips above it. TP = HTF external liquidity.
- Pros: confirmed reaction, tighter stop, better R:R. Cons: the HTF POI can flip, or price may sweep more liquidity first; over-refining causes misses.

### C. Ultra-conservative: nested timeframes *(img 11–12)*
1. A 4H setup passes all 5 checks → price returns to the **4H supply**.
2. **1H CHOCH** → mark the 1H supply/OB from that leg.
3. Price taps the 1H OB → **15m CHOCH** → mark the 15m OB.
4. Price taps the 15m OB → **1m CHOCH** → mark the 1m OB → **sell limit at its low**, stop above it.
- TP: an HTF unmitigated demand zone or the current swing low.
- Most confirmation and the best R:R, but the most screen time and the most missed trades.

---

## 3. Bot logic
```
setup_ok = htf_origin_unmitigated(1H/4H) AND side_in_control == direction
           AND poi_from_liquidity_sweep_then_BOS AND poi_has_fvg
           AND poi_in_discount(buy)/premium(sell) of dealing range
           AND htf_liquidity_target_with_RR >= min_RR
entry_mode ∈ {aggressive: limit at zone edge or 50%,
              conservative: HTF POI tap -> LTF CHOCH -> limit at LTF OB edge,
              ultra: 4H -> 1H CHOCH -> 15m CHOCH -> 1m CHOCH -> limit at 1m OB}
stop = beyond the zone used for entry (+ few pips) ; tp = HTF liquidity
```

## 4. Detector labels
`htf_zone_tf, htf_zone_fresh, side_in_control, poi_sweep (bool), poi_bos (bool), poi_fvg (bool), fib_position (premium/discount), target_rr, entry_mode, ltf_choch_tf(s), entry, stop, tp, outcome_R, label (A+/reject + reason)`

## Image index (visuals/)
01 HTF supply origin · 02 who's in control (supply→fresh demand flip) · 03 POI from sweep+BOS · 04 inefficiency · 05 discount OB valid / premium OB rejected · 06 HTF target with room · 07–08 aggressive entry · 09–10 conservative entry · 11–12 ultra-conservative nested OBs
