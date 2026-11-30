# Spec v48: cancel a smart-money limit order when price reaches the target first

Pre-registered 30 Nov 2026, before any result was looked at.

## Why
Ore asked to check every current setup for bugs like the gold tracker one. A live-candle audit
(8 pairs, 16-30 Nov 2026, hourly, live functions) found the tracking lines clean, but 12 of 30
smart-money setup cards (Toni, order block) kept saying "limit order still valid" after price
had already run to the target without filling the order. The backtests treat these orders the
same way (a limit order stays valid until it fills or its window ends), so live matches the
tested rule. CRT already cancels an unfilled order once price reaches 50% (spec v13: late fills
there lost -0.43R each).

## Rule tested
For every smart-money strategy (order block, IRL/ERL, Toni, Lingard, Ore's model): an unfilled
limit order is cancelled as soon as price reaches its target before the fill. Trades that filled
only after their target had been reached are removed; nothing else changes.

## Data (no new runs of the strategies)
- Backtest main: GBP/USD + gold, Nov 2021 - Nov 2026 (`backtest/out/ob38_ore_*_v22.csv` for order
  block, Toni, Lingard; `pb44_live_*.csv` for Ore's model, fill = first touch of the entry after the
  decision). IRL/ERL backtest files carry no prices, so IRL/ERL uses the replay only.
- Backtest fresh: EUR/USD + silver, same files.
- Live-scanner replay 2025 - 18 Nov 2026, 8 pairs (`rd45_replay_ore_blocks.csv` for order block and
  Lingard with Ore's block, `rt41_replay_all.csv` for Toni, IRL/ERL, Ore's model).
- Price path: M1 (Dukascopy) where available, else the Twelve Data M5 history.

## Decision rule (per strategy)
Adopt the cancel for a strategy if removing the trades does not lower the average R on any set
where it removes at least one trade, and the removed trades' pooled total R is below 0. Otherwise
keep the live rule unchanged.

Either way the setup card will say plainly when price has already reached the target before the
order filled (display only), so a stale-looking card is never shown without a warning.

## Results (run 30 Nov 2026, `python -m backtest.tgt_first_v48`, trades in `backtest/out/v48_trades.csv`)

| Strategy | Set | Trades | Avg R | Filled after target reached | Their total R | Avg R with the cancel |
|---|---|---|---|---|---|---|
| Order block | main | 28 | -0.59 | 3 | +0.8 | -0.70 |
| Order block | fresh | 29 | -0.31 | 6 | -6.0 | -0.13 |
| Order block | replay | 39 | -0.40 | 8 | 0.0 | -0.50 |
| IRL/ERL | replay | 51 | +0.34 | 5 | +7.0 | +0.22 |
| Toni (live H1, liquidity target) | main | 303 | -0.06 | 193 | -6.6 | -0.10 |
| Toni | fresh | 333 | -0.17 | 181 | -38.6 | -0.12 |
| Toni | replay | 445 | -0.11 | 244 | -41.2 | -0.05 |
| Lingard | main | 146 | -0.12 | 56 | -1.1 | -0.18 |
| Lingard | fresh | 196 | +0.11 | 76 | +22.5 | -0.00 |
| Lingard | replay | 34 | +0.13 | 7 | -7.0 | +0.43 |
| Ore's model | main | 34 | +0.32 | 19 | +10.3 | +0.05 |
| Ore's model | fresh | 30 | +0.50 | 8 | +3.0 | +0.54 |
| Ore's model | replay | 53 | +0.06 | 19 | +1.0 | +0.06 |

**Verdict: no strategy passes; the live rule stays** (a limit order stays valid until it fills or its
window ends, as in every backtest). Toni comes closest (better on fresh and replay, worse on main).
For Ore's model the late fills are among its best trades (+10.3R on the main set).

Disclosure: the first run mixed in Toni's M15 and 5R variants (2,624 / 2,750 trades), which passed;
the spec is about the live rule, so it was rerun on the live Toni variant only, which fails. Both are
reported here.

## Changes made (display only, engine v2.8)
- `engine.setups.track_order`: a pending order whose cancel level was reached (CRT: the 50%) is
  reported as cancelled at once, instead of "waiting for fill" until its window ended. Same outcome as
  `simulate()` (such an order can never fill under the rules); the label of an unfilled order whose
  window ended after the 50% was reached is now "cancelled" rather than "expired" in the live record.
- A pending smart-money order whose target was already reached carries `target_seen`: the card shows
  "waiting for fill · target already reached once", and the actionable note says so.
