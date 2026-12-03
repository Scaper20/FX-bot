# Spec v80: daily candle stories vs the next day

Pre-registered: `docs/spec-v80-candle-stories.md`. 30,689 valid daily candles, 24 markets, 2021-11-30 to 2026-11-27 (GMT+0 days, Sunday joined to Monday).
All days: next day takes today's high or low 48.2% of the time (each side); next day's low comes before its high 50.7%.

## Part A: daily candles (D1)

O1 = next close-to-close move in the claimed direction, ATR units, drift removed. O2 = next day takes the claimed-side extreme, minus the rate expected for that distance. t clustered by date; pass = t >= 3, same sign in all 4 market sets and both halves, n >= 150.

| Story | Claim | n | O1 mean | O1 t | O1 after spread | O2 excess | O2 t | Takes it | 3-day | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| bullish marubozu | up | 982 | -0.080 | -2.4 | -0.104 | -0.6 pts | +0.0 | 86% | -0.066 | no |
| bearish marubozu | down | 700 | -0.031 | -1.5 | -0.058 | -1.3 pts | -1.1 | 85% | -0.035 | no |
| strong bullish body | up | 4165 | -0.013 | -0.6 | -0.038 | +1.4 pts | +1.6 | 77% | -0.045 | no |
| strong bearish body | down | 3793 | -0.004 | -0.3 | -0.030 | +2.8 pts | +2.7 | 76% | -0.002 | no |
| dragonfly doji | up | 131 | +0.043 | +1.4 | +0.017 | +4.0 pts | +1.1 | 89% | +0.048 | no |
| gravestone doji | down | 99 | +0.008 | -0.0 | -0.020 | -3.7 pts | -0.9 | 82% | +0.093 | no |
| hammer | up | 478 | +0.001 | +0.0 | -0.025 | +6.3 pts | +3.4 | 79% | -0.075 | O2 PASS |
| hanging man | down | 494 | -0.050 | -1.7 | -0.077 | -3.0 pts | -1.4 | 26% | +0.027 | no |
| shooting star | down | 402 | +0.015 | -0.2 | -0.011 | +4.7 pts | +1.7 | 78% | -0.092 | no |
| inverted hammer | up | 380 | +0.008 | +0.4 | -0.019 | -0.4 pts | -0.0 | 29% | +0.142 | no |
| outside day, closed up | up | 1582 | -0.011 | -0.5 | -0.038 | +0.9 pts | +0.2 | 66% | -0.014 | no |
| outside day, closed down | down | 1739 | -0.008 | +0.8 | -0.034 | +2.1 pts | +2.6 | 64% | -0.018 | no |
| swept yesterday's low, closed back inside | up | 4851 | +0.004 | +0.5 | -0.022 | +1.9 pts | +3.1 | 60% | -0.006 | no |
| swept yesterday's high, closed back inside | down | 5080 | -0.018 | -1.3 | -0.045 | -0.7 pts | +0.1 | 57% | -0.050 | no |
| swept yesterday's low, closed inside its body | up | 2288 | -0.011 | -1.0 | -0.037 | +1.6 pts | +1.5 | 65% | -0.025 | no |
| swept yesterday's high, closed inside its body | down | 2405 | -0.014 | -1.8 | -0.040 | +0.1 pts | -0.1 | 63% | -0.047 | no |
| closed above yesterday's high | up | 7690 | -0.034 | -2.0 | -0.060 | +0.0 pts | +1.1 | 70% | -0.044 | no |
| closed below yesterday's low | down | 6791 | -0.016 | -0.9 | -0.042 | +0.9 pts | +1.4 | 67% | -0.018 | no |
| bullish engulfing | up | 1820 | +0.016 | +0.3 | -0.012 | +1.7 pts | +0.9 | 72% | -0.033 | no |
| bearish engulfing | down | 1636 | +0.003 | +0.1 | -0.023 | +3.1 pts | +2.5 | 71% | +0.023 | no |
| bullish harami | up | 1434 | -0.000 | +0.4 | -0.026 | +0.2 pts | +0.8 | 64% | +0.027 | no |
| bearish harami | down | 1678 | -0.016 | -0.7 | -0.042 | -0.2 pts | +0.2 | 62% | -0.006 | no |
| piercing line | up | 905 | +0.004 | +0.2 | -0.021 | +0.6 pts | +1.2 | 69% | +0.035 | no |
| dark cloud cover | down | 963 | +0.004 | -0.1 | -0.022 | +1.6 pts | +1.5 | 69% | +0.014 | no |
| tweezer bottom | up | 1276 | +0.039 | +1.1 | +0.013 | +4.0 pts | +2.6 | 70% | +0.004 | no |
| tweezer top | down | 1461 | +0.021 | +0.5 | -0.005 | +1.0 pts | +1.3 | 64% | +0.017 | no |
| morning star | up | 563 | -0.024 | -1.2 | -0.050 | -0.4 pts | -0.2 | 70% | -0.033 | no |
| evening star | down | 572 | -0.007 | -0.5 | -0.034 | +4.0 pts | +2.1 | 72% | -0.027 | no |
| three white soldiers | up | 212 | -0.026 | -0.4 | -0.049 | +0.1 pts | +0.1 | 79% | +0.050 | no |
| three black crows | down | 164 | +0.048 | -0.4 | +0.021 | +5.5 pts | +1.3 | 81% | +0.146 | no |
| three inside up | up | 337 | -0.049 | -1.2 | -0.074 | -0.5 pts | -0.4 | 72% | -0.008 | no |
| three inside down | down | 361 | +0.047 | +0.8 | +0.021 | +3.5 pts | +1.0 | 70% | +0.023 | no |
| three outside up | up | 946 | -0.072 | -2.7 | -0.099 | -2.4 pts | -1.3 | 65% | -0.072 | no |
| three outside down | down | 823 | -0.016 | -1.5 | -0.043 | +0.1 pts | -0.7 | 63% | +0.011 | no |

