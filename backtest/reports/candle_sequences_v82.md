# Spec v82: candle sequences vs direction, and the reaction candle at the entry zone

Pre-registered: `docs/spec-v82-candle-sequences-entry-zone.md`.

## Part A: does the story of the last N candles tell the next candle's direction?

24 markets, Nov 2021 - Nov 2026. Mean = next candle's move in the reading's direction, ATR units, drift removed, averaged per candle time across markets. Pass = t >= 3, same sign in all 4 market sets and both halves, positive after spread. Hit = share of next candles closing the reading's way.

Passes: **0 of 140**. Works in reverse: 42. Largest: M15 S2 N=1, t -39.4.


### M15

| Reading | N | Signals | Mean | t | Hit | After spread | Next 3 | 1st half | 2nd half | main | fresh | other | new | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| more up than down closes | 1 | 2,810,491 | -0.025 | -29.5 | 45.8% | -0.306 | -0.029 | -0.030 | -0.019 | -0.012 | -0.013 | -0.026 | -0.027 | works in reverse |
| more up than down closes | 3 | 2,771,971 | -0.015 | -19.7 | 46.5% | -0.296 | -0.018 | -0.019 | -0.012 | -0.006 | -0.009 | -0.017 | -0.017 | works in reverse |
| more up than down closes | 5 | 2,754,860 | -0.012 | -16.3 | 46.7% | -0.293 | -0.015 | -0.014 | -0.011 | -0.007 | -0.009 | -0.013 | -0.014 | works in reverse |
| more up than down closes | 10 | 2,357,050 | -0.010 | -12.2 | 46.8% | -0.296 | -0.013 | -0.011 | -0.009 | -0.004 | -0.007 | -0.009 | -0.011 | works in reverse |
| more up than down closes | 20 | 2,565,904 | -0.006 | -8.4 | 47.1% | -0.292 | -0.008 | -0.008 | -0.005 | +0.000 | -0.006 | -0.006 | -0.007 |  |
| buyers won on average (close location) | 1 | 2,907,144 | -0.031 | -39.4 | 45.2% | -0.315 | -0.036 | -0.037 | -0.025 | -0.016 | -0.014 | -0.033 | -0.035 | works in reverse |
| buyers won on average (close location) | 3 | 2,934,431 | -0.021 | -27.4 | 46.0% | -0.304 | -0.024 | -0.025 | -0.017 | -0.011 | -0.012 | -0.022 | -0.023 | works in reverse |
| buyers won on average (close location) | 5 | 2,934,519 | -0.017 | -22.4 | 46.4% | -0.301 | -0.019 | -0.019 | -0.015 | -0.009 | -0.011 | -0.017 | -0.018 | works in reverse |
| buyers won on average (close location) | 10 | 2,934,561 | -0.012 | -16.4 | 46.8% | -0.296 | -0.014 | -0.014 | -0.010 | -0.006 | -0.009 | -0.012 | -0.013 | works in reverse |
| buyers won on average (close location) | 20 | 2,934,604 | -0.008 | -10.6 | 47.2% | -0.291 | -0.008 | -0.009 | -0.006 | -0.005 | -0.005 | -0.008 | -0.008 | works in reverse |
| wick pressure (lower minus upper wicks) | 1 | 2,528,930 | -0.026 | -32.4 | 46.0% | -0.309 | -0.029 | -0.031 | -0.021 | -0.005 | -0.008 | -0.028 | -0.030 | works in reverse |
| wick pressure (lower minus upper wicks) | 3 | 2,356,437 | -0.016 | -18.8 | 46.8% | -0.300 | -0.017 | -0.017 | -0.014 | -0.004 | -0.005 | -0.017 | -0.018 | works in reverse |
| wick pressure (lower minus upper wicks) | 5 | 2,210,501 | -0.013 | -15.3 | 47.0% | -0.298 | -0.013 | -0.014 | -0.012 | -0.004 | -0.004 | -0.014 | -0.015 | works in reverse |
| wick pressure (lower minus upper wicks) | 10 | 1,970,542 | -0.010 | -11.3 | 47.3% | -0.296 | -0.011 | -0.012 | -0.008 | -0.005 | -0.005 | -0.011 | -0.011 | works in reverse |
| wick pressure (lower minus upper wicks) | 20 | 1,680,182 | -0.007 | -7.7 | 47.6% | -0.295 | -0.008 | -0.008 | -0.006 | -0.007 | -0.004 | -0.007 | -0.007 | works in reverse |
| close near the top of the N-candle range | 3 | 2,011,635 | -0.036 | -35.6 | 44.8% | -0.319 | -0.042 | -0.043 | -0.029 | -0.017 | -0.017 | -0.037 | -0.040 | works in reverse |
| close near the top of the N-candle range | 5 | 2,000,366 | -0.033 | -31.9 | 45.1% | -0.316 | -0.040 | -0.039 | -0.027 | -0.014 | -0.016 | -0.034 | -0.036 | works in reverse |
| close near the top of the N-candle range | 10 | 1,997,085 | -0.027 | -26.1 | 45.6% | -0.310 | -0.034 | -0.031 | -0.023 | -0.012 | -0.014 | -0.028 | -0.029 | works in reverse |
| close near the top of the N-candle range | 20 | 2,006,077 | -0.020 | -19.5 | 46.1% | -0.303 | -0.025 | -0.023 | -0.018 | -0.008 | -0.010 | -0.020 | -0.022 | works in reverse |
| candle story votes (v81) added up | 1 | 2,703,158 | -0.031 | -38.7 | 45.3% | -0.314 | -0.036 | -0.038 | -0.024 | -0.015 | -0.012 | -0.032 | -0.035 | works in reverse |
| candle story votes (v81) added up | 3 | 2,720,876 | -0.020 | -26.4 | 46.0% | -0.304 | -0.024 | -0.024 | -0.016 | -0.010 | -0.011 | -0.022 | -0.022 | works in reverse |
| candle story votes (v81) added up | 5 | 2,757,584 | -0.017 | -21.8 | 46.4% | -0.300 | -0.020 | -0.018 | -0.015 | -0.010 | -0.012 | -0.016 | -0.018 | works in reverse |
| candle story votes (v81) added up | 10 | 2,806,844 | -0.011 | -15.4 | 46.8% | -0.295 | -0.013 | -0.013 | -0.010 | -0.007 | -0.007 | -0.012 | -0.012 | works in reverse |
| candle story votes (v81) added up | 20 | 2,845,247 | -0.007 | -10.2 | 47.2% | -0.291 | -0.008 | -0.008 | -0.006 | -0.006 | -0.005 | -0.008 | -0.007 | works in reverse |
| swept the N-candle low and closed back above | 3 | 803,743 | -0.016 | -13.1 | 47.1% | -0.299 | -0.013 | -0.020 | -0.012 | -0.009 | -0.000 | -0.017 | -0.019 | works in reverse |
| swept the N-candle low and closed back above | 5 | 645,712 | -0.013 | -9.6 | 47.4% | -0.297 | -0.008 | -0.017 | -0.009 | -0.005 | +0.003 | -0.015 | -0.017 |  |
| swept the N-candle low and closed back above | 10 | 461,105 | -0.010 | -6.5 | 47.7% | -0.297 | -0.005 | -0.014 | -0.006 | -0.001 | +0.004 | -0.013 | -0.013 |  |
| swept the N-candle low and closed back above | 20 | 320,308 | -0.008 | -3.9 | 48.0% | -0.296 | -0.002 | -0.011 | -0.004 | -0.006 | +0.001 | -0.010 | -0.012 |  |

