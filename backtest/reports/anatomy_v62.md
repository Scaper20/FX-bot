# Spec v62: what causes the wins and losses, and do the strategies work?

Spec: `docs/spec-v62-win-loss-anatomy.md` (written before the results). Trades: engine v2.13 live-scanner replay, 8 live pairs, Jun 2022 - Nov 2026, after spreads.

## 1. Were the rules followed and scored correctly?

| Strategy | Trades checked | Rule problems | Same card with future candles present | Independent re-score = tracker (5-min) | Result changes on 1-minute data |
|---|---|---|---|---|---|
| CRT | 408 | 0 | 408 of 408 | 408 of 408 | 1 of 199 |
| Ore's model | 75 | 0 | 75 of 75 | 75 of 75 | 0 of 33 |
| IRL/ERL | 108 | 0 | 108 of 108 | 108 of 108 | 0 of 34 |
| Lingard | 56 | 0 | 56 of 56 | 56 of 56 | 0 of 25 |

## 2. Does each strategy work?

Win = reached the target (or profit). Chance = the win rate a coin-flip market would give with these stops and targets. Baselines on the same trades: the same trade taken the other way, and the same trade at a random time that week.

| Strategy | Trades | Win rate vs chance (z) | Avg R (95% range) | Total R | Same trade other way | Random time | Years positive | Without top 5 |
|---|---|---|---|---|---|---|---|---|
| CRT | 408 | 30% vs 14% (z +9.0) | +0.46 (+0.15 to +0.82) | +188.8 | -0.16 | +0.02 | 5 of 5 | +0.23 |
| Ore's model | 75 | 32% vs 25% (z +1.4) | +0.28 (-0.15 to +0.71) | +21.0 | -0.17 | -0.15 | 4 of 5 | +0.09 |
| IRL/ERL | 108 | 38% vs 25% (z +3.1) | +0.45 (+0.11 to +0.82) | +48.2 | -0.21 | -0.52 | 5 of 5 | +0.32 |
| Lingard | 56 | 27% vs 17% (z +2.0) | +0.42 (-0.20 to +1.09) | +23.7 | +0.08 | -0.27 | 4 of 5 | -0.03 |
| Toni (paused) | 1049 | 29% vs 31% (z -1.5) | -0.10 (-0.20 to +0.01) | -102.1 | -0.12 | +0.00 | 0 of 5 | -0.15 |
| Order block (paused) | 92 | 24% vs 25% (z -0.2) | -0.07 (-0.40 to +0.29) | -6.4 | -0.09 | -0.33 | 2 of 5 | -0.25 |

## 3. Why trades lost and won

Every trade's price path after the fill (finest data available).

### CRT: 408 trades, 121 won

| Outcome | Trades | Share | Avg R |
|---|---|---|---|
| A stopped, then target reached | 69 | 17% | -1.00 |
| B reached +1R first | 51 | 12% | -1.00 |
| C reached +0.5-1R | 41 | 10% | -1.00 |
| D never worked | 43 | 11% | -1.00 |
| E time stop / breakeven | 2 | 0% | -0.37 |
| F instant | 81 | 20% | -1.00 |
| win: clean | 67 | 16% | +4.14 |
| win: rough (went below -0.5R first) | 54 | 13% | +3.65 |

