# Spec v67: four new packs

Spec: `docs/spec-v67-four-packs.md` (written before the run). After spread. Cells: trades · avg R · total R · win rate. Main = GBP/USD + gold, fresh = EUR/USD + silver, other = USD/CHF, GBP/AUD, AUD/JPY, EUR/NZD, EUR/CAD. Halves = all sets pooled, before 2024 / from 2024. z = target reached vs chance, pooled. Works = positive on every set, 30+ main trades, both halves positive, z >= 2 (spec v57 rule).

## Part A: TTrades CISD

**A0.** The live CRT trigger is TTrades' CISD (a close through the open of the first candle of the run that made the extreme). Differences: the live rule lets the extreme candle itself be the CISD candle, and looks back up to 10 candles for the run when a down candle made the high.

Re-score check: the simulator reproduces the live result on 44 of 44 CRT trades.

| CRT version | Main | Fresh | Other | Before 2024 | From 2024 | All | v60 rule |
|---|---|---|---|---|---|---|---|
| live (all 408 placed trades) | 0 | 0 | 44 · +0.43 · +18.9 · 30% | 15 · +0.40 · +5.9 · 27% | 29 · +0.45 · +13.0 · 31% | 44 · +0.43 · +18.9 · 30% |  |
| A1 strict CISD: skip trades whose CISD candle is the high itself | 0 | 0 | 43 · +0.46 · +19.9 · 30% | 15 · +0.40 · +5.9 · 27% | 28 · +0.50 · +14.0 · 32% | 43 · +0.46 · +19.9 · 30% | no |
| A2 target at the -2 projection | 0 | 0 | 43 · -0.06 · -2.6 · 37% | 15 · -0.53 · -8.0 · 27% | 28 · +0.19 · +5.4 · 43% | 43 · -0.06 · -2.6 · 37% | no |
| A2 target at the -2.5 projection | 0 | 0 | 43 · -0.09 · -3.8 · 33% | 15 · -0.47 · -7.1 · 27% | 28 · +0.12 · +3.3 · 36% | 43 · -0.09 · -3.8 · 33% | no |

CISD trades whose CISD candle was the high itself: 1 of 44 (1 · -1.00 · -1.0 · 0%).

## Part A3: TTrades CISD entry model (standalone)

| Version | Main | Fresh | Other | Halves | z | Worst run | Works |
|---|---|---|---|---|---|---|---|
| **A3 primary**: M15, D1 trend, limit at the CISD level, -2 target | 0 | 0 | 3343 · -0.15 · -501.7 · 28% | -0.15 / -0.15 | -2.0 | 32 | no |
| A3 context: HTF zone tapped (no trend) | 0 | 0 | 1502 · -0.16 · -241.3 · 27% | -0.19 / -0.13 | -2.5 | 21 | no |
| A3 context: D1 trend + HTF zone | 0 | 0 | 738 · -0.11 · -84.8 · 28% | -0.10 / -0.13 | -0.6 | 18 | no |
| A3 no context | 0 | 0 | 6919 · -0.16 · -1134.2 · 27% | -0.15 / -0.18 | -3.4 | 33 | no |
| A3 market at the CISD close (E1) | 0 | 0 | 1402 · -0.22 · -314.3 · 28% | -0.22 / -0.22 | -4.3 | 30 | no |
| A3 M5 | 0 | 0 | 5889 · -0.21 · -1211.0 · 26% | -0.18 / -0.23 | -2.0 | 48 | no |
| A3 H1 | 0 | 0 | 1129 · -0.17 · -195.8 · 27% | -0.14 / -0.19 | -4.5 | 29 | no |
| A3 -2.5 target | 0 | 0 | 4670 · -0.19 · -907.4 · 25% | -0.18 / -0.20 | -4.2 | 40 | no |
| A3 primary with 1:3 minimum | 0 | 0 | 790 · -0.21 · -162.0 · 22% | -0.25 / -0.17 | -2.3 | 28 | no |

## Part B: TTrades A+ checklist

| Version | Main | Fresh | Other | Halves | z | Worst run | Works |
|---|---|---|---|---|---|---|---|
| **B primary**: M15, D1 bias, FVG in the OTE | 0 | 0 | 17 · -0.75 · -12.8 · 6% | -0.53 / -1.00 | -1.5 | 11 | no |
| B any PD array (FVG, else OB, else OTE 0.705) | 0 | 0 | 74 · -0.33 · -24.4 · 18% | -0.30 / -0.38 | -1.3 | 12 | no |
| B 2+ arrays overlapping | 0 | 0 | 23 · -0.63 · -14.5 · 9% | -0.39 / -1.00 | -1.5 | 14 | no |
| B M5 | 0 | 0 | 21 · -0.66 · -13.9 · 10% | -0.71 / -0.61 | -0.8 | 7 | no |
| B H1 | 0 | 0 | 12 · +0.56 · +6.7 · 42% | +1.19 / +0.24 | +1.4 | 5 | no |
| B no daily bias | 0 | 0 | 39 · -0.55 · -21.4 · 10% | -0.59 / -0.49 | -1.4 | 16 | no |
| B partial at the first internal low (M2) | 0 | 0 | 17 · -0.49 · -8.3 · 29% | -0.47 / -0.51 | -1.5 | 6 | no |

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
| **D primary**: 15m context + 1m entry, break-even at the 1m BOS | 0 | 0 | +nan / +nan | +nan | 0 | no |
| D 1m, no break-even | 0 | 0 | +nan / +nan | +nan | 0 | no |
| D 1m, fixed 4R | 0 | 0 | +nan / +nan | +nan | 0 | no |

| Version | Main | Fresh | Other | Halves | z | Worst run | Works |
|---|---|---|---|---|---|---|---|
| D live-feasible: H1 context + M5 entry, break-even | 0 | 0 | 83 · -0.31 · -26.0 · 12% | -0.40 / -0.24 | -2.6 | 9 | no |
| D H1 + M5, no break-even | 0 | 0 | 83 · -0.31 · -26.0 · 22% | -0.54 / -0.12 | -2.6 | 14 | no |
| D H1 + M5, fixed 4R | 0 | 0 | 83 · -0.27 · -22.0 · 23% | -0.56 / -0.00 | -2.6 | 14 | no |

**Versions that work / pass: none.**
