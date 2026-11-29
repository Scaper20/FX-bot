# Spec v34: 13 more pairs for the prop plan (pre-registered 28 Nov 2026)

## Why
Ore, 28 Nov 2026: "add USDCHF to it either ways, then check AUDJPY GBPCHF GBPNZD GBPAUD AUDCHF NZDCHF GBPCAD
CADJPY CADCHF EURCAD EURNZD AUDCAD BTCUSD."

USD/CHF is now live (engine v2.1) even though spec v33 did not select it. This spec tests the 13 new pairs the same
way as v33.

## Candidates and assumed spreads
Spreads are my assumptions (Ore chose "use your assumptions" in v33) until he gives his real ones.

| Pair | Spread |
|---|---|
| AUD/JPY, CAD/JPY | 2.0 pips |
| AUD/CHF, AUD/CAD | 2.0 pips |
| GBP/CHF, GBP/AUD, NZD/CHF, CAD/CHF, EUR/CAD | 2.5 pips |
| GBP/CAD | 3.0 pips |
| GBP/NZD, EUR/NZD | 3.5 pips |
| BTC/USD | $30 (1 BTC contract) |

## Data
- **Source:** Twelve Data 5-minute history, 1 Nov 2021 onward (`scripts/fetch_twelvedata_history.py`, mid prices).
- **Weekends:** weekend candles are dropped, as in the live feed.
- **BTC/USD:** the scanner only runs Sunday 17:00 to Friday 17:00 New York, so BTC is tested on weekdays only, like it
  would be scanned.
- **Pairs not available:** a pair the free plan doesn't carry is reported as "needs a paid plan" and not tested.

## Test (as v33)
- **Replay:** the live scanner (`backtest/replay_live.py --only ore_poi,irl_erl`), 1 Jun 2022 to 18 Nov 2026.
- **Simulator:** `backtest/prop_sim.py` at 1.5% risk, using `backtest/complement_v33.py --spec v34`.
- **Leverage cap:**
  - FX crosses: 1:30, priced with fixed rates (AUD 0.65, NZD 0.59, CAD 0.72, CHF 1.13, JPY 1/150 USD).
  - BTC/USD: 1:2, assumed (unverified crypto leverage for Equity Edge; Ore to confirm).
- **Baselines:**
  - **C:** GBP/USD + gold + EUR/USD + USD/CHF (what runs live now).
  - **C+silver:** C plus silver (paid plan only).

## Selection rule (same as v33)
1. A candidate qualifies only if its own plan trades are net positive after its spread.
2. Baseline + the candidate must have a pass rate and a funded payout both at or above the baseline's.
3. Of the qualifying candidates, the two-pair combination with the highest pass rate is chosen, if it also meets
   rule 2. Otherwise the single best qualifying pair is chosen.
4. If nothing qualifies, nothing is added and Ore is told.

The rule is applied to C and to C+silver. If they disagree, Ore is shown both.

## Warning, stated before the run
- **Few trades:** each pair gives about 20–35 plan trades in 4.5 years.
- **Many tries:** with v32 and v33 this is now 21 pairs tried for the same plan. The best of 13 will partly be luck.
- **The real test:** a pair that "qualifies" here still has to prove itself live.

## Interim (28 Nov 2026, 7 of 13 pairs; not the verdict)
Baseline C 25.5% pass, $126 funded. Only GBP/AUD qualified so far (+4.0R own; 26.5%, $137). AUD/JPY +11.0R own but
pass 21.6%. **Ore's decision after the interim: add GBP/AUD and AUD/JPY live, keep USD/CHF.** The pre-registered verdict
below still covers all 13 pairs.

## Results (run 29 Nov 2026, all 13 pairs)
- **Replays:** live scanner, Ore POI + IRL/ERL, 1 Jun 2022 to 18 Nov 2026, assumed spreads above.
  - Half A ran in this session (AUD/JPY, GBP/NZD, AUD/CHF, GBP/CAD, NZD/CHF, CAD/CHF, EUR/NZD, BTC/USD).
  - Half B ran in the second session (GBP/CHF, GBP/AUD, CAD/JPY, EUR/CAD, AUD/CAD).
  - GBP/AUD was replayed on both machines and gave the same trades.
- **Data:** all 13 pairs were available on the free plan. None needed a paid plan.
- **Command:** `python -m backtest.complement_v33 --spec v34 --candles <dir> <replays>`, output `backtest/out/v34_complement.csv` (not tracked).

### Baselines (1.5% risk)
| Baseline | Trades | Net R | Pass | Funded payout |
|---|---|---|---|---|
| C | 110 | +34.5 | 25.5% | $126 |
| C+silver | 134 | +42.5 | 24.5% | $101 |