| Condition at the decision | Trades | Win rate | Avg R | vs strategy |
|---|---|---|---|---|
| setup type: E5-S1p-M2_T3 | 18 | 33% | -0.30 | -0.77 |
| setup type: E3-S1a-M1_T3 | 106 | 20% | -0.17 | -0.63 |
| setup type: E4-S1a-M1_T3 | 19 | 32% | +0.03 | -0.43 |
| day: Mon | 105 | 28% | +0.08 | -0.39 |
| ICT killzone: yes | 141 | 29% | +0.08 | -0.39 |
| setup type: E2-S1a-M2_T3 | 27 | 52% | +0.08 | -0.38 |
| pair: GBPUSD | 62 | 21% | +0.09 | -0.37 |
| session: New York 12-17 | 201 | 29% | +0.12 | -0.35 |
| stop size in H1 ATRs: middle third | 136 | 26% | +0.16 | -0.30 |
| stop size in H1 ATRs: highest third | 136 | 38% | +0.19 | -0.27 |
| day: Wed | 84 | 23% | +0.22 | -0.24 |
| setup type: E5-S1p-M1_T2 | 33 | 21% | +0.26 | -0.20 |
| hours from decision to fill: middle third | 146 | 29% | +0.29 | -0.17 |
| spread as share of risk: lowest third | 136 | 36% | +0.33 | -0.13 |
| volatility (H1 ATR vs last 250 h): lowest third | 136 | 25% | +0.35 | -0.12 |
| pair: USDCHF | 49 | 24% | +0.37 | -0.09 |
| spread as share of risk: highest third | 136 | 26% | +0.41 | -0.06 |
| volatility (H1 ATR vs last 250 h): middle third | 136 | 30% | +0.41 | -0.05 |
| pair: AUDJPY | 65 | 29% | +0.43 | -0.03 |
| pair: EURCAD | 44 | 30% | +0.43 | -0.03 |
| D1 trend: against | 147 | 33% | +0.44 | -0.03 |
| pair: EURUSD | 66 | 27% | +0.44 | -0.02 |
| weekly structure agrees: yes | 408 | 30% | +0.46 | +0.00 |
| D1 trend: with | 261 | 28% | +0.48 | +0.01 |
| setup type: E5-S1p-M1_T3 | 40 | 25% | +0.50 | +0.03 |
| pair: EURNZD | 46 | 37% | +0.53 | +0.06 |
| news day (US high impact) | 38 | 26% | +0.54 | +0.08 |
| hours from decision to fill: highest third | 118 | 29% | +0.55 | +0.08 |
| hours from decision to fill: lowest third | 144 | 31% | +0.57 | +0.11 |
| volatility (H1 ATR vs last 250 h): highest third | 136 | 34% | +0.63 | +0.17 |
| day: Tue | 83 | 31% | +0.63 | +0.17 |
| spread as share of risk: middle third | 136 | 27% | +0.65 | +0.19 |
| ICT killzone: no | 267 | 30% | +0.67 | +0.20 |
| session: London 07-12 | 103 | 27% | +0.73 | +0.27 |
| day: Fri | 57 | 33% | +0.76 | +0.30 |
| day: Thu | 79 | 35% | +0.84 | +0.38 |
| pair: XAUUSD | 76 | 38% | +0.85 | +0.39 |
| session: late 17-24 | 104 | 33% | +0.87 | +0.41 |
| stop size in H1 ATRs: lowest third | 136 | 24% | +1.03 | +0.57 |
| setup type: E2-S1a-M1_T3 | 30 | 43% | +1.37 | +0.91 |
| setup type: E4-S2-M1_T3 | 19 | 37% | +1.47 | +1.01 |
| setup type: E5-S1a-M1_T2 | 19 | 42% | +2.08 | +1.62 |
| setup type: E2-S2-M1_T3 | 25 | 20% | +2.23 | +1.77 |

### Ore's model: 75 trades, 24 won

| Outcome | Trades | Share | Avg R |
|---|---|---|---|
| A stopped, then target reached | 18 | 24% | -1.00 |
| B reached +1R first | 12 | 16% | -1.00 |
| C reached +0.5-1R | 4 | 5% | -1.00 |
| D never worked | 5 | 7% | -1.00 |
| F instant | 12 | 16% | -1.00 |
| win: clean | 12 | 16% | +3.00 |
| win: rough (went below -0.5R first) | 12 | 16% | +3.00 |

