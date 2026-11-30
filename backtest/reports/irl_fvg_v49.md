# Spec v49 result: IRL/ERL with an H1 FVG pullback and an M5/M15 MSS entry

Spec: `docs/spec-v49-irl-erl-h1-fvg.md` (written before the run). After spread, 3R, 5-day time stop.
Main = GBP/USD + gold, fresh = EUR/USD + silver (Dukascopy M1, Nov 2021 - Nov 2026); other = USD/CHF, GBP/AUD, AUD/JPY, EUR/NZD, EUR/CAD (Twelve Data M5, mid-2022 - Nov 2026).

| Row | Main: trades · avg R · total · win · yrs+ · worst run | Fresh | Other | Candidate |
|---|---|---|---|---|
| Live IRL/ERL (H1 MSS, H1 order block, bias A) | 24 · +0.46 · +11.0R · 38% · 3 · 7 | 32 · +0.10 · +3.1R · 28% · 3 · 7 | 81 · +0.45 · +36.2R · 43% · 4 · 6 |  |
| Bias A · M15 MSS · market at MSS close | 269 · -0.04 · -11.4R · 32% · 3 · 14 | 307 · +0.05 · +16.8R · 34% · 3 · 11 | 631 · -0.07 · -43.5R · 32% · 1 · 22 | no |
| Bias A · M15 MSS · order block limit | 32 · -0.38 · -12.3R · 16% · 1 · 9 | 42 · -0.04 · -1.9R · 26% · 2 · 5 | 82 · -0.15 · -12.5R · 23% · 1 · 11 | no |
| Bias A · M5 MSS · market at MSS close | 433 · -0.08 · -34.7R · 26% · 2 · 18 | 396 · +0.02 · +9.8R · 29% · 2 · 17 | 905 · -0.11 · -103.0R · 26% · 2 · 32 | no |
| Bias A · M5 MSS · order block limit | 56 · +0.14 · +7.8R · 30% · 2 · 6 | 47 · -0.35 · -16.6R · 17% · 2 · 15 | 123 · -0.32 · -39.7R · 19% · 0 · 16 | no |
| Bias B · M15 MSS · market at MSS close | 300 · -0.05 · -15.6R · 32% · 2 · 13 | 274 · +0.15 · +41.3R · 36% · 4 · 13 | 620 · -0.10 · -61.4R · 30% · 2 · 26 | no |
| Bias B · M15 MSS · order block limit | 35 · -0.45 · -15.9R · 14% · 0 · 12 | 43 · -0.32 · -13.9R · 19% · 1 · 11 | 74 · -0.20 · -14.5R · 22% · 2 · 10 | no |
| Bias B · M5 MSS · market at MSS close | 573 · -0.06 · -32.1R · 26% · 1 · 20 | 463 · -0.06 · -30.0R · 27% · 2 · 19 | 1078 · -0.18 · -191.1R · 24% · 0 · 23 | no |
| Bias B · M5 MSS · order block limit | 82 · +0.19 · +15.7R · 32% · 4 · 7 | 75 · -0.41 · -30.4R · 16% · 1 · 20 | 165 · -0.20 · -32.8R · 22% · 0 · 14 | no |

H1 gaps tapped (M15 count): 50049; no M15 MSS within 30 candles: 41685; disrespected (H1 close through) before the MSS: 3677.

**Verdict: no row meets the rule; the live IRL/ERL stays as it is.**
