# Spec v62: what causes the wins and losses, and do the strategies work?

Spec: `docs/spec-v62-win-loss-anatomy.md` (written before the results). Trades: engine v2.13 live-scanner replay, 8 live pairs, Jun 2022 - Nov 2026, after spreads.

## 1. Were the rules followed and scored correctly?

| Strategy | Trades checked | Rule problems | Same card with future candles present | Independent re-score = tracker (5-min) | Result changes on 1-minute data |
|---|---|---|---|---|---|
| CRT | 183 | 0 | 183 of 183 | 183 of 183 | 0 of 100 |
| Ore's model | 38 | 0 | 38 of 38 | 38 of 38 | 0 of 14 |
| IRL/ERL | 51 | 0 | 51 of 51 | 51 of 51 | 0 of 18 |
| Lingard | 22 | 0 | 22 of 22 | 22 of 22 | 0 of 11 |

## 2. Does each strategy work?

Win = reached the target (or profit). Chance = the win rate a coin-flip market would give with these stops and targets. Baselines on the same trades: the same trade taken the other way, and the same trade at a random time that week.

| Strategy | Trades | Win rate vs chance (z) | Avg R (95% range) | Total R | Same trade other way | Random time | Years positive | Without top 5 |
|---|---|---|---|---|---|---|---|---|
| CRT | 183 | 30% vs 15% (z +6.0) | +0.51 (+0.01 to +1.09) | +92.7 | -0.06 | -0.09 | 2 of 2 | +0.00 |
| Ore's model | 38 | 32% vs 25% (z +0.9) | +0.26 (-0.26 to +0.89) | +10.0 | -0.14 | -0.31 | 2 of 2 | -0.15 |
| IRL/ERL | 51 | 35% vs 25% (z +1.7) | +0.34 (-0.15 to +0.85) | +17.3 | -0.26 | -0.47 | 2 of 2 | +0.05 |
| Lingard | 22 | 23% vs 17% (z +0.8) | +0.32 (-0.73 to +1.42) | +7.1 | +0.32 | -0.64 | 2 of 2 | -1.00 |
| Toni (paused) | 446 | 29% vs 32% (z -1.5) | -0.12 (-0.26 to +0.03) | -51.9 | -0.24 | -0.03 | 0 of 2 | -0.20 |
| Order block (paused) | 34 | 18% vs 25% (z -1.0) | -0.31 (-0.76 to +0.26) | -10.4 | +0.27 | -0.38 | 0 of 2 | -0.88 |

## 3. Why trades lost and won

Every trade's price path after the fill (finest data available).

### CRT: 183 trades, 55 won

| Outcome | Trades | Share | Avg R |
|---|---|---|---|
| A stopped, then target reached | 28 | 15% | -1.00 |
| B reached +1R first | 22 | 12% | -1.00 |
| C reached +0.5-1R | 21 | 11% | -1.00 |
| D never worked | 17 | 9% | -1.00 |
| E time stop / breakeven | 1 | 1% | -0.30 |
| F instant | 39 | 21% | -1.00 |
| win: clean | 30 | 16% | +3.90 |
| win: rough (went below -0.5R first) | 25 | 14% | +4.13 |

