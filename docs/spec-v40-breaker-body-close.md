# Spec v40: breaker blocks with a body close (pre-registered 29 Nov 2026)

## Why
Ore, 29 Nov 2026: "You can also test breaker blocks with body close."

## Where breakers are used
- **Ore's model (M15):** the breaker is Ore's opposite block at the swing the MSS broke. M15 structure uses wick
  breaks ("a break is a break", kept by Ore's "ignore for now" on 29 Nov), so today a breaker exists even if price
  only wicked through it. **This is what the test changes.**
- **Toni:** breakers are the candles of swing levels the leg **closed** beyond; already a body close. Not run.
- **H4 breakers** in Ore's model are ignored (Ore's rule) and already need a close through the block. Not run.

## Rules compared (everything else as live, Ore's block for ore_poi)
- **live (wick):** the breaker counts once the MSS wick-breaks its swing.
- **mss:** the breaker counts only if a candle **closed** through the whole block (sell: below its low; buy: above
  its high) between the block's last candle and the MSS candle.
- **decision:** the same, but the close may come up to the BOS candle (when the order is placed).
- Without a valid breaker the setup falls back to the order block at the top (the live rule).
Switch: env `ORE_BB_CLOSE` (default off). Baseline = spec v38's "ore" v26 runs (live code).
Data: GBP/USD + gold (main), EUR/USD + silver (fresh), Nov 2021 - Nov 2026, Ore's spreads, 1-minute scoring, D1 trend,
3R, as spec v26.

## Rule
A body-close rule replaces the live one only if its average R after spread is higher on **both** sets **and** its
total R on the main set is not lower. If both qualify, the one with the higher main average. Ore decides before it
goes live.

## Warning, stated before the run
The breaker trades are few (live: 12 on main, 11 on fresh). Differences will be within luck.

## Results
(appended after the run)
Run 29 Nov 2026: `python -m backtest.bb_close_v40 MODE PAIR` x 8, then no args (`backtest/out/bb40_summary.csv`).
Filled trades, average R after spread (total); breaker trades in brackets:

| Rule | Main (GBP/USD + gold) | Fresh (EUR/USD + silver) |
|---|---|---|
| live (wick) | +0.32 over 34 (+10.9R); breakers +0.88 over 12 | +0.50 over 30 (+14.9R); breakers +0.62 over 11 |
| close by the MSS | +0.17 over 32 (+5.3R); breakers +0.66 over 9 | +0.41 over 29 (+11.9R); breakers +0.53 over 9 |
| close by the BOS (order time) | identical to live | identical to live |

**Verdict: keep the live breaker rule.** By the time the order is placed, every breaker the live model used had
already been closed through by a candle body, so the "decision" rule changes nothing. Requiring the close by the
MSS candle drops 3 + 2 breakers that worked (they fall back to the order block or no trade) and lowers both sets.