| Condition at the decision | Trades | Win rate | Avg R | vs strategy |
|---|---|---|---|---|
| hours from decision to fill: lowest third | 26 | 15% | -0.38 | -0.66 |
| volatility (H1 ATR vs last 250 h): lowest third | 25 | 16% | -0.36 | -0.64 |
| spread as share of risk: highest third | 25 | 24% | -0.04 | -0.32 |
| day: Mon | 20 | 25% | +0.00 | -0.28 |
| ICT killzone: yes | 19 | 26% | +0.05 | -0.23 |
| day: Thu | 15 | 27% | +0.07 | -0.21 |
| session: London 07-12 | 22 | 27% | +0.09 | -0.19 |
| stop size in H1 ATRs: middle third | 25 | 28% | +0.12 | -0.16 |
| session: New York 12-17 | 24 | 29% | +0.17 | -0.11 |
| day: Fri | 20 | 30% | +0.20 | -0.08 |
| setup type: BB | 26 | 31% | +0.23 | -0.05 |
| H4 IRL/ERL agrees: no | 16 | 31% | +0.25 | -0.03 |
| weekly structure agrees: no | 22 | 32% | +0.27 | -0.01 |
| stop size in H1 ATRs: highest third | 25 | 32% | +0.28 | +0.00 |
| spread as share of risk: middle third | 25 | 32% | +0.28 | +0.00 |
| hours from decision to fill: middle third | 25 | 32% | +0.28 | +0.00 |
| weekly structure agrees: yes | 53 | 32% | +0.28 | +0.00 |
| H4 IRL/ERL agrees: yes | 59 | 32% | +0.29 | +0.01 |
| setup type: OB | 49 | 33% | +0.31 | +0.03 |
| ICT killzone: no | 56 | 34% | +0.36 | +0.08 |
| stop size in H1 ATRs: lowest third | 25 | 36% | +0.44 | +0.16 |
| volatility (H1 ATR vs last 250 h): highest third | 24 | 38% | +0.50 | +0.22 |
| spread as share of risk: lowest third | 25 | 40% | +0.60 | +0.32 |
| session: Asia 00-07 UTC | 19 | 42% | +0.68 | +0.40 |
| volatility (H1 ATR vs last 250 h): middle third | 26 | 42% | +0.69 | +0.41 |
| hours from decision to fill: highest third | 24 | 50% | +1.00 | +0.72 |

### IRL/ERL: 108 trades, 41 won

| Outcome | Trades | Share | Avg R |
|---|---|---|---|
| A stopped, then target reached | 11 | 10% | -1.00 |
| B reached +1R first | 19 | 18% | -1.00 |
| C reached +0.5-1R | 14 | 13% | -1.00 |
| D never worked | 14 | 13% | -1.00 |
| E time stop / breakeven | 1 | 1% | -0.02 |
| F instant | 8 | 7% | -1.00 |
| win: clean | 24 | 22% | +2.90 |
| win: rough (went below -0.5R first) | 17 | 16% | +2.62 |

