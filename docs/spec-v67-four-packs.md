# Spec v67: four new packs (TTrades CISD, TTrades A+ checklist, Smart Risk A+, Craig Percoco)

Pre-registered 1 Dec 2026, before any result was looked at. Ore: "implement these, there's also a CISD training
pack". Packs in `docs/packs_dec1/` (notes + frames from each creator's free video). Everything below is mechanical;
where a pack leaves a choice open, the choice is written here and marked (choice).

Markets: main GBP/USD + gold, fresh EUR/USD + silver (Dukascopy M1, Nov 2021 - Nov 2026), other USD/CHF, GBP/AUD,
AUD/JPY, EUR/NZD, EUR/CAD (Twelve Data M5, mid-2022 - Nov 2026). After spread (live spreads); limit orders, stop first
if both are hit in one candle. Structure = the engine's external structure (body-close breaks), the same as every
live smart-money strategy. Daily bias = the live D1 external trend. Directions mirror (sells shown).

## Part A: TTrades CISD (pack 3)
**A0. Definition check (no test).** TTrades' CISD = a close through the open of the first candle of the run of
up-close candles that made the high. The live CRT trigger already uses exactly that. Two differences: (1) the live
rule lets the high candle itself be the CISD candle (pack: the close must come after the run), (2) if the high is made
by a down-close candle it looks back up to 10 candles for the run.
**A1. CRT, strict CISD:** skip the CRT trades where the CISD candle is the high candle itself (pack rule). Judged on
the 406 CISD trades of the spec v61 replay with the spec v60 rule (vs live).
**A2. CRT, standard-deviation targets:** the live pick's entry and stop with the target at the -2 / -2.5 projection
of the manipulation leg (sweep extreme to the lowest low between the sweep and the CISD close), 408 replay cards,
re-scored with the v62 simulator; v60 rule vs live.
**A3. CISD entry model (standalone):** on M5 and M15. Manipulation = a candle trades above the latest confirmed swing
high (external structure leg high or a 5-bar fractal high within the last 50 candles, (choice)) and the CISD follows
within 20 candles: a close below the open of the first candle of the up-close run that made the new high. Context
(choice, two versions): (i) D1 trend down; (ii) the high was made inside an untouched H1/H4 order block or FVG (the
live Ore's-model zones) - plus (iii) both. Entry: E1 market at the CISD close; E2 limit at the CISD level (retest of
the series = its order block), valid 20 candles. Stop: the manipulation high + 2 spreads. Target: the -2 projection
of the manipulation leg; skip if under 2R (pack) - and for the site's own minimum, versions with 1:3 reported too.
Hold 2 days. **Primary: M15, context (i) D1 trend, E2 limit at the CISD level, -2 target.**

