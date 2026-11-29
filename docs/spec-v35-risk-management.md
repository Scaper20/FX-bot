# Spec v35: risk management for the prop plan (pre-registered 29 Nov 2026)

## Why
Ore, 29 Nov 2026: "go ahead with step 1": re-test risk management on the fixed prop simulator. Most lost accounts
come from losing runs and from 2-3 trades losing on the same day, not from single bad setups. The 27 Nov management
grid (spec v29) ran on the simulator with the same-candle bug, so it is re-done here. Entries, stops and targets do
not change; only how much is risked and when trading pauses.

## Fixed inputs
- **Trades:** Ore's model + IRL/ERL on the 8 live pairs (GBP/USD, gold, EUR/USD, USD/CHF, GBP/AUD, AUD/JPY,
  EUR/NZD, EUR/CAD), live-scanner replays, fills 1 Jun 2022 to 18 Nov 2026 (the same files as v34).
- **Simulator:** `backtest/prop_sim.py` after the 29 Nov fix (same-candle trades, 2-Step static max loss).
- **Accounts (Equity Edge Swift 5K):**
  - 1-Step: target 8%, daily 3%, max loss 5% trailing from the highest balance or equity, 2 days. Fee $19.
  - 2-Step: phase 1 8%, phase 2 5%, daily 4%, max loss 8% static, 2 days a phase. Fee $22 (assumed).
  - Funded: same limits, 80% every 14 days.
- **Starts:** every Monday with at least 365 days of data after it (Jun 2022 to Nov 2025); each challenge may run
  365 days (2-Step: both phases inside the 365 days). Funded value: the existing `funded_value` (182 days).
- **Risk levels:** 1.0% and 1.5% of $5,000 per trade.

## Variants (the same set for both accounts and both risk levels)
| Code | Rule |
|---|---|
| base | take every trade (as now) |
| open1 | at most 1 trade open at a time; skip new ones while one is open |
| open2 | at most 2 trades open at a time |
| daystop | no new trades for the rest of the day (22:00 London reset) once the day's closed P&L is negative |
| halve | half risk while the balance is 2.5% or more below its highest |
| taper | near the target, risk only what one 3R win needs (minimum 0.25%) |
| halve+taper | both |
| open2+halve | both |

## Measures
- Pass rate (funded, both phases for 2-Step); share failed; median days to funded.
- Funded average payout; expected value per account bought = pass rate x funded payout - fee.
- Each half separately: starts Jun 2022 - Dec 2023 and Jan 2024 - Nov 2025.

## Selection rule (per account type and risk level)
A variant replaces `base` only if all hold:
1. Pass rate at least 5 points above `base`.
2. Pass rate not below `base` in either half.
3. Funded average payout not more than 10% below `base`.

If several qualify, the one with the highest pass rate is chosen. If none qualifies, `base` stays. The site's
default risk (1.5%) changes to 1.0% only if 1.0% `base` (or its chosen variant) beats 1.5% on pass rate by 5
points and in both halves. 1-Step vs 2-Step is reported, not chosen: it is Ore's purchase.

## Warning, stated before the run
- 8 variants x 2 risks x 2 accounts = 32 rows on ~210 trades; the best row will partly be luck.
- The two strategies were themselves chosen on this history (v29). Live results are the real test.
- News windows (4 minutes) are not modelled.

## Results (run 29 Nov 2026)
`python -m backtest.risk_v35 --candles <dir> <replays>` -> `backtest/out/v35_risk.csv`. 212 trades (15 Jun 2022 to
6 Nov 2026), 180 Monday starts, each account allowed 365 days.

| Account | Risk | Variant | Pass | 1st half | 2nd half | Median days | Funded payout |
|---|---|---|---|---|---|---|---|
| 1-Step | 1.0% | base | 61.7% | 71.6% | 53.5% | 67 | $211 |
| 1-Step | 1.0% | **halve+taper** | **73.9%** | 77.8% | 70.7% | 107 | $200 |
| 1-Step | 1.5% | base | 30.0% | 29.6% | 30.3% | 28 | $183 |
| 1-Step | 1.5% | halve | 41.7% | 43.2% | 40.4% | 44 | $190 |
| 1-Step | 1.5% | taper | 46.1% | 46.9% | 45.5% | 43 | $185 |
| 1-Step | 1.5% | **halve+taper** | **50.6%** | 49.4% | 51.5% | 49 | $191 |
| 2-Step | 1.0% | **base** | **86.1%** | 98.8% | 75.8% | 217 | $278 |
| 2-Step | 1.5% | base | 83.3% | 85.2% | 81.8% | 143 | $358 |
| 2-Step | 1.5% | **open1** | **91.7%** | 93.8% | 89.9% | 165 | $344 |

(All 32 rows in the csv; open1/open2/daystop did not help the 1-Step; halve and halve+taper hurt the 2-Step,
leaving many accounts unfinished after a year.)

### Verdict (selection rule)
- **1-Step 1.0%:** halve+taper qualifies (+12.2 points, both halves up, funded -5%) -> chosen.
- **1-Step 1.5%:** halve, taper, halve+taper, open2+halve qualify -> halve+taper chosen (50.6%).
- **2-Step 1.0%:** nothing qualifies -> base (86.1%).
- **2-Step 1.5%:** open1 qualifies (+8.4 points, both halves up, funded -4%) -> chosen (91.7%).
- **Risk level:** 1-Step: 1.0% (73.9%) beats 1.5% (50.6%) by 23 points and in both halves -> **default 1.0%**.
  2-Step: 1.5% stays (91.7% vs 86.1%).

### Same rules, accounts back to back (`prop_chain`), 8 pairs
| | 2025 accounts / funded / lost, fees, paid | 2026 (to 18 Nov) |
|---|---|---|
| 1-Step 1.5% base | 15 / 4 / 10, $285, $350 | 11 / 3 / 7, $209, $616 |
| 1-Step 1.0% halve+taper | 5 / 1 / 3, $95, $0 | 4 / 1 / 2, $76, $16 |
| 2-Step 1.5% base | 3 / 1 / 1, $66, $350 | 4 / 1 / 2, $88, $350 |
| 2-Step 1.5% open1 | 2 / 1 / 0, $44, $184 | 3 / 1 / 1, $66, $60 |

**Caveat found in the run:** the chosen rules lose far fewer accounts but pass slowly (1-Step 1.0% halve+taper:
median 107 days), so within 2025 and 2026 alone they funded fewer accounts and paid out less than the plain
1.5% plan. The higher pass rates come from accounts surviving long enough; the 180 Monday starts overlap heavily
(the same ~210 trades), so they are not 180 independent tries.
