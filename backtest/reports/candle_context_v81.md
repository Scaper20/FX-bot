# Spec v81: candle stories on every timeframe as context for every strategy

Pre-registered: `docs/spec-v81-candle-context.md`. Trades: engine v2.13 live-scanner replay (spec v61), Jun 2022 - Nov 2026, 8 pairs: 647 active trades, 1141 paused. Set A = GBP/USD, gold, EUR/USD; set B = the 5 other live pairs. 38 votes per trade (6 readings of the last closed candle on M15, H1, H4, D1, W1 + 2 readings of the forming H1, H4, D1, W1 candle), each +1 with the trade, -1 against. S = sum.

S over active trades: median 5, middle half -1 to 10, S < 0 on 26% of trades.

## Primary 1: skip trades whose candles are against them (S < 0)

Pass = kept avg R above all trades in both halves and both pair sets, skipped trades negative in total, random-removal p < 0.05.

| Strategy | Trades | All | Kept (n) | Skipped (n) | Skipped total R | 1st half all -> kept | 2nd half | Set A | Set B | p | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| CRT | 408 | +0.46 | +0.44 (316) | +0.53 (92) | +48.4 | +0.59 -> +0.37 | +0.39 -> +0.49 | +0.49 -> +0.45 | +0.44 -> +0.44 | 0.607 | fail |
| IRL/ERL | 108 | +0.45 | +0.54 (79) | +0.18 (29) | +5.3 | +0.55 -> +0.70 | +0.38 -> +0.44 | +0.41 -> +0.57 | +0.46 -> +0.53 | 0.206 | fail |
| Lingard | 56 | +0.42 | +0.38 (32) | +0.48 (24) | +11.4 | +0.76 -> +1.40 | +0.17 -> -0.08 | +0.50 -> +0.45 | +0.36 -> +0.33 | 0.557 | fail |
| Ore's model | 75 | +0.28 | +0.24 (55) | +0.40 (20) | +8.0 | +0.22 -> +0.33 | +0.31 -> +0.18 | +0.33 -> +0.33 | +0.24 -> +0.14 | 0.740 | fail |
| Toni (paused) | 1049 | -0.10 | -0.09 (811) | -0.11 (238) | -26.2 | -0.06 -> -0.02 | -0.13 -> -0.16 | -0.18 -> -0.15 | -0.05 -> -0.06 | 0.464 | report only |
| Order block (paused) | 92 | -0.07 | +0.01 (77) | -0.47 (15) | -7.0 | -0.05 -> +0.13 | -0.09 -> -0.11 | -0.43 -> -0.34 | +0.10 -> +0.18 | 0.194 | report only |

## Primary 2: does a higher score mean a better trade? (active four pooled)

| Score third | S range | Trades | Avg R | Target hit | 1st half | 2nd half | Set A | Set B |
|---|---|---|---|---|---|---|---|---|
| low | -15 to 2 | 216 | +0.43 | 17% | +0.74 | +0.21 | +0.50 | +0.38 |
| middle | 2 to 8 | 215 | +0.61 | 21% | +0.38 | +0.72 | +0.71 | +0.51 |
| high | 8 to 22 | 216 | +0.27 | 14% | +0.53 | +0.11 | +0.19 | +0.35 |

Regression of R on S (clustered by decision day): -0.0060 R per vote, t -0.38. Top third above bottom third in all four splits: no. **Primary 2: fail.**

By strategy (report only):

| Strategy | Trades | slope per vote | t | low third | high third |
|---|---|---|---|---|---|
| CRT | 408 | -0.0089 | -0.40 | +0.44 | +0.26 |
| IRL/ERL | 108 | +0.0070 | +0.25 | +0.29 | +0.46 |
| Lingard | 56 | -0.0047 | -0.13 | +0.23 | +0.26 |
| Ore's model | 75 | -0.0169 | -0.50 | +0.60 | +0.28 |
| Toni (paused) | 1049 | +0.0021 | +0.27 | -0.09 | -0.06 |
| Order block (paused) | 92 | -0.0155 | -0.55 | +0.03 | -0.19 |

## Report only (post-hoc): each timeframe's own score (active four)

| Timeframe | votes | share with the trade | share against | slope per vote | t | sub-score < 0: n, avg R | >= 0: avg R |
|---|---|---|---|---|---|---|---|
| M15 | 6 | 31% | 20% | -0.0598 | -1.44 | 244, +0.61 | +0.33 |
| H1 | 8 | 28% | 12% | +0.0175 | +0.42 | 181, +0.41 | +0.45 |
| H4 | 8 | 33% | 9% | +0.0389 | +0.96 | 104, +0.37 | +0.45 |
| D1 | 8 | 28% | 25% | -0.0300 | -0.80 | 278, +0.45 | +0.43 |
| W1 | 8 | 29% | 23% | +0.0173 | +0.45 | 240, +0.39 | +0.47 |

## Report only (post-hoc): each single reading (active four)

Against = the reading points the other way. t = Welch t of (with or none) minus (against). A lead needs |t| >= 3 (38 tries).

