# Spec v66: CRT entries and the second candle's range

Pre-registered 1 Dec 2026, before any result was looked at. Ore: "depending on the entry used, the entries (FVG, OB,
BB, CISD, MSS) are always mostly in the second candle range. Run your tests."

C1 = the range candle, C2 = the sweep candle (it trades beyond C1 and closes back inside C1's body; `sweep_open` on the
card). CRT has no breaker entry in the scanner; its entries are E1 market at the CISD / MSS trigger close, E2/E3 FVG
edge / middle, E4/E5 order block near edge / middle.

## Measures (every option)
Position of the entry inside C2, measured from the sweep extreme: 0 = at C2's extreme (C2 high for a short),
1 = at C2's other end; < 0 or > 1 = outside C2's range. Zones: (a) in C2's sweep wick beyond C1 (past C1's swept side),
(b) inside C2's body, (c) elsewhere inside C2's range, (d) outside C2's range.

## Part A: is Ore right? (description)
Share of entries in each zone, by entry type, trigger (CISD / MSS), range TF; on (1) the 408 CRT trades the live rules
placed on the spec v61 replay (8 pairs, Jun 2022 - Nov 2026) and every option on those cards, (2) the 2021-24 backtest
options with the current CRT option rules (session, no Friday late, D1 trend or HTF-backed, FVG in the entry move,
spread <= 30% of the risk / 15% tight stop, not GBP/AUD).

## Part B: does the zone matter? (filters)
F1 entry inside C2's range only; F2 entry inside C2's body only; F3 entry in C2's sweep wick beyond C1 only; F4 skip
entries in the sweep wick. Applied to the replay trades (the placed option) and to the backtest options (each setup
counted once, average of its options). Pass = the spec v60 rule on both (at least as good on all three sets and both
halves, pooled +0.05R, total not lower, at least 20 trades a set; a filter keeps at least half the trades).

## Part C: use C2 as the entry
On the same 408 replay cards, a limit at a C2 level instead of the live choice: X1 C2's 50%, X2 C2's close (the body
edge), X3 C1's swept side (C1 high for a short: the retest of the swept level). Placed at the decision with the live
pick's stop rule (sweep + 2 spreads or + 0.1 ATR as the pick), target, management, expiry and cancel-at-50%; only if
it is a valid limit at the decision (price not already past it), reward:risk >= 1:3 after spread and spread <= 30% of
the risk. Scored with the v62 simulator (matched the live tracker on every audited trade). Pass = the v60 rule against
the live choice on the same cards.

## Use
Passes are put live (Ore's standing instruction 30 Nov 2026), labelled with their evidence. Part A is reported either
way.