### H1

| Reading | N | Signals | Mean | t | Hit | After spread | Next 3 | 1st half | 2nd half | main | fresh | other | new | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| more up than down closes | 1 | 713,793 | -0.012 | -7.2 | 47.4% | -0.148 | -0.014 | -0.012 | -0.012 | -0.009 | -0.011 | -0.012 | -0.012 | works in reverse |
| more up than down closes | 3 | 707,159 | -0.007 | -4.9 | 47.8% | -0.143 | -0.009 | -0.007 | -0.008 | -0.008 | -0.005 | -0.005 | -0.008 | works in reverse |
| more up than down closes | 5 | 703,434 | -0.005 | -3.5 | 48.0% | -0.141 | -0.010 | -0.007 | -0.003 | -0.003 | -0.004 | -0.004 | -0.006 | works in reverse |
| more up than down closes | 10 | 573,796 | -0.005 | -2.7 | 47.9% | -0.142 | -0.004 | -0.007 | -0.002 | +0.001 | -0.004 | -0.003 | -0.006 |  |
| more up than down closes | 20 | 628,652 | -0.004 | -2.8 | 48.1% | -0.141 | -0.008 | -0.006 | -0.003 | -0.004 | -0.003 | -0.003 | -0.005 |  |
| buyers won on average (close location) | 1 | 727,219 | -0.016 | -10.0 | 47.0% | -0.152 | -0.018 | -0.019 | -0.013 | -0.008 | -0.015 | -0.017 | -0.017 | works in reverse |
| buyers won on average (close location) | 3 | 730,528 | -0.010 | -6.6 | 47.5% | -0.147 | -0.008 | -0.010 | -0.010 | -0.010 | -0.009 | -0.007 | -0.011 | works in reverse |
| buyers won on average (close location) | 5 | 730,544 | -0.007 | -4.7 | 47.9% | -0.144 | -0.008 | -0.010 | -0.005 | -0.005 | -0.008 | -0.006 | -0.007 | works in reverse |
| buyers won on average (close location) | 10 | 730,545 | -0.006 | -4.1 | 48.1% | -0.143 | -0.005 | -0.008 | -0.005 | -0.000 | -0.010 | -0.006 | -0.006 | works in reverse |
| buyers won on average (close location) | 20 | 730,545 | -0.004 | -2.6 | 48.3% | -0.140 | -0.003 | -0.004 | -0.003 | -0.001 | -0.007 | -0.005 | -0.003 |  |
| wick pressure (lower minus upper wicks) | 1 | 633,122 | -0.016 | -9.6 | 47.4% | -0.153 | -0.018 | -0.020 | -0.012 | -0.006 | -0.012 | -0.018 | -0.018 | works in reverse |
| wick pressure (lower minus upper wicks) | 3 | 582,071 | -0.009 | -5.2 | 48.0% | -0.146 | -0.009 | -0.012 | -0.007 | -0.007 | -0.005 | -0.009 | -0.010 | works in reverse |
| wick pressure (lower minus upper wicks) | 5 | 545,773 | -0.007 | -3.9 | 48.4% | -0.144 | -0.007 | -0.009 | -0.005 | -0.009 | -0.004 | -0.007 | -0.008 | works in reverse |
| wick pressure (lower minus upper wicks) | 10 | 483,332 | -0.004 | -2.4 | 48.6% | -0.142 | -0.006 | -0.005 | -0.003 | -0.005 | -0.001 | -0.007 | -0.005 |  |
| wick pressure (lower minus upper wicks) | 20 | 403,742 | -0.005 | -2.4 | 48.9% | -0.142 | -0.008 | -0.008 | -0.002 | -0.005 | -0.002 | -0.006 | -0.005 |  |
| close near the top of the N-candle range | 3 | 497,119 | -0.018 | -8.9 | 46.7% | -0.154 | -0.016 | -0.018 | -0.018 | -0.018 | -0.017 | -0.017 | -0.018 | works in reverse |
| close near the top of the N-candle range | 5 | 499,010 | -0.012 | -5.9 | 47.1% | -0.148 | -0.013 | -0.012 | -0.012 | -0.011 | -0.008 | -0.012 | -0.012 | works in reverse |
| close near the top of the N-candle range | 10 | 505,449 | -0.007 | -3.6 | 47.5% | -0.143 | -0.006 | -0.009 | -0.006 | -0.006 | -0.006 | -0.006 | -0.007 | works in reverse |
| close near the top of the N-candle range | 20 | 507,395 | -0.006 | -2.9 | 47.6% | -0.142 | -0.005 | -0.008 | -0.004 | -0.000 | -0.008 | -0.003 | -0.006 |  |
| candle story votes (v81) added up | 1 | 675,368 | -0.016 | -10.0 | 47.1% | -0.152 | -0.019 | -0.018 | -0.015 | -0.010 | -0.014 | -0.016 | -0.017 | works in reverse |
| candle story votes (v81) added up | 3 | 676,726 | -0.012 | -7.8 | 47.5% | -0.148 | -0.010 | -0.012 | -0.012 | -0.015 | -0.010 | -0.008 | -0.012 | works in reverse |
| candle story votes (v81) added up | 5 | 686,196 | -0.007 | -4.3 | 47.9% | -0.143 | -0.009 | -0.008 | -0.005 | -0.007 | -0.005 | -0.006 | -0.006 | works in reverse |
| candle story votes (v81) added up | 10 | 698,462 | -0.006 | -3.8 | 48.1% | -0.142 | -0.005 | -0.007 | -0.004 | -0.003 | -0.011 | -0.006 | -0.005 | works in reverse |
| candle story votes (v81) added up | 20 | 707,646 | -0.004 | -2.5 | 48.3% | -0.140 | -0.004 | -0.004 | -0.003 | +0.002 | -0.001 | -0.006 | -0.004 |  |
| swept the N-candle low and closed back above | 3 | 210,549 | -0.010 | -4.0 | 48.6% | -0.148 | -0.014 | -0.012 | -0.008 | +0.001 | -0.004 | -0.013 | -0.013 |  |
| swept the N-candle low and closed back above | 5 | 170,724 | -0.006 | -2.4 | 48.8% | -0.145 | -0.008 | -0.008 | -0.004 | -0.002 | +0.008 | -0.011 | -0.010 |  |
| swept the N-candle low and closed back above | 10 | 122,617 | -0.007 | -2.3 | 49.0% | -0.147 | -0.011 | -0.009 | -0.006 | -0.012 | +0.010 | -0.009 | -0.009 |  |
| swept the N-candle low and closed back above | 20 | 83,111 | -0.005 | -1.2 | 49.3% | -0.146 | -0.008 | -0.008 | -0.001 | -0.031 | +0.011 | +0.003 | -0.006 |  |