Neutral / volatility stories: O4 = next range minus the market's average range (ATR units).

| Story | n | O4 mean | t | main | fresh | other | new | half 1 | half 2 | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| bullish marubozu (dir up) | 982 | +0.029 | +1.4 | +0.05 | +0.08 | +0.06 | +0.01 | +0.01 | +0.04 | no |
| bearish marubozu (dir down) | 700 | +0.086 | +1.4 | +0.16 | -0.11 | +0.03 | +0.12 | +0.07 | +0.10 | no |
| strong bullish body (dir up) | 4165 | -0.010 | -0.7 | +0.03 | +0.03 | -0.02 | -0.02 | +0.01 | -0.03 | no |
| strong bearish body (dir down) | 3793 | +0.049 | +2.0 | +0.00 | -0.02 | +0.08 | +0.05 | +0.01 | +0.09 | no |
| doji | 1284 | -0.020 | -1.3 | +0.04 | +0.03 | -0.05 | -0.03 | -0.04 | -0.00 | no |
| long-legged doji | 1693 | -0.044 | -2.4 | -0.02 | -0.01 | -0.04 | -0.05 | -0.04 | -0.05 | no |
| dragonfly doji (dir up) | 131 | -0.036 | -2.0 | -0.04 | -0.13 | -0.05 | -0.01 | -0.08 | -0.02 | no |
| gravestone doji (dir down) | 99 | +0.071 | +0.5 | +0.16 | -0.02 | +0.43 | -0.02 | +0.03 | +0.12 | no |
| spinning top | 6682 | -0.025 | -1.1 | +0.03 | +0.01 | -0.02 | -0.04 | -0.02 | -0.03 | no |
| hammer (dir up) | 478 | -0.014 | -1.3 | -0.09 | -0.00 | -0.01 | -0.01 | -0.04 | +0.01 | no |
| hanging man (dir down) | 494 | -0.019 | -0.8 | -0.05 | +0.17 | -0.02 | -0.03 | -0.02 | -0.02 | no |
| shooting star (dir down) | 402 | -0.013 | -0.4 | -0.02 | +0.01 | -0.02 | -0.01 | -0.01 | -0.01 | no |
| inverted hammer (dir up) | 380 | +0.022 | +0.8 | -0.07 | +0.05 | -0.00 | +0.04 | -0.03 | +0.07 | no |
| big day (>= 1.5 ATR) | 3577 | +0.277 | +9.6 | +0.34 | +0.21 | +0.27 | +0.28 | +0.21 | +0.34 | PASS |
| small day (<= 0.6 ATR) | 3977 | -0.164 | -12.5 | -0.14 | -0.11 | -0.16 | -0.18 | -0.14 | -0.18 | PASS |
| NR4 | 7920 | -0.072 | -4.5 | -0.06 | -0.06 | -0.06 | -0.08 | -0.08 | -0.07 | PASS |
| NR7 | 4544 | -0.096 | -6.4 | -0.07 | -0.06 | -0.09 | -0.11 | -0.09 | -0.10 | PASS |
| widest of 7 (WR7) | 4482 | +0.158 | +5.9 | +0.20 | +0.10 | +0.14 | +0.16 | +0.13 | +0.19 | PASS |
| inside day | 4387 | +0.003 | +0.3 | -0.02 | +0.01 | -0.05 | +0.02 | -0.03 | +0.03 | no |
| outside day, closed up (dir up) | 1582 | +0.037 | +1.2 | -0.01 | -0.00 | +0.05 | +0.05 | +0.03 | +0.04 | no |
| outside day, closed down (dir down) | 1739 | +0.051 | +1.4 | +0.04 | +0.05 | +0.04 | +0.05 | +0.04 | +0.06 | no |
| swept yesterday's low, closed back inside (dir up) | 4851 | -0.027 | -1.6 | -0.04 | -0.03 | -0.01 | -0.03 | -0.03 | -0.02 | no |
| swept yesterday's high, closed back inside (dir down) | 5080 | -0.037 | -2.3 | -0.02 | -0.02 | -0.01 | -0.05 | -0.03 | -0.04 | no |
| swept yesterday's low, closed inside its body (dir up) | 2288 | -0.017 | -0.3 | -0.03 | -0.03 | -0.03 | -0.01 | -0.01 | -0.02 | no |
| swept yesterday's high, closed inside its body (dir down) | 2405 | -0.031 | -2.0 | +0.03 | -0.01 | -0.02 | -0.05 | -0.03 | -0.04 | no |
| closed above yesterday's high (dir up) | 7690 | -0.005 | +0.2 | +0.04 | +0.05 | -0.01 | -0.02 | -0.01 | -0.00 | no |
| closed below yesterday's low (dir down) | 6791 | +0.048 | +1.1 | -0.00 | -0.04 | +0.05 | +0.07 | +0.02 | +0.07 | no |
| bullish engulfing (dir up) | 1820 | +0.005 | -0.2 | +0.02 | -0.01 | +0.02 | -0.00 | -0.01 | +0.02 | no |
| bearish engulfing (dir down) | 1636 | +0.018 | +0.7 | -0.01 | -0.03 | +0.01 | +0.03 | +0.01 | +0.02 | no |
| bullish harami (dir up) | 1434 | -0.037 | -2.0 | -0.13 | +0.00 | -0.02 | -0.04 | -0.04 | -0.04 | no |
| bearish harami (dir down) | 1678 | -0.016 | -0.6 | +0.03 | +0.09 | +0.04 | -0.05 | -0.01 | -0.02 | no |
| piercing line (dir up) | 905 | -0.013 | -0.2 | -0.08 | -0.04 | -0.00 | -0.00 | -0.03 | +0.00 | no |
| dark cloud cover (dir down) | 963 | +0.205 | +1.0 | +0.03 | +0.08 | +0.00 | +0.31 | +0.01 | +0.40 | no |
| tweezer bottom (dir up) | 1276 | -0.045 | -1.8 | -0.04 | +0.03 | -0.01 | -0.07 | -0.05 | -0.04 | no |
| tweezer top (dir down) | 1461 | -0.033 | -1.1 | +0.11 | -0.05 | +0.00 | -0.06 | -0.05 | -0.02 | no |
| morning star (dir up) | 563 | +0.012 | +1.1 | -0.04 | -0.02 | -0.03 | +0.04 | -0.01 | +0.04 | no |
| evening star (dir down) | 572 | +0.053 | +2.6 | +0.02 | +0.03 | +0.11 | +0.04 | +0.02 | +0.09 | no |
| three white soldiers (dir up) | 212 | +0.069 | -0.0 | -0.03 | -0.02 | -0.01 | +0.13 | +0.21 | -0.10 | no |
| three black crows (dir down) | 164 | +0.153 | +2.2 | +0.29 | -0.18 | +0.32 | +0.13 | +0.07 | +0.24 | no |
| three inside up (dir up) | 337 | -0.023 | -0.5 | -0.15 | +0.05 | -0.04 | -0.01 | -0.03 | -0.01 | no |
| three inside down (dir down) | 361 | +0.071 | +2.4 | -0.08 | -0.01 | +0.14 | +0.08 | +0.04 | +0.11 | no |
| three outside up (dir up) | 946 | -0.038 | -1.1 | -0.00 | -0.06 | -0.05 | -0.04 | -0.03 | -0.05 | no |
| three outside down (dir down) | 823 | +0.036 | +1.3 | +0.04 | -0.05 | +0.02 | +0.05 | -0.02 | +0.09 | no |

