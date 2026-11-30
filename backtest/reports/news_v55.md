# Spec v55 result: high-impact news and the trades

Spec: `docs/spec-v55-news-days.md` (written before the run). Calendar: 155 releases (NFP 58, CPI 58, FOMC 39), Jan 2022 - Nov 2026. Trades: live-scanner replay, Jun 2022 - Nov 2026, 8 pairs.

Cells: trades · win rate · avg R · total R. t = Welch t against 'no news' (no release during the trade and not a news day).

| Strategy | No news | News during the trade (t) | News day (t) | Filled ≤2h before a release (t) | Verdict |
|---|---|---|---|---|---|
| CRT | 1213 · 26% · +0.03 · +39.7R | 25 · 44% · +1.18 · +29.4R (+1.8) | 64 · 20% · +0.23 · +14.5R (+0.5) | 14 · 36% · +0.82 · +11.4R (+0.9) | no measurable effect |
| Order block | 78 · 23% · -0.11 · -8.4R | 4 · 50% · +1.00 · +4.0R (+0.9) | 13 · 31% · +0.23 · +3.0R (+0.6) | 2 · 50% · +1.00 · +2.0R (+0.6) | no measurable effect |
| IRL/ERL | 98 · 39% · +0.47 · +46.2R | 5 · 40% · +0.60 · +3.0R (+0.1) | 8 · 25% · +0.00 · +0.0R (-0.7) | 3 · 33% · +0.33 · +1.0R (-0.1) | no measurable effect |
| Toni | 959 · 30% · -0.09 · -82.2R | 16 · 38% · -0.11 · -1.8R (-0.1) | 81 · 26% · -0.19 · -15.1R (-0.5) | 4 · 25% · -0.51 · -2.0R (-0.9) | no measurable effect |
| Lingard | 38 · 18% · +0.11 · +4.0R | 9 · 33% · -0.05 · -0.5R (-0.2) | 10 · 50% · +1.91 · +19.1R (+1.7) | 0 | no measurable effect |
| Ore's model | 71 · 34% · +0.35 · +25.0R | 0 | 4 · 0% · -1.00 · -4.0R (-6.0) | 0 | no measurable effect |
| All six | 2457 · 28% · +0.01 · +24.4R | 59 · 41% · +0.58 · +34.2R (+1.8) | 180 · 25% · +0.10 · +17.5R (+0.5) | 23 · 35% · +0.54 · +12.4R (+0.9) | no measurable effect |

## By release (all strategies, news during the trade)

| Release | Trades | Win | Avg R | Total |
|---|---|---|---|---|
| CPI | 22 | 36% | +0.29 | +6.4R |
| FOMC | 13 | 38% | +1.05 | +13.7R |
| NFP | 27 | 44% | +0.59 | +16.0R |

**Verdict (all strategies together): no measurable effect.**
