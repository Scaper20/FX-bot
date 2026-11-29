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

### Part A: backtest Nov 2021 - Nov 2026 (`python -m backtest.retest_v41`, `backtest/out/rt41_summary.csv`)
Average R after spread (trades), main = GBP/USD + gold, fresh = EUR/USD + silver; identical to the spec v38/v40 rows,
so the live code is the code that was tested.

| Strategy | Main | Fresh | Years + (main / fresh) | Worst drawdown R (main / fresh) |
|---|---|---|---|---|
| Ore's model | +0.32 (34) | +0.50 (30) | 4/6 / 4/6 | 8 / 4 |
| IRL/ERL | +0.46 (24) | +0.10 (32) | 3/6 / 3/5 | 7 / 7 |
| Lingard (Smart Risk) | +0.22 (24) | +0.54 (33) | 2/5 / 2/6 | 8 / 6 |
| Order block (Smart Risk + checks) | +0.04 (72) | -0.10 (74) | 3/6 / 2/6 | 10 / 14 |
| Toni | -0.06 (303) | -0.17 (333) | 2/6 / 1/6 | 38 / 70 |
| CRT, all options, Ore's rules | -0.11 | -0.23 | 2/6 / 1/6 | - |
| CRT, order-block entries | +0.01 | -0.18 | 2/6 / 1/6 | - |

### Part B: live scanner replayed, 1 Jan 2025 - 18 Nov 2026, all 8 live pairs (`backtest/out/rt41_replay_all.csv`)
5,564 setups shown; 2,341 trades filled. CRT scores the option the card ranks first.

| Strategy | Setups | Trades | Win rate | Avg R | Total R | Worst drawdown R | 2025 / 2026 avg R |
|---|---|---|---|---|---|---|---|
| IRL/ERL | 162 | 51 | 35% | +0.34 | +17.3 | 7.0 | +0.47 / +0.19 |
| Lingard | 94 | 40 | 25% | +0.06 | +2.3 | 15.7 | +0.07 / +0.05 |
| Ore's model | 119 | 53 | 26% | +0.06 | +3.0 | 8.0 | +0.09 / 0.00 |
| CRT | 3,977 | 1,660 | 23% | -0.11 | -179.0 | 280.6 | -0.09 / -0.13 |
| Toni | 973 | 445 | 29% | -0.11 | -50.9 | 64.1 | -0.07 / -0.17 |
| Order block | 239 | 91 | 15% | -0.54 | -49.2 | 49.2 | -0.52 / -0.58 |

All strategies together: 8 of 23 months positive.

### Cross-check of the v2.4 order-block switch on the six pairs it was not chosen on
Live-scanner replays, Jun 2022 - Nov 2026, EUR/USD, USD/CHF, GBP/AUD, AUD/JPY, EUR/CAD, EUR/NZD (engine v2.3 with
Ore's block vs v2.4): order-block strategy +0.04R over 82 -> **-0.41R over 149**; Lingard +0.35R over 57 -> **+0.12R
over 65**. CRT order-block entries (2021-24 option history, all 8 pairs): better on 6 of 8 pairs (worse on gold and
AUD/JPY). The Smart Risk switch for the order-block strategy and Lingard did not hold up outside the four markets it
was chosen on; Ore decides whether to revert them.