| Reading | With: n, avg R | None: n, avg R | Against: n, avg R | t (not-against minus against) | lead? |
|---|---|---|---|---|---|
| M15 close location | 272, +0.23 | 198, +0.27 | 177, +0.94 | -2.28 |  |
| M15 rejection wick | 95, +0.40 | 416, +0.41 | 136, +0.54 | -0.42 |  |
| M15 named patterns | 350, +0.30 | 67, +0.34 | 230, +0.66 | -1.42 |  |
| M15 vs previous candle | 329, +0.37 | 120, +0.26 | 198, +0.65 | -1.15 |  |
| M15 displacement | 85, +0.13 | 536, +0.46 | 26, +0.87 | -0.67 |  |
| M15 failed pattern | 60, +0.44 | 563, +0.46 | 24, -0.07 | +1.29 |  |
| H1 close location | 369, +0.46 | 172, +0.24 | 106, +0.67 | -0.82 |  |
| H1 rejection wick | 114, +0.79 | 430, +0.41 | 103, +0.14 | +1.29 |  |
| H1 named patterns | 416, +0.49 | 65, +0.38 | 166, +0.31 | +0.66 |  |
| H1 vs previous candle | 368, +0.39 | 110, +0.53 | 169, +0.48 | -0.21 |  |
| H1 displacement | 118, +0.44 | 515, +0.43 | 14, +0.59 | -0.25 |  |
| H1 failed pattern | 74, +0.54 | 562, +0.41 | 11, +0.85 | -0.51 |  |
| H4 close location | 332, +0.51 | 257, +0.40 | 58, +0.17 | +1.03 |  |
| H4 rejection wick | 231, +0.51 | 362, +0.38 | 54, +0.51 | -0.18 |  |
| H4 named patterns | 525, +0.46 | 42, +0.20 | 80, +0.37 | +0.30 |  |
| H4 vs previous candle | 524, +0.46 | 50, +0.65 | 73, +0.13 | +1.34 |  |
| H4 displacement | 33, +0.61 | 604, +0.43 | 10, +0.04 | +0.72 |  |
| H4 failed pattern | 39, +0.37 | 596, +0.44 | 12, +0.33 | +0.17 |  |
| D1 close location | 230, +0.30 | 183, +0.54 | 234, +0.48 | -0.33 |  |
| D1 rejection wick | 91, +0.55 | 461, +0.43 | 95, +0.37 | +0.31 |  |
| D1 named patterns | 307, +0.30 | 57, +0.36 | 283, +0.60 | -1.26 |  |
| D1 vs previous candle | 287, +0.31 | 120, +0.34 | 240, +0.64 | -1.31 |  |
| D1 displacement | 57, +0.11 | 541, +0.41 | 49, +1.10 | -1.47 |  |
| D1 failed pattern | 43, +0.42 | 561, +0.43 | 43, +0.52 | -0.18 |  |
| W1 close location | 272, +0.50 | 205, +0.36 | 170, +0.42 | +0.08 |  |
| W1 rejection wick | 112, +0.15 | 423, +0.56 | 112, +0.24 | +0.97 |  |
| W1 named patterns | 347, +0.41 | 64, +0.65 | 236, +0.41 | +0.16 |  |
| W1 vs previous candle | 320, +0.48 | 107, +0.52 | 220, +0.32 | +0.79 |  |
| W1 displacement | 51, +0.44 | 570, +0.41 | 26, +1.06 | -1.33 |  |
| W1 failed pattern | 35, +0.56 | 572, +0.42 | 40, +0.52 | -0.25 |  |
| H1 forming: power of three (vs open) | 4, +1.00 | 595, +0.45 | 48, +0.15 | +1.09 |  |
| H1 forming: sweep in progress | 1, -1.00 | 621, +0.43 | 25, +0.60 | -0.41 |  |
| H4 forming: power of three (vs open) | 0, - | 499, +0.48 | 148, +0.27 | +1.03 |  |
| H4 forming: sweep in progress | 25, -0.08 | 597, +0.47 | 25, +0.12 | +0.85 |  |
| D1 forming: power of three (vs open) | 295, +0.63 | 132, +0.18 | 220, +0.32 | +0.80 |  |
| D1 forming: sweep in progress | 153, +0.23 | 374, +0.60 | 120, +0.19 | +1.20 |  |
| W1 forming: power of three (vs open) | 270, +0.63 | 143, +0.34 | 234, +0.27 | +1.11 |  |
| W1 forming: sweep in progress | 99, +0.33 | 420, +0.42 | 128, +0.58 | -0.53 |  |

Leads (|t| >= 3): none.

## Report only: size of the last daily candle (v80's real story)

| Last D1 candle | Trades | Avg R | Target hit |
|---|---|---|---|
| small (<= 0.6 ATR) | 70 | +1.03 | 24% |
| narrowest of 7 | 76 | +0.98 | 26% |
| big (>= 1.5 ATR) | 92 | +0.84 | 15% |
| widest of 7 | 107 | +0.84 | 15% |
| none of these | 414 | +0.25 | 16% |

Read with the spread and trade type in mind: no test, no rule.


### Post-hoc check of the size line (run after seeing the table above)
Trades after an unusual D1 (small, NR7, big or WR7) vs ordinary days, active four: 1st half +0.65 vs +0.51R, 2nd half +0.83 vs +0.10R, set A +0.87 vs +0.21R, set B +0.66 vs +0.28R; clustered t 1.84. But without the 5 biggest winners only +0.35 vs +0.25R; IRL/ERL goes the other way (+0.12 vs +0.59R); paused Toni + order block the other way too (-0.20 vs -0.04R, 387 / 754 trades). A few big runners, not a context edge. Not a lead.

### Why the forming-candle readings are mostly "none" or "against"
583 of 647 active trades are decided exactly on the hour (a candle close), so the new H1 candle has no bars yet. CRT and Lingard decide on H4 closes (H4 forming = none). IRL/ERL and Ore's model decide right after a break in the trade's direction, so price is already on the trade's side of the H4 open (power of three = against). Power of three is measured at the decision, as pre-registered, not at the later limit fill.

Audit: 100 random trades rebuilt from raw bars with simple loops (L1, L2, L4, N1, N2 on all 5 timeframes): 0 problems after fixing a time-unit bug the first audit caught (price files in milliseconds vs trade times in microseconds made every forming-candle reading look at the wrong bar; closed-candle readings were unaffected).
Corrupted-copy check: 16 of 16 flipped votes flagged.