## Part B: TTrades A+ checklist (pack 2)
On M5, M15, H1 entries, with the D1 bias (pack: "after he already has a daily bias"). Sell:
1. **Stop raid:** a candle trades above the latest confirmed swing high (as A3) - by more than 1 spread (a 1-tick poke
   doesn't count, pack).
2. **MSS / displacement:** the first bearish external MSS / BOS (body close) within 20 candles after the raid.
3. **Premium + OTE:** leg = the raid high to the lowest low up to the MSS candle; entry zone = 0.62-0.79 of the leg
   back up (OTE), premium half only.
4. **PD array** in the zone: the latest bearish FVG of the leg whose range overlaps the OTE (primary), else the order
   block at the raid high (Ore's 2/3-candle block) if its near edge is in the OTE, else the 0.705 level (plain OTE).
   Score = number of arrays overlapping (FVG, OB, OTE).
5. **Entry** limit at the array's near edge (FVG: its bottom for sells; OB: its near edge; OTE: 0.705), valid 20
   candles. **Stop** the raid high + 2 spreads. **Target** the next external liquidity: the lowest of the leg's
   origin swing low / the latest confirmed swing low below the entry (choice); min 1:3 (site rule).
**Primary: M15, D1 bias, FVG-in-OTE entry.** Variations: any array, M5, H1, no bias, partial at the first internal
low with the rest to the target (M2).

## Part C: Smart Risk A+ (pack 1)
Built on spec v37 (Smart Risk order-block quality model, same creator; `backtest/ob_quality_v37.py`), which already
codes H1 (origin from an H4/D1 zone = v37 C1), H2 (sweep + BOS origin = v37 Q2 + BOS), H3 (FVG = v37 Q1) and H5 (an
untaken liquidity target at least 2.5R away = v37 Q4), and the aggressive (direct limit at the zone edge) and
conservative (zone tap -> M5 MSS -> M5 order block) entries. New here: **H4 premium / discount** - the zone's near
edge must be in the upper half (sells) of the dealing range of its timeframe at the decision (engine
`dealing_range`). A+ = C1 and Q1 and Q2 and Q4 and H4. "Who's in control" is taken as given by C1 (choice). Run on all
9 markets (v37 ran 4). **Primary: A+, H1 zones, conservative entry.** Variations: aggressive entry, M15 / H4 zones,
without H4 (= v37 A+), H4 alone. Ultra-conservative nested entries (4 timeframes down to 1m) are not tested: the live
feed has no 1-minute candles (stated, not hidden).

## Part D: Craig Percoco 15m context + 1m entry (pack 4)
Long (shorts mirror). 15m context: price is inside an unfilled bullish 15m FVG in the discount half of the 15m dealing
range. Entry TF 1m: a bullish 1m CHOCH (external MSS, body close) while price is in that FVG (the CHOCH leg's low inside
it); the CHOCH leg (its low to the high of the move up to the CHOCH candle) left a bullish 1m FVG whose midpoint is at
or below 0.5 of the leg. Entry: limit at that FVG's midpoint, valid 30 candles. Stop: the leg low (sweep) or the order
block low if lower, + 2 spreads. Management: stop to break-even at the first 1m bullish BOS after the fill. Target: the
further of 4R and the next unfilled bearish 15m FVG above (its lower edge); hold 1 day.
**Primary: 1m entry, 15m context, on the four M1 markets (main + fresh).** Live-feasible version (the live feed is
M5): H1 context + M5 entry on all 9 markets. Variations: no break-even, fixed 4R.

## Judging
A strategy version **works** (the spec v57 rule) if its average R after spread is above 0 on every set it runs on
(Craig 1m: main and fresh), it has at least 30 trades on the main set, it is positive in both halves (before 2024 /
from 2024, all sets pooled), and its target is hit more often than chance (z >= 2, pooled). A1/A2 use the spec v60
rule against live CRT. Each primary is named above; other versions that work are candidates chosen after the fact.

## Use
Ore's standing instruction (30 Nov 2026): what works goes live, labelled with its evidence - a working primary as a
new strategy (shown and alerted, not in the prop plan until a prop simulation says so); a working A1/A2 as a CRT
change. The 1m Craig version cannot run live on the current feed; if only it works, that is reported instead.

## Results (run 1 Dec 2026; report `backtest/reports/packs_v67.md`, scripts `backtest/sr_aplus_v67.py`,
`ttrades_v67.py`, `craig_v67.py`, `crt_cisd_v67.py`, `packs_v67.py`)
**Nothing works or passes.**
- **A0:** the live CRT trigger is TTrades' CISD. **A1** strict version (skip the 15 of 406 trades whose CISD candle is
  the high itself, -0.05R): +0.46 -> +0.48R, below the +0.05R the v60 rule needs. **A2** -2 / -2.5 projection targets:
  +0.18R / +0.24R vs +0.46R live (the live targets are better). Simulator reproduced all 408 live results.
- **A3** CISD entry model standalone: negative everywhere (-0.03 to -0.17R a trade, tens of thousands of trades) with
  every context, entry, timeframe and target.
- **B** A+ checklist: primary M15 +0.07 / +0.00 / -0.28R; any array -0.07 to -0.31R. Lead only (post-hoc, not
  pre-registered as primary): H1 +0.76R main (54) / -0.12R fresh (37) / +0.37R other (58).
- **C** Smart Risk A+: primary -0.30 / -0.43 / -0.08R (27 / 21 / 42 trades); premium/discount doesn't help; aggressive
  H1 +0.14 / -0.27 / +0.02R.
- **D** Craig Percoco 1m: -0.21R main / -0.27R fresh over 3,649 trades (break-even rule cuts the losing run 56 -> 24 but
  not the loss); live-feasible H1 + M5: +0.04 / +0.03 / -0.22R.
Caveat on z: with time stops, "target reached vs chance" understates every model (see spec v68); the verdicts fail on
average R anyway.