### Which extreme does the next day make first? (report only)

| Story | n | next day's low came first |
|---|---|---|
| bullish marubozu | 982 | 45.0% |
| bearish marubozu | 700 | 50.9% |
| strong bullish body | 4165 | 49.0% |
| strong bearish body | 3793 | 52.1% |
| doji | 1284 | 48.4% |
| long-legged doji | 1693 | 50.9% |
| dragonfly doji | 131 | 60.3% |
| gravestone doji | 99 | 49.5% |
| spinning top | 6682 | 52.1% |
| hammer | 478 | 51.3% |
| hanging man | 494 | 55.3% |
| shooting star | 402 | 48.0% |
| inverted hammer | 380 | 50.0% |
| big day (>= 1.5 ATR) | 3577 | 49.5% |
| small day (<= 0.6 ATR) | 3977 | 51.7% |
| NR4 | 7920 | 51.9% |
| NR7 | 4544 | 52.2% |
| widest of 7 (WR7) | 4482 | 49.7% |
| inside day | 4387 | 50.2% |
| outside day, closed up | 1582 | 49.5% |
| outside day, closed down | 1739 | 51.9% |
| swept yesterday's low, closed back inside | 4851 | 51.7% |
| swept yesterday's high, closed back inside | 5080 | 51.5% |
| swept yesterday's low, closed inside its body | 2288 | 51.8% |
| swept yesterday's high, closed inside its body | 2405 | 51.1% |
| closed above yesterday's high | 7690 | 47.9% |
| closed below yesterday's low | 6791 | 52.7% |
| bullish engulfing | 1820 | 51.3% |
| bearish engulfing | 1636 | 49.4% |
| bullish harami | 1434 | 52.0% |
| bearish harami | 1678 | 52.3% |
| piercing line | 905 | 52.5% |
| dark cloud cover | 963 | 52.5% |
| tweezer bottom | 1276 | 54.9% |
| tweezer top | 1461 | 47.8% |
| morning star | 563 | 47.6% |
| evening star | 572 | 53.7% |
| three white soldiers | 212 | 42.5% |
| three black crows | 164 | 57.3% |
| three inside up | 337 | 45.7% |
| three inside down | 361 | 51.0% |
| three outside up | 946 | 46.1% |
| three outside down | 823 | 53.1% |