### Each candidate, own trades and added to C
| Pair | Own trades | Own net R | C + pair pass | C + pair funded | Qualifies |
|---|---|---|---|---|---|
| EUR/NZD | 26 | +13.5 | 19.1% | $140 | no (pass lower) |
| EUR/CAD | 30 | +13.2 | 23.5% | $159 | no (pass lower) |
| AUD/JPY | 25 | +11.0 | 21.6% | $130 | no (pass lower) |
| GBP/AUD | 21 | +4.0 | 26.5% | $137 | **yes** |
| GBP/CAD | 15 | +1.0 | 15.2% | $96 | no |
| CAD/CHF | 13 | −1.1 | 27.9% | $126 | no (own net R negative, funded lower) |
| AUD/CHF | 20 | −2.0 | 21.0% | $119 | no |
| GBP/NZD | 23 | −4.6 | 21.6% | $120 | no |
| AUD/CAD | 17 | −5.0 | 14.7% | $128 | no |
| CAD/JPY | 22 | −6.0 | 20.1% | $108 | no |
| NZD/CHF | 13 | −7.2 | 24.4% | $115 | no |
| GBP/CHF | 14 | −7.4 | 22.1% | $116 | no |
| BTC/USD | 18 | −7.8 | 24.0% | $120 | no |

With C+silver the same single pair qualifies: GBP/AUD (28.4% pass, $109 funded, against 24.5% and $101).

### Verdict (selection rule)
- **C:** only GBP/AUD qualifies, so no two-pair combination is possible. **Chosen: GBP/AUD.**
- **C+silver:** the same, **GBP/AUD.** The two baselines agree.
- **AUD/JPY (live since engine v2.2 by Ore's decision) does not qualify.** Its own trades are +11.0R, but adding it lowers the pass rate from 25.5% to 21.6%: challenges failing on the trailing limit rise from 45.6% to 63.2%.
- **The live 6-pair plan** (C + GBP/AUD + AUD/JPY), from the 28 Nov run: 24.0% pass, $138 funded at 1.5%; 29.9% pass, $154 funded at 1.0%.
- **Caveat:** every candidate has 13–30 trades in 4.5 years. GBP/AUD's edge over the baseline is +1.0 point of pass rate, from 21 trades, the best of 13 tries. It is not evidence that GBP/AUD will help live. The live record decides.

## Correction (29 Nov 2026): simulator bug, results re-run
A bug in `backtest/prop_sim.run` kept trades that fill and hit their stop in the same 5-minute candle open forever
(10 of 236 plan trades, all -1R): their losses were not counted and every later pass was blocked. Fixed and tested
(`tests/test_prop_sim.py`); the replays and the selection rule are unchanged. Re-run, same command:

| | Pass | Funded payout |
|---|---|---|
| Baseline C | 37.3% | $162 |
| C+silver | 33.3% | $132 |

| Pair | Own net R | C + pair pass | C + pair funded | Qualifies |
|---|---|---|---|---|
| CAD/CHF | −1.1 | 39.7% | $161 | no (own net R negative, funded lower) |
| BTC/USD | −7.8 | 35.8% | $160 | no |
| EUR/CAD | +13.2 | 31.4% | $193 | no (pass lower) |
| GBP/CHF | −7.4 | 31.4% | $147 | no |
| AUD/JPY | +11.0 | 30.9% | $195 | no (pass lower) |
| GBP/AUD | +4.0 | 29.4% | $159 | no (pass lower) |
| NZD/CHF | −7.2 | 29.3% | $148 | no |
| EUR/NZD | +13.5 | 24.0% | $176 | no (pass lower) |
| GBP/NZD | −4.6 | 23.5% | $129 | no |
| AUD/CHF | −2.0 | 22.9% | $124 | no |
| CAD/JPY | −6.0 | 22.5% | $124 | no |
| AUD/CAD | −5.0 | 18.1% | $158 | no |
| GBP/CAD | +1.0 | 16.7% | $115 | no |

**Corrected verdict: nothing qualifies, with C or with C+silver. GBP/AUD no longer qualifies** (the earlier
"GBP/AUD qualifies" came from the bug). Live pairs are Ore's decision and stay as they are.

Whole live plans after the fix (all challenges Jun 2022 - Nov 2026, pass / funded payout):

| Plan | 1.5% risk | 1.0% risk |
|---|---|---|
| 6 pairs | 27.0% / $179 | 44.1% / $209 |
| 8 live pairs (+ EUR/NZD, EUR/CAD) | 30.4% / $183 | 56.4% / $211 |
