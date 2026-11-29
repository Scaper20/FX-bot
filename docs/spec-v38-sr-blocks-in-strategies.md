# Spec v38: Smart Risk order blocks inside every strategy (pre-registered 29 Nov 2026)

## Why
Ore, 29 Nov 2026: the Smart Risk notes are "for how to draw and detect order blocks, not that you want to trade
only order blocks alone ... use it to test all the strategies that include order block formations".

## What changes (only the order block; every other rule of each strategy stays as live)
- **ore** (live now): Ore's 2/3-candle block (engulfing, or candle + pin bar + engulfing), box from the first candle.
- **sr**: Smart Risk block: the last opposite-close candle, or run of them, at or up to 3 candles before the move's
  origin; zone = the run's high to low; entry at the near edge (buy: the run's high; sell: its low).
- **srq**: sr + Smart Risk Q1 (an FVG in the move away, complete by the break) and Q2 (the run took the previous
  candle's high/low).
- Switch: `engine.smc_structure.OB_STYLE` (env `OB_STYLE`), default `ore`; one function `zone_block` used by every
  strategy and by the H4 zones of Ore's model. CRT's order-block entries (E4 open/edge, E5 middle) switch too.

## Strategies and the row that is compared (the live settings)
| Strategy | Where the block is used | Row |
|---|---|---|
| Order block | block at the H1 MSS origin | H1, 3R, D1 + H4 trend (spec v22 script) |
| IRL/ERL | same block | H1, 3R, H4 IRL/ERL + D1 trend (spec v23 script) |
| Toni | block at the origin as a POI choice | H1, liquidity target, D1 trend (v22) |
| Lingard | block beyond the first-pullback liquidity | H4, 5R, D1 trend, London/NY (v22) |
| Ore's model | H4 zones + M15 block / breaker | M15, 3R, D1 trend (spec v26 script) |
| CRT | E4/E5 order-block entries | design + check + final periods, options with E4/E5 that match Ore's rules (session, direction) |

Data: GBP/USD + gold (main), EUR/USD + silver (fresh), Nov 2021 - Nov 2026, Ore's spreads, 1-minute scoring.

## Rule (per strategy)
The live block for a strategy switches to sr or srq only if that style's average R after spread is higher than ore's
on **both** sets **and** its total R is not lower on the main set. If both sr and srq qualify, the one with the higher
main-set average. Otherwise the strategy keeps ore. Ore decides on any change before it goes live.

## Results
(appended after the run)
Run 29 Nov 2026: `python -m backtest.sr_blocks_v38 STYLE PAIR` for 3 styles x 4 markets (silver needed
`backtest/run.py` to know the paid-plan pairs; the ore-silver CRT step was rerun after that fix), then no args
(`backtest/out/ob38_summary.csv`). Average R after spread (trades):

| Strategy | ore main | ore fresh | sr main | sr fresh | srq main | srq fresh | Rule |
|---|---|---|---|---|---|---|---|
| Order block | -0.59 (28) | -0.31 (29) | -0.05 (98) | -0.07 (97) | **+0.04 (72)** | **-0.10 (74)** | srq |
| IRL/ERL | **+0.46 (24)** | **+0.10 (32)** | +0.14 (77) | -0.06 (100) | +0.09 (54) | -0.08 (66) | keep ore |
| Toni | **-0.06 (303)** | -0.17 (333) | -0.10 (301) | -0.18 (333) | -0.08 (297) | -0.17 (329) | keep ore |
| Lingard | -0.39 (17) | +0.38 (33) | **+0.22 (24)** | **+0.54 (33)** | +0.01 (16) | +0.44 (19) | sr |
| Ore's model | +0.32 (34) | **+0.50 (30)** | +0.45 (53) | +0.02 (46) | +0.42 (38) | +0.08 (30) | keep ore |
| CRT (E4/E5, pooled options) | -0.10 (16,126) | -0.29 (15,157) | -0.03 | -0.18 | **-0.00 (13,410)** | **-0.16 (12,343)** | srq |

Totals on main (R): order block -16.6 / -5.3 / +2.8; Lingard -6.6 / +5.2 / +0.1; Ore's model +10.9 / +23.9 / +15.9;
IRL/ERL +11.0 / +10.7 / +4.6.

**Verdict by the rule.** Order block -> srq, Lingard -> sr, CRT E4/E5 -> srq; IRL/ERL, Toni and Ore's model keep
ore. Ore decides before anything changes live; `OB_STYLE` stays `ore`.

**Read with care (not part of the rule).**
- Order block with srq is still negative on the fresh set (-0.10) and only just positive on main (+0.04); the
  Smart Risk block makes it lose less (and trade about 2.5x as often), not win.
- Lingard: 24 and 33 trades; by year on main sr is +/- (2022 -0.08, 2023 +0.96, 2024 one trade, 2025 0.00,
  2026 +0.25). Fresh is carried by 2025 (+2.35 on 11 trades). Too few trades to trust.
- CRT is pooled over every E4/E5 option row that matches Ore's rules, not one live option; every style is negative.
- Ore's model with sr is better on main (+23.9R vs +10.9R) but collapses on fresh (+0.02 vs +0.50), so it fails.
- The OB_STYLE switch is global today; switching only some strategies needs a per-strategy setting.