| Condition at the decision | Trades | Win rate | Avg R | vs strategy |
|---|---|---|---|---|
| pair: USDCHF | 18 | 11% | -0.59 | -1.10 |
| setup type: E5-S1p-M1_T3 | 17 | 12% | -0.57 | -1.08 |
| pair: EURNZD | 17 | 24% | -0.32 | -0.82 |
| news day (US high impact) | 15 | 20% | -0.30 | -0.81 |
| stop size in H1 ATRs: middle third | 61 | 20% | -0.26 | -0.77 |
| pair: EURUSD | 26 | 19% | -0.25 | -0.76 |
| hours from decision to fill: middle third | 70 | 23% | -0.19 | -0.70 |
| session: New York 12-17 | 91 | 26% | -0.19 | -0.70 |
| ICT killzone: yes | 59 | 22% | -0.11 | -0.62 |
| setup type: E3-S1a-M1_T3 | 43 | 28% | -0.03 | -0.54 |
| day: Wed | 42 | 19% | +0.07 | -0.44 |
| stop size in H1 ATRs: highest third | 61 | 41% | +0.09 | -0.42 |
| spread as share of risk: highest third | 61 | 26% | +0.19 | -0.31 |
| volatility (H1 ATR vs last 250 h): middle third | 61 | 33% | +0.21 | -0.29 |
| D1 trend: against | 69 | 35% | +0.35 | -0.16 |
| day: Mon | 44 | 32% | +0.36 | -0.14 |
| spread as share of risk: lowest third | 61 | 34% | +0.37 | -0.13 |
| pair: GBPUSD | 31 | 29% | +0.41 | -0.10 |
| weekly structure agrees: yes | 183 | 30% | +0.51 | +0.00 |
| pair: EURCAD | 22 | 32% | +0.54 | +0.03 |
| volatility (H1 ATR vs last 250 h): highest third | 61 | 30% | +0.57 | +0.06 |
| hours from decision to fill: highest third | 52 | 33% | +0.58 | +0.08 |
| D1 trend: with | 114 | 27% | +0.60 | +0.09 |
| day: Tue | 38 | 32% | +0.63 | +0.12 |
| volatility (H1 ATR vs last 250 h): lowest third | 61 | 28% | +0.73 | +0.23 |
| pair: AUDJPY | 24 | 42% | +0.78 | +0.28 |
| ICT killzone: no | 124 | 34% | +0.80 | +0.30 |
| day: Thu | 33 | 36% | +0.82 | +0.31 |
| day: Fri | 26 | 35% | +0.89 | +0.38 |
| spread as share of risk: middle third | 61 | 30% | +0.95 | +0.45 |
| session: late 17-24 | 53 | 40% | +1.17 | +0.66 |
| session: London 07-12 | 39 | 26% | +1.23 | +0.73 |
| hours from decision to fill: lowest third | 61 | 36% | +1.24 | +0.74 |
| pair: XAUUSD | 45 | 40% | +1.60 | +1.09 |
| stop size in H1 ATRs: lowest third | 61 | 30% | +1.69 | +1.18 |
| setup type: E2-S2-M1_T3 | 19 | 21% | +3.16 | +2.65 |

### Ore's model: 38 trades, 12 won

| Outcome | Trades | Share | Avg R |
|---|---|---|---|
| A stopped, then target reached | 9 | 24% | -1.00 |
| B reached +1R first | 6 | 16% | -1.00 |
| C reached +0.5-1R | 3 | 8% | -1.00 |
| D never worked | 4 | 11% | -1.00 |
| F instant | 4 | 11% | -1.00 |
| win: clean | 5 | 13% | +3.00 |
| win: rough (went below -0.5R first) | 7 | 18% | +3.00 |

| Condition at the decision | Trades | Win rate | Avg R | vs strategy |
|---|---|---|---|---|
| weekly structure agrees: yes | 26 | 27% | +0.08 | -0.19 |
| setup type: OB | 25 | 32% | +0.28 | +0.02 |
| ICT killzone: no | 28 | 32% | +0.29 | +0.02 |
| H4 IRL/ERL agrees: yes | 31 | 35% | +0.42 | +0.16 |

### IRL/ERL: 51 trades, 18 won

| Outcome | Trades | Share | Avg R |
|---|---|---|---|
| A stopped, then target reached | 5 | 10% | -1.00 |
| B reached +1R first | 12 | 24% | -1.00 |
| C reached +0.5-1R | 8 | 16% | -1.00 |
| D never worked | 5 | 10% | -1.00 |
| E time stop / breakeven | 1 | 2% | -0.02 |
| F instant | 2 | 4% | -1.00 |
| win: clean | 13 | 25% | +2.94 |
| win: rough (went below -0.5R first) | 5 | 10% | +2.23 |

