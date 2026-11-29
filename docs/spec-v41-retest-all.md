# Spec v41: retest of every strategy with the final settings (pre-registered 29 Nov 2026)

## Why
Ore, 29 Nov 2026: "by the time everything is pushed and everything is done, I now want a retest of all the
strategies to see how the performance of all the updated strategies are."

## Settings tested (engine v2.5, exactly as live)
- Order block: H1 MSS, D1 + H4 trend, **Smart Risk block with FVG + sweep checks**, 3R.
- IRL/ERL: H1 MSS, H4 IRL/ERL draw + D1 trend, Ore's block, 3R.
- Toni: H1 MSS or multiple BOS, inducement, closest breaker / Ore's block, liquidity target, D1 trend.
- Lingard: H4 first BOS after MSS, **Smart Risk block**, 5R, D1 trend, London/NY.
- Ore's model: D1 trend, first tap of a fresh H4 order block / FVG, M15 MSS -> BOS, breaker (**body close through it
  by order time**) else Ore's block, 3R.
- CRT: body-close CRT, Ore's rules (London/NY, not late Friday, with the D1 direction or HTF-backed), 1:3 after
  spread; order-block entries use the **Smart Risk block with checks**.

## Part A: backtest, Nov 2021 - Nov 2026 (`backtest/retest_v41.py`)
GBP/USD + gold (main) and EUR/USD + silver (fresh), Dukascopy 1-minute, Ore's spreads, stop-first, 1-minute scoring.
Same scripts as specs v22/v23/v26 and `backtest/run.py`, with no `OB_STYLE` override (each strategy's live block).
Per strategy and set: trades, win rate, average R after spread, total R, years positive, worst drawdown (R), and the
average by year. CRT: every option that matches Ore's rules, pooled, and the order-block entries (E4/E5) alone.

## Part B: the live scanner replayed, 1 Jan 2025 - 18 Nov 2026 (`backtest/replay_live`)
All 8 live pairs (GBP/USD, gold, EUR/USD, USD/CHF, GBP/AUD, AUD/JPY, EUR/NZD, EUR/CAD), all six strategies, every 15
minutes on only the candles the live feed would have had, scored with the live tracker; CRT scores the option the
card ranks first. Per strategy: setups shown, orders, trades, win rate, average R, total R, by year and by pair.

## What this is (and is not)
A report, not a decision rule: nothing changes live because of it. The settings were chosen on these same years
(specs v22-v40), so Part A flatters them; Part B's 2025-2026 overlaps the data used to choose too. The first
honest out-of-sample numbers will come from the live record (Performance page) from 29 Nov 2026 on.

## Results
(appended after the run)