### H4

| Reading | N | Signals | Mean | t | Hit | After spread | Next 3 | 1st half | 2nd half | main | fresh | other | new | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| more up than down closes | 1 | 54,848 | +0.007 | +1.1 | 49.2% | -0.058 | +0.002 | -0.000 | +0.016 | +0.002 | -0.004 | -0.002 | +0.005 |  |
| more up than down closes | 3 | 54,510 | +0.002 | +0.3 | 49.2% | -0.063 | -0.008 | -0.009 | +0.014 | +0.015 | -0.016 | -0.006 | -0.001 |  |
| more up than down closes | 5 | 54,309 | -0.001 | -0.1 | 49.1% | -0.066 | -0.020 | -0.004 | +0.003 | +0.006 | -0.000 | -0.004 | -0.003 |  |
| more up than down closes | 10 | 42,886 | -0.001 | -0.2 | 49.3% | -0.067 | -0.012 | -0.007 | +0.005 | -0.003 | -0.002 | -0.011 | -0.001 |  |
| more up than down closes | 20 | 47,253 | -0.000 | -0.0 | 49.8% | -0.066 | -0.018 | -0.012 | +0.015 | +0.017 | -0.016 | -0.003 | -0.002 |  |
| buyers won on average (close location) | 1 | 55,387 | +0.001 | +0.2 | 49.2% | -0.064 | -0.001 | -0.002 | +0.005 | -0.001 | +0.007 | -0.001 | -0.002 |  |
| buyers won on average (close location) | 3 | 55,486 | +0.000 | +0.0 | 49.3% | -0.065 | -0.003 | -0.004 | +0.005 | +0.013 | -0.011 | -0.003 | +0.002 |  |
| buyers won on average (close location) | 5 | 55,486 | -0.001 | -0.2 | 49.3% | -0.066 | -0.003 | -0.005 | +0.004 | +0.023 | -0.013 | -0.010 | -0.000 |  |
| buyers won on average (close location) | 10 | 55,486 | -0.001 | -0.2 | 49.4% | -0.067 | -0.011 | -0.006 | +0.004 | +0.022 | -0.008 | -0.010 | -0.002 |  |
| buyers won on average (close location) | 20 | 55,486 | -0.003 | -0.5 | 49.5% | -0.068 | -0.025 | -0.008 | +0.003 | -0.002 | -0.022 | -0.006 | -0.001 |  |
| wick pressure (lower minus upper wicks) | 1 | 47,818 | -0.011 | -1.6 | 49.0% | -0.076 | -0.015 | -0.009 | -0.013 | -0.032 | -0.001 | -0.016 | -0.008 |  |
| wick pressure (lower minus upper wicks) | 3 | 43,797 | -0.006 | -0.8 | 49.5% | -0.071 | -0.004 | -0.002 | -0.010 | -0.021 | +0.003 | -0.000 | -0.004 |  |
| wick pressure (lower minus upper wicks) | 5 | 41,184 | -0.007 | -1.0 | 49.3% | -0.073 | -0.012 | -0.011 | -0.002 | -0.022 | +0.005 | -0.011 | -0.004 |  |
| wick pressure (lower minus upper wicks) | 10 | 36,763 | +0.002 | +0.3 | 49.8% | -0.064 | -0.000 | -0.003 | +0.009 | -0.022 | +0.008 | -0.003 | +0.006 |  |
| wick pressure (lower minus upper wicks) | 20 | 30,938 | -0.015 | -2.0 | 49.1% | -0.081 | -0.035 | -0.009 | -0.024 | -0.056 | -0.026 | -0.009 | -0.009 |  |
| close near the top of the N-candle range | 3 | 38,702 | +0.008 | +1.0 | 49.3% | -0.057 | +0.006 | +0.002 | +0.016 | +0.031 | -0.002 | +0.012 | +0.003 |  |
| close near the top of the N-candle range | 5 | 38,751 | +0.003 | +0.4 | 49.1% | -0.062 | -0.001 | -0.006 | +0.014 | +0.029 | -0.011 | +0.003 | -0.002 |  |
| close near the top of the N-candle range | 10 | 38,804 | -0.001 | -0.1 | 49.2% | -0.066 | -0.016 | -0.008 | +0.007 | +0.017 | -0.011 | -0.002 | -0.005 |  |
| close near the top of the N-candle range | 20 | 38,659 | +0.001 | +0.2 | 49.3% | -0.064 | -0.016 | -0.008 | +0.013 | +0.002 | -0.012 | +0.001 | -0.002 |  |
| candle story votes (v81) added up | 1 | 51,594 | +0.003 | +0.5 | 49.2% | -0.062 | +0.008 | -0.002 | +0.010 | -0.001 | +0.019 | +0.002 | -0.003 |  |
| candle story votes (v81) added up | 3 | 51,491 | -0.000 | -0.0 | 49.2% | -0.065 | +0.003 | -0.005 | +0.006 | +0.012 | +0.011 | -0.009 | +0.001 |  |
| candle story votes (v81) added up | 5 | 52,096 | -0.004 | -0.7 | 49.2% | -0.070 | -0.000 | -0.007 | -0.000 | -0.001 | +0.015 | -0.006 | -0.005 |  |
| candle story votes (v81) added up | 10 | 53,088 | -0.004 | -0.7 | 49.2% | -0.070 | -0.020 | -0.009 | +0.001 | +0.004 | -0.004 | -0.006 | -0.006 |  |
| candle story votes (v81) added up | 20 | 53,867 | -0.004 | -0.7 | 49.5% | -0.069 | -0.024 | -0.010 | +0.003 | -0.003 | -0.011 | -0.006 | -0.005 |  |
| swept the N-candle low and closed back above | 3 | 16,989 | +0.005 | +0.5 | 49.3% | -0.062 | +0.007 | +0.006 | +0.002 | -0.048 | +0.002 | +0.003 | +0.007 |  |
| swept the N-candle low and closed back above | 5 | 13,591 | -0.008 | -0.7 | 49.2% | -0.076 | +0.004 | -0.006 | -0.010 | -0.065 | -0.016 | -0.013 | -0.001 |  |
| swept the N-candle low and closed back above | 10 | 9,957 | -0.004 | -0.3 | 49.8% | -0.072 | -0.005 | -0.002 | -0.007 | -0.059 | +0.052 | -0.010 | +0.000 |  |
| swept the N-candle low and closed back above | 20 | 7,051 | +0.002 | +0.1 | 50.4% | -0.067 | +0.009 | -0.000 | +0.005 | -0.072 | +0.061 | -0.005 | +0.014 |  |

