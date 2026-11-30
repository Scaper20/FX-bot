# Spec v45: what a ranging market is, and how each strategy does in one (pre-registered 30 Nov 2026)

## Why
Ore, 30 Nov 2026: "Look deeper into the ranging market filter, i think to understand it, you have to define a ranging
market." Spec v42 used generic trend-strength indicators (ADX etc.); none said *where* the range is.

## The definition (from the common elements of the sources; Ore to confirm on the example charts)
Sources: classic price action (a trading range = price moving between a support floor and a resistance ceiling, each
tested at least twice: CFI, FXCM, IG; Al Brooks: "an area of two-sided trading"), Wyckoff (the range's edges are set
by tested swing points), ICT/SMC (sideways price inside the dealing range, range high / range low, equilibrium at
50%; a dealing range alone is not "sideways"). None is a formal standard.

**A market is ranging on a timeframe when price is boxed in and trading both ways inside the box: it has visited the
top and the bottom of the box alternately at least twice each, and has not broken out.** Two codings:

1. **Box range (classic).** At each closed candle, take the last N candles (D1: N = 20, one trading month; H4: N = 30,
   one trading week). Box = their highest high to lowest low. Top zone = top 25% of the box, bottom zone = bottom 25%.
   Mark each candle that reaches a zone (high in the top zone = T, low in the bottom zone = B), merge repeats, and the
   market is ranging if the sequence alternates at least 4 times (T,B,T,B or B,T,B,T = two visits to each side) and
   the latest close is inside the box.
2. **Structure range (Ore's framework).** The dealing range = the current external high and low (the same structure
   code every smart-money strategy uses). Ranging if no BOS or MSS happened in the last N candles (same N) and,
   within those N candles, price visited the top 25% and the bottom 25% of the dealing range alternately at least
   twice each.

Both on D1 and on H4, known at the close of the last finished candle before a setup (no look-ahead).

## Part 1: describe the market (report)
For GBP/USD, gold, EUR/USD, silver and the 5 other live pairs: share of time ranging per definition and timeframe,
typical length of a range, and example charts with the detected box drawn, for Ore to check by eye.

## Part 2: each strategy, ranging vs not (rule)
Trades = the live settings (engine v2.6): backtest Nov 2021 - Nov 2026 on GBP/USD + gold (set 1) and EUR/USD + silver
(set 2), and the live-scanner replay 2025 - 18 Nov 2026 on all 8 live pairs (set 3); order block and Lingard with
Ore's block (spec v43). For each strategy and each of the 4 filters (box/structure x D1/H4):
**"skip ranging" helps** only if, on all three sets, the kept trades average more R than all trades, the removed ones
average less than the kept ones, at least half are kept; **and** the same holds with N x 0.75 and N x 1.5 (D1 15 / 30,
H4 22 / 45); **and** a random removal of the same size does as well on all three sets less than 5% of the time
(2,000 draws). Only then is it proposed for live; Ore decides.
The mirror is checked the same way: **"trade only in ranges"** (keep the ranging trades) for strategies built around
ranges (IRL/ERL, CRT), since v42 hinted they do better there.

## Part 3: where in the range (report only, not a rule)
For ranging trades: entry location in the box (bottom 25%, middle 50%, top 25%) and direction (towards the middle vs
towards the nearer edge), average R per group. This is exploratory: small groups, many cuts.

## Warning, stated before the run
4 filters x 2 directions x 6 strategies; the robustness and luck checks are there to stop chance passes. Ranges are
judged on the box at the time, so a "range" can still be the start of a breakout.

## Results
(appended after the run)
Run 30 Nov 2026: `python -m backtest.range_def_v45 PAIR` for 9 markets, then no args (`backtest/out/rd45_describe.csv`,
`rd45_part2.csv`, `rd45_part3.csv`, `rd45_trades.csv`).

### Part 1: how often
**Box range**: D1 ranging 12-23% of the time (GBP/USD 16%, gold 14%, EUR/USD 15%, silver 12%, USD/CHF 16%, GBP/AUD
14%, AUD/JPY 18%, EUR/CAD 19%, EUR/NZD 23%); H4 15-22%. A ranging stretch lasts a median 4 D1 / 6 H4 candles past the
point it is first recognised. **Structure range**: 0-2% only. Checked: on GBP/USD D1, 34% of days have had no BOS/MSS in
20 days, but in almost all of them price stays at one end of the dealing range (the range spans the whole leg, from the
protected low to the external high); swinging across it twice in 20 candles is rare. Coded as written, it cannot work as
a filter. Example charts (box): GBP/USD D1 Jan 2024, gold D1 Jun 2023 (an edge case: a slow drift down inside the box),
EUR/USD H4 Aug 2025, GBP/AUD H4 Mar 2026, and gold D1 late 2024 (trending, not flagged).

### Part 2: skip ranging / only ranging (box; structure flags too rare)
Average R, all trades -> kept (skip ranging), sets main / fresh / live replay:
| Strategy | D1 box | H4 box | Verdict |
|---|---|---|---|
| Ore's model | +0.32->+0.30 / +0.50->+0.53 / +0.06->+0.17 | +0.32->+0.35 / +0.50->+0.60 / +0.06->+0.11 | no (fails N robustness; luck p 0.06-0.07) |
| IRL/ERL | +0.46->+0.22 / +0.10->-0.14 / +0.34->+0.03 | +0.46->+0.63 / +0.10->+0.17 / +0.34->+0.44 | no (H4 fails at N 22) |
| Lingard | -0.39->-0.31 / +0.38->+0.37 / +0.13->+0.48 | -0.39->-0.39 / +0.38->+0.44 / +0.13->+0.38 | no |
| Order block | -0.59->-0.70 / -0.31->-0.52 / -0.40->-0.50 | -0.59->-0.67 / -0.31->-0.31 / -0.40->-0.53 | no (skipping makes it worse) |
| Toni | -0.06->-0.12 / -0.17->-0.20 / -0.11->-0.11 | -0.06->-0.06 / -0.17->-0.18 / -0.11->-0.11 | no |
| CRT | -0.11->-0.10 / -0.23->-0.23 / -0.11->-0.07 | -0.11->-0.14 / -0.23->-0.24 / -0.11->-0.10 | no |
**Nothing passes**: skipping a defined range does not reliably help any strategy. (The v42 ADX effect was about weak
trend strength, not ranges.)

**Lead, not a pass: IRL/ERL only when D1 is in a box range** - +1.37R (5 trades) / +1.37R (5) / +1.07R (15) vs
+0.46 / +0.10 / +0.34 for all IRL/ERL trades; random picks match it < 0.1% of the time. It fails the pre-registered
rule only because "keep at least half" cannot hold for a filter that keeps the ~17% ranging trades (a flaw in how the
mirror check was written), and it is not stable: with a 15-day box the fresh set turns negative (-0.20R, 5 trades); the
sets overlap (about 21 distinct trades). Consistent with the idea of IRL/ERL (internal -> external range liquidity), but
far too few trades to act on. Not live; worth watching and re-testing on new data.

### Part 3: where in the range (exploratory)
Groups are 1-15 trades for every strategy except Toni and CRT (whose CRT counts are pooled entry options). Nothing
readable; no conclusions drawn.
