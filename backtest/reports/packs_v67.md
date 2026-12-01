# Spec v67: four new packs

Spec: `docs/spec-v67-four-packs.md` (written before the run). After spread. Cells: trades · avg R · total R · win rate. Main = GBP/USD + gold, fresh = EUR/USD + silver, other = USD/CHF, GBP/AUD, AUD/JPY, EUR/NZD, EUR/CAD. Halves = all sets pooled, before 2024 / from 2024. z = target reached vs chance, pooled. Works = positive on every set, 30+ main trades, both halves positive, z >= 2 (spec v57 rule).

## Part A: TTrades CISD

**A0.** The live CRT trigger is TTrades' CISD (a close through the open of the first candle of the run that made the extreme). Differences: the live rule lets the extreme candle itself be the CISD candle, and looks back up to 10 candles for the run when a down candle made the high.

Re-score check: the simulator reproduces the live result on 408 of 408 CRT trades.

| CRT version | Main | Fresh | Other | Before 2024 | From 2024 | All | v60 rule |
|---|---|---|---|---|---|---|---|
| live (all 408 placed trades) | 138 · +0.51 · +70.3 · 30% | 66 · +0.44 · +29.3 · 27% | 204 · +0.44 · +89.3 · 30% | 124 · +0.55 · +68.3 · 31% | 284 · +0.42 · +120.5 · 29% | 408 · +0.46 · +188.8 · 30% |  |
| A1 strict CISD: skip trades whose CISD candle is the high itself | 134 · +0.53 · +71.5 · 31% | 64 · +0.49 · +31.3 · 28% | 195 · +0.45 · +86.8 · 30% | 121 · +0.59 · +71.3 · 31% | 272 · +0.43 · +118.2 · 29% | 393 · +0.48 · +189.5 · 30% | no |
| A2 target at the -2 projection | 131 · +0.21 · +27.7 · 31% | 65 · +0.38 · +24.4 · 32% | 197 · +0.09 · +18.1 · 35% | 122 · +0.20 · +24.8 · 34% | 271 · +0.17 · +45.5 · 32% | 393 · +0.18 · +70.3 · 33% | no |
| A2 target at the -2.5 projection | 132 · +0.33 · +43.9 · 31% | 65 · +0.44 · +28.5 · 32% | 198 · +0.11 · +22.6 · 32% | 122 · +0.26 · +32.0 · 34% | 273 · +0.23 · +63.0 · 31% | 395 · +0.24 · +95.0 · 32% | no |

CISD trades whose CISD candle was the high itself: 15 of 406 (15 · -0.05 · -0.7 · 20%).

## Part A3: TTrades CISD entry model (standalone)

| Version | Main | Fresh | Other | Halves | z | Worst run | Works |
|---|---|---|---|---|---|---|---|
| **A3 primary**: M15, D1 trend, limit at the CISD level, -2 target | 9849 · -0.08 · -833.0 · 26% | 7503 · -0.09 · -662.2 · 28% | 19479 · -0.13 · -2522.1 · 28% | -0.10 / -0.12 | -5.0 | 56 | no |
| A3 context: HTF zone tapped (no trend) | 4882 · -0.12 · -568.8 · 26% | 3751 · -0.08 · -306.7 · 28% | 8983 · -0.10 · -933.0 · 28% | -0.12 / -0.09 | -3.3 | 48 | no |
| A3 context: D1 trend + HTF zone | 2419 · -0.17 · -408.2 · 25% | 1878 · -0.06 · -108.0 · 29% | 4520 · -0.10 · -467.5 · 28% | -0.12 / -0.11 | -2.8 | 39 | no |
| A3 no context | 20595 · -0.08 · -1688.0 · 26% | 15619 · -0.11 · -1685.8 · 27% | 39921 · -0.12 · -4826.8 · 28% | -0.10 / -0.11 | -6.5 | 52 | no |
| A3 market at the CISD close (E1) | 7197 · -0.06 · -410.4 · 31% | 4115 · -0.05 · -221.9 · 32% | 9233 · -0.16 · -1460.5 · 29% | -0.09 / -0.11 | -6.7 | 40 | no |
| A3 M5 | 24864 · -0.11 · -2808.4 · 26% | 15643 · -0.13 · -2054.7 · 27% | 36370 · -0.17 · -6243.8 · 27% | -0.12 / -0.16 | -4.9 | 69 | no |
| A3 H1 | 2497 · -0.06 · -150.6 · 27% | 2358 · -0.05 · -108.5 · 28% | 6404 · -0.09 · -598.5 · 28% | -0.05 / -0.09 | -7.1 | 40 | no |
| A3 -2.5 target | 10561 · -0.10 · -1045.9 · 24% | 9448 · -0.09 · -815.4 · 26% | 24482 · -0.15 · -3645.3 · 26% | -0.11 / -0.14 | -8.8 | 64 | no |
| A3 primary with 1:3 minimum | 3902 · -0.10 · -385.4 · 22% | 2358 · -0.03 · -59.4 · 24% | 5473 · -0.17 · -936.1 · 22% | -0.10 / -0.13 | -3.7 | 47 | no |

## Part B: TTrades A+ checklist

