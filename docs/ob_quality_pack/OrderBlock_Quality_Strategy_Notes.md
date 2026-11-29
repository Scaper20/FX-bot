# High-Quality Order Blocks: Notes + Detector Labels (Smart Risk masterclass)

Source: Smart Risk, [How to Trade Order Blocks Like a PRO (Even With ZERO Experience)](https://www.youtube.com/watch?v=1AzedMTVSJU), 17 min. Free video from the creator's own channel; I read the full transcript and captured 22 frames.

**Why it matters for your bot:** this fills the main gap in the Toni Iyke pack, which was how to tell a valid order block (POI) from a weak one. Treat these rules as the **order-block filter**, and use them with the Toni (MSS → inducement → POI), Inter Equity (liquidity block stop) and Romeo (CRT bias) notes.

> These are one educator's rules. They're logical and widely used in SMC, but no win-rate is given. Backtest before risking money. This is not financial advice.

---

## 1. Definition (what the detector should mark)
- **Order block (OB)** = the origin of a strong move that **breaks market structure**.
- **Bullish OB** = the **last down-close candle (or run of down-close candles)** right before a strong bullish move that breaks a prior high. *(img 01)*
- **Bearish OB** = the **last up-close candle (or run of up-close candles)** right before a strong bearish move that breaks a prior low. *(img 02)*
- Zone = the high-to-low range of that candle or candle run. The OB is drawn forward in time until price returns to it.

---

## 2. Order-block quality: 4 characteristics (score each)

| # | Check | Rule for the detector | Image |
|---|---|---|---|
| Q1 | **Imbalance / FVG** | The displacement leaving the OB must leave a **fair value gap** (candle 1 wick and candle 3 wick don't overlap). | 03 |
| Q2 | **Liquidity sweep by the OB candle** | The OB candle **takes out the previous candle's low** (bullish) or **high** (bearish) before the expansion. | 04 |
| Q3 | **Real break of structure** | The move from the OB must **close a full candle body beyond the prior major swing** (BOS/CHOCH). **A wick through the level = a liquidity sweep, not a BOS → the OB is invalid.** | 05 (valid), 08 (invalid) |
| Q4 | **Clear HTF liquidity target with room** | There's a liquidity target in the trade direction (equal highs/lows, a daily high/low, a previous session high/low) **far enough for a decent R:R**. If an opposing level or resistance sits just past the entry → **not tradable**. | 06 (tradable), 07 (not tradable) |

---

## 3. Market conditions: 2 filters (the context)

### C1: Higher-timeframe delivery *(img 09–12)*
- The move that creates the OB must **originate from a key HTF area**: a supply/demand zone, an HTF FVG, or a major liquidity level that price has **just swept**.
- **The trap:** in a downtrend, a deep retracement breaks a short-term high → a **fake CHOCH** → a "bullish OB". Buyers enter, the OB fails, and price continues to the HTF FVG below. **An OB without HTF context acts as inducement.** *(img 10 → 11)*
- **Timeframe pairs:**
  - **4H** supply/demand rejection → look for the OB on the **15m**. *(img 12)*
  - **1H** OB rejection → OB on the **5m/1m**.
  - **1H** major swing high/low swept → OB on the **5m**.
  - **15m** sweep of the **previous session's high/low** (e.g. the Asia low) → **5m/1m** OB, breaker, mitigation block or IFVG. *(img 15)*
- He prefers OBs on **15m or higher** as zones, and avoids trading 1m/2m OBs directly.

### C2: Liquidity around the OB *(img 13–14)*
- **Best:** price **sweeps the liquidity in front of the OB** first (e.g. equal lows above a bullish OB get taken, then price taps the OB). *(img 13)*
- **Avoid:** **unswept liquidity beyond the OB** (e.g. equal lows below a bullish OB). Price is likely to break through the OB to reach it. *(img 14)*
- A sweep alone is not a reversal signal. You still need context and confirmation.

---

## 4. The A+ order-block trading model (step by step)

**Step 1: find the HTF zone (15m or 30m)** *(img 16)*
- Bearish example: price sweeps buy-side liquidity (a swing high or equal highs) → a strong bearish reaction → **CHOCH/BOS** → mark the bearish OB tied to the sweep and the break.
- It must pass **Q1–Q4**. That OB is your area of interest.

**Step 2: entry model, version A: 15m → 1m with an IFVG** *(img 17–20)*
1. Price returns to the 15m OB → drop to the **1m**.
2. Wait for a strong bearish move that **violates a bullish FVG**, turning it into a **bearish inversion FVG (IFVG)**, which now acts as resistance. An **MSS at the same time** adds confluence.
3. Entry:
   - **Option 1:** market sell at the **open of the next candle** after the IFVG is confirmed, with the stop **above the most recent swing high**. *(img 18)*
   - **Option 2:** **sell limit at the lower edge of the IFVG**, waiting for the retrace. This gives a better price but may not fill. *(img 19)*
4. Take profit:
   - conservative: the nearest 1m sell-side liquidity;
   - bigger: significant 15m/30m sell-side liquidity;
   - or fixed: **2.5R–3R**. *(img 20)*

**Step 2: entry model, version B: 30m → 5m with an LTF OB** *(img 21–22)*
1. Price mitigates the 30m OB → drop to the **5m**.
2. Wait for an **MSS/CHOCH** against the prior LTF move.
3. Mark the **5m OB that caused the shift**: the last up-close candle(s) before the bearish displacement. It must pass the quality checks.
4. **Sell limit at the lower boundary of that LTF OB**, with the stop above it. Target the HTF liquidity level.

Bullish = mirror image of everything above.

---

## 5. Detector labels (suggested schema for your training data)
For each candidate OB, store:
```
ob_id, symbol, timeframe, direction (bull/bear)
ob_high, ob_low, ob_start_time, ob_end_time, n_candles
q1_fvg_present (bool), fvg_high, fvg_low
q2_candle_sweep (bool)  # OB candle took prev candle high/low
q3_bos_type (body_close | wick_only | none), broken_swing_price
q4_target_price, q4_rr_available, q4_opposing_level_before_target (bool)
c1_htf_origin (none | supply_demand | htf_fvg | htf_ob | liquidity_sweep), htf_tf
c1_fake_choch_risk (bool)       # formed inside an HTF counter-trend retracement
c2_front_liquidity_swept (bool) # liquidity before OB taken
c2_unswept_liquidity_beyond (bool)
mitigated (bool), mitigation_time
entry_model (ifvg_1m | ltf_ob_5m | none), entry, stop, tp, outcome_R
label: A+ | tradable | weak | invalid
```
Suggested rule: **A+** = Q1–Q4 all true + C1 present + front liquidity swept + nothing unswept beyond. **Invalid** = q3 = wick_only, or an opposing level blocks the target.

---

## 6. Algorithmic definitions (to code the detector)
- **Swing high/low:** an N-bar fractal (N = 2 or 3 per side), set per timeframe.
- **BOS (body):** `close > last_swing_high` (bull) or `close < last_swing_low` (bear). A wick-only break → tag it as a `sweep`.
- **Displacement leg:** a run of candles from the OB to the BOS candle, which must contain at least one FVG.
- **Bullish FVG** at candles (i-1, i, i+1): `low[i+1] > high[i-1]`. **Bearish FVG:** `high[i+1] < low[i-1]`.
- **IFVG:** a bullish FVG that a later candle **closes below** becomes a bearish IFVG (and vice versa).
- **OB candle(s):** walking back from the displacement start, take the consecutive opposite-colour candles. Zone = their max high and min low. Some traders use body-only; test both.
- **Q2 sweep:** `ob_low < low[prev]` (bull) or `ob_high > high[prev]` (bear).
- **Mitigation:** the first later bar trading back into the zone.
- **Equal highs/lows:** two or more swings within a tolerance (e.g. 0.1×ATR).
- **Session levels:** Asia, London and NY highs/lows (define the session times in New York time).

---

## 7. How this plugs into the other packs
- **Toni Iyke:** "POI = nearest OB/breaker to the inducement" → now filter that POI with Q1–Q4 and C1–C2.
- **Inter Equity:** "unswept liquidity beyond the zone = price will run it" is the same idea as C2 here. Their liquidity-block stop can replace the "stop above swing high".
- **Romeo CRT:** the HTF delivery (C1) can be the CRT high/low sweep or a key level. The 50% / opposite range end gives the Q4 target.

---

## Image index (visuals/)
| # | File | Shows |
|---|---|---|
| 01 | bullish_OB_last_down_candles_before_BOS | Bullish OB definition (origin of the trend) |
| 02 | bearish_OB_last_up_candles_before_BOS | Bearish OB definition |
| 03 | quality1_OB_leaves_FVG_imbalance | Q1: FVG left by the displacement |
| 04 | quality2_OB_candle_sweeps_previous_candle_low | Q2: the OB candles take out previous lows |
| 05 | quality3_move_from_OB_breaks_structure_body_close | Q3: body close beyond the swing high = valid |
| 06 | quality4_clear_HTF_liquidity_target_tradable | Q4: daily level far away = room to run |
| 07 | quality4_target_too_close_NOT_tradable | Q4 fails: daily level right above the entry |
| 08 | wick_above_high_is_sweep_not_BOS_OB_invalid | Wick-only break = sweep → OB invalid, price falls through |
| 09 | condition1_move_must_originate_from_HTF_area | C1: the reversal starts inside an HTF area of interest |
| 10 | trap_fake_CHOCH_OB_in_downtrend_retracement | Fake CHOCH in a downtrend creates a trap OB |
| 11 | trap_result_OB_fails_price_continues_to_HTF_FVG | The trap OB fails, price runs to the HTF FVG |
| 12 | 4H_supply_tap_then_15m_OB_sell_limit | 4H supply → 15m OB sell limit |
| 13 | condition2_equal_lows_swept_into_high_quality_OB | Equal lows swept, then the high-quality OB holds |
| 14 | unswept_equal_lows_beyond_OB_OB_fails | Unswept equal lows below → the OB breaks |
| 15 | 15m_session_low_sweep_then_zoom_to_1m_5m_entry_types | Asia low swept on 15m → 1m/5m entry types |
| 16 | strategy_step1_15m_buyside_sweep_CHOCH_high_quality_bearish_OB | Model step 1 |
| 17 | 15m_1m_model_MSS_creates_IFVG_resistance | 1m MSS creates the IFVG (resistance) |
| 18 | entry_option1_market_sell_after_IFVG_stop_above_swing_high | Entry option 1 |
| 19 | entry_option2_sell_limit_at_IFVG | Entry option 2 |
| 20 | take_profit_fixed_2.5R_or_3R | TP options |
| 21 | 30m_5m_model_MSS_after_OB_mitigation | 30m/5m model: MSS after mitigation |
| 22 | 30m_5m_sell_limit_at_LTF_OB_target_HTF_liquidity | Sell limit at the LTF OB, target HTF liquidity |
