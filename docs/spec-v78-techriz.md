# Spec v78: Techriz's key level -> session sweep -> CISD model

Pre-registered 3 Dec 2026, before any code was run on prices. Source: Ore's Techriz pack (`docs/techriz_pack/`: study
guide built from the transcripts of 15 of the 55 videos on the @Techriztm channel, his chart frames, the video list).
The model tested is his own one-page process (cheat sheet + Part 11 "his LTF model"); wording in quotes is from the
guide. Buys are described; sells run the same code on mirrored prices.

## The model (primary: key level H4, confirmation M15)
1. **Bias** ("HTF structure (W/D). Last BOS direction = trend"): the D1 external structure trend (engine
   `external_structure`, close breaks, as the live strategies use) is up, and the weekly structure of finished weeks
   (`engine.htf_bias`, as on the live cards) is not down.
2. **Key level** ("unmitigated, in discount (buys) ... priority FVG > OB > old H/L"; "his non-negotiable: the order
   block must agree with market structure"): a bullish H4 FVG or H4 order block (engine `smc_poi.htf_zones`, types FVG
   and OB; breakers excluded, he does not list them), known at the H4 close that made it, **touched for the first time**
   (unmitigated: the first M15 candle that reaches it). Discount: the zone's middle is below 50% of the H4 dealing range
   (engine `dealing_range`) known at the last H4 close before the touch. Old highs/lows are used as liquidity (step 3)
   and targets (step 6), not as zones.
3. **Session sweep into the key level** ("Wait for price to sweep a session low (Asia, London or New York) into that key
   level"; "No session sweep into a key level = no LTF trade"): from the first touch, the running M15 low is tracked.
   A session low (Asia 00:00-07:00 London, London 07:00-12:00 London, New York 08:00-12:00 New York; finished
   sessions only, 24 hours life; engine `dol.session_pools`) that was still untaken 3 hours (12 M15 candles) before the
   first touch must sit **above the running low** at the confirmation, i.e. it was taken by the move into the zone. The inducement ("a valid POI needs an inducement") is taken to be this swept session low; it is not coded
   separately.
4. **Confirmation, CISD on M15** (his map: H4 key level -> M15; type 2 "down-close candle engulfed": "once a later
   close goes above that candle, the CISD is in"): the open of the run of down-close candles that made the running low
   (engine `structure.cisd_level`, up to 10 candles back) is the CISD line; the first M15 close above it is the CISD.
   A new lower low before that resets the run. Dead if: no CISD within 48 M15 candles (12 hours) of the first touch, or
   an M15 candle body closes below the zone's low first (zone broken, the spec v44 rule). One setup per zone, and one
   per CISD candle (overlapping zones counted once). The CISD candle must close in London or New York (engine
   `sessions.session_of`: london / newyork; "He doesn't trade Asia"); a first CISD outside them = no trade.
5. **Entry** ("CISD line if >= 3R, else the OB inside it. Stop beyond the swept/protected extreme"): stop = the running
   low - 2 spreads. E-line = buy limit at the CISD line. If the target (step 6) is less than 3R from E-line, E-OB = buy
   limit at the open of the last down-close candle of that run (the source candle, the minor order block inside the
   CISD); if that is also below 3R, no trade. The limit stays 12 M15 candles (3 hours) and is cancelled if price reaches
   the target first.
6. **Target** ("objective targeting = the nearest opposing high/low"): the nearest H1 3-candle swing high above the
   entry that no later candle has traded through, known at the CISD close. Minimum 1:3 (step 5).
7. Hold up to 5 days. Scored on 1-minute candles (5-minute for the 15 Twelve Data pairs) with the spec v76 simulator
   (`backtest.advanced.Outcome`), spread on entry and exit, stop first inside a candle, trades from 2022.

## Variants (shown, not judged: a pass is only a lead)
- **Controls:** no session sweep (does the sweep help?); no premium/discount; no bias.
- His other pairings from the time-frame map: D1 key level -> H1 CISD; H1 key level -> M5 CISD (he says M5 only with
  solid session skills). Same steps, all counts in candles of the confirmation timeframe.
- Entry: market at the CISD close (if >= 3R).
- Targets: fixed 3R; 5R ("he aims for a minimum of 1:5 on these setups"); nearest H1 swing high at least 3R away
  (skip closer ones); nearest draw on liquidity >= 3R (spec v76 pools).
- Filters: London only; + D1 not ranging (Ore's rule, as the live Lingard filter); FVG zones only; OB zones only.

## Judging (as v71-v76)
The primary works only if average R after spread > 0 on every set (main GBP/USD + gold, fresh EUR/USD + silver, the
other 5 live pairs, the 15 new pairs) and in both halves (before 2024 / from 2024), with >= 30 main trades, pooled
t >= 2.5 and targets hit above chance (z >= 2). If it works it is offered to Ore as a live strategy labelled with its
evidence; otherwise it is a lead at most. Nothing changes live without Ore's decision.

## Code checks (before results are read)
Unit tests on hand-built candles: first touch only, discount check, session low taken, CISD line and reset on a lower
low, zone broken before the CISD, E-line vs E-OB choice, nearest untaken H1 swing high, mirrored sell. Independent
audit of 100 random primary trades from raw candles with a cut-after-the-decision look-ahead check, and a
corrupted-row check (16 rows changed must be flagged).

## Not tested (no precise rule in the guide)
Hidden blocks, SMT, "3-break rule", 5th-rule breakouts, Quasimodo, engineered liquidity, his subjective targets, the
weekly "catch every sell in the leg" process (it repeats steps 2-6 after each BOS, which this test already does by
taking every qualifying zone).

## Results (3 Dec 2026; report `backtest/reports/techriz_v78.md`)
Code checks first: 7 unit tests (`tests/test_techriz_v78.py`; two of my hand-written expectations were wrong, the
code was right) and the audit of 100 random primary trades from raw candles with a cut-at-the-decision rebuild:
**0 of 100 problems, 16 of 16 corrupted rows flagged.** GBP/USD's file was produced first to check the script ran
(row counts only, results not read).

**The primary FAILS.** 289 trades -0.36R after spread (-104.8R), 12% wins: main +0.70R (12 trades), fresh +0.13R (13),
other 5 live -0.54R (63), new 15 -0.40R (201); before 2024 -0.43R, from 2024 -0.30R; every year negative; t -3.31;
target reached 13.2% vs 18.2% by chance (z -2.6, worse than random); -0.51R without the top 5 winners.
- **Controls:** without the session sweep -0.23R (630 trades), without premium/discount -0.28R, without the bias
  -0.13R (806): his sweep and the bias make it worse, not better.
- **His other pairings:** D1 -> H1 18 trades -0.18R; H1 -> M5 943 trades -0.14R (main +0.06R, every other set negative).
- **Entries / targets:** market at the CISD close -0.12R (168); fixed 3R -0.16R; 5R -0.15R (z +2.3 but negative);
  nearest H1 high >= 3R -0.15R; nearest DOL >= 3R -0.17R.
- **Filters:** London only -0.61R (75); + D1 not ranging -0.30R; FVG zones -0.49R; order-block zones -0.11R (98).
No variant meets every test. Not live.
