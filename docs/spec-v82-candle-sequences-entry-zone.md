# Spec v82: candle sequences vs market direction, and the reaction candle at the entry zone

Pre-registered 3 Dec 2026, before any result was run. Follows v80 (single daily candles) and v81 (38 readings at the decision).
Ore after v81: "does it help with market direction and also, you can check back as many candles as you need, not just the last candle"; chose "Test candle at the entry zone".

## Part A: does the story of the last N candles tell the next candle's direction?
Markets: the 24 of v80 (sets main / fresh / other / new). Timeframes M15, H1, H4, D1 (GMT+0, Sunday joins Monday), W1. Lookback N = 1, 3, 5, 10, 20 closed candles (everything known at the close of candle t).
Readings (each gives +1 up / -1 down / 0):
- S1 closes: sign of (up closes - down closes) over the N candles.
- S2 who won: sign of the average close location - 0.5.
- S3 wick pressure: sign of (sum of lower wicks - sum of upper wicks) / sum of ranges, if |value| >= 0.05.
- S4 position: close of t in the N-candle high-low range: top third up, bottom third down (N >= 3).
- S5 story: sign of the sum of the v81 closed-candle votes (close location, rejection wick, named patterns, vs previous candle, displacement, failed pattern) over the N candles.
- S6 sweep and reclaim: candle t took the low of the N candles before it and closed back above it -> up; mirror -> down (N >= 3).
Outcome: next candle's close-to-close move in ATR(20) units times the reading, minus the market's average move times the reading (drift removed). Also next 3 candles (report only) and the share of next candles closing the reading's way.
Statistics: averaged per candle time across markets first (markets move together), t over candle times. 6 readings x 5 N x 5 timeframes (S4/S6 not at N = 1): 140 tests -> a pass needs t >= 3.0, the same sign in all 4 market sets and both halves (split 1 May 2024), and a positive average after the market's spread (spread / ATR subtracted per candle). A "works in reverse" result (t <= -3 with the same consistency) is reported separately.
If any reading passes on H4, D1 or W1, it is then tried as a direction rule on the v61 replay trades (skip trades against it; v53c rule: kept beat all in both halves and both pair sets, skipped negative in total, random-removal p < 0.05). If none passes, this step is not run.

## Part B: the reaction candle when price reaches the entry zone
Trades: v61 replay fills (active four; paused reported only), limit orders only (fill at least 5 minutes after the card was first shown). The reaction candle = the M15 candle containing the fill (and the M5 candle, report only).
- B1 (hold or cut): a reaction candle that closes back the trade's way (buy: close above the entry) with a rejection wick on the stop side >= 40% of its range = "rejected". Rule tested: when the reaction candle closes beyond the entry against the trade (buy: close below the entry), exit at that close. R of that exit = (close - entry) / (entry - stop) for a buy, minus nothing extra (the spread was paid at entry).
- B2 (wait for confirmation): no blind limit. After price first reaches the entry, enter at the close of the first M15 candle that closes back the trade's way with a rejection wick >= 40%, within 4 M15 candles of the touch; stop and target unchanged (stop beyond the candle's extreme if that is farther); entry pays the market's spread; no confirmation -> no trade. Exits simulated on 1-minute (Dukascopy) or 5-minute (Twelve Data) bars: stop first if both in one bar; held until stop, target, or the original trade's exit time if it ended by time, max 5 days.
Pass (per strategy, each of B1 and B2): avg R above the live trades on the same setups in both halves and both pair sets (A = GBP/USD, gold, EUR/USD; B = other 5), and total R not lower than live.

## What would change live
Nothing automatically. A Part A pass is offered as a direction rule or display; a B1 pass as a management option on cards; a B2 pass as an alternative entry. Whatever the results, cards will carry the plain-words candle story (Ore's choice, display only).

## Results (run 3 Dec 2026, after this spec was committed)
Full tables: `backtest/reports/candle_sequences_v82.md`, `backtest/out/v82a_table.csv`, `backtest/out/v82b_trades.csv`.

**Part A: 0 of 140 pass.** 42 readings "work in reverse" (t <= -3, same sign everywhere): 24 of 28 M15 readings, 17 of 28 H1 readings and D1 close location over 3 candles (t -3.0). The largest is M15 close location of the last candle, t -39.4: the next candle leans against the recent candle story. Hit rates 45-48%; after the spread every reading loses (M15 about -0.30 ATR per candle, H1 about -0.15). Nothing passes on H4, D1 or W1, so the follow-up direction rule on the replay is not run.

**Part B: B1 and B2 fail for all four active strategies.** 1,694 limit fills (562 active).
- B1 (cut at the reaction close if it closed against the entry): total R falls for every strategy (CRT +109.5 -> +32.0, IRL/ERL +49.2 -> +2.8, Lingard +23.7 -> -0.9, Ore's model +21.0 -> -15.1), lower in every half and set.
- B2 (wait for an M15 rejection candle, enter at its close): 232 of 562 active setups confirm; average R lower than live for all four (CRT +0.31 vs +0.34, IRL/ERL +0.21 vs +0.46, Lingard +0.28 vs +0.42, Ore's model +0.16 vs +0.28) and total R about a third of live.
- Report only: trades whose reaction candle rejected did better than those closing against the entry (CRT +0.80 vs +0.01), but that split is partly the trade's own result (it is already in profit), which is why B1/B2 are the tested forms.

Checks: Part A audit 60 candles 0 problems, corrupted copy 26 flagged; Part B audit 60 trades 0 problems, corrupted copy 16/16 flagged; B2 rebuilt from scratch on 80 setups, 0 mismatches.

Live change: none. Cards get the plain-words candle story (display only), as Ore chose.
