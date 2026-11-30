# Spec v60: CRT rule changes on the live-scanner replay

Live option choice (ranked by the card history), Jun 2022 - Nov 2026, 8 pairs, after spread. Sets: main GBP/USD + gold, fresh EUR/USD, other five pairs. Changes act as filters on the trades the live rules took (the next-best option is not substituted). Cells: trades · avg R · total R.

| Change | Main | Fresh | Other | Before 2024 | From 2024 | All | t | Pass |
|---|---|---|---|---|---|---|---|---|
| **live** | 344 · +0.15 · +51.5 | 180 · +0.18 · +31.8 | 761 · -0.02 · -16.0 | 409 · +0.03 · +14.0 | 876 · +0.06 · +53.3 | 1285 · +0.05 · +67.3 | | |
| show each order once (drop duplicate k1/k2 orders) | 340 · +0.15 · +50.1 | 177 · +0.18 · +31.0 | 744 · -0.01 · -5.7 | 399 · +0.05 · +18.8 | 862 · +0.07 · +56.6 | 1261 · +0.06 · +75.4 | +0.1 | no |
| skip options with spread > 30% of the risk (post-hoc) | 338 · +0.17 · +57.5 | 174 · +0.22 · +37.8 | 617 · +0.07 · +40.9 | 381 · +0.11 · +42.0 | 748 · +0.13 · +94.3 | 1129 · +0.12 · +136.2 | +0.7 | **YES** |
| skip options with spread > 20% of the risk (post-hoc) | 323 · +0.18 · +57.4 | 155 · +0.32 · +49.4 | 380 · +0.04 · +13.5 | 293 · +0.15 · +42.7 | 565 · +0.14 · +77.7 | 858 · +0.14 · +120.4 | +0.8 | **YES** |
| 1-candle ranges only (k1) (post-hoc) | 317 · +0.16 · +51.5 | 171 · +0.17 · +29.0 | 707 · +0.01 · +4.1 | 376 · +0.01 · +2.1 | 819 · +0.10 · +82.5 | 1195 · +0.07 · +84.5 | +0.2 | no |
| M1 management only (no half-off + breakeven) | 234 · +0.17 · +40.6 | 177 · +0.17 · +29.3 | 516 · +0.07 · +35.0 | 290 · +0.08 · +24.6 | 637 · +0.13 · +80.2 | 927 · +0.11 · +104.9 | +0.5 | no |
| M5 entries only | 265 · +0.16 · +43.0 | 112 · +0.06 · +6.6 | 595 · +0.01 · +7.3 | 310 · -0.07 · -21.5 | 662 · +0.12 · +78.4 | 972 · +0.06 · +56.9 | +0.1 | no |
| M15 entries only | 79 · +0.11 · +8.5 | 68 · +0.37 · +25.2 | 165 · -0.13 · -22.3 | 99 · +0.36 · +35.5 | 213 · -0.11 · -24.0 | 312 · +0.04 · +11.4 | -0.1 | no |
| S2 stop only | 63 · +0.85 · +53.4 | 63 · +0.43 · +27.3 | 18 · +0.42 · +7.5 | 42 · +0.79 · +33.0 | 102 · +0.54 · +55.2 | 144 · +0.61 · +88.1 | +1.5 | no |
| no S1a stop | 112 · +0.57 · +63.6 | 83 · +0.42 · +34.5 | 311 · +0.01 · +1.8 | 151 · +0.33 · +50.3 | 355 · +0.14 · +49.5 | 506 · +0.20 · +99.8 | +1.0 | no |
| no E1 (market) entry | 339 · +0.16 · +54.9 | 175 · +0.16 · +28.3 | 750 · -0.01 · -8.1 | 404 · +0.05 · +19.0 | 860 · +0.07 · +56.2 | 1264 · +0.06 · +75.1 | +0.1 | no |

By spread share of the risk (all trades):

| Spread / risk | Trades · avg R · total |
|---|---|
| (0.0, 0.05] | 106 · -0.09 · -9.3 |
| (0.05, 0.1] | 258 · +0.27 · +69.1 |
| (0.1, 0.15] | 301 · +0.14 · +43.5 |
| (0.15, 0.2] | 193 · +0.09 · +17.1 |
| (0.2, 0.3] | 271 · +0.06 · +15.8 |
| (0.3, 10.0] | 156 · -0.44 · -68.9 |

**Passes:** skip options with spread > 30% of the risk (post-hoc), skip options with spread > 20% of the risk (post-hoc)
