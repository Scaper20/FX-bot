# Spec v49: IRL/ERL with an H1 FVG pullback and a lower-timeframe MSS entry

Pre-registered 30 Nov 2026, before any result was looked at. Ore's idea (30 Nov 2026):
"after we confirm D1 and H4 TF are aligned, we wait for price to pullback into the close H1 FVG to fuel
the move, and then enter on the MSS on M5 / M15. The H1 FVG can be disrespected so it is more like a
confirmation to either follow through if respected or reanalyse from top to down again and use maybe the
next FVG."

## Rules tested (my reading; Ore to correct)
1. **Bias (D1 and H4 aligned)**, checked at the decision (the MSS candle's close). Two readings:
   - **A** (the live IRL/ERL bias): the H4 IRL/ERL draw and the D1 external trend point the same way.
   - **B**: the D1 and H4 external trends point the same way.
2. **H1 FVG pullback**: an unfilled H1 fair value gap pointing the bias way (bullish gap for a buy, below
   price; bearish for a sell, above price). The setup starts at the gap's **first touch** (a wick into it),
   so the closest gap is the first one price reaches.
3. **Disrespected**: if an H1 candle **closes** beyond the gap's far side (below the bottom of a bullish gap)
   before the MSS, that gap is dead. Nothing is traded from it; the next gap price taps is a new candidate,
   with the bias checked again at its own MSS ("reanalyse top-down, use the next FVG").
4. **Entry trigger**: after the tap, the first market structure shift in the bias direction on the entry
   timeframe (M5 or M15; external structure, body close, the same definition every strategy uses), within
   30 entry candles of the tap and before the gap is disrespected.
5. **Entry, two versions**:
   - **E1 market**: enter at the MSS candle's close; stop beyond the low (high) of the pullback the MSS
     launched from, plus 2 spreads.
   - **OB limit**: limit at the near edge of Ore's 2/3-candle order block at that low (high), as the live
     IRL/ERL entry does on H1; stop beyond the block / move extreme plus 2 spreads; order valid 12 entry
     candles.
6. Target 3R, time stop 5 days (as live IRL/ERL). One setup per MSS (two gaps tapped together count once).

Grid: bias A/B x entry timeframe M5/M15 x E1/OB = 8 rows, plus the live IRL/ERL (H1 MSS, H1 order block,
bias A) run on the same data as the baseline.

## Data
- Main: GBP/USD + gold, Dukascopy M1, Nov 2021 - Nov 2026.
- Fresh: EUR/USD + silver, same.
- Other live pairs: USD/CHF, GBP/AUD, AUD/JPY, EUR/NZD, EUR/CAD (Twelve Data M5, mid-2022 - Nov 2026,
  assumed spreads). Here M5 rows use M5 candles as the finest price path.
Ore's spreads (GBP/USD 1.0 pip, gold $0.24) and the assumed ones for the others; results after spread.

## Decision rule
A row is a **candidate** if its average R after spread is above 0 on all three sets, it has at least 30
trades on the main set, and its average R is at least the live IRL/ERL's on both the main and fresh sets.
If more than one row qualifies, the one with the best pooled average R over the three sets is proposed.
Nothing goes live without Ore's decision. Also reported: trades, win rate, total R, years positive, worst
losing run, and how often a tapped gap was disrespected before an MSS.

## Result (run 30 Nov 2026; full table in `backtest/reports/irl_fvg_v49.md`, script `backtest/irl_fvg_v49.py`)
**No row meets the rule; the live IRL/ERL stays as it is.** The live version (H1 MSS, H1 order block) on the
same data: main 24 trades +0.46R, fresh 32 +0.10R, other live pairs 81 +0.45R. The H1 FVG + M5/M15 MSS
versions trade 5-10x more often but average -0.45 to +0.19R; only bias B M15 market entry is positive on the
fresh set (+0.15R, 274 trades), and it loses on main (-0.05R) and the other pairs (-0.10R, 620). Of 50,049
H1 gap taps, 83% saw no M15 MSS within 30 candles and 7% were closed through first.
