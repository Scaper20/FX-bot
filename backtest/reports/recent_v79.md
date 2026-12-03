# Spec v79: every strategy on recent data only (2024 - Nov 2026)

Spec: `docs/spec-v79-recent-only.md`. A re-cut of existing tests, not a new test: every strategy was chosen on the full history. After spreads. Cells: trades · avg R · total R.

## Part A: live strategies

Live-scanner replay (engine v2.13 rules), 8 live pairs, fills 02 Jan 2024 - 18 Nov 2026; Reversal = spec v75 backtest of the live version on the same 8 pairs. 2022-23 = Jun 2022 - Dec 2023, for comparison.

| Strategy | Trades | Win (chance) | Avg R | Total R | Worst drawdown | Worst losing run | z vs chance | Without top 5 | 2022-23 |
|---|---|---|---|---|---|---|---|---|---|
| CRT | 284 | 29% (14%) | +0.42 | +120.5 | 17.8 | 11 | +7.2 | +0.09 | 124 · +0.55 · +68.3 |
| IRL/ERL | 71 | 37% (25%) | +0.36 | +25.2 | 7.0 | 7 | +2.3 | +0.15 | 37 · +0.62 · +23.0 |
| Lingard | 35 | 26% (17%) | +0.41 | +14.4 | 10.0 | 10 | +1.4 | -0.35 | 21 · +0.44 · +9.3 |
| Ore's model | 54 | 35% (25%) | +0.41 | +22.0 | 6.0 | 6 | +1.7 | +0.14 | 21 · -0.05 · -1.0 |
| **All four active** | 444 | 31% (18%) | +0.41 | +182.1 | 14.0 | 12 | +7.5 | +0.20 | 203 · +0.49 · +99.6 |
| Prop plan (Ore's model + IRL/ERL) | 125 | 36% (25%) | +0.38 | +47.2 | 9.0 | 8 | +2.8 | +0.27 | 58 · +0.38 · +22.0 |
| Reversal (watch only) | 38 | 32% (12%) | +0.70 | +26.6 | 8.0 | 8 | +3.7 | -0.26 | 28 · +0.79 · +22.1 |
| Toni (paused) | 646 | 29% (32%) | -0.12 | -78.5 | 91.7 | 19 | -1.4 | -0.18 | 403 · -0.06 · -23.6 |
| Order block (paused) | 53 | 23% (25%) | -0.15 | -7.8 | 15.4 | 14 | -0.4 | -0.48 | 39 · +0.04 · +1.5 |

### By year

| Strategy | 2024 | 2025 | 2026 |
|---|---|---|---|
| CRT | 101 · +0.27 · +27.8 | 93 · +0.66 · +61.4 | 90 · +0.35 · +31.4 |
| IRL/ERL | 20 · +0.40 · +7.9 | 27 · +0.47 · +12.7 | 24 · +0.19 · +4.6 |
| Lingard | 13 · +0.56 · +7.2 | 14 · +0.29 · +4.0 | 8 · +0.39 · +3.1 |
| Ore's model | 16 · +0.75 · +12.0 | 23 · +0.22 · +5.0 | 15 · +0.33 · +5.0 |
| Reversal (watch only) | 17 · +0.44 · +7.5 | 13 · +0.57 · +7.4 | 8 · +1.46 · +11.7 |
| Toni (paused) | 200 · -0.13 · -26.6 | 244 · -0.07 · -16.5 | 202 · -0.18 · -35.4 |
| Order block (paused) | 19 · +0.14 · +2.6 | 22 · -0.29 · -6.4 | 12 · -0.33 · -4.0 |
| **All four active** | 150 · +0.37 · +54.9 | 157 · +0.53 · +83.1 | 137 · +0.32 · +44.1 |

### By pair (2024+)

| Pair | CRT | IRL/ERL | Lingard | Ore's model | All four |
|---|---|---|---|---|---|
| GBPUSD | 42 · +0.04 · +1.7 | 9 · +0.78 · +7.0 | 4 · +1.06 · +4.2 | 7 · +0.71 · +5.0 | 62 · +0.29 · +17.9 |
| XAUUSD | 65 · +0.99 · +64.0 | 4 · -1.00 · -4.0 | 3 · +0.71 · +2.1 | 7 · +0.71 · +5.0 | 79 · +0.85 · +67.2 |
| EURUSD | 43 · -0.11 · -4.8 | 9 · -0.11 · -1.0 | 7 · -0.14 · -1.0 | 6 · +0.33 · +2.0 | 65 · -0.07 · -4.8 |
| USDCHF | 35 · +0.18 · +6.4 | 9 · +0.39 · +3.5 | 7 · +0.71 · +5.0 | 10 · +0.20 · +2.0 | 61 · +0.28 · +17.0 |
| GBPAUD | — | 9 · +0.89 · +8.0 | 2 · -1.00 · -2.0 | 7 · -1.00 · -7.0 | 18 · -0.06 · -1.0 |
| AUDJPY | 41 · +0.75 · +30.8 | 8 · +0.00 · +0.0 | 1 · -1.00 · -1.0 | 7 · +1.29 · +9.0 | 57 · +0.68 · +38.8 |
| EURNZD | 29 · +0.32 · +9.3 | 12 · +0.63 · +7.5 | 6 · +2.00 · +12.0 | 4 · +1.00 · +4.0 | 51 · +0.64 · +32.9 |
| EURCAD | 29 · +0.45 · +13.0 | 11 · +0.38 · +4.2 | 5 · -1.00 · -5.0 | 6 · +0.33 · +2.0 | 51 · +0.28 · +14.1 |

### Prop pass rate, accounts started from 2024 (spec v64 simulator; before 2024 in brackets)

| Strategies | 1-Step 1.5% every trade | 1-Step 1.5% halve + taper | 1-Step 1.0% halve + taper | 2-Step 1.5% one trade at a time |
|---|---|---|---|---|
| Current plan (Ore's model + IRL/ERL) | 37% (26%) | 52% (59%) | 72% (78%) | 82% (86%) |
| CRT | 16% (14%) | 28% (18%) | 34% (36%) | 12% (46%) |
| Ore's model | 26% (36%) | 42% (53%) | 28% (26%) | 48% (17%) |
| IRL/ERL | 27% (46%) | 40% (72%) | 50% (74%) | 46% (94%) |
| Lingard | 14% (11%) | 19% (40%) | 14% (53%) | 12% (75%) |
| Current plan + Lingard | 31% (20%) | 39% (28%) | 39% (62%) | 56% (86%) |
| Current plan + CRT | 18% (17%) | 29% (18%) | 37% (38%) | 39% (40%) |
| All four active | 22% (17%) | 28% (20%) | 37% (56%) | 48% (73%) |

## Part B: every idea tested (v1 - v78), headline rule cut to 2024+

From the saved trade files in `backtest/out/`, cut by decision/order time. Same trades and R as each spec's report (after spread); only the dates are cut. Cells: trades · avg R. Sets: main = GBP/USD + gold, fresh = EUR/USD + silver, other 5 = the other live pairs, new 15 = pairs added in v69+ tests (only where a spec used them).

| Spec | Headline rule | All years | Before 2024 | **2024+** | 2024+ win % | 2024+ total R | 2024+ by set (main / fresh / other 5 / new 15) |
|---|---|---|---|---|---|---|---|
| v4 | Advanced CRT models pooled (RTM1, OTE, Kiss of Death, fake-MSS fade, rejection block, MSnR, mix) | 10161 · -0.13 | 4212 · -0.13 | **5949 · -0.14** | 46% | -832.8 | 5949 · -0.14 / — / — / — |
| v6 | Breaker blocks standalone, M15 + H1, all entries/stops pooled | 53911 · -0.12 | 23405 · -0.13 | **30506 · -0.10** | 27% | -3183.2 | 30506 · -0.10 / — / — / — |
| v9/v10 | Romeo loose 3 filters + MSnR, H4, breaker edge (body-close retest files) | 180 · -0.10 | 88 · -0.25 | **92 · +0.05** | 60% | +4.4 | 48 · +0.23 / 44 · -0.15 / — / — |
| v14 | Inter Equity sniper H4 edge, management B (the one consistent row) | 100 · +0.08 | 30 · +0.11 | **70 · +0.07** | 40% | +4.8 | 70 · +0.07 / — / — / — |
| v15 | Daily-swing breakout, 1R target | 1108 · +0.02 | 473 · +0.03 | **635 · +0.02** | 53% | +15.2 | 319 · -0.01 / 316 · +0.06 / — / — |
| v16 | Top-down SMC H1 order-block open, D1+H4 bias (old tiny-swing structure) | 456 · +0.08 | 197 · +0.01 | **259 · +0.13** | 31% | +33.9 | 129 · +0.26 / 130 · +0.01 / — / — |
| v19 | H4 flag, breakout entry, measured-move target | 538 · +0.10 | 256 · +0.10 | **282 · +0.11** | 31% | +30.8 | 142 · +0.15 / 140 · +0.07 / — / — |
| v19 | D1 head-and-shoulders, breakout entry, 2R (lead) | 68 · +0.31 | 25 · +0.13 | **43 · +0.41** | 60% | +17.8 | 22 · +0.24 / 21 · +0.59 / — / — |
| v20 | Toni (first build), every row pooled | 64714 · -0.15 | 28036 · -0.18 | **36678 · -0.13** | 23% | -4652.8 | 18560 · -0.13 / 18118 · -0.13 / — / — |
| v20 | Lingard H4 pattern B, 5R (near miss) | 289 · +0.05 | 139 · -0.03 | **150 · +0.12** | 24% | +18.0 | 80 · +0.31 / 70 · -0.10 / — / — |
| v21 | Order block rebuild, Ore's block, H1, no bias, edge entry (only consistent row) | 199 · +0.05 | 98 · +0.05 | **101 · +0.06** | 32% | +6.2 | 42 · +0.41 / 59 · -0.18 / — / — |
| v22 | Toni H1 multiple BOS, D1 bias, liquidity target | 332 · -0.06 | 156 · -0.09 | **176 · -0.04** | 31% | -6.9 | 84 · -0.02 / 92 · -0.06 / — / — |
| v23 | IRL/ERL H4 + D1 trend, order-block entry (became the live IRL/ERL) | 56 · +0.25 | 26 · +0.61 | **30 · -0.06** | 23% | -1.9 | 13 · +0.19 / 17 · -0.26 / — / — |
| v24 | Ore's reversal, M15 breaker, D1 trend, 5R | 64 · +0.17 | 23 · +0.28 | **41 · +0.10** | 20% | +4.1 | 18 · +0.56 / 23 · -0.26 / — / — |
| v26 | Ore's model (live rules, backtest) | 64 · +0.40 | 29 · +0.49 | **35 · +0.33** | 34% | +11.7 | 20 · +0.18 / 15 · +0.53 / — / — |
| v37 | Smart Risk order block, A+ grade | 69 · -0.29 | 27 · -0.44 | **42 · -0.20** | 26% | -8.4 | 24 · +0.02 / 18 · -0.49 / — / — |
| v49 | IRL/ERL H1 FVG pullback, bias B, M15 market entry (best new row) | 1194 · -0.03 | 503 · -0.06 | **691 · -0.01** | 33% | -4.8 | 176 · +0.09 / 163 · +0.17 / 352 · -0.14 / — |
| v54 | Weekly CRT, 50% target (primary) | 337 · +0.03 | 152 · +0.01 | **185 · +0.05** | 75% | +9.3 | 40 · +0.08 / 38 · +0.09 / 107 · +0.03 / — |
| v57 | PR7's CRT, A-mss, H4+D1 trend, all filters (primary) | 167 · +0.07 | 81 · +0.25 | **86 · -0.10** | 20% | -8.9 | 27 · -0.14 / 22 · -0.32 / 37 · +0.05 / — |
| v58 | Turtle soup D1, 2R (primary) | 920 · +0.02 | 379 · +0.04 | **541 · +0.01** | 38% | +3.8 | 122 · +0.06 / 121 · +0.01 / 298 · -0.01 / — |
| v59 | Turtle soup H4, stop 0.5 ATR, 2R (primary) | 4761 · -0.02 | 2050 · -0.04 | **2711 · -0.01** | 39% | -14.0 | 602 · -0.02 / 616 · -0.04 / 1493 · +0.01 / — |
| v67 | Craig Percoco H1 -> M5 | 4920 · -0.20 | 2017 · -0.20 | **2903 · -0.20** | 11% | -591.0 | 1415 · -0.17 / 1095 · -0.22 / 393 · -0.27 / — |
| v69 | TTrades A+ checklist on H1 (frozen v67 rule) | 703 · -0.03 | 337 · +0.04 | **366 · -0.09** | 23% | -32.1 | 66 · +0.21 / 39 · +0.38 / 73 · -0.10 / 188 · -0.28 |
| v70 | Intraday momentum | 30751 · -0.07 | 12974 · -0.05 | **17750 · -0.08** | 42% | -1389.2 | 1488 · -0.01 / 1485 · -0.03 / 3708 · -0.08 / 11069 · -0.09 |
| v70 | Asia-range sweep | 19849 · -0.20 | 8891 · -0.17 | **10940 · -0.22** | 23% | -2429.5 | 1038 · -0.19 / 1009 · -0.18 / 2338 · -0.25 / 6555 · -0.22 |
| v70 | London opening-range breakout | 30501 · -0.11 | 12955 · -0.09 | **17520 · -0.13** | 35% | -2253.3 | 1449 · -0.01 / 1445 · -0.06 / 3668 · -0.12 / 10958 · -0.16 |
| v71 | H4 leg-origin sweep, M15 block middle (primary) | 9977 · -0.39 | 4257 · -0.44 | **5720 · -0.35** | 14% | -1980.4 | 592 · -0.33 / 504 · -0.19 / 1355 · -0.30 / 3269 · -0.39 |
| v72 | Return to the leg's origin block (primary) | 4095 · -0.08 | 1714 · -0.07 | **2381 · -0.09** | 20% | -218.9 | 313 · +0.03 / 296 · -0.11 / 456 · -0.18 / 1316 · -0.09 |
| v72c | Leg-origin with FVG entry | 2695 · -0.08 | 1039 · -0.06 | **1656 · -0.09** | 19% | -149.5 | 251 · +0.07 / 219 · -0.10 / 286 · -0.09 / 900 · -0.13 |
| v73 | Every leg, discount pullback, H1 (primary) | 533 · -0.23 | 229 · -0.25 | **304 · -0.22** | 17% | -66.3 | 38 · -0.33 / 24 · +0.25 / 61 · -0.31 / 181 · -0.23 |
| v74 | Inducement -> H1 zone, zone entry, leg target | 2121 · -0.14 | 868 · -0.09 | **1253 · -0.18** | 12% | -229.6 | 141 · -0.55 / 106 · -0.38 / 249 · -0.00 / 757 · -0.15 |
| v74b | Inducement -> H1 order-block zones only | 722 · -0.03 | 290 · -0.01 | **432 · -0.04** | 19% | -15.3 | 43 · -0.63 / 41 · +0.58 / 83 · +0.42 / 265 · -0.18 |
| v75 | Ore's reversal model H4/H1/M15, range target (primary) | 361 · +0.11 | 168 · +0.06 | **193 · +0.15** | 24% | +29.2 | 14 · +0.68 / 18 · +0.25 / 43 · +0.64 / 118 · -0.11 |
| v75 | Same, against the D1 trend (the lead; live as watch only) | 199 · +0.37 | 97 · +0.36 | **102 · +0.39** | 26% | +39.4 | 7 · +1.66 / 10 · -0.03 / 24 · +0.80 / 61 · +0.15 |
| v75c | D1/H4/H1 reversal against D1 trend, 28-day hold | 58 · -0.26 | 35 · -0.45 | **23 · +0.04** | 17% | +0.9 | 1 · -1.00 / — / 6 · +1.97 / 16 · -0.62 |
| v76 | Draw on liquidity model (primary) | 2014 · -0.06 | 759 · -0.01 | **1255 · -0.10** | 22% | -120.0 | 113 · +0.09 / 120 · -0.04 / 282 · -0.21 / 740 · -0.09 |
| v78 | Techriz key level -> session sweep -> CISD (primary) | 289 · -0.36 | 131 · -0.43 | **158 · -0.30** | 13% | -48.0 | 7 · +1.92 / 7 · -0.37 / 34 · -0.42 / 110 · -0.40 |

**15 of 37 headline rules are positive from 2024; 6 are positive on every set they used with 30+ trades:** v14 Inter Equity sniper H4 edge, management B (70 trades, +0.07R, t +0.4), v16 Top-down SMC H1 order-block open, D1+H4 bias (259 trades, +0.13R, t +1.2), v19 H4 flag, breakout entry, measured-move target (282 trades, +0.11R, t +1.0), v19 D1 head-and-shoulders, breakout entry, 2R (43 trades, +0.41R, t +2.2), v26 Ore's model (35 trades, +0.33R, t +1.1), v54 Weekly CRT, 50% target (185 trades, +0.05R, t +1.1). (t = average / its standard error; the v71-v78 rule asks t >= 2.5.)

### Not repeated here

| Specs | What they were | Why |
|---|---|---|
| v1-v3, v7, v11-v13, v12b | Old CRT rule sets and CRT order rules | replaced by the live CRT (Part A) |
| v2 search, v3 edge hunt, v5 trend | Combination searches / long-history trend signals | no single rule; v5 used other data |
| v8, v17, v18, v27, v28, v30-v32, v36, v38-v40, v42-v48, v51-v53, v55, v56, v60, v63, v65, v66, v68, v77 | Filters, entry/zone/exit changes and checks applied to existing strategies | not a strategy on its own |
| v25, v41, v47, v61, v62, v64 | Earlier versions/replays of the live strategies | covered by Part A |
| v29, v33-v35, v46, v50 | Prop sizing, pair choice, labelling, grid with no headline row | not a trading rule |