| Condition at the decision | Trades | Win rate | Avg R | vs strategy |
|---|---|---|---|---|
| day: Fri | 26 | 23% | -0.08 | -0.52 |
| day: Mon | 19 | 26% | +0.00 | -0.44 |
| pair: EURCAD | 17 | 29% | +0.13 | -0.32 |
| session: Asia 00-07 UTC | 25 | 28% | +0.16 | -0.29 |
| stop size in H1 ATRs: highest third | 36 | 33% | +0.19 | -0.26 |
| news day (US high impact) | 16 | 31% | +0.20 | -0.25 |
| session: New York 12-17 | 33 | 33% | +0.21 | -0.24 |
| hours from decision to fill: middle third | 36 | 31% | +0.22 | -0.22 |
| spread as share of risk: lowest third | 36 | 31% | +0.24 | -0.21 |
| ICT killzone: no | 67 | 34% | +0.26 | -0.19 |
| spread as share of risk: middle third | 36 | 39% | +0.39 | -0.05 |
| volatility (H1 ATR vs last 250 h): highest third | 36 | 36% | +0.40 | -0.05 |
| weekly structure agrees: yes | 68 | 38% | +0.40 | -0.05 |
| volatility (H1 ATR vs last 250 h): middle third | 36 | 36% | +0.42 | -0.03 |
| setup type: 2-candle | 81 | 38% | +0.43 | -0.02 |
| H4 IRL/ERL agrees: yes | 108 | 38% | +0.45 | +0.00 |
| pair: EURNZD | 19 | 42% | +0.45 | +0.00 |
| hours from decision to fill: lowest third | 36 | 42% | +0.48 | +0.04 |
| stop size in H1 ATRs: middle third | 36 | 39% | +0.48 | +0.04 |
| setup type: 3-candle | 27 | 37% | +0.50 | +0.06 |
| weekly structure agrees: no | 40 | 38% | +0.52 | +0.08 |
| volatility (H1 ATR vs last 250 h): lowest third | 36 | 42% | +0.52 | +0.08 |
| pair: USDCHF | 16 | 44% | +0.53 | +0.09 |
| hours from decision to fill: highest third | 36 | 42% | +0.63 | +0.19 |
| stop size in H1 ATRs: lowest third | 36 | 42% | +0.67 | +0.22 |
| spread as share of risk: highest third | 36 | 44% | +0.71 | +0.26 |
| ICT killzone: yes | 41 | 44% | +0.76 | +0.31 |
| day: Tue | 23 | 43% | +0.78 | +0.33 |
| pair: GBPUSD | 15 | 47% | +0.87 | +0.42 |
| session: London 07-12 | 41 | 49% | +0.87 | +0.42 |
| day: Thu | 28 | 57% | +1.03 | +0.59 |

### Lingard: 56 trades, 15 won

| Outcome | Trades | Share | Avg R |
|---|---|---|---|
| A stopped, then target reached | 5 | 9% | -1.00 |
| B reached +1R first | 12 | 21% | -1.00 |
| C reached +0.5-1R | 6 | 11% | -1.00 |
| D never worked | 13 | 23% | -1.00 |
| F instant | 5 | 9% | -1.00 |
| win: clean | 8 | 14% | +4.76 |
| win: rough (went below -0.5R first) | 7 | 12% | +3.80 |

| Condition at the decision | Trades | Win rate | Avg R | vs strategy |
|---|---|---|---|---|
| hours from decision to fill: highest third | 19 | 21% | -0.18 | -0.60 |
| volatility (H1 ATR vs last 250 h): highest third | 19 | 16% | -0.15 | -0.58 |
| stop size in H1 ATRs: lowest third | 19 | 16% | -0.05 | -0.48 |
| spread as share of risk: highest third | 19 | 16% | -0.05 | -0.48 |
| stop size in H1 ATRs: middle third | 18 | 17% | -0.05 | -0.47 |
| spread as share of risk: lowest third | 19 | 21% | +0.16 | -0.26 |
| H4 IRL/ERL agrees: no | 43 | 23% | +0.27 | -0.16 |
| weekly structure agrees: yes | 36 | 22% | +0.31 | -0.11 |
| ICT killzone: no | 41 | 24% | +0.32 | -0.10 |
| volatility (H1 ATR vs last 250 h): middle third | 18 | 22% | +0.33 | -0.09 |
| setup type: first pullback | 56 | 27% | +0.42 | +0.00 |
| session: New York 12-17 | 34 | 26% | +0.45 | +0.02 |
| hours from decision to fill: lowest third | 19 | 26% | +0.48 | +0.05 |
| weekly structure agrees: no | 20 | 35% | +0.63 | +0.20 |
| session: London 07-12 | 15 | 33% | +0.69 | +0.27 |
| ICT killzone: yes | 15 | 33% | +0.69 | +0.27 |
| hours from decision to fill: middle third | 18 | 33% | +1.00 | +0.58 |
| volatility (H1 ATR vs last 250 h): lowest third | 19 | 42% | +1.09 | +0.66 |
| spread as share of risk: middle third | 18 | 44% | +1.20 | +0.78 |
| stop size in H1 ATRs: highest third | 19 | 47% | +1.34 | +0.92 |
| day: Wed | 17 | 41% | +1.42 | +1.00 |

### Toni (paused): 1049 trades, 308 won