| Version | Main | Fresh | Other | Halves | z | Worst run | Works |
|---|---|---|---|---|---|---|---|
| **B primary**: M15, D1 bias, FVG in the OTE | 117 · +0.07 · +8.1 · 23% | 78 · +0.00 · +0.1 · 21% | 168 · -0.28 · -47.1 · 20% | -0.04 / -0.16 | -1.4 | 19 | no |
| B any PD array (FVG, else OB, else OTE 0.705) | 401 · -0.31 · -123.7 · 15% | 259 · -0.07 · -17.1 · 22% | 600 · -0.20 · -122.4 · 20% | -0.00 / -0.37 | -3.5 | 40 | no |
| B 2+ arrays overlapping | 164 · -0.13 · -21.1 · 18% | 120 · -0.10 · -12.1 · 21% | 239 · -0.27 · -65.3 · 20% | +0.01 / -0.33 | -2.7 | 27 | no |
| B M5 | 272 · -0.21 · -57.1 · 17% | 147 · -0.23 · -33.7 · 16% | 204 · -0.26 · -52.1 · 19% | -0.12 / -0.30 | -1.8 | 35 | no |
| B H1 | 54 · +0.76 · +41.3 · 39% | 37 · -0.12 · -4.5 · 22% | 58 · +0.37 · +21.7 · 33% | +0.71 / +0.17 | +1.8 | 20 | no |
| B no daily bias | 256 · +0.25 · +63.8 · 27% | 156 · -0.00 · -0.4 · 22% | 318 · -0.28 · -87.9 · 19% | -0.00 / -0.06 | -0.7 | 18 | no |
| B partial at the first internal low (M2) | 117 · +0.03 · +3.0 · 42% | 78 · +0.12 · +9.1 · 44% | 168 · -0.08 · -13.7 · 48% | +0.02 / -0.02 | -1.4 | 13 | no |

## Part C: Smart Risk A+

| Version | Main | Fresh | Other | Halves | z | Worst run | Works |
|---|---|---|---|---|---|---|---|
| **C primary**: A+, H1 zones, conservative (zone tap -> M5 MSS -> M5 OB) | 27 · -0.30 · -8.0 · 19% | 21 · -0.43 · -8.9 · 19% | 42 · -0.08 · -3.3 · 31% | -0.51 / -0.01 | -1.7 | 15 | no |
| C A+, M30 zones, conservative | 42 · -0.15 · -6.3 · 26% | 32 · -0.55 · -17.7 · 16% | 59 · -0.44 · -25.9 · 19% | -0.48 / -0.29 | -3.4 | 15 | no |
| C without premium/discount (v37 checks), H1 conservative | 33 · -0.27 · -8.8 · 21% | 31 · -0.37 · -11.5 · 23% | 60 · -0.17 · -9.9 · 27% | -0.60 / +0.01 | -2.0 | 17 | no |
| C premium/discount alone, H1 conservative | 228 · -0.13 · -28.9 · 25% | 193 · -0.10 · -18.5 · 28% | 447 · -0.10 · -44.3 · 29% | -0.12 / -0.10 | -2.2 | 17 | no |
| C all H1 zones, conservative (no checks) | 547 · -0.15 · -79.4 · 26% | 505 · -0.19 · -98.3 · 25% | 1184 · -0.14 · -169.2 · 27% | -0.14 / -0.17 | -4.8 | 22 | no |
| C A+, aggressive limit at the M15 zone edge | 1052 · -0.03 · -35.4 · 25% | 931 · -0.17 · -156.6 · 22% | 1532 · -0.12 · -188.6 · 24% | -0.09 / -0.12 | +0.8 | 33 | no |
| C A+, aggressive limit at the H1 zone edge | 166 · +0.14 · +23.7 · 31% | 125 · -0.27 · -34.0 · 20% | 272 · +0.02 · +6.3 · 29% | -0.06 / +0.04 | +0.3 | 19 | no |
| C A+, aggressive limit at the H4 zone edge | 27 · +0.32 · +8.7 · 37% | 22 · +0.23 · +5.1 · 50% | 64 · -0.20 · -12.6 · 31% | -0.11 / +0.08 | -0.8 | 7 | no |

## Part D: Craig Percoco (1m entry: main + fresh only, M1 data)

| Version | Main | Fresh | Halves | z | Worst run | Works |
|---|---|---|---|---|---|---|
| **D primary**: 15m context + 1m entry, break-even at the 1m BOS | 2058 · -0.21 · -440.5 · 10% | 1591 · -0.27 · -431.1 · 8% | -0.24 / -0.24 | -7.4 | 24 | no |
| D 1m, no break-even | 2058 · -0.24 · -503.1 · 14% | 1591 · -0.22 · -353.6 · 15% | -0.26 / -0.21 | -7.4 | 56 | no |
| D 1m, fixed 4R | 2058 · -0.23 · -475.2 · 16% | 1591 · -0.26 · -406.7 · 16% | -0.24 / -0.24 | -7.4 | 49 | no |

| Version | Main | Fresh | Other | Halves | z | Worst run | Works |
|---|---|---|---|---|---|---|---|
| D live-feasible: H1 context + M5 entry, break-even | 346 · +0.04 · +12.7 · 19% | 282 · +0.03 · +8.5 · 19% | 643 · -0.22 · -144.3 · 14% | -0.07 / -0.12 | -5.7 | 16 | no |
| D H1 + M5, no break-even | 346 · +0.05 · +17.6 · 24% | 282 · +0.08 · +21.4 · 23% | 643 · -0.23 · -149.1 · 19% | -0.08 / -0.09 | -5.7 | 23 | no |
| D H1 + M5, fixed 4R | 346 · +0.06 · +21.8 · 25% | 282 · +0.12 · +34.8 · 25% | 643 · -0.22 · -141.9 · 20% | -0.05 / -0.08 | -5.7 | 22 | no |

**Versions that work / pass: none.**
