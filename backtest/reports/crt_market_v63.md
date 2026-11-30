# Spec v63: CRT market entry on the trigger close, with stop positions

Every CRT card of the live-scanner replay (spec v61, 2025-2026, 8 pairs). Market = enter at the close of the trigger candle (E1), all out at the target (the live T3 target), live rules (session, direction, FVG, spread cap with that stop, weekly, monthly, pair, 1:3). Live = the option the live rules placed. After spread. Cells: trades · avg R · total R. Pass = the v60 rule.

| Entry and stop | Main | Fresh | Other | Before 2024 | From 2024 | All | Pass |
|---|---|---|---|---|---|---|---|
| **live (limit or market, ranked)** | 76 · +1.11 · +84.7 | 26 · -0.25 · -6.5 | 81 · +0.18 · +14.6 | 0 | 183 · +0.51 · +92.7 | 183 · +0.51 · +92.7 | |
| market, S1 (sweep extreme, no buffer) | 57 · +0.15 · +8.8 | 25 · -0.42 · -10.6 | 80 · -0.08 · -6.3 | 0 | 162 · -0.05 · -8.1 | 162 · -0.05 · -8.1 | no |
| market, S1p (sweep + 2 spreads (live)) | 53 · +0.07 · +3.6 | 22 · -0.31 · -6.8 | 64 · -0.11 · -6.8 | 0 | 139 · -0.07 · -10.0 | 139 · -0.07 · -10.0 | no |
| market, S1a (sweep + 0.1 ATR (live)) | 57 · +0.13 · +7.7 | 25 · -0.43 · -10.7 | 80 · -0.05 · -4.0 | 0 | 162 · -0.04 · -7.0 | 162 · -0.04 · -7.0 | no |
| market, SW (sweep + 0.5 ATR (wider)) | 50 · +0.02 · +1.0 | 20 · -0.22 · -4.3 | 69 · -0.10 · -7.0 | 0 | 139 · -0.07 · -10.3 | 139 · -0.07 · -10.3 | no |

## Same cards: market entry vs the live choice, on the trades the live rules filled

| Stop | Trades | Live avg R | Market avg R | Live total | Market total |
|---|---|---|---|---|---|
| S1 | 89 | +0.80 | -0.27 | +70.8 | -24.4 |
| S1p | 89 | +0.80 | -0.20 | +70.8 | -18.1 |
| S1a | 89 | +0.80 | -0.25 | +70.8 | -21.9 |
| SW | 89 | +0.80 | -0.21 | +70.8 | -19.0 |

Passes: none.
