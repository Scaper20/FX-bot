# Spec v69: TTrades' A+ checklist on H1, tested properly

Pre-registered 1 Dec 2026, before any result was looked at. Ore: "test the A+ checklist on H1 properly."

## Why a new test
In spec v67 the A+ checklist on H1 (a variation, not the primary) made +0.76R a trade on GBP/USD + gold (54 trades),
-0.12R on EUR/USD + silver (37) and +0.37R on the other five pairs (58). It was noticed after the results, on the
same data, so it is only a lead. A proper test needs data the rule has never seen, robustness to its settings, and a
check that every trade is correct.

## The rule, frozen (exactly as run in v67, `backtest/ttrades_v67.py`, model "aplus")
H1 candles; D1 external trend with the trade. Sell (buy mirrors): (1) a candle trades more than one spread above the
latest confirmed 5-bar swing high (at most 50 candles old; each swing raided once); (2) a bearish external structure
break (MSS/BOS, body close) within 20 candles after the raid; (3) leg = the raid high to the lowest low up to that
break; (4) the latest bearish FVG of the leg overlapping the 0.62-0.79 retrace band; entry = a sell limit at its lower
edge (not below 0.5), valid 20 candles; (5) stop = the raid high + 2 spreads; target = the nearest untaken confirmed
swing low below the leg low; at least 1:3 after spread; time stop 4 days. Scored on the finest candles (1-minute where
available, else 5-minute), spread included.

## Test 1 - fresh markets (primary)
15 currency pairs never used for this rule: USD/JPY, AUD/USD, GBP/JPY, EUR/JPY, USD/CAD, NZD/USD, EUR/GBP, GBP/CHF,
GBP/NZD, AUD/CHF, NZD/CHF, GBP/CAD, CAD/JPY, CAD/CHF, AUD/CAD (Twelve Data 5-minute, mid-2022 - Nov 2026, spreads as
assumed in specs v33/v34). **Passes if** average R after spread > 0 with at least 50 trades, positive before 2024 and
from 2024, and wins (R > 0) above chance (z >= 2).

## Test 2 - robustness (the 9 original markets + the 15 fresh ones)
One setting changed at a time: retrace band 0.5-0.79 / 0.62-0.705 / 0.705-0.79; raid-to-break window 10 / 30; raid
size 0 / 2 spreads; limit valid 10 / 40 candles; target: half at the leg low then the rest (M2); without the D1 trend.
**Passes if** at least 7 of these 10 variants are positive (all markets pooled).

## Test 3 - audit
100 random trades re-checked from the candles by separate code (raid, break, leg, FVG in the band, entry above price,
stop, target untaken, fill), plus the look-ahead test: the same trade is found when every candle after the order's
decision is deleted. **Passes if** 0 problems.

## Use
All three pass -> the H1 A+ checklist goes live as a new strategy (Ore's standing instruction; shown and alerted,
labelled with this evidence; not in the prop plan until a prop simulation says so). Otherwise it stays a tested idea.

## Results (run 1 Dec 2026; `backtest/aplus_h1_v69.py PAIR` then no args, report `backtest/reports/aplus_h1_v69.md`,
audit `backtest/out/v69_audit.csv`)
The frozen rule reproduces v67 exactly (EUR/CAD: same 12 trades, same R).
- **Test 1 (fresh markets) FAILS:** 15 new pairs, 159 trades, -0.31R a trade (-49.1R), 18% wins; before 2024 -0.04R
  (68), from 2024 -0.51R (91); z -0.8. 9 of 15 pairs negative.
- **Test 2 (robustness):** 7 of 11 variants positive pooled over all 24 markets (the spec counted 10; there are 11: 3
  bands, 2 windows, 2 raid sizes, 2 validities, M2, no trend). Base +0.03R (308 trades): the +0.76R lead came from the
  original data.
- **Test 3 (audit) passes:** 100 random trades, 0 problems, look-ahead test included; the checker flagged every trade
  when GBP/USD entries and targets were deliberately corrupted.
**Verdict: does not go live** (Test 1 fails). The H1 result in v67 was luck on those markets.