### D1

| Reading | N | Signals | Mean | t | Hit | After spread | Next 3 | 1st half | 2nd half | main | fresh | other | new | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| more up than down closes | 1 | 28,859 | -0.014 | -1.9 | 49.2% | -0.040 | -0.023 | -0.006 | -0.022 | -0.002 | -0.009 | -0.005 | -0.019 |  |
| more up than down closes | 3 | 28,819 | -0.013 | -1.9 | 48.9% | -0.039 | -0.013 | -0.010 | -0.015 | -0.005 | -0.005 | -0.007 | -0.016 |  |
| more up than down closes | 5 | 28,757 | -0.010 | -1.5 | 49.6% | -0.036 | -0.021 | -0.004 | -0.016 | +0.012 | +0.009 | -0.015 | -0.013 |  |
| more up than down closes | 10 | 21,982 | -0.016 | -2.0 | 49.3% | -0.042 | -0.043 | -0.007 | -0.024 | +0.005 | -0.010 | -0.011 | -0.019 |  |
| more up than down closes | 20 | 24,023 | -0.017 | -2.4 | 49.6% | -0.043 | -0.045 | -0.017 | -0.017 | +0.008 | -0.010 | -0.010 | -0.024 |  |
| buyers won on average (close location) | 1 | 28,947 | -0.012 | -1.6 | 49.2% | -0.037 | -0.030 | +0.004 | -0.026 | -0.002 | -0.011 | -0.012 | -0.013 |  |
| buyers won on average (close location) | 3 | 28,966 | -0.022 | -3.0 | 48.8% | -0.047 | -0.028 | -0.016 | -0.027 | -0.012 | -0.018 | -0.016 | -0.024 | works in reverse |
| buyers won on average (close location) | 5 | 28,966 | -0.008 | -1.2 | 49.9% | -0.034 | -0.018 | -0.004 | -0.013 | +0.008 | -0.012 | -0.005 | -0.011 |  |
| buyers won on average (close location) | 10 | 28,966 | -0.006 | -0.9 | 50.0% | -0.032 | -0.018 | +0.000 | -0.013 | +0.007 | -0.011 | -0.004 | -0.008 |  |
| buyers won on average (close location) | 20 | 28,966 | -0.020 | -2.9 | 49.7% | -0.046 | -0.056 | -0.014 | -0.026 | +0.009 | -0.008 | -0.016 | -0.026 |  |
| wick pressure (lower minus upper wicks) | 1 | 24,484 | -0.001 | -0.1 | 50.1% | -0.027 | -0.029 | +0.013 | -0.014 | -0.011 | -0.007 | +0.007 | -0.002 |  |
| wick pressure (lower minus upper wicks) | 3 | 22,253 | -0.015 | -1.9 | 49.7% | -0.041 | -0.033 | -0.011 | -0.019 | -0.031 | -0.029 | -0.008 | -0.013 |  |
| wick pressure (lower minus upper wicks) | 5 | 20,447 | -0.008 | -0.9 | 50.1% | -0.034 | -0.026 | -0.010 | -0.006 | -0.016 | -0.013 | -0.003 | -0.007 |  |
| wick pressure (lower minus upper wicks) | 10 | 17,554 | -0.002 | -0.2 | 51.0% | -0.028 | -0.002 | +0.003 | -0.006 | -0.013 | +0.013 | +0.011 | -0.005 |  |
| wick pressure (lower minus upper wicks) | 20 | 14,083 | -0.008 | -0.8 | 50.8% | -0.034 | -0.026 | +0.003 | -0.019 | -0.004 | -0.006 | -0.001 | -0.009 |  |
| close near the top of the N-candle range | 3 | 20,439 | -0.014 | -1.5 | 48.9% | -0.040 | -0.022 | -0.012 | -0.016 | +0.005 | +0.008 | -0.007 | -0.023 |  |
| close near the top of the N-candle range | 5 | 20,365 | -0.009 | -1.0 | 49.4% | -0.035 | -0.012 | -0.004 | -0.014 | +0.026 | +0.010 | -0.008 | -0.017 |  |
| close near the top of the N-candle range | 10 | 20,289 | -0.016 | -1.7 | 49.3% | -0.042 | -0.021 | -0.012 | -0.021 | +0.037 | +0.007 | -0.016 | -0.026 |  |
| close near the top of the N-candle range | 20 | 20,192 | -0.016 | -1.7 | 49.4% | -0.042 | -0.028 | -0.012 | -0.020 | +0.028 | +0.008 | -0.019 | -0.024 |  |
| candle story votes (v81) added up | 1 | 26,976 | -0.018 | -2.4 | 48.6% | -0.044 | -0.029 | -0.009 | -0.027 | -0.020 | -0.014 | -0.018 | -0.019 |  |
| candle story votes (v81) added up | 3 | 26,879 | -0.017 | -2.4 | 48.9% | -0.043 | -0.020 | -0.014 | -0.020 | -0.017 | -0.010 | -0.010 | -0.019 |  |
| candle story votes (v81) added up | 5 | 27,191 | -0.008 | -1.2 | 49.8% | -0.034 | -0.018 | -0.006 | -0.011 | +0.008 | +0.000 | -0.006 | -0.013 |  |
| candle story votes (v81) added up | 10 | 27,702 | -0.011 | -1.6 | 49.5% | -0.037 | -0.023 | -0.008 | -0.013 | +0.010 | -0.007 | -0.006 | -0.016 |  |
| candle story votes (v81) added up | 20 | 28,048 | -0.018 | -2.7 | 49.5% | -0.044 | -0.054 | -0.016 | -0.020 | +0.018 | -0.009 | -0.004 | -0.027 |  |
| swept the N-candle low and closed back above | 3 | 8,801 | -0.000 | -0.0 | 49.4% | -0.027 | -0.009 | +0.006 | -0.006 | -0.046 | +0.002 | -0.008 | +0.006 |  |
| swept the N-candle low and closed back above | 5 | 7,170 | +0.001 | +0.1 | 49.1% | -0.026 | -0.015 | +0.007 | -0.005 | -0.052 | +0.024 | -0.029 | +0.003 |  |
| swept the N-candle low and closed back above | 10 | 5,226 | +0.017 | +1.2 | 50.0% | -0.010 | +0.007 | +0.018 | +0.016 | -0.014 | -0.001 | -0.012 | +0.024 |  |
| swept the N-candle low and closed back above | 20 | 3,687 | +0.024 | +1.4 | 50.3% | -0.003 | +0.017 | +0.038 | +0.010 | -0.024 | +0.007 | -0.015 | +0.033 |  |