| Outcome | Trades | Share | Avg R |
|---|---|---|---|
| A stopped, then target reached | 281 | 27% | -1.00 |
| B reached +1R first | 96 | 9% | -1.00 |
| C reached +0.5-1R | 67 | 6% | -1.00 |
| D never worked | 75 | 7% | -1.00 |
| F instant | 222 | 21% | -1.00 |
| win: clean | 188 | 18% | +2.00 |
| win: rough (went below -0.5R first) | 120 | 11% | +2.18 |

| Condition at the decision | Trades | Win rate | Avg R | vs strategy |
|---|---|---|---|---|
| pair: EURUSD | 132 | 23% | -0.39 | -0.29 |
| pair: USDCHF | 107 | 24% | -0.36 | -0.27 |
| session: Asia 00-07 UTC | 234 | 25% | -0.33 | -0.23 |
| pair: XAUUSD | 128 | 22% | -0.30 | -0.21 |
| day: Mon | 172 | 28% | -0.24 | -0.14 |
| stop size in H1 ATRs: lowest third | 350 | 14% | -0.23 | -0.13 |
| spread as share of risk: middle third | 349 | 26% | -0.23 | -0.13 |
| volatility (H1 ATR vs last 250 h): middle third | 352 | 27% | -0.21 | -0.12 |
| day: Fri | 192 | 26% | -0.19 | -0.09 |
| session: New York 12-17 | 256 | 25% | -0.18 | -0.08 |
| day: Thu | 234 | 28% | -0.16 | -0.06 |
| stop size in H1 ATRs: middle third | 349 | 26% | -0.15 | -0.06 |
| hours from decision to fill: middle third | 338 | 30% | -0.14 | -0.04 |
| hours from decision to fill: highest third | 349 | 26% | -0.12 | -0.02 |
| volatility (H1 ATR vs last 250 h): highest third | 346 | 25% | -0.10 | +0.00 |
| spread as share of risk: lowest third | 350 | 39% | -0.07 | +0.03 |
| pair: EURCAD | 134 | 31% | -0.05 | +0.05 |
| hours from decision to fill: lowest third | 362 | 33% | -0.04 | +0.06 |
| pair: EURNZD | 149 | 30% | -0.02 | +0.08 |
| session: London 07-12 | 221 | 33% | -0.02 | +0.08 |
| day: Wed | 209 | 31% | +0.01 | +0.11 |
| spread as share of risk: highest third | 350 | 22% | +0.01 | +0.11 |
| day: Tue | 223 | 33% | +0.02 | +0.12 |
| volatility (H1 ATR vs last 250 h): lowest third | 351 | 37% | +0.02 | +0.12 |
| pair: GBPAUD | 127 | 35% | +0.04 | +0.13 |
| session: late 17-24 | 338 | 33% | +0.07 | +0.17 |
| stop size in H1 ATRs: highest third | 350 | 48% | +0.09 | +0.19 |
| pair: AUDJPY | 131 | 35% | +0.11 | +0.20 |
| pair: GBPUSD | 141 | 32% | +0.13 | +0.23 |
| news day (US high impact) | 143 | 38% | +0.22 | +0.32 |

### Order block (paused): 92 trades, 22 won

| Outcome | Trades | Share | Avg R |
|---|---|---|---|
| A stopped, then target reached | 17 | 18% | -1.00 |
| B reached +1R first | 16 | 17% | -1.00 |
| C reached +0.5-1R | 6 | 7% | -1.00 |
| D never worked | 18 | 20% | -1.00 |
| E time stop / breakeven | 1 | 1% | -0.54 |
| F instant | 12 | 13% | -1.00 |
| win: clean | 15 | 16% | +2.84 |
| win: rough (went below -0.5R first) | 7 | 8% | +2.94 |

