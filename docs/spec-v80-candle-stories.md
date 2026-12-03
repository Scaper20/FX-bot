# Spec v80: what does a daily candle's story tell about the next day?

Pre-registered 3 Dec 2026, before any result was run. Research behind it: `docs/candle_stories/README.md`.
Code: `backtest/candles_v80.py` (classifier `engine/candle_story.py`, shared so the site can later use the same words). Report: `backtest/reports/candle_stories_v80.md`.

## Question
Ore: every daily candle tells a story (who controlled, what was rejected, what it did against yesterday). Does that story say anything measurable about the next day, before looking at the bigger picture?

## Data
- 24 markets, Nov 2021 - Nov 2026: main GBP/USD, gold (Dukascopy M1); fresh EUR/USD, silver (Dukascopy M1); other = the 5 other live pairs (USD/CHF, GBP/AUD, AUD/JPY, EUR/NZD, EUR/CAD); new = 15 more pairs (Twelve Data M5), the same sets as v69-v79.
- D1 candles in GMT+0 (Exness MT5 time), built from M1/M5. The short Sunday candle is merged into Monday (a 2-hour candle carries no daily story). Saturdays dropped. A day needs at least 70% of its normal minutes, else it and the next day are skipped.
- ATR = mean true range of the 20 days before the candle (known at its close). First 25 days of each market skipped.

