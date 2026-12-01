# Spec v68: lower-timeframe entry models paired with CRT

Spec: `docs/spec-v68-crt-entry-models.md` (written before the run). Every CRT setup the live engine finds, 9 markets, Nov 2021 - Nov 2026. After spread. Cells: trades · avg R · total R · win rate.

## 1. Where CRT setups are lost (live engine and rules)

Share of valid CRT sweeps (C2 swept one side and closed inside C1's body) that still have at least one live option after each rule, in order:

| Stage | Main | Fresh | Other | All |
|---|---|---|---|---|
| valid CRT sweeps | 2,794 | 2,821 | 7,350 | 12,965 |
| a CISD or MSS trigger in time | 97% | 96% | 97% | 97% |
| an entry option with 1:3 or more | 93% | 89% | 85% | 88% |
| + London / New York session | 52% | 50% | 50% | 50% |
| + D1 trend or HTF-backed | 42% | 39% | 39% | 39% |
| + not against the weekly structure | 24% | 22% | 22% | 23% |
| + not against a monthly CRT | 23% | 21% | 19% | 21% |
| + an FVG in the entry move | 20% | 18% | 16% | 17% |
| + spread <= 30% of the risk | 20% | 16% | 15% | 17% |
| + not GBP/AUD (= a live order) | 20% | 16% | 12% | 15% |

What the setups each rule removes would have made, traded with the live CISD trigger (limit at the latest FVG of the move when there is one, else market at the close), by the first rule they fail:

| First rule failed | Main | Fresh | Other | All |
|---|---|---|---|---|
| session | 710 · -0.01 · -5.3 · 24% | 623 · -0.13 · -81.3 · 24% | 1336 · -0.13 · -180.3 · 26% | 2669 · -0.10 · -266.9 · 25% |
| D1 trend / HTF-backed | 139 · +0.08 · +11.5 · 33% | 128 · -0.20 · -26.0 · 26% | 341 · -0.15 · -51.7 · 31% | 608 · -0.11 · -66.2 · 30% |
| weekly structure | 190 · -0.10 · -19.3 · 32% | 166 · -0.14 · -23.1 · 31% | 354 · -0.11 · -37.5 · 29% | 710 · -0.11 · -79.8 · 30% |
| monthly CRT | 10 · -0.33 · -3.3 · 30% | 14 · -0.21 · -3.0 · 21% | 64 · +0.12 · +7.9 · 42% | 88 · +0.02 · +1.6 · 38% |
| FVG in the entry move | 75 · -0.20 · -14.9 · 24% | 72 · -0.16 · -11.2 · 28% | 192 · -0.12 · -22.2 · 30% | 339 · -0.14 · -48.3 · 28% |
| spread over 30% | 0 | 0 | 0 | 0 |
| GBP/AUD | 0 | 0 | 67 · +0.16 · +10.8 · 39% | 67 · +0.16 · +10.8 · 39% |
| passes every rule | 150 · +0.19 · +28.2 · 39% | 107 · +0.12 · +13.3 · 35% | 205 · -0.06 · -12.9 · 36% | 462 · +0.06 · +28.6 · 37% |

## 2. The models on the setups the live rules miss (no live order), all live rules except the FVG one

Works = average R > 0 on all three sets and both halves, 20+ trades a set, targets above chance (z >= 2).
z = wins (R > 0) vs chance, as in spec v62 (a time stop in profit counts; the far CRT targets are rarely reached inside the time stop, so target-only z is negative for every model, the live trigger included).

| Model | Entry | Main | Fresh | Other | Before 2024 | From 2024 | z | Works |
|---|---|---|---|---|---|---|---|---|
| CISD (live trigger) | market | 42 · -0.18 · -7.4 · 24% | 41 · -0.31 · -12.6 · 24% | 83 · -0.10 · -8.0 · 27% | 84 · +0.04 · +3.8 · 32% | 82 · -0.39 · -31.9 · 18% | +3.0 | no |
| CISD, loose run | market | 35 · -0.23 · -8.1 · 20% | 40 · -0.28 · -11.3 · 25% | 73 · -0.20 · -14.8 · 25% | 76 · -0.04 · -2.9 · 32% | 72 · -0.43 · -31.3 · 15% | +2.3 | no |
| Engulfing candle | limit | 3 · -0.80 · -2.4 · 0% | 0 | 2 · -1.00 · -2.0 · 0% | 2 · -1.00 · -2.0 · 0% | 3 · -0.80 · -2.4 · 0% | -1.0 | no |
| Engulfing candle | market | 35 · -0.39 · -13.8 · 17% | 38 · -0.36 · -13.7 · 24% | 81 · -0.13 · -10.4 · 25% | 76 · -0.04 · -3.4 · 28% | 78 · -0.44 · -34.5 · 18% | +2.1 | no |
| H1 order block (Romeo Model 1) | limit | 0 | 3 · -1.00 · -3.0 · 0% | 1 · -0.68 · -0.7 · 0% | 2 · -0.84 · -1.7 · 0% | 2 · -1.00 · -2.0 · 0% | -0.9 | no |
| Inversion FVG | limit | 5 · -0.88 · -4.4 · 0% | 5 · -1.00 · -5.0 · 0% | 11 · -0.61 · -6.8 · 18% | 8 · -1.00 · -8.0 · 0% | 13 · -0.63 · -8.1 · 15% | -0.9 | no |
| Inversion FVG | market | 46 · -0.14 · -6.5 · 26% | 44 · -0.28 · -12.4 · 27% | 92 · -0.06 · -5.3 · 28% | 88 · +0.10 · +9.2 · 34% | 94 · -0.36 · -33.4 · 21% | +3.9 | no |
| MSS (live trigger) | market | 37 · -0.07 · -2.4 · 27% | 31 · -0.16 · -4.8 · 26% | 49 · -0.26 · -12.5 · 27% | 54 · +0.02 · +0.9 · 33% | 63 · -0.33 · -20.7 · 21% | +2.8 | no |
| 2022 model / OTE | limit | 11 · -1.00 · -11.0 · 0% | 4 · -1.00 · -4.0 · 0% | 21 · +0.11 · +2.3 · 19% | 14 · -0.10 · -1.3 · 14% | 22 · -0.52 · -11.4 · 9% | -0.6 | no |
| Pin bar | limit | 0 | 1 · -1.00 · -1.0 · 0% | 4 · -1.00 · -4.0 · 0% | 3 · -1.00 · -3.0 · 0% | 2 · -1.00 · -2.0 · 0% | -1.0 | no |
| Pin bar | market | 31 · -0.27 · -8.4 · 19% | 33 · -0.44 · -14.7 · 24% | 70 · -0.19 · -13.1 · 24% | 63 · +0.01 · +0.8 · 32% | 71 · -0.52 · -37.0 · 15% | +2.1 | no |
| Silver Bullet FVG | limit | 37 · -0.22 · -8.0 · 24% | 27 · -0.18 · -5.0 · 26% | 40 · +0.32 · +12.9 · 35% | 51 · -0.01 · -0.6 · 29% | 53 · +0.01 · +0.5 · 28% | +3.1 | no |
| Unicorn (breaker + FVG) | limit | 9 · +0.14 · +1.3 · 22% | 4 · +3.05 · +12.2 · 50% | 18 · -0.49 · -8.8 · 17% | 14 · +0.79 · +11.0 · 36% | 17 · -0.37 · -6.4 · 12% | +0.9 | no |

Same, with the live FVG rule too:

| Model | Entry | All sets | z |
|---|---|---|---|
| CISD (live trigger) | market | 2 · -1.00 · -2.0 · 0% | -0.7 |
| CISD, loose run | market | 3 · -0.51 · -1.5 · 33% | +0.6 |
| Engulfing candle | limit | 5 · -0.88 · -4.4 · 0% | -1.0 |
| Engulfing candle | market | 5 · -0.61 · -3.1 · 20% | +0.1 |
| Inversion FVG | limit | 21 · -0.77 · -16.1 · 10% | -0.9 |
| Inversion FVG | market | 13 · -0.26 · -3.3 · 23% | +0.5 |
| MSS (live trigger) | market | 1 · +0.46 · +0.5 · 100% | +2.0 |
| 2022 model / OTE | limit | 3 · -1.00 · -3.0 · 0% | -0.9 |
| Pin bar | limit | 5 · -1.00 · -5.0 · 0% | -1.0 |
| Pin bar | market | 3 · -0.51 · -1.5 · 33% | +0.6 |
| Silver Bullet FVG | limit | 74 · -0.11 · -7.9 · 30% | +2.8 |

## 3. The models on the setups the live rules do take (context)

| Model | Entry | Main | Fresh | Other | All | z |
|---|---|---|---|---|---|---|
| CISD (live trigger) | limit | 125 · +0.14 · +17.8 · 34% | 94 · +0.30 · +28.5 · 31% | 173 · -0.05 · -8.9 · 26% | 392 · +0.10 · +37.4 · 30% | +6.5 |
| CISD (live trigger) | market | 153 · +0.07 · +10.0 · 36% | 112 · +0.09 · +10.3 · 34% | 216 · -0.10 · -20.7 · 37% | 481 · -0.00 · -0.4 · 36% | +10.6 |
| CISD, loose run | limit | 111 · +0.24 · +27.0 · 34% | 82 · +0.30 · +24.2 · 30% | 154 · +0.03 · +3.9 · 29% | 347 · +0.16 · +55.1 · 31% | +6.9 |
| CISD, loose run | market | 144 · +0.05 · +7.0 · 35% | 104 · +0.12 · +12.1 · 35% | 206 · -0.08 · -17.1 · 38% | 454 · +0.00 · +2.0 · 36% | +10.3 |
| Engulfing candle | limit | 85 · +0.14 · +11.7 · 32% | 64 · +0.34 · +21.6 · 34% | 83 · +0.19 · +16.1 · 33% | 232 · +0.21 · +49.4 · 33% | +6.3 |
| Engulfing candle | market | 137 · +0.10 · +13.4 · 37% | 96 · +0.09 · +9.1 · 33% | 159 · -0.06 · -9.2 · 38% | 392 · +0.03 · +13.2 · 36% | +9.8 |
| H1 order block (Romeo Model 1) | limit | 13 · -0.12 · -1.5 · 23% | 9 · +0.12 · +1.1 · 44% | 25 · -0.18 · -4.4 · 32% | 47 · -0.10 · -4.8 · 32% | +2.6 |
| Inversion FVG | limit | 126 · +0.26 · +32.5 · 36% | 91 · +0.27 · +24.2 · 31% | 162 · +0.05 · +8.0 · 28% | 379 · +0.17 · +64.8 · 31% | +7.3 |
| Inversion FVG | market | 156 · +0.13 · +19.6 · 37% | 113 · +0.11 · +12.7 · 34% | 212 · -0.08 · -16.6 · 38% | 481 · +0.03 · +15.7 · 36% | +10.8 |
| MSS (live trigger) | limit | 93 · +0.14 · +13.0 · 33% | 65 · +0.51 · +33.2 · 34% | 123 · -0.02 · -2.4 · 28% | 281 · +0.16 · +43.9 · 31% | +6.4 |
| MSS (live trigger) | market | 125 · -0.05 · -5.8 · 33% | 87 · +0.09 · +8.2 · 36% | 170 · -0.05 · -8.4 · 38% | 382 · -0.02 · -6.0 · 36% | +9.1 |
| 2022 model / OTE | limit | 46 · +0.24 · +11.0 · 20% | 31 · -0.09 · -2.9 · 16% | 93 · -0.12 · -11.0 · 18% | 170 · -0.02 · -2.9 · 18% | +1.2 |
| Pin bar | limit | 53 · +0.18 · +9.7 · 34% | 36 · -0.18 · -6.5 · 25% | 65 · +0.03 · +2.3 · 31% | 154 · +0.04 · +5.4 · 31% | +4.4 |
| Pin bar | market | 107 · +0.08 · +8.4 · 36% | 76 · -0.01 · -0.8 · 32% | 139 · -0.18 · -25.1 · 35% | 322 · -0.05 · -17.5 · 34% | +7.8 |
| Silver Bullet FVG | limit | 73 · +0.45 · +32.9 · 40% | 53 · -0.16 · -8.4 · 21% | 109 · +0.04 · +4.0 · 29% | 235 · +0.12 · +28.6 · 31% | +5.4 |
| Unicorn (breaker + FVG) | limit | 68 · +0.17 · +11.9 · 29% | 52 · +0.19 · +10.0 · 23% | 103 · +0.03 · +3.0 · 27% | 223 · +0.11 · +24.8 · 27% | +4.2 |

**Models that catch missed setups profitably (pre-registered rule): none.**
