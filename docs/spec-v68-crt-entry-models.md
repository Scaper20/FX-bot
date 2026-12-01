# Spec v68: more lower-timeframe entry models for CRT (catch the setups we miss)

Pre-registered 1 Dec 2026, before any result was looked at. Ore: "I noticed we missed so many setups at times. Research
the internet for different entry models that work on the lower TF and even the H1, pair them with CRT and show me the
results." (The CISD check and the TTrades CISD pack, spec v67, came from the same worry.)

## Research (sources in the report)
Entry models that recur across ICT / CRT educators and can be written as exact rules: CISD (live), MSS (live), inversion
FVG (iFVG), Unicorn (breaker + FVG overlap), the 2022 model / OTE (raid, displacement, retrace into the 62-79% band /
FVG), Silver Bullet (an FVG formed inside the 3-4, 10-11, 14-15 New York hours after a sweep), candle rejection
(engulfing, pin bar), and Romeo's Model 1 (after the sweep, drop to H1 and use the order block). Sources say the rules
vary by author and no independent test exists - so each is coded one way, written here.

## Setups (unchanged)
Every CRT setup exactly as the live scanner finds it (engine `find_orders` front half: C1 range D1/H4, C2 sweeps one
side and closes inside C1's body, k = 1 or 2, window until the 2nd range candle after C2, cancelled if price goes past
the sweep extreme first). Entry timeframes: live mapping D1 -> H1, M15; H4 -> M15, M5; plus H4 -> H1 (Ore: "even the
H1"). 9 markets (main GBP/USD + gold, fresh EUR/USD + silver, other USD/CHF, GBP/AUD, AUD/JPY, EUR/NZD, EUR/CAD),
Nov 2021 - Nov 2026 (other pairs from mid-2022).

## Funnel (description)
Valid CRT sweeps -> live trigger (CISD or MSS) found -> a live option meeting every current rule -> filled. A setup is
**missed** when the live rules place no order on it (no trigger in time, invalidated, or no option meeting the rules).

## Models (sell side; buys mirror). Signal searched from the top (the highest entry-TF candle inside C2) until the
window ends or price goes past the sweep extreme; the order is placed at max(signal candle, C2's last candle) close
(as live: the CRT must be confirmed first). First signal per setup and model only.
- **cisd** (live baseline): close below the open of the up-close run that made the top.
- **mss** (live baseline): close below the last swing low before the top.
- **cisd_loose**: as cisd, but the run skips small opposite candles (body < 0.3 x entry-TF ATR) inside it.
- **ifvg**: the latest bullish FVG of the move into the top (within 30 candles before it) is closed through (a body
  close below its bottom).
- **engulf**: a bearish engulfing candle (closes below the previous candle's open, opens at/above its close) within 6
  candles after the top.
- **pin**: the top candle (or the next one) is a pin bar: upper wick >= 2x body and >= half its range, close in its
  lower half.
- **unicorn**: after an MSS, a bearish FVG of the drop overlaps the breaker (the down-close candle run at the swing
  low the MSS broke); limit at the overlap's lower edge.
- **ote**: after an MSS, limit at 0.705 of the leg (top to the lowest low by the MSS) if a bearish FVG of the leg
  overlaps the 0.62-0.79 band (2022 model).
- **sb**: the first bearish FVG completed inside a Silver Bullet hour (3-4, 10-11, 14-15 New York) after the top;
  limit at its lower edge. M5 / M15 only.
- **h1ob** (Romeo Model 1): H1 entry TF only; at C2's close, limit at the near edge of the order block at the top
  (Smart Risk block, the live CRT block) - no confirmation candle.
Entries: models confirmed by a close (cisd, mss, cisd_loose, ifvg, engulf, pin) are taken two ways: **market** at the
decision close, and **limit** at the near edge of the latest untouched bearish FVG between the top and the decision
(the live E2). unicorn / ote / sb / h1ob are limits as above.
Stop: the sweep extreme + 2 spreads (live S1p). Target: C1's opposite side, else the live T3 (next swing), whichever
first gives 1:3 after spread; all out (live M1). Cancelled at C1's 50% before the fill, expiry at the window end,
time stop as live. Rules: London/NY session, not Friday late, D1 trend with the trade or HTF-backed, not against the
weekly structure or an active monthly CRT, spread <= 30% of the risk, not GBP/AUD, 1:3 (the live rules; the live CRT
FVG rule is reported as a variation). Scored with the v62 simulator on 5-minute candles (it matched the live tracker
on every audited trade).

## Judging (named in advance)
**Primary question - does a model catch missed setups profitably?** For each model and entry, its trades on missed
setups only: average R > 0 on all three sets and both halves (before / from 2024), at least 20 trades a set, and
targets reached above chance (z >= 2, pooled). Such a model is **added** to the live CRT as an extra trigger used only
when the live triggers give no order (Ore's standing instruction: put live what works, labelled with its evidence).
**Second question - is it better than the live trigger on the setups where both fire?** Reported, not acted on alone.
Everything with trades, win rate, average and total R, worst losing run.

## Results (run 1 Dec 2026; `backtest/crt_entries_v68.py PAIR` then no args, report `backtest/reports/crt_entries_v68.md`)
**Where setups are lost.** 12,965 valid CRT sweeps (9 markets, Nov 2021 - Nov 2026). A live CISD or MSS trigger
fires in time on **97%** of them; an option with 1:3 exists on 88%. The **rules** then remove most: London/NY session
-> 50%, D1 trend or HTF-backed -> 39%, weekly structure -> 23%, monthly CRT -> 21%, FVG in the entry move -> 17%,
spread cap -> 17%, GBP/AUD -> **15% get a live order**. So the trigger is not what misses setups; the rules are.
**Those removed setups lose** (traded with the live CISD trigger): session -0.10R (2,669), D1 trend -0.11R (608),
weekly -0.11R (710), FVG -0.14R (339); small exceptions: monthly CRT +0.02R (88), GBP/AUD +0.16R (67).
**New entry models on the missed setups** (all live rules except the FVG one, so they could only add trades the live
rules don't take): **none works** - every model is negative on at least two sets and from 2024: CISD -0.10 to -0.31R,
loose CISD -0.20 to -0.28R, iFVG market -0.06 to -0.28R, engulfing, pin bar, MSS all negative; Silver Bullet +0.32R on
the other pairs but -0.22 / -0.18R main / fresh; Unicorn and OTE 4-21 trades a set.
**Same models on the setups the live rules do take** (context, not acted on): limit entries +0.10 to +0.21R
(iFVG limit +0.17R / 379, engulfing limit +0.21R / 232, loose CISD limit +0.16R / 347, Unicorn +0.11R / 223, Silver
Bullet +0.12R / 235) vs the standardized CISD limit +0.10R; market entries about 0 (as v63). These use one fixed stop
and target, not the live ranked option (+0.46R on the replay), so they are not a like-for-like replacement test.
Report fix before reading results: the funnel's last stage overwrote the pair column (pair taken from the setup id),
and "target reached vs chance" is negative for every model (far CRT targets, 5-candle time stop), so z uses wins
(R > 0) vs chance as in spec v62; both shown. Neither changes any trade.
**Verdict: no model is added. The setups the scanner skips are skipped by rules that each removed losing trades.**