### W1

| Reading | N | Signals | Mean | t | Hit | After spread | Next 3 | 1st half | 2nd half | main | fresh | other | new | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| more up than down closes | 1 | 5,806 | -0.013 | -0.9 | 48.9% | -0.025 | -0.040 | -0.014 | -0.013 | +0.005 | -0.003 | -0.010 | -0.018 |  |
| more up than down closes | 3 | 5,802 | -0.022 | -1.5 | 48.6% | -0.033 | -0.062 | -0.032 | -0.013 | -0.010 | +0.005 | -0.007 | -0.032 |  |
| more up than down closes | 5 | 5,797 | -0.021 | -1.6 | 48.5% | -0.032 | -0.062 | -0.021 | -0.021 | -0.014 | +0.035 | +0.004 | -0.038 |  |
| more up than down closes | 10 | 4,267 | -0.039 | -2.4 | 46.9% | -0.050 | -0.103 | -0.038 | -0.040 | +0.024 | +0.002 | -0.040 | -0.049 |  |
| more up than down closes | 20 | 4,752 | -0.021 | -1.3 | 49.3% | -0.032 | -0.057 | -0.047 | +0.001 | +0.005 | +0.055 | -0.008 | -0.037 |  |
| buyers won on average (close location) | 1 | 5,811 | -0.005 | -0.3 | 49.6% | -0.017 | -0.028 | +0.000 | -0.010 | +0.036 | +0.012 | +0.001 | -0.015 |  |
| buyers won on average (close location) | 3 | 5,813 | -0.008 | -0.5 | 49.9% | -0.019 | -0.068 | -0.005 | -0.011 | +0.042 | +0.000 | -0.014 | -0.014 |  |
| buyers won on average (close location) | 5 | 5,813 | -0.037 | -2.5 | 47.7% | -0.049 | -0.085 | -0.016 | -0.055 | -0.030 | -0.013 | -0.023 | -0.047 |  |
| buyers won on average (close location) | 10 | 5,813 | -0.035 | -2.7 | 48.4% | -0.047 | -0.093 | -0.026 | -0.043 | -0.008 | +0.021 | -0.034 | -0.048 |  |
| buyers won on average (close location) | 20 | 5,813 | -0.015 | -1.0 | 50.4% | -0.027 | -0.046 | -0.015 | -0.015 | -0.008 | +0.018 | -0.016 | -0.019 |  |
| wick pressure (lower minus upper wicks) | 1 | 4,941 | +0.001 | +0.1 | 50.9% | -0.010 | +0.002 | +0.024 | -0.018 | +0.017 | +0.044 | +0.000 | -0.010 |  |
| wick pressure (lower minus upper wicks) | 3 | 4,595 | -0.000 | -0.0 | 51.1% | -0.011 | -0.045 | +0.031 | -0.026 | -0.032 | -0.002 | +0.001 | +0.001 |  |
| wick pressure (lower minus upper wicks) | 5 | 4,165 | -0.021 | -1.1 | 48.4% | -0.032 | -0.035 | +0.015 | -0.051 | -0.025 | -0.011 | -0.027 | -0.020 |  |
| wick pressure (lower minus upper wicks) | 10 | 3,688 | -0.005 | -0.3 | 49.6% | -0.017 | -0.036 | +0.023 | -0.029 | -0.093 | -0.011 | +0.012 | -0.004 |  |
| wick pressure (lower minus upper wicks) | 20 | 2,877 | -0.020 | -0.9 | 48.7% | -0.031 | -0.070 | -0.012 | -0.027 | -0.064 | -0.018 | -0.032 | -0.015 |  |
| close near the top of the N-candle range | 3 | 4,080 | -0.009 | -0.5 | 49.1% | -0.021 | -0.064 | +0.002 | -0.019 | +0.031 | +0.007 | +0.002 | -0.028 |  |
| close near the top of the N-candle range | 5 | 4,040 | -0.021 | -1.0 | 47.8% | -0.032 | -0.068 | -0.012 | -0.028 | +0.067 | +0.014 | -0.014 | -0.039 |  |
| close near the top of the N-candle range | 10 | 4,021 | -0.023 | -1.2 | 48.2% | -0.034 | -0.075 | -0.032 | -0.015 | +0.090 | +0.038 | -0.038 | -0.043 |  |
| close near the top of the N-candle range | 20 | 3,957 | -0.019 | -1.0 | 49.0% | -0.030 | -0.034 | -0.029 | -0.011 | +0.089 | +0.036 | -0.029 | -0.038 |  |
| candle story votes (v81) added up | 1 | 5,460 | +0.005 | +0.3 | 50.2% | -0.006 | -0.030 | +0.001 | +0.009 | +0.050 | +0.026 | -0.002 | -0.001 |  |
| candle story votes (v81) added up | 3 | 5,399 | -0.011 | -0.7 | 49.9% | -0.022 | -0.071 | -0.013 | -0.010 | +0.002 | +0.028 | -0.021 | -0.015 |  |
| candle story votes (v81) added up | 5 | 5,430 | -0.031 | -2.1 | 47.8% | -0.042 | -0.072 | -0.008 | -0.050 | -0.014 | +0.028 | -0.040 | -0.038 |  |
| candle story votes (v81) added up | 10 | 5,522 | -0.026 | -2.0 | 48.3% | -0.038 | -0.084 | -0.015 | -0.036 | -0.009 | +0.008 | -0.028 | -0.033 |  |
| candle story votes (v81) added up | 20 | 5,623 | -0.017 | -1.2 | 49.5% | -0.028 | -0.048 | -0.022 | -0.012 | +0.020 | -0.001 | -0.028 | -0.019 |  |
| swept the N-candle low and closed back above | 3 | 1,853 | +0.027 | +1.2 | 53.3% | +0.016 | +0.029 | +0.005 | +0.046 | -0.040 | +0.091 | +0.021 | +0.036 |  |
| swept the N-candle low and closed back above | 5 | 1,506 | +0.021 | +0.8 | 53.1% | +0.010 | +0.014 | -0.000 | +0.040 | -0.107 | +0.064 | +0.026 | +0.035 |  |
| swept the N-candle low and closed back above | 10 | 1,071 | +0.014 | +0.5 | 53.3% | +0.002 | +0.026 | -0.024 | +0.046 | -0.114 | +0.142 | +0.010 | +0.026 |  |
| swept the N-candle low and closed back above | 20 | 742 | +0.038 | +1.2 | 53.5% | +0.026 | +0.015 | -0.012 | +0.079 | -0.075 | +0.146 | +0.040 | +0.025 |  |

