# Spec v65: CRT option history rebuilt with the current rules

Pre-registered 30 Nov 2026, before any result was looked at. Ore: "rebuild the CRT option history with the new rules
if it helps."

## Now
Each CRT card ranks its entry options (entry type x stop x management x entry TF) by that option's 2021-24 backtest
average R, shrunk towards the overall average (`engine/data/pattern_stats.json`, `backtest/pattern_stats.py`). The
ranking picks the option that is placed and tracked. The history uses the spec v1.3 rules only (session, no Friday
late, D1 trend or HTF-backed), not the newer CRT rules.

## Rebuild
Same 2021-24 backtest trades (`trades_design*`, `trades_check*`, Smart Risk E4/E5 rows), now keeping only options
that meet every current CRT rule (engine v2.13):
- the v1.3 rules as now;
- an FVG in the entry-timeframe move (`has_fvg`);
- spread <= 30% of the risk (tight stop S2: <= 15%);
- not GBP/AUD;
- not against the weekly structure and not against an active monthly CRT, from `engine.htf_bias.sentiment` on the
  pair's D1 candles at the decision time (the live function);
- each order once (the 1-candle and 2-candle range giving the identical order: keep the 1-candle one).
Ranking prior: GBP/USD + gold, as now. Written to a candidate file first.

## Test
The 408 CRT trades the live rules placed on the spec v61 replay (8 pairs, Jun 2022 - Nov 2026). Each card is rebuilt
at its first sighting with the candidate history; the placed option is chosen exactly as the replay does (the top-
ranked option if it meets the rules and is still open, else the first such option). Where the choice changes, the new
option is re-scored by the v62 simulator (it matched the live tracker on every audited trade); otherwise the trade's
result is unchanged. Cards the new ranking drops as duplicates are counted.

**Use the new history if** it is at least as good on all three sets (main GBP/USD + gold, fresh EUR/USD, other five
pairs) and both halves (before / from 2024), total R not lower, and better on 2025-26 (the part not used to build
either history). Otherwise keep the current history and say so. Either way the card's history text states which rules
the figures use. Caveat: 2022-24 is inside both the history and the test.