## Part B: story of the latest finished D1 candle vs live-strategy trades

Stories that passed O1 or O2 in Part A: hammer. Rule: skip trades against the story only if kept trades beat all trades in both halves and the skipped trades lose in total.

| Story (latest finished day) | Trades with it | agree n / avg R | against n / avg R | all trades avg R h1 / h2 | kept avg R h1 / h2 | skipped total R | Passes |
|---|---|---|---|---|---|---|---|
| hammer | 6 | 1 / -0.45 | 5 / +0.70 | +0.566 / +0.357 | +0.544 / +0.368 | +3.5 | no |

647 active-strategy fills (v61 replay, engine v2.13 rules, 8 live pairs, Jun 2022 - Nov 2026), all strategies avg R +0.435.

Post-hoc (not pre-registered, report only): the five stories with the largest |t| on O1.

| Story (latest finished day) | Trades with it | agree n / avg R | against n / avg R | all trades avg R h1 / h2 | kept avg R h1 / h2 | skipped total R | Passes |
|---|---|---|---|---|---|---|---|
| three_outside_up | 19 | 13 / +0.99 | 6 / +1.47 | +0.566 / +0.357 | +0.579 / +0.334 | +8.8 | no |
| marubozu_bull | 34 | 15 / +0.36 | 19 / +1.45 | +0.566 / +0.357 | +0.467 / +0.368 | +27.5 | no |
| breakout_up | 195 | 103 / +0.57 | 92 / +0.65 | +0.566 / +0.357 | +0.485 / +0.347 | +60.2 | no |
| crt_bear_body | 42 | 28 / +0.20 | 14 / -0.55 | +0.566 / +0.357 | +0.589 / +0.379 | -7.7 | yes |
| hanging_man | 7 | 5 / -1.00 | 2 / -1.00 | +0.566 / +0.357 | +0.579 / +0.357 | -2.0 | no |

647 active-strategy fills (v61 replay, engine v2.13 rules, 8 live pairs, Jun 2022 - Nov 2026), all strategies avg R +0.435.

## Post-hoc check (D1): claimed side minus opposite side

A bigger next candle takes both extremes more often, which can make O2 look good. Here the claimed-side excess minus the opposite-side excess (points) removes that. Same consistency rule; report only.

