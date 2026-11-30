# PR7's CRT strategy: notes (tested 30 Nov 2026, spec v57)

Ore's friend PR7. Questionnaire (partly filled): `questionnaire_partial_2026-11-30.docx`. More answers from Ore in chat
(30 Nov 2026) and 14 trade screenshots (`pr7_ss.zip`, not in the repo). Ore: PR7 cannot answer the open points, so they
were tested as variations: **spec v57** (`docs/spec-v57-pr7-crt.md`, report `backtest/reports/pr7_v57.md`). Result: no
version meets the rule; his full rules are about break-even (+0.09/+0.01/+0.09R, negative from 2024). Not live.

## Answers so far
**About**
- Strategy: CRT, learned from Romeo, traded ~1 year.
- Platform: MT5, server time New York close. Prop account at Equity Edge (account size 10k-50k; account type and
  1-Step/2-Step not stated). Spread 0.01/0.02 (units unclear).
- In his words: wait for a range (daily, weekly or H4). Wait for price to sweep or break the range. If it **sweeps**,
  enter with "normal SMC"; if it **breaks**, enter with a breaker block or FVG.

**Markets and timeframes**
- Works on all pairs; trades mostly **gold, GBP/USD, EUR/USD**.
- Direction: D1 and H4. Setup/zone: D1 and H4. Entry: **M5**. Timeframes don't pair in fixed ways.
- Sessions: Asia makes the range, London is the sweep/manipulation, New York is the distribution (trades London and NY).

**Direction**
- Buys or sells "depends on the trend".
- Swing high/low: one candle is fine.
- BOS: body close on the higher timeframe; on the lower timeframe wick or body both count.
- MSS: "if the daily range breaks the low or high with full body, without sweeping it".
- If the higher timeframes disagree: no trade.
- Against the bias: normally never; if he does, he targets 50% of the CRT range.
- Uses premium/discount and liquidity draws: "yes" (not defined yet).

**Entry, stop, target, management (from Ore, 30 Nov)**
- Enters on a **candle close (market order), no limit orders**. Also uses **OTE (optimal trade entry)**.
- **Cancels an unfilled order if price hits 50% first** (same as our CRT cancel at 50%).
- Takes **more than one entry on the same idea** if another trigger shows.
- Target: **the other side of the range** (the opposite low or high), not the 50%.
- Minimum reward-to-risk **1:3**.
- No partial profits, no move to breakeven, no trailing stop.

**Filters**
- **No new trades after 7 p.m.** (time zone not stated); a running trade is left open past it.
- News does not affect his trades.
- **Skips ranging markets.**

## Still open (ask PR7)
1. **Section 4**: the setup step by step after the sweep ("normal SMC") and after the break (breaker block / FVG):
   which timeframe, which candle, must-have vs bonus.
2. **Definitions**: order block, breaker block, FVG, liquidity sweep, inducement, POI, S/R; when a zone stops being
   valid; which zone if several qualify.
3. **OTE**: which swing he measures (on which timeframe), which levels (62%, 70.5%, 79%?), and whether OTE is the entry
   price or only a zone he waits for.
4. **Entry vs cancel**: he enters by market on a candle close, yet cancels "unfilled orders" at 50%. Are there pending
   orders after all (e.g. at OTE), or does he mean he drops the idea if the 50% is reached before his trigger?
5. **Stop**: exactly where (sweep extreme? OB/FVG edge?) and any buffer.
6. **Trigger candle**: which candle close is the entry, on which timeframe (M5 MSS / CISD / FVG?).
7. **7 p.m.**: in which time zone (New York, London, Lagos, his MT5 server time)?
8. **Ranging market**: how he judges it (our spec v46 used Ore's equal highs/lows + no break of structure).
9. **Trend** for direction: which timeframe and how (last BOS? HH/HL?); premium/discount and liquidity-draw definitions.
10. **Range candle**: D1, weekly or H4 - all three? which pairs with the M5 entry?
11. "Full-body break without a sweep" (his MSS) = the range-break case (breaker/FVG entry)?
12. Time exits (Friday, session end)? Closes early by feel?
13. Section 7 rest: days/times never traded, spread/stop-size skips, max trades a day/week, stop after a loss/win.
14. Section 8: risk per trade, trades per week, win rate and R:R, sample size, longest losing streak, journal.
15. Section 9: at least 3 winners, 2 losers, 1 skipped, with screenshots (Ore is sending some).
16. Section 10: what is by feel, what makes him skip a valid setup, common mistakes, anything else.
17. Prop account: 1-Step or 2-Step Swift, and size.

## How it relates to what is already built
Close to the live CRT (Romeo, C2 closes inside C1's body, cancel at 50%, 1:3 minimum, lower-timeframe trigger). New
parts: weekly and H4 ranges alongside D1, the **range-break branch** (enter on a breaker block or FVG after a full-body
break), OTE entries, several entries per idea, a 7 p.m. cut-off, opposite-side target only, and skipping ranging markets.