### Checks

- Audit (`audit`): 60 random candles (GBP/USD, AUD/JPY, silver on H1, D1, W1), every reading for every N and the next-candle outcome re-done with plain loops: 0 problems. Corrupted copy (5% of three readings flipped and outcomes moved): 26 problems flagged.

### Plain words

- No candle story, over 1 to 20 candles, tells the next candle's direction on any timeframe in a way you could trade.
- On M15 and H1 the next candle leans slightly against the story (after a run of strong up candles, the next one is a little more likely to go down). The lean is real (t up to 39) but tiny: 45-48% hit rates, and it disappears after the spread (M15 about -0.30 ATR, H1 about -0.15 ATR per candle).
- On H4, D1 and W1 there is no lean either way, so the follow-up direction rule on the live strategies is not run.


## Part B: the reaction candle when price reaches the entry zone

Limit fills from the v61 replay (filled more than 5 minutes after the card was shown): 1694 trades (562 active). Reaction candle = the M15 candle containing the fill. Rejected = closed back the trade's way with a stop-side wick >= 40% of its range.

### What the reaction candle looked like, and how the trades ended (report only)

| Strategy | Trades | Rejected: n, avg R | Closed against the entry: n, avg R | Neither: n, avg R |
|---|---|---|---|---|
| CRT | 324 | 78, +0.80 | 203, +0.01 | 43, +1.03 |
| IRL/ERL | 107 | 29, +0.62 | 63, +0.50 | 15, -0.04 |
| Lingard | 56 | 10, +0.69 | 38, +0.49 | 8, -0.25 |
| Ore's model | 75 | 15, +0.07 | 49, +0.39 | 11, +0.09 |
| Toni (paused) | 1042 | 237, +0.38 | 646, -0.32 | 159, +0.10 |
| Order block (paused) | 90 | 23, +0.17 | 56, -0.17 | 11, +0.09 |