| Condition at the decision | Trades | Win rate | Avg R | vs strategy |
|---|---|---|---|---|
| session: New York 12-17 | 16 | 19% | -0.41 | -0.75 |
| volatility (H1 ATR vs last 250 h): highest third | 17 | 24% | -0.07 | -0.41 |
| spread as share of risk: lowest third | 17 | 24% | -0.02 | -0.36 |
| hours from decision to fill: highest third | 17 | 29% | +0.11 | -0.23 |
| stop size in H1 ATRs: lowest third | 17 | 29% | +0.18 | -0.16 |
| stop size in H1 ATRs: middle third | 17 | 29% | +0.18 | -0.16 |
| hours from decision to fill: lowest third | 18 | 33% | +0.19 | -0.15 |
| setup type: 2-candle | 37 | 35% | +0.29 | -0.05 |
| weekly structure agrees: yes | 33 | 36% | +0.31 | -0.03 |
| H4 IRL/ERL agrees: yes | 51 | 35% | +0.34 | +0.00 |
| weekly structure agrees: no | 18 | 33% | +0.39 | +0.05 |
| spread as share of risk: highest third | 17 | 35% | +0.41 | +0.07 |
| ICT killzone: no | 38 | 39% | +0.48 | +0.14 |
| volatility (H1 ATR vs last 250 h): lowest third | 17 | 41% | +0.50 | +0.16 |
| volatility (H1 ATR vs last 250 h): middle third | 17 | 41% | +0.59 | +0.25 |
| spread as share of risk: middle third | 17 | 47% | +0.63 | +0.29 |
| stop size in H1 ATRs: highest third | 17 | 47% | +0.66 | +0.33 |
| hours from decision to fill: middle third | 16 | 44% | +0.75 | +0.42 |
| session: London 07-12 | 16 | 69% | +1.69 | +1.35 |

### Lingard: 22 trades, 5 won

| Outcome | Trades | Share | Avg R |
|---|---|---|---|
| A stopped, then target reached | 3 | 14% | -1.00 |
| B reached +1R first | 4 | 18% | -1.00 |
| C reached +0.5-1R | 2 | 9% | -1.00 |
| D never worked | 6 | 27% | -1.00 |
| F instant | 2 | 9% | -1.00 |
| win: clean | 4 | 18% | +4.78 |
| win: rough (went below -0.5R first) | 1 | 5% | +5.00 |

| Condition at the decision | Trades | Win rate | Avg R | vs strategy |
|---|---|---|---|---|
| setup type: first pullback | 22 | 23% | +0.32 | +0.00 |

### Toni (paused): 446 trades, 129 won

| Outcome | Trades | Share | Avg R |
|---|---|---|---|
| A stopped, then target reached | 134 | 30% | -1.00 |
| B reached +1R first | 40 | 9% | -1.00 |
| C reached +0.5-1R | 27 | 6% | -1.00 |
| D never worked | 31 | 7% | -1.00 |
| F instant | 85 | 19% | -1.00 |
| win: clean | 83 | 19% | +2.03 |
| win: rough (went below -0.5R first) | 46 | 10% | +2.11 |