| Condition at the decision | Trades | Win rate | Avg R | vs strategy |
|---|---|---|---|---|
| spread as share of risk: lowest third | 31 | 10% | -0.60 | -0.53 |
| session: Asia 00-07 UTC | 21 | 10% | -0.60 | -0.53 |
| hours from decision to fill: middle third | 30 | 13% | -0.45 | -0.38 |
| day: Tue | 21 | 14% | -0.43 | -0.36 |
| day: Fri | 20 | 15% | -0.40 | -0.33 |
| volatility (H1 ATR vs last 250 h): middle third | 31 | 16% | -0.35 | -0.29 |
| stop size in H1 ATRs: lowest third | 31 | 16% | -0.35 | -0.29 |
| stop size in H1 ATRs: highest third | 31 | 19% | -0.30 | -0.23 |
| volatility (H1 ATR vs last 250 h): lowest third | 31 | 19% | -0.21 | -0.14 |
| day: Mon | 15 | 20% | -0.20 | -0.13 |
| spread as share of risk: highest third | 31 | 23% | -0.10 | -0.03 |
| pair: USDCHF | 17 | 24% | -0.06 | +0.01 |
| hours from decision to fill: highest third | 31 | 26% | +0.02 | +0.09 |
| day: Wed | 16 | 25% | +0.03 | +0.10 |
| news day (US high impact) | 19 | 26% | +0.05 | +0.12 |
| session: London 07-12 | 30 | 27% | +0.07 | +0.14 |
| session: New York 12-17 | 33 | 30% | +0.14 | +0.21 |
| hours from decision to fill: lowest third | 31 | 32% | +0.21 | +0.28 |
| volatility (H1 ATR vs last 250 h): highest third | 30 | 37% | +0.37 | +0.44 |
| stop size in H1 ATRs: middle third | 30 | 37% | +0.47 | +0.54 |
| spread as share of risk: middle third | 30 | 40% | +0.51 | +0.58 |
| day: Thu | 20 | 45% | +0.66 | +0.73 |

## 4. Weak spots: skipping a group, judged by the spec v60 rule (replay)

| Strategy | Skip | Trades skipped | Their avg R | Passes |
|---|---|---|---|---|
| CRT | session: New York 12-17 | 201 | +0.12 | no |
| CRT | day: Mon | 105 | +0.08 | no |
| CRT | stop size in H1 ATRs: middle third | 136 | +0.16 | no |
| CRT | stop size in H1 ATRs: highest third | 136 | +0.19 | no |
| CRT | pair: GBPUSD | 62 | +0.09 | no |
| CRT | setup type: E3-S1a-M1_T3 | 106 | -0.17 | **YES** |
| CRT | setup type: E2-S1a-M2_T3 | 27 | +0.08 | no |
| CRT | setup type: E4-S1a-M1_T3 | 19 | +0.03 | no |
| CRT | setup type: E5-S1p-M2_T3 | 18 | -0.30 | no |
| CRT | ICT killzone: yes | 141 | +0.08 | no |
| Ore's model | day: Mon | 20 | +0.00 | no |
| Ore's model | volatility (H1 ATR vs last 250 h): lowest third | 25 | -0.36 | no |
| Ore's model | spread as share of risk: highest third | 25 | -0.04 | no |
| Ore's model | hours from decision to fill: lowest third | 26 | -0.38 | no |
| IRL/ERL | session: Asia 00-07 UTC | 25 | +0.16 | no |
| IRL/ERL | day: Mon | 19 | +0.00 | no |
| IRL/ERL | day: Fri | 26 | -0.08 | no |
| IRL/ERL | stop size in H1 ATRs: highest third | 36 | +0.19 | no |
| IRL/ERL | pair: EURCAD | 17 | +0.13 | no |
| Lingard | volatility (H1 ATR vs last 250 h): highest third | 19 | -0.15 | no |
| Lingard | stop size in H1 ATRs: lowest third | 19 | -0.05 | no |
| Lingard | stop size in H1 ATRs: middle third | 18 | -0.05 | no |
| Lingard | spread as share of risk: lowest third | 19 | +0.16 | no |
| Lingard | spread as share of risk: highest third | 19 | -0.05 | no |
| Lingard | hours from decision to fill: highest third | 19 | -0.18 | no |
