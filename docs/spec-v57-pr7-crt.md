# Spec v57: PR7's CRT strategy, with variations for every open point

Pre-registered 30 Nov 2026, before any result was looked at. Source: PR7's questionnaire (sections 1-3,
`docs/pr7_pack/`), Ore's answers for him (`docs/pr7_pack/NOTES.md`) and 14 trade screenshots (all sells: a range high
on H1-H4 candles is swept by a wick, a candle closes back below it, sell near the level, stop just above the sweep's
wick, target the range's opposite low, about 3-5R). Ore: PR7 cannot answer the open questions, "do your test and do
your variations". Nothing goes live without Ore's decision.

## Fixed (stated by PR7 / Ore)
- Range candle **C1** on H4, D1 or W1 (all three tested; pooled as "all"). Its high, low, 50%.
- Sell when price trades above C1's high and comes back; buy mirrored at C1's low.
- Entry by **market on an M5 candle close** (no limit orders), except the OTE variation below.
- Stop beyond the sweep's extreme (highest high since the sweep began, for a sell) + 2 spreads.
- Target **C1's opposite side** (no 50% target); skip if reward-to-risk at entry is below **1:3**.
- **Drop the idea if price reaches C1's 50% before the entry.**
- No partials, no breakeven, no trailing; a trade runs to stop, target or a time stop (H4/D1 ranges 5 days, W1 10).
- Spreads: Ore's / the assumed ones; results after spread.

## Families and triggers (the open points become variations)
**A. Intraday (during C2)** - PR7's screenshots and "London sweeps the range": while the next candle C2 is still
forming, price trades beyond C1's high, then:
- **A-close**: the first M5 candle that closes back below C1's high.
- **A-mss**: the first M5 market structure shift down (external structure, body close; the shared engine rule) after
  the sweep, closing back below C1's high. ("Normal SMC" after the sweep.)
- **A-ote**: after that M5 MSS, a sell limit at the 70.5% retracement of the leg from the sweep high to the MSS low
  (OTE), valid until C2 closes; cancelled if price reaches C1's 50% first. (Tests "OTE" and "unfilled order".)
**B. Classic CRT (after C2 closes back inside C1's body)** - Romeo's rule as on the live CRT:
- **B-market**: market at C2's close. **B-mss**: the first M5 MSS down during C3. **B-ote**: OTE limit after that MSS,
  valid during C3. Stop above C2's high. Variation: C2 closes inside C1's range instead of its body.
**C. Range break (his "breaks the range -> breaker block or FVG")**: C2 closes beyond C1's high (sell: below the low)
without sweeping C1's other side; trade the break's direction during C3:
- **C-retest**: price comes back to C1's broken extreme, then the first M5 MSS back in the break direction; market
  entry; stop beyond the retest's extreme + 2 spreads; target 3R.
- **C-fvg**: limit at the near edge of the last H1 fair value gap made by the break during C2; stop beyond the gap + 2
  spreads; target 3R; valid during C3.
**Entries per idea**: first only (primary) or **all** (every later M5 MSS the same way while the idea is valid counts
as a new trade, with its own swing as the stop).

## Filters (PR7's stated rules; each switched off one at a time)
- **Trend**: D1 and H4 external trend agree with the trade (he rests when they disagree). Variations: D1 only, none.
- **Skip ranging**: D1 ranging by Ore's rule (spec v46) -> no trade. Variation: off.
- **Sessions**: entries in London or New York only. Variation: any time.
- **No new trades after 19:00** - time zone unknown: Lagos (18:00 UTC, primary), New York, none.

## Sets
Main GBP/USD + gold, fresh EUR/USD + silver (Dukascopy M1, Nov 2021 - Nov 2026); other = USD/CHF, GBP/AUD, AUD/JPY,
EUR/NZD, EUR/CAD (Twelve Data M5, mid-2022 - Nov 2026). PR7 trades gold, GBP/USD and EUR/USD most.

## Primary (named in advance)
**A-mss, first entry, range H4 + D1, all PR7 filters (D1 + H4 agree, skip D1 ranging, London/NY, none after 19:00
Lagos).**

## Decision rule
A version **works** if its average R after spread is above 0 on all three sets, it has at least 30 trades on the main
set, it is positive in both halves (before 2024 / from 2024, all sets pooled) and its target is hit more often than
chance (z >= 2, pooled). If the primary works it is proposed to Ore as a live strategy ("PR7's CRT"); if only other
versions work, the best by pooled average R is a candidate (chosen after the fact). Everything reported with trades,
win rate, average and total R, worst losing run.

## Result (run 30 Nov 2026; `backtest/reports/pr7_v57.md`, `backtest/pr7_v57.py`, audit `backtest/audit_pr7_v57.py`)
Audit: 1,600 sampled trades (GBP/USD, gold, EUR/USD, AUD/JPY) re-checked from the candles, 0 problems.
**No version meets the decision rule.**
- **Primary** (A-mss, first entry, H4 + D1, all filters): main 55 trades +0.09R (+4.7R), fresh 35 +0.01R, other 77
  +0.09R - positive on all three sets, but **2022-23 +0.25R and 2024-26 -0.10R** (2026 -0.24R), and the target is hit
  no more often than chance (z +0.5). Fails on halves and z. About 37 trades a year over 9 markets.
- The plain "close back inside" trigger loses everywhere (-0.20 to -0.33R; z -10 unfiltered): the sweep alone is not
  enough. The M5 MSS trigger is better than the close; the OTE limit is about the same as the MSS on main/fresh and
  worse on the other pairs.
- PR7's filters do the work: without them the A-mss trades are -0.02 to -0.16R. London/NY matters most (any session:
  -0.21R main); trend D1 + H4 helps the main and other sets; skipping D1 ranging days helps the main set only. The
  7 p.m. cut-off changes nothing once London/NY is required (New York's session ends at 17:00), and the Lagos time
  removes a few winners (+0.21R main without it).
- Classic CRT (C2 closes inside C1's body): with PR7's filters only 1-13 trades a set (the D1 close is at midnight
  and the 50% is often reached inside C2); unfiltered -0.22 to +0.16R. Range breaks: retest +0.02 / -0.14 / -0.15R,
  H1 FVG limit -0.21 to -0.32R; targets below chance.
- Ranges: D1 best on main (+0.35R / 41) but negative on fresh and other; H4 the reverse; W1 negative.