| Story | n | claimed side | opposite side | net | t | consistent and t >= 3 | claimed side made first | t |
|---|---|---|---|---|---|---|---|---|
| bullish marubozu | 982 | -0.6 | -2.4 | +1.8 | +1.6 | no | 55.0% | +2.4 |
| bearish marubozu | 700 | -1.3 | -3.2 | +1.9 | -0.0 | no | 50.9% | +0.9 |
| strong bullish body | 4165 | +1.4 | -2.6 | +4.0 | +2.5 | no | 51.0% | +0.6 |
| strong bearish body | 3793 | +2.8 | -1.9 | +4.7 | +3.0 | yes | 52.1% | +1.6 |
| dragonfly doji | 131 | +4.0 | -2.8 | +6.8 | +1.2 | no | 39.7% | -2.4 |
| gravestone doji | 99 | -3.7 | -0.3 | -3.4 | -0.3 | no | 49.5% | +0.0 |
| hammer | 478 | +6.3 | -1.1 | +7.4 | +2.2 | no | 48.7% | -1.1 |
| hanging man | 494 | -3.0 | +2.6 | -5.6 | -1.9 | no | 55.3% | +2.4 |
| shooting star | 402 | +4.7 | -1.5 | +6.2 | +1.0 | no | 48.0% | -1.0 |
| inverted hammer | 380 | -0.4 | +1.1 | -1.5 | -0.3 | no | 50.0% | -0.2 |
| outside day, closed up | 1582 | +0.9 | -0.6 | +1.5 | +0.9 | no | 50.5% | +0.1 |
| outside day, closed down | 1739 | +2.1 | -1.6 | +3.7 | +2.8 | no | 51.9% | -0.3 |
| swept yesterday's low, closed back inside | 4851 | +1.9 | -0.5 | +2.4 | +2.4 | no | 48.3% | -2.2 |
| swept yesterday's high, closed back inside | 5080 | -0.7 | +0.8 | -1.5 | -0.5 | no | 51.5% | +1.5 |
| swept yesterday's low, closed inside its body | 2288 | +1.6 | +0.1 | +1.5 | +0.9 | no | 48.2% | -0.9 |
| swept yesterday's high, closed inside its body | 2405 | +0.1 | +1.0 | -1.0 | -0.9 | no | 51.1% | +0.8 |
| closed above yesterday's high | 7690 | +0.0 | -1.4 | +1.4 | +1.8 | no | 52.1% | +1.3 |
| closed below yesterday's low | 6791 | +0.9 | -0.7 | +1.6 | +1.8 | no | 52.7% | +1.6 |
| bullish engulfing | 1820 | +1.7 | -4.2 | +5.9 | +2.9 | no | 48.7% | -0.1 |
| bearish engulfing | 1636 | +3.1 | -2.0 | +5.1 | +2.2 | no | 49.4% | -0.6 |
| bullish harami | 1434 | +0.2 | -0.7 | +0.9 | +1.0 | no | 48.0% | -1.4 |
| bearish harami | 1678 | -0.2 | -0.4 | +0.2 | -0.1 | no | 52.3% | +1.5 |
| piercing line | 905 | +0.6 | -0.9 | +1.5 | +1.3 | no | 47.5% | -1.3 |
| dark cloud cover | 963 | +1.6 | -1.3 | +3.0 | +1.3 | no | 52.5% | +1.4 |
| tweezer bottom | 1276 | +4.0 | -4.0 | +8.0 | +2.7 | no | 45.1% | -2.0 |
| tweezer top | 1461 | +1.0 | -1.9 | +2.9 | +1.4 | no | 47.8% | -1.0 |
| morning star | 563 | -0.4 | -1.3 | +0.9 | +0.1 | no | 52.4% | +1.5 |
| evening star | 572 | +4.0 | +0.2 | +3.8 | +0.8 | no | 53.7% | +1.6 |
| three white soldiers | 212 | +0.1 | +0.1 | -0.1 | +0.3 | no | 57.5% | +1.5 |
| three black crows | 164 | +5.5 | -2.3 | +7.7 | +0.6 | no | 57.3% | +2.7 |
| three inside up | 337 | -0.5 | +0.8 | -1.3 | -0.5 | no | 54.3% | +1.9 |
| three inside down | 361 | +3.5 | -1.3 | +4.8 | +0.8 | no | 51.0% | +0.2 |
| three outside up | 946 | -2.4 | +0.2 | -2.6 | -1.0 | no | 53.9% | +2.9 |
| three outside down | 823 | +0.1 | -0.5 | +0.6 | -0.7 | no | 53.1% | +1.7 |

## Post-hoc check (H4): claimed side minus opposite side

A bigger next candle takes both extremes more often, which can make O2 look good. Here the claimed-side excess minus the opposite-side excess (points) removes that. Same consistency rule; report only.

| Story | n | claimed side | opposite side | net | t | consistent and t >= 3 |
|---|---|---|---|---|---|---|
| bullish marubozu | 4676 | +1.6 | -1.9 | +3.5 | +4.7 | yes |
| bearish marubozu | 3933 | +1.1 | -1.8 | +2.9 | +1.2 | no |
| strong bullish body | 20057 | +1.8 | -1.9 | +3.7 | +5.6 | yes |
| strong bearish body | 18743 | +3.1 | -2.0 | +5.1 | +8.0 | yes |
| dragonfly doji | 1027 | +0.9 | -2.7 | +3.6 | +1.6 | no |
| gravestone doji | 670 | +1.5 | -0.7 | +2.2 | +0.7 | no |
| hammer | 2996 | +2.2 | -0.7 | +2.9 | +2.4 | no |
| hanging man | 3285 | -0.5 | -0.6 | +0.2 | -1.2 | no |
| shooting star | 2534 | +2.4 | -2.5 | +4.8 | +4.1 | no |
| inverted hammer | 2349 | -0.9 | -0.1 | -0.8 | -1.5 | no |
| outside day, closed up | 11321 | +5.5 | +0.3 | +5.1 | +5.8 | yes |
| outside day, closed down | 11776 | +5.3 | +0.1 | +5.2 | +6.3 | yes |
| swept yesterday's low, closed back inside | 25412 | +0.1 | -0.4 | +0.5 | +2.9 | no |
| swept yesterday's high, closed back inside | 25386 | +0.9 | -1.5 | +2.4 | +5.1 | yes |
| swept yesterday's low, closed inside its body | 12304 | +1.3 | -1.3 | +2.5 | +3.8 | yes |
| swept yesterday's high, closed inside its body | 12370 | +1.6 | -2.0 | +3.6 | +4.3 | yes |
| closed above yesterday's high | 39133 | +2.3 | -0.4 | +2.7 | +2.2 | no |
| closed below yesterday's low | 35891 | +3.4 | -0.1 | +3.5 | +4.0 | yes |
| bullish engulfing | 10004 | +3.7 | -0.3 | +4.0 | +6.3 | yes |
| bearish engulfing | 9345 | +4.1 | -1.4 | +5.5 | +7.7 | yes |
| bullish harami | 7599 | +0.7 | -2.9 | +3.6 | +5.6 | yes |
| bearish harami | 8400 | -0.5 | -2.4 | +1.9 | +2.5 | no |
| piercing line | 4112 | +2.1 | -1.6 | +3.7 | +4.4 | no |
| dark cloud cover | 4068 | +1.7 | -0.9 | +2.5 | +1.2 | no |
| tweezer bottom | 6870 | +0.8 | -1.0 | +1.7 | +2.5 | no |
| tweezer top | 7549 | +1.2 | -3.4 | +4.5 | +6.2 | yes |
| morning star | 2813 | +4.1 | -2.2 | +6.3 | +4.5 | yes |
| evening star | 3020 | +3.7 | -1.6 | +5.2 | +3.5 | yes |
| three white soldiers | 926 | -1.8 | -0.9 | -0.9 | -2.7 | no |
| three black crows | 684 | +5.8 | -2.6 | +8.3 | +1.8 | no |
| three inside up | 1583 | +2.5 | -0.3 | +2.8 | +1.2 | no |
| three inside down | 1702 | +1.4 | +0.4 | +1.1 | +1.9 | no |
| three outside up | 4969 | +1.3 | -1.3 | +2.5 | +1.8 | no |
| three outside down | 4448 | +2.6 | -1.7 | +4.3 | +3.0 | yes |