| Condition at the decision | Trades | Win rate | Avg R | vs strategy |
|---|---|---|---|---|
| pair: USDCHF | 50 | 14% | -0.63 | -0.52 |
| day: Fri | 77 | 22% | -0.44 | -0.32 |
| session: Asia 00-07 UTC | 102 | 21% | -0.42 | -0.30 |
| pair: EURUSD | 44 | 23% | -0.41 | -0.29 |
| pair: XAUUSD | 50 | 22% | -0.36 | -0.25 |
| day: Mon | 82 | 24% | -0.34 | -0.22 |
| hours from decision to fill: highest third | 149 | 22% | -0.26 | -0.15 |
| stop size in H1 ATRs: lowest third | 149 | 15% | -0.22 | -0.11 |
| volatility (H1 ATR vs last 250 h): middle third | 148 | 27% | -0.22 | -0.10 |
| spread as share of risk: lowest third | 149 | 34% | -0.22 | -0.10 |
| spread as share of risk: middle third | 148 | 28% | -0.22 | -0.10 |
| day: Thu | 92 | 25% | -0.21 | -0.10 |
| volatility (H1 ATR vs last 250 h): highest third | 149 | 22% | -0.17 | -0.05 |
| session: New York 12-17 | 111 | 26% | -0.16 | -0.04 |
| day: Wed | 87 | 29% | -0.13 | -0.02 |
| pair: AUDJPY | 62 | 32% | -0.13 | -0.01 |
| pair: EURCAD | 59 | 29% | -0.09 | +0.02 |
| stop size in H1 ATRs: middle third | 148 | 30% | -0.07 | +0.05 |
| stop size in H1 ATRs: highest third | 149 | 42% | -0.06 | +0.06 |
| hours from decision to fill: middle third | 147 | 30% | -0.05 | +0.06 |
| pair: GBPAUD | 60 | 33% | -0.04 | +0.07 |
| hours from decision to fill: lowest third | 150 | 35% | -0.03 | +0.08 |
| session: late 17-24 | 146 | 32% | +0.02 | +0.13 |
| volatility (H1 ATR vs last 250 h): lowest third | 149 | 38% | +0.04 | +0.15 |
| session: London 07-12 | 87 | 37% | +0.06 | +0.18 |
| pair: GBPUSD | 53 | 26% | +0.08 | +0.19 |
| spread as share of risk: highest third | 149 | 25% | +0.09 | +0.20 |
| news day (US high impact) | 53 | 36% | +0.11 | +0.22 |
| day: Tue | 99 | 41% | +0.35 | +0.46 |
| pair: EURNZD | 68 | 44% | +0.41 | +0.52 |

### Order block (paused): 34 trades, 6 won

| Outcome | Trades | Share | Avg R |
|---|---|---|---|
| A stopped, then target reached | 9 | 26% | -1.00 |
| B reached +1R first | 4 | 12% | -1.00 |
| C reached +0.5-1R | 2 | 6% | -1.00 |
| D never worked | 9 | 26% | -1.00 |
| F instant | 4 | 12% | -1.00 |
| win: clean | 5 | 15% | +3.00 |
| win: rough (went below -0.5R first) | 1 | 3% | +2.61 |

| Condition at the decision | Trades | Win rate | Avg R | vs strategy |
|---|---|---|---|---|

## 4. Weak spots: skipping a group, judged by the spec v60 rule (replay)

| Strategy | Skip | Trades skipped | Their avg R | Passes |
|---|---|---|---|---|
| CRT | session: New York 12-17 | 91 | -0.19 | no |
| CRT | day: Wed | 42 | +0.07 | no |
| CRT | news day (US high impact) | 15 | -0.30 | no |
| CRT | volatility (H1 ATR vs last 250 h): middle third | 61 | +0.21 | no |
| CRT | stop size in H1 ATRs: middle third | 61 | -0.26 | no |
| CRT | stop size in H1 ATRs: highest third | 61 | +0.09 | no |
| CRT | spread as share of risk: highest third | 61 | +0.19 | no |
| CRT | hours from decision to fill: middle third | 70 | -0.19 | no |
| CRT | pair: EURNZD | 17 | -0.32 | no |
| CRT | pair: EURUSD | 26 | -0.25 | no |
| CRT | pair: USDCHF | 18 | -0.59 | no |
| CRT | setup type: E3-S1a-M1_T3 | 43 | -0.03 | no |
| CRT | setup type: E5-S1p-M1_T3 | 17 | -0.57 | no |
| CRT | ICT killzone: yes | 59 | -0.11 | no |
| IRL/ERL | session: New York 12-17 | 16 | -0.41 | no |
| IRL/ERL | volatility (H1 ATR vs last 250 h): highest third | 17 | -0.07 | no |
| IRL/ERL | spread as share of risk: lowest third | 17 | -0.02 | no |
