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

## Results
(appended after the run)