## Part C: 4-hour candles (H4, report only)

O1 = next close-to-close move in the claimed direction, ATR units, drift removed. O2 = next day takes the claimed-side extreme, minus the rate expected for that distance. t clustered by date; pass = t >= 3, same sign in all 4 market sets and both halves, n >= 150.

| Story | Claim | n | O1 mean | O1 t | O1 after spread | O2 excess | O2 t | Takes it | 3-day | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| bullish marubozu | up | 4676 | -0.022 | -1.9 | -0.089 | +1.6 pts | +3.2 | 88% | -0.015 | O2 PASS |
| bearish marubozu | down | 3933 | -0.027 | -3.2 | -0.094 | +1.1 pts | +0.2 | 86% | -0.017 | O1 works in reverse |
| strong bullish body | up | 20057 | +0.001 | -2.3 | -0.067 | +1.8 pts | +3.3 | 76% | -0.002 | O2 PASS |
| strong bearish body | down | 18743 | +0.000 | -2.0 | -0.068 | +3.1 pts | +6.2 | 76% | -0.003 | O2 PASS |
| dragonfly doji | up | 1027 | +0.007 | +0.2 | -0.067 | +0.9 pts | +1.3 | 85% | -0.020 | no |
| gravestone doji | down | 670 | -0.069 | -2.1 | -0.139 | +1.5 pts | +1.3 | 87% | -0.036 | no |
| hammer | up | 2996 | -0.009 | -0.8 | -0.080 | +2.2 pts | +2.8 | 75% | +0.027 | no |
| hanging man | down | 3285 | +0.019 | +1.4 | -0.051 | -0.5 pts | -1.0 | 28% | +0.029 | no |
| shooting star | down | 2534 | +0.023 | +1.0 | -0.046 | +2.4 pts | +3.5 | 76% | +0.055 | no |
| inverted hammer | up | 2349 | -0.011 | -0.2 | -0.082 | -0.9 pts | -1.9 | 27% | +0.011 | no |
| outside day, closed up | up | 11321 | +0.017 | +2.0 | -0.054 | +5.5 pts | +9.6 | 67% | +0.018 | O2 PASS |
| outside day, closed down | down | 11776 | +0.007 | +0.9 | -0.063 | +5.3 pts | +8.1 | 64% | -0.006 | O2 PASS |
| swept yesterday's low, closed back inside | up | 25412 | -0.008 | +0.2 | -0.078 | +0.1 pts | +2.3 | 60% | -0.005 | no |
| swept yesterday's high, closed back inside | down | 25386 | -0.003 | +0.7 | -0.073 | +0.9 pts | +3.9 | 60% | -0.001 | O2 PASS |
| swept yesterday's low, closed inside its body | up | 12304 | -0.007 | +0.1 | -0.077 | +1.3 pts | +3.4 | 66% | -0.014 | O2 PASS |
| swept yesterday's high, closed inside its body | down | 12370 | -0.006 | -0.2 | -0.075 | +1.6 pts | +3.4 | 65% | -0.003 | O2 PASS |
| closed above yesterday's high | up | 39133 | -0.003 | -4.8 | -0.071 | +2.3 pts | +3.9 | 70% | -0.003 | O2 PASS |
| closed below yesterday's low | down | 35891 | -0.004 | -5.0 | -0.073 | +3.4 pts | +5.9 | 68% | +0.001 | O2 PASS |
| bullish engulfing | up | 10004 | +0.010 | +2.5 | -0.061 | +3.7 pts | +7.8 | 72% | +0.005 | O2 PASS |
| bearish engulfing | down | 9345 | +0.007 | +1.8 | -0.062 | +4.1 pts | +8.3 | 70% | +0.005 | O2 PASS |
| bullish harami | up | 7599 | -0.001 | +1.9 | -0.069 | +0.7 pts | +3.3 | 65% | +0.001 | no |
| bearish harami | down | 8400 | -0.011 | -0.4 | -0.079 | -0.5 pts | +0.4 | 62% | -0.044 | no |
| piercing line | up | 4112 | -0.012 | +0.8 | -0.080 | +2.1 pts | +4.0 | 70% | -0.025 | no |
| dark cloud cover | down | 4068 | -0.002 | -0.4 | -0.071 | +1.7 pts | +1.2 | 68% | -0.043 | no |
| tweezer bottom | up | 6870 | -0.005 | +1.5 | -0.073 | +0.8 pts | +1.7 | 66% | -0.014 | no |
| tweezer top | down | 7549 | +0.004 | +2.1 | -0.064 | +1.2 pts | +4.1 | 64% | -0.016 | O2 PASS |
| morning star | up | 2813 | +0.024 | +1.0 | -0.045 | +4.1 pts | +3.8 | 71% | +0.017 | O2 PASS |
| evening star | down | 3020 | +0.012 | +0.7 | -0.057 | +3.7 pts | +3.6 | 68% | +0.003 | O2 PASS |
| three white soldiers | up | 926 | -0.052 | -3.4 | -0.116 | -1.8 pts | -3.0 | 75% | -0.012 | no |
| three black crows | down | 684 | +0.052 | -1.3 | -0.014 | +5.8 pts | +1.8 | 80% | +0.071 | no |
| three inside up | up | 1583 | -0.019 | -0.4 | -0.086 | +2.5 pts | +1.6 | 69% | -0.031 | no |
| three inside down | down | 1702 | -0.025 | +0.5 | -0.095 | +1.4 pts | +2.2 | 67% | -0.030 | no |
| three outside up | up | 4969 | +0.004 | -0.2 | -0.065 | +1.3 pts | +1.6 | 66% | -0.029 | no |
| three outside down | down | 4448 | -0.001 | +0.7 | -0.069 | +2.6 pts | +2.5 | 65% | -0.011 | no |

