# Spec v51: daily bias from higher highs / higher lows (Ore's trend definition)

Pre-registered 30 Nov 2026, before any result was looked at.

Ore (30 Nov 2026): "the daily bias is important, is market creating HIGHER HIGHS AND HIGHER LOWS OR LOWER
HIGHS AND LOWER LOW? Because that is how I determine a trend or if the market is just going sideways
within 2 price range." Prompted by GBP/USD: the site said D1 uptrend (the last external break was the
27 Jan 2026 MSS up and price has not closed below its protected low 1.30112), while daily swings since
4 Nov are lower highs and lower lows.

## Current rule (live)
D1 trend = direction of the last external structure break (BOS/MSS by a daily close). It only flips when
the protected low/high that launched the last break is closed through, so a long pullback stays "up".

## Ore's rule, as tested
Daily swing highs and lows = fractal swings, known only once the candles after them have closed.
- **Uptrend**: the last swing high is higher than the one before AND the last swing low is higher than the
  one before (HH + HL).
- **Downtrend**: lower high AND lower low (LH + LL).
- **Sideways**: anything else -> no direction, no trade.
Two versions:
- **Swings only (S)**: only confirmed swings count.
- **Swings + closes (SC)**: a daily close above the last swing high already counts as a higher high, and a
  close below the last swing low as a lower low (no need to wait for the next swing to confirm). Breaking
  the last swing the other way therefore cancels the trend (sideways) until the swings line up again.
Two swing sizes: 5-candle (2 each side, the size used everywhere else) and 7-candle (3 each side, bigger
swings). Grid: S/SC x 5/7 = 4 definitions. Primary (named in advance): **SC, 5-candle**.

## Test
The D1 part of every smart-money strategy's bias is replaced by the new trend; everything else stays live:
order block (H1, D1 + H4 trend, H4 ranging filter), IRL/ERL (H1, H4 IRL/ERL + D1), Toni (H1, liquidity
target, D1), Lingard (H4, 5R, D1, London/NY, D1 ranging filter), Ore's model (M15, H4 POI, D1, D1 fitted
ranging filter). CRT does not use this trend and is not part of the test.
Sets: main GBP/USD + gold, fresh EUR/USD + silver (Dukascopy M1, Nov 2021 - Nov 2026); other = USD/CHF,
GBP/AUD, AUD/JPY, EUR/NZD, EUR/CAD (Twelve Data M5, mid-2022 - Nov 2026). After spread.

## Decision rule
- Per strategy: the new trend **passes** if its average R after spread is at least the current rule's on
  all three sets (sets where either rule has no trades are skipped, at least two sets must count).
- Site-wide: the primary definition (SC, 5-candle) replaces the current D1 trend if it passes for at least
  3 of the 5 strategies and the total R over all strategies and sets is not lower. If only another
  definition does that, it is reported as a candidate (picked after seeing four; weaker evidence).
- Also reported: how often each definition agrees with the current rule and how often it says sideways,
  and what each says for every live pair today.

## Result (run 30 Nov 2026; `backtest/reports/d1_hhll_v51.md`, `backtest/d1_hhll_v51.py`, trend `engine/hhll.py`)
Current-rule baselines reproduce earlier tests (IRL/ERL GBP/USD 18 trades +0.72R; Ore's model 15 +0.02R).
**Primary SC5 fails: 0 of 5 strategies, total -47.7R vs current +14.1R.** SC7 passes for order block and
Toni (2 of 5, total +24.6R), S5 for order block only (-59.8R), S7 none (+28.9R) -> no definition meets the
site-wide rule. The two prop-plan strategies get worse with every definition: Ore's model main +0.66R ->
-0.14 to +0.59R, fresh +0.60R -> +0.09 to +0.94R (S7 better on fresh, worse on main and other); IRL/ERL
fresh +0.10R -> -0.30 to -0.46R. The HH/HL trend agrees with the current D1 trend 42-46% of the time and
says sideways 36-38% of the time. Today (30 Nov 02:06) SC5 reads GBP/USD down, gold sideways, EUR/USD
down, USD/CHF up, GBP/AUD up, AUD/JPY down, EUR/NZD sideways, EUR/CAD down.
Live D1 trend unchanged.
