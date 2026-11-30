# Spec v64: prop simulations with the current live rules (engine v2.13)

Trades: live-scanner replay (spec v61), 8 live pairs, 13 Jun 2022 - 18 Nov 2026, 646 filled trades. Monday starts, 365-day limit per account. Value = pass rate x funded average payout - fee.

Average R per trade: crt +0.47 (407), irl_erl +0.45 (108), lingard +0.42 (56), ore_poi +0.28 (75)

## Prop-page presets

| Set | Preset | Pass | Median days | Pass before / from 2024 | Funded avg paid | Value per account |
|---|---|---|---|---|---|---|
| **Current plan (Ore's model + IRL/ERL)** | 1s_fast | 32.2% | 39 | 26% / 37% | $185 | +40 |
| **Current plan (Ore's model + IRL/ERL)** | 1s_protect | 55.0% | 66 | 59% / 52% | $211 | +97 |
| **Current plan (Ore's model + IRL/ERL)** | 1s_safe | 74.4% | 121 | 78% / 72% | $228 | +151 |
| **Current plan (Ore's model + IRL/ERL)** | 2s_one | 83.9% | 171 | 86% / 82% | $362 | +282 |
| CRT | 1s_fast | 15.0% | 7 | 14% / 16% | $74 | -8 |
| CRT | 1s_protect | 23.9% | 16 | 18% / 28% | $144 | +15 |
| CRT | 1s_safe | 35.0% | 25 | 36% / 34% | $177 | +43 |
| CRT | 2s_one | 27.2% | 58 | 46% / 12% | $314 | +64 |
| Ore's model | 1s_fast | 30.6% | 99 | 36% / 26% | $148 | +26 |
| Ore's model | 1s_protect | 47.2% | 142 | 53% / 42% | $173 | +63 |
| Ore's model | 1s_safe | 27.2% | 240 | 26% / 28% | $132 | +17 |
| Ore's model | 2s_one | 33.9% | 318 | 17% / 48% | $241 | +60 |
| IRL/ERL | 1s_fast | 35.6% | 77 | 46% / 27% | $181 | +46 |
| IRL/ERL | 1s_protect | 54.4% | 85 | 72% / 40% | $152 | +64 |
| IRL/ERL | 1s_safe | 60.6% | 186 | 74% / 50% | $161 | +78 |
| IRL/ERL | 2s_one | 67.8% | 221 | 94% / 46% | $268 | +159 |
| Lingard | 1s_fast | 12.8% | 86 | 11% / 14% | $123 | -3 |
| Lingard | 1s_protect | 28.3% | 86 | 40% / 19% | $134 | +19 |
| Lingard | 1s_safe | 31.7% | 193 | 53% / 14% | $132 | +23 |
| Lingard | 2s_one | 40.6% | 249 | 75% / 12% | $230 | +71 |
| Current plan + Lingard | 1s_fast | 26.1% | 24 | 20% / 31% | $158 | +22 |
| Current plan + Lingard | 1s_protect | 34.4% | 35 | 28% / 39% | $170 | +39 |
| Current plan + Lingard | 1s_safe | 49.4% | 64 | 62% / 39% | $206 | +83 |
| Current plan + Lingard | 2s_one | 69.4% | 122 | 86% / 56% | $381 | +242 |
| Current plan + CRT | 1s_fast | 17.8% | 6 | 17% / 18% | $66 | -7 |
| Current plan + CRT | 1s_protect | 24.4% | 13 | 18% / 29% | $131 | +13 |
| Current plan + CRT | 1s_safe | 37.8% | 23 | 38% / 37% | $190 | +53 |
| Current plan + CRT | 2s_one | 39.4% | 45 | 40% / 39% | $417 | +142 |
| All four active | 1s_fast | 20.0% | 8 | 17% / 22% | $67 | -6 |
| All four active | 1s_protect | 24.4% | 11 | 20% / 28% | $134 | +14 |
| All four active | 1s_safe | 45.6% | 26 | 56% / 37% | $191 | +68 |
| All four active | 2s_one | 59.4% | 50 | 73% / 48% | $428 | +232 |

## Rule: beats the current plan on >= 3 of 4 presets (pass both halves + value)

- CRT: 0 of 4
- Ore's model: 0 of 4
- IRL/ERL: 0 of 4
- Lingard: 0 of 4
- Current plan + Lingard: 0 of 4
- Current plan + CRT: 0 of 4
- All four active: 0 of 4

Passes: none.

## Back-to-back accounts

| Set | Account | Risk | Year | Accounts | Fees | Funded | Lost | Funded paid |
|---|---|---|---|---|---|---|---|---|
| Current plan (Ore's model + IRL/ERL) | 1-Step | 1.0% | 2025 | 6 | $114 | 2 | 3 | $79 |
| Current plan (Ore's model + IRL/ERL) | 1-Step | 1.0% | 2026 | 6 | $114 | 2 | 3 | $465 |
| Current plan (Ore's model + IRL/ERL) | 1-Step | 1.5% | 2025 | 13 | $247 | 4 | 8 | $410 |
| Current plan (Ore's model + IRL/ERL) | 1-Step | 1.5% | 2026 | 10 | $190 | 3 | 6 | $740 |
| Current plan (Ore's model + IRL/ERL) | 2-Step | 1.0% | 2025 | 2 | $44 | 1 | 0 | $79 |
| Current plan (Ore's model + IRL/ERL) | 2-Step | 1.0% | 2026 | 2 | $44 | 1 | 0 | $0 |
| Current plan (Ore's model + IRL/ERL) | 2-Step | 1.5% | 2025 | 3 | $66 | 1 | 1 | $410 |
| Current plan (Ore's model + IRL/ERL) | 2-Step | 1.5% | 2026 | 5 | $110 | 2 | 2 | $680 |

Best-case figures: every strategy was chosen on this same history. The live record is the real test.