Neutral / volatility stories: O4 = next range minus the market's average range (ATR units).

| Story | n | O4 mean | t | main | fresh | other | new | half 1 | half 2 | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| bullish marubozu (dir up) | 4676 | +0.027 | -0.2 | -0.01 | -0.04 | +0.05 | +0.03 | +0.06 | -0.00 | no |
| bearish marubozu (dir down) | 3933 | +0.102 | +4.3 | +0.08 | +0.08 | +0.08 | +0.12 | +0.09 | +0.12 | PASS |
| strong bullish body (dir up) | 20057 | +0.001 | -1.2 | -0.00 | +0.01 | +0.01 | -0.00 | +0.01 | -0.01 | no |
| strong bearish body (dir down) | 18743 | +0.084 | +1.8 | +0.05 | +0.04 | +0.04 | +0.11 | +0.03 | +0.14 | no |
| doji | 8178 | -0.038 | -4.1 | -0.06 | -0.02 | -0.03 | -0.04 | -0.04 | -0.04 | PASS |
| long-legged doji | 9938 | -0.029 | -1.8 | -0.02 | +0.00 | -0.01 | -0.04 | -0.03 | -0.03 | no |
| dragonfly doji (dir up) | 1027 | -0.051 | -1.6 | -0.05 | -0.05 | -0.07 | -0.05 | +0.01 | -0.08 | no |
| gravestone doji (dir down) | 670 | +0.023 | +1.3 | +0.05 | -0.01 | -0.02 | +0.04 | +0.00 | +0.04 | no |
| spinning top | 37743 | -0.024 | -2.3 | -0.01 | -0.00 | -0.03 | -0.03 | -0.02 | -0.03 | no |
| hammer (dir up) | 2996 | -0.033 | -2.5 | -0.04 | -0.10 | -0.01 | -0.03 | -0.00 | -0.06 | no |
| hanging man (dir down) | 3285 | -0.038 | -2.3 | -0.06 | -0.04 | -0.04 | -0.03 | -0.03 | -0.05 | no |
| shooting star (dir down) | 2534 | +0.015 | +1.2 | +0.02 | +0.05 | +0.02 | +0.01 | +0.05 | -0.02 | no |
| inverted hammer (dir up) | 2349 | +0.040 | +1.1 | -0.01 | +0.06 | +0.02 | +0.05 | +0.04 | +0.04 | no |
| big day (>= 1.5 ATR) | 26106 | +0.207 | +4.9 | +0.21 | +0.14 | +0.17 | +0.23 | +0.19 | +0.23 | PASS |
| small day (<= 0.6 ATR) | 30078 | -0.200 | -18.9 | -0.23 | -0.22 | -0.21 | -0.19 | -0.21 | -0.19 | PASS |
| NR4 | 41242 | -0.194 | -22.6 | -0.32 | -0.30 | -0.18 | -0.17 | -0.23 | -0.16 | PASS |
| NR7 | 19264 | -0.146 | -12.9 | -0.25 | -0.25 | -0.14 | -0.12 | -0.16 | -0.13 | PASS |
| widest of 7 (WR7) | 23712 | +0.125 | +5.3 | +0.16 | +0.11 | +0.12 | +0.13 | +0.14 | +0.11 | PASS |
| inside day | 26693 | -0.173 | -19.4 | -0.28 | -0.24 | -0.16 | -0.15 | -0.20 | -0.14 | PASS |
| outside day, closed up (dir up) | 11321 | +0.090 | +8.0 | +0.10 | +0.07 | +0.11 | +0.09 | +0.14 | +0.04 | PASS |
| outside day, closed down (dir down) | 11776 | +0.126 | +10.0 | +0.13 | +0.09 | +0.12 | +0.13 | +0.15 | +0.11 | PASS |
| swept yesterday's low, closed back inside (dir up) | 25412 | -0.026 | -2.4 | +0.01 | -0.02 | -0.02 | -0.03 | -0.02 | -0.03 | no |
| swept yesterday's high, closed back inside (dir down) | 25386 | -0.027 | -1.9 | -0.00 | -0.01 | -0.02 | -0.03 | -0.03 | -0.02 | no |
| swept yesterday's low, closed inside its body (dir up) | 12304 | -0.029 | -2.7 | +0.02 | -0.00 | -0.04 | -0.04 | -0.02 | -0.04 | no |
| swept yesterday's high, closed inside its body (dir down) | 12370 | -0.019 | +0.3 | +0.01 | +0.02 | -0.00 | -0.03 | -0.03 | -0.01 | no |
| closed above yesterday's high (dir up) | 39133 | +0.039 | +3.7 | +0.07 | +0.07 | +0.06 | +0.03 | +0.07 | +0.01 | PASS |
| closed below yesterday's low (dir down) | 35891 | +0.103 | +4.5 | +0.11 | +0.10 | +0.07 | +0.11 | +0.08 | +0.12 | PASS |
| bullish engulfing (dir up) | 10004 | +0.030 | +2.6 | +0.02 | +0.00 | +0.05 | +0.03 | +0.05 | +0.01 | no |
| bearish engulfing (dir down) | 9345 | +0.062 | +4.8 | +0.06 | +0.06 | +0.07 | +0.06 | +0.07 | +0.06 | PASS |
| bullish harami (dir up) | 7599 | -0.054 | -5.4 | -0.07 | -0.06 | -0.06 | -0.05 | -0.06 | -0.05 | PASS |
| bearish harami (dir down) | 8400 | -0.060 | -4.7 | -0.04 | -0.04 | -0.03 | -0.07 | -0.08 | -0.04 | PASS |
| piercing line (dir up) | 4112 | +0.002 | +0.1 | +0.04 | -0.02 | -0.01 | +0.00 | +0.01 | -0.01 | no |
| dark cloud cover (dir down) | 4068 | -0.002 | -0.5 | +0.04 | +0.01 | +0.01 | -0.01 | -0.01 | +0.01 | no |
| tweezer bottom (dir up) | 6870 | -0.041 | -3.0 | -0.04 | -0.01 | -0.03 | -0.05 | -0.03 | -0.05 | PASS |
| tweezer top (dir down) | 7549 | -0.035 | -1.5 | -0.05 | -0.05 | -0.01 | -0.04 | -0.04 | -0.03 | no |
| morning star (dir up) | 2813 | +0.019 | +0.1 | +0.13 | +0.04 | +0.04 | -0.01 | +0.04 | -0.01 | no |
| evening star (dir down) | 3020 | +0.089 | +4.7 | +0.13 | +0.13 | +0.09 | +0.08 | +0.10 | +0.08 | PASS |
| three white soldiers (dir up) | 926 | +0.030 | +0.6 | +0.00 | +0.08 | +0.04 | +0.02 | +0.12 | -0.05 | no |
| three black crows (dir down) | 684 | +0.110 | +2.2 | +0.20 | -0.12 | +0.09 | +0.14 | +0.10 | +0.12 | no |
| three inside up (dir up) | 1583 | +0.031 | +1.4 | +0.15 | +0.08 | +0.01 | +0.02 | +0.06 | -0.00 | no |
| three inside down (dir down) | 1702 | +0.110 | +4.8 | +0.16 | +0.10 | +0.07 | +0.12 | +0.09 | +0.12 | PASS |
| three outside up (dir up) | 4969 | +0.019 | +1.4 | +0.07 | +0.06 | +0.02 | +0.01 | +0.04 | +0.00 | no |
| three outside down (dir down) | 4448 | +0.051 | +3.3 | +0.01 | +0.04 | +0.07 | +0.05 | +0.06 | +0.04 | PASS |