### B1: cut the trade at the reaction candle's close when it closed against the entry

Pass = avg R above live in both halves and both pair sets, and total R not lower.

| Strategy | Trades | Cut | Live avg / total | B1 avg / total | 1st half live -> B1 | 2nd half | Set A | Set B | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| CRT | 324 | 176 | +0.34 / +109.5 | +0.10 / +32.0 | +0.55 -> +0.13 | +0.19 -> +0.08 | +0.16 -> -0.01 | +0.48 -> +0.18 | fail |
| IRL/ERL | 107 | 59 | +0.46 / +49.2 | +0.03 / +2.8 | +0.58 -> +0.03 | +0.38 -> +0.02 | +0.41 -> +0.12 | +0.48 -> -0.02 | fail |
| Lingard | 56 | 38 | +0.42 / +23.7 | -0.02 / -0.9 | +0.76 -> +0.00 | +0.17 -> -0.03 | +0.50 -> -0.08 | +0.36 -> +0.04 | fail |
| Ore's model | 75 | 40 | +0.28 / +21.0 | -0.20 / -15.1 | +0.22 -> -0.25 | +0.31 -> -0.18 | +0.33 -> -0.32 | +0.24 -> -0.11 | fail |
| Toni (paused) | 1042 | 530 | -0.09 / -97.7 | -0.13 / -133.2 | -0.06 -> -0.09 | -0.12 -> -0.15 | -0.17 -> -0.18 | -0.04 -> -0.10 | report only |
| Order block (paused) | 90 | 51 | -0.05 / -4.4 | -0.10 / -9.2 | -0.02 -> -0.07 | -0.07 -> -0.14 | -0.41 -> -0.22 | +0.12 -> -0.05 | report only |

