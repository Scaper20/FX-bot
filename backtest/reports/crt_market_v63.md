# Spec v63: CRT market entry on the trigger close, with stop positions

Every CRT card of the live-scanner replay (spec v61, 2022-2026, 8 pairs). Market = enter at the close of the trigger candle (E1), all out at the target (the live T3 target), live rules (session, direction, FVG, spread cap with that stop, weekly, monthly, pair, 1:3). Live = the option the live rules placed. After spread. Cells: trades · avg R · total R. Pass = the v60 rule.

| Entry and stop | Main | Fresh | Other | Before 2024 | From 2024 | All | Pass |
|---|---|---|---|---|---|---|---|
| **live (limit or market, ranked)** | 138 · +0.51 · +70.3 | 66 · +0.44 · +29.3 | 204 · +0.44 · +89.3 | 124 · +0.55 · +68.3 | 284 · +0.42 · +120.5 | 408 · +0.46 · +188.8 | |
| market, S1 (sweep extreme, no buffer) | 123 · +0.03 · +3.8 | 58 · -0.15 · -8.9 | 199 · -0.10 · -20.2 | 129 · +0.10 · +13.0 | 251 · -0.15 · -38.3 | 380 · -0.07 · -25.4 | no |
| market, S1p (sweep + 2 spreads (live)) | 116 · +0.00 · +0.2 | 53 · -0.12 · -6.1 | 161 · -0.06 · -10.0 | 112 · +0.13 · +14.7 | 218 · -0.14 · -30.6 | 330 · -0.05 · -16.0 | no |
| market, S1a (sweep + 0.1 ATR (live)) | 123 · +0.02 · +2.8 | 58 · -0.17 · -10.1 | 199 · -0.08 · -16.3 | 129 · +0.08 · +10.2 | 251 · -0.13 · -33.7 | 380 · -0.06 · -23.6 | no |
| market, SW (sweep + 0.5 ATR (wider)) | 109 · -0.03 · -3.0 | 48 · -0.10 · -4.9 | 170 · -0.07 · -11.6 | 110 · +0.13 · +14.5 | 217 · -0.16 · -33.9 | 327 · -0.06 · -19.5 | no |

## Same cards: market entry vs the live choice, on the trades the live rules filled

| Stop | Trades | Live avg R | Market avg R | Live total | Market total |
|---|---|---|---|---|---|
| S1 | 209 | +0.66 | -0.33 | +138.0 | -67.9 |
| S1p | 209 | +0.66 | -0.25 | +138.0 | -51.3 |
| S1a | 209 | +0.66 | -0.31 | +138.0 | -64.4 |
| SW | 209 | +0.66 | -0.27 | +138.0 | -56.8 |

Passes: none.