## Classifier (exact; shared code)
Shares of the range R = high - low: body B, upper wick U, lower wick W, close location CL = (close - low) / R.
Single shape (first match wins): doji B <= 0.10 (dragonfly U <= 0.10; gravestone W <= 0.10; long-legged U >= 0.30 and W >= 0.30; else plain doji) -> hammer shape B <= 0.35, W >= 2B, U <= 0.15 -> star shape B <= 0.35, U >= 2B, W <= 0.15 -> spinning top B <= 0.35 -> marubozu B >= 0.85 -> strong body B >= 0.60 -> normal.
Prior move = close of yesterday minus close 6 days ago. Hammer shape after a fall = hammer, after a rise = hanging man; star shape after a rise = shooting star, after a fall = inverted hammer.
Size tags: big R >= 1.5 ATR, small R <= 0.6 ATR, NR4 / NR7 (narrowest of last 4 / 7), WR7.
Two-candle (today vs yesterday): inside day; outside day (closing up / down); swept yesterday's high and closed back below it without taking the low (CRT bearish) and the stricter close inside yesterday's body; mirror for lows; breakout close above yesterday's high / below its low; engulfing (body covers yesterday's body, opposite colours, yesterday B >= 0.1); harami (body inside yesterday's body, opposite colours, yesterday B >= 0.5); piercing / dark cloud (yesterday B >= 0.5, today closes beyond yesterday's body middle but not beyond its open); tweezer bottom / top (lows / highs within 0.05 ATR, colours down then up / up then down).
Three-candle: morning / evening star (day-2 B >= 0.5, day-1 B <= 0.3, today closes beyond day-2's body middle, colours right); three white soldiers / black crows (three same colour, each B >= 0.5, each close beyond the last, CL >= 0.7 / <= 0.3); three inside up / down (harami then close beyond day-2's open); three outside up / down (engulfing then close beyond the engulfing candle's close).
Each story has a claimed direction from the books (table in the research page): +1 bullish, -1 bearish, 0 neutral. Neutral stories: doji, long-legged doji, spinning top, inside day, NR4, NR7, small, big, WR7.

## Outcomes (day t+1 = the next GMT+0 day)
- O1 primary, directional stories: next-day close-to-close move in ATR units, times the claimed direction, minus that market's average daily move times the direction (so drift cannot make a story look good).
- O2 directional: does the next day take today's extreme on the claimed side (high for bullish, low for bearish)? Shape alone makes this easier or harder (a hammer closes near its high), so the comparison is with the expected rate for the same distance: from all days of all markets, the take rate in 20 bins of (distance from close to that extreme) / ATR. Excess = observed - expected.
- O3: close-to-close over the next 3 days, in ATR, times direction, drift-adjusted (report only).
- O4 neutral stories: next-day range / ATR minus the market average (does a quiet or undecided day lead to a bigger day?).
- O5 (report only): next day's first extreme, from intraday candles: did the next day make its low before its high? Compared with the all-days rate.

## Statistics
Days on the same date across markets move together (the US dollar), so each story's outcomes are averaged per date first and the t-statistic is taken over dates. 39 stories x 2 outcomes: a pass needs t >= 3.0.

## Pass rule (fixed now)
A story passes on an outcome when, pooled over all 24 markets: n >= 150 days, effect in the claimed direction with t >= 3.0, the same sign in all four market sets (main, fresh, other, new), and in both halves (Nov 2021 - Apr 2024, May 2024 - Nov 2026). A story whose effect is significant (t <= -3.0) the other way with the same consistency is reported as "works in reverse" (not a pass of the book's claim; a separate finding).
Neutral stories pass on O4 with the same rule (either sign reported as found).
Trading check, report only: O1 after spread (the market's spread / ATR subtracted) = a one-day trade at the next open, held to the next close.

## Part B (only for stories that pass O1 or O2)
The latest finished D1 candle's story at each live-strategy trade (v61 replay fills, engine v2.13 rules, active strategies, Jun 2022 - Nov 2026, 8 pairs): agree / against / none. Rule as in v53c: skip "against" only if kept trades beat all trades in avg R in both halves and skipped trades are negative in total. If nothing passes Part A, Part B runs report-only on the five stories with the largest |t| on O1, labelled post-hoc.

## Part C (report only)
The same tables on H4 candles (GMT+0 4-hour candles), to see whether shorter candles tell the same story.

## What would change live
Nothing automatically. A pass is offered to Ore as a bias or display. Separately, and whatever the result, the classifier can write each pair's last daily candle as a plain-words story on the Scanner page (display, Ore's choice).

## Results (3 Dec 2026, run after the spec above was fixed)
Report: `backtest/reports/candle_stories_v80.md`. Tables: `backtest/out/v80_table.csv`, `v80h4_table.csv`.
Disclosure: the spec text says "39 stories x 2 outcomes"; the classifier as written has 43 stories (34 directional + 9 neutral). The pass bar (t >= 3 with the four-set and two-half consistency) was kept as written; with 34 x 2 directional tests it stays strict enough (a t >= 3 by luck is about 1 in 370 per test).
- Data: 30,689 valid D1 candles, 24 markets, 30 Nov 2021 - 27 Nov 2026. All days: the next day takes a given extreme 48.2% of the time; its low comes first 50.7%.
- **Direction (O1): 0 of 34 stories predict the next close.** Largest |t| 2.7 (three outside up, -0.072 ATR, the wrong way). After spread 4 of 34 positive, best +0.021 ATR. Bullish marubozu -0.080 (t -2.4), close above yesterday's high -0.034 (t -2.0): strong up days slightly give back, not continue.
- **O2: only the hammer passes** (next day takes its high +6.3 pts above the expected rate, t 3.4, 79% of the time). Post-hoc net check (claimed side minus opposite side) weakens it: +7.4 pts, t 2.2, fresh set -0.07 -> not robust.
- **Size (O4) is the one clear story**: big day +0.277 ATR next range (t 9.6), WR7 +0.158 (t 5.9), small day -0.164 (t -12.5), NR4 -0.072, NR7 -0.096, all consistent. A quiet day is followed by a quieter-than-average day (NR7 next range 0.93 ATR vs 1.03 for all days, though a median 1.49x its own range); a big day by a bigger one. Volatility clusters; the Crabel "coil then release" is only true relative to the coil itself.
- Next-day order (O5, report only, none pass): after a bullish marubozu the high comes first 55% (t 2.4), three white soldiers 57.5%; after a dragonfly the low comes first 60% (n 131).
- **Part B**: hammer 6 trades -> fails (skipped trades +3.5R). Post-hoc top 5 by |t| (three outside up, bullish marubozu, breakout up, hanging man, strong bearish body): all fail; trades against them did as well or better (breakout up against: 92 trades +0.65R).
- **Part C (H4)**: 0 O1 passes, O1 after spread negative for all 34; 15 O2 passes and the post-hoc net check holds for several (outside days, engulfing, CRT, harami, morning/evening star, tweezer top, strong bodies), about +3 to +5 pts: the next H4 candle runs the claimed extreme slightly more often but does not close further. Too small to trade after spread.
- Verdict: **a daily candle's shape or formation does not tell the next day's direction on these 24 markets; its size tells the next day's size.** No live change. Display of each pair's last daily-candle story (plain words, `engine/candle_story.narrate`) offered to Ore.
