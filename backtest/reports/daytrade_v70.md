# Spec v70: day-trading setups that form every day

Spec: `docs/spec-v70-daily-day-trading.md` (written before the run). 24 markets, Nov 2021 - Nov 2026. After spread on entry and exit. R = 0.5 x daily ATR for the timed trades (stop 1R), the stop distance for the two bracket models. Cells: trades · avg R · total R. Works = positive on every set and both halves, t >= 2.5, forms on 80%+ of trading days.

Code checks: 12 unit tests on synthetic candles pass; audit of 100 random trades by separate code plus the look-ahead test (each trade recomputed with every candle after its exit deleted): 0 problems (the audit flagged all 16 trades when results were deliberately corrupted).

| Model | Main | Fresh | Other | New 15 | Before 2024 | From 2024 | t | Days with a trade | Works |
|---|---|---|---|---|---|---|---|---|---|
| **FIX-PRE** buy the dollar 13:00-16:00 London (into the London fix) | 2590 · -0.012 · -31.3 | 2590 · -0.049 · -127.7 | 1302 · -0.068 · -88.9 | 5207 · -0.043 · -226.2 | 4948 · -0.015 · -72.0 | 6741 · -0.060 · -402.1 | -5.5 | 99% | no |
| **FIX-POST** sell the dollar 16:00-17:00 (after the fix) | 2590 · -0.015 · -39.8 | 2590 · -0.049 · -125.7 | 1305 · -0.059 · -76.9 | 5209 · -0.052 · -273.4 | 4941 · -0.029 · -144.0 | 6753 · -0.055 · -371.8 | -12.9 | 100% | no |
| **FIX-REV** 16:00-17:00 against the dollar's 13:00-16:00 move | 2589 · -0.024 · -61.3 | 2585 · -0.057 · -148.2 | 1282 · -0.033 · -42.3 | 5158 · -0.041 · -209.9 | 4913 · -0.039 · -193.3 | 6701 · -0.040 · -268.4 | -11.9 | 99% | no |
| **MOM** 15:00-16:00 in the direction of the 08:00-09:00 move | 2585 · -0.008 · -20.2 | 2573 · -0.044 · -114.2 | 6416 · -0.064 · -408.5 | 19150 · -0.077 · -1467.0 | 12974 · -0.048 · -620.6 | 17750 · -0.078 · -1389.2 | -24.0 | 98% | no |
| **GOLD-ASIA** buy gold / silver 00:00-08:00 | 1291 · +0.018 · +23.5 | 1291 · -0.055 · -71.6 | 0 | 0 | 1092 · -0.066 · -72.5 | 1490 · +0.016 · +24.3 | -1.4 | 100% | no |
| **GOLD-DAY** sell gold / silver 08:00-16:00 | 1291 · -0.012 · -15.8 | 1291 · -0.057 · -73.4 | 0 | 0 | 1092 · -0.041 · -45.0 | 1490 · -0.030 · -44.3 | -1.8 | 100% | no |
| **ASIA-SWEEP** Asian range swept 07:00-10:00, close back inside -> trade to the other side | 1862 · -0.153 · -285.8 | 1797 · -0.164 · -294.8 | 4272 · -0.205 · -873.7 | 11900 · -0.210 · -2501.0 | 8891 · -0.172 · -1525.8 | 10940 · -0.222 · -2429.5 | -16.9 | 63% | no |
| **LONDON-ORB** break of the 07:00-08:00 range, 2R | 2531 · -0.039 · -97.7 | 2516 · -0.069 · -174.9 | 6371 · -0.093 · -594.5 | 19057 · -0.135 · -2574.9 | 12955 · -0.092 · -1188.6 | 17520 · -0.129 · -2253.3 | -16.1 | 97% | no |

Spread share of the risk unit (median), by set: main 2.1%, fresh 4.3%, other 5.4%, new 5.3%.

**Models that work: none.**