### B2: no blind limit - wait for a rejection candle at the entry, enter at its close

Same setups; no confirmation within 4 M15 candles (or the stop / target reached first) = no trade. Pass = avg R above live in both halves and both pair sets, and total R not lower.

| Strategy | Setups | Confirmed trades | Live avg / total | B2 avg / total | B2 win rate | 1st half live -> B2 | 2nd half | Set A | Set B | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| CRT | 324 | 134 | +0.34 / +109.5 | +0.31 / +41.6 | 36% | +0.55 -> +0.43 | +0.19 -> +0.24 | +0.16 -> +0.26 | +0.48 -> +0.35 | fail |
| IRL/ERL | 107 | 47 | +0.46 / +49.2 | +0.21 / +9.8 | 43% | +0.58 -> +0.20 | +0.38 -> +0.21 | +0.41 -> +0.45 | +0.48 -> +0.13 | fail |
| Lingard | 56 | 20 | +0.42 / +23.7 | +0.28 / +5.6 | 40% | +0.76 -> +0.85 | +0.17 -> -0.18 | +0.50 -> -0.12 | +0.36 -> +0.49 | fail |
| Ore's model | 75 | 31 | +0.28 / +21.0 | +0.16 / +4.9 | 35% | +0.22 -> -0.31 | +0.31 -> +0.38 | +0.33 -> -0.03 | +0.24 -> +0.31 | fail |
| Toni (paused) | 1042 | 409 | -0.09 / -97.7 | -0.05 / -22.3 | 43% | -0.06 -> -0.04 | -0.12 -> -0.07 | -0.17 -> -0.20 | -0.04 -> +0.04 | report only |
| Order block (paused) | 90 | 38 | -0.05 / -4.4 | -0.16 / -5.9 | 29% | -0.02 -> -0.09 | -0.07 -> -0.23 | -0.41 -> -0.44 | +0.12 -> -0.03 | report only |

B2 outcomes (active four): none 188, stopped or target before a confirmation 142, stop 140, target 51, time 41.

### Checks

- Audit (`audit`): 60 random trades, reaction close and B1 re-done with pandas time windows: 0 problems. Corrupted copy (8 reaction closes moved 0.1%, 8 B1 results +0.3R): 16 of 16 flagged.
- B2 re-done from scratch (pandas M15 resample, own exit loop) on 80 random setups, 32 of them traded: 0 mismatches.

### Plain words

- B1 and B2 fail for all four active strategies. Cutting a trade when the first M15 candle closes against the entry throws away trades that later reach the target: every strategy's total R falls (CRT +109.5R -> +32.0R).
- Waiting for a rejection candle at the entry keeps fewer than half the setups and does not raise the average R in both halves and both pair sets for any strategy.
- The first table is not a signal: a trade whose first M15 candle closes back its way is already in profit, so a better average there is partly the trade's own result. B1 and B2 are the forms you could act on, and both fail.

