# Spec v64: prop simulations rerun with the current live rules (engine v2.13)

Pre-registered 30 Nov 2026, before any result was looked at. Ore: "rerun the prop simulation with the new rules."

## What changed since spec v47 (engine v2.7)
- CRT: weekly-structure rule (v2.10), monthly-CRT rule (v2.11), each order once (v2.12), spread <= 30% of the risk,
  an FVG in the entry move, off on GBP/AUD (v2.13). CRT went from +0.06R (1,260 trades) to +0.46R (408 trades).
- Toni and order block paused (v2.13): shown, never recommended.
- Ore's model, IRL/ERL, Lingard: rules unchanged since v2.7.

## Trades
The spec v61 live-scanner replay with engine v2.13: every 15 minutes, 8 live pairs, 1 Jun 2022 - 18 Nov 2026, the
order the live rules place, same tracker as live, after spreads (`backtest/out/v61_replay_*.csv`, a card counted once).
Each trade's best point between fill and exit from the price data, as in v47.

## Simulated (fixed now, same machinery as v47: `backtest/prop_sim.py`, `backtest/risk_v35.py`)
- Strategy sets: the current prop plan (Ore's model + IRL/ERL); each active strategy alone (CRT, Ore's model,
  IRL/ERL, Lingard); the current plan + Lingard (smart money, three); the current plan + CRT; all four active.
- Accounts: Equity Edge 1-Step Swift 5K ($19) and 2-Step Swift 5K ($22). Risk 1.0% and 1.5%. Variants: every trade,
  at most one open, halve below -2.5% from the high + taper near the target.
- Monday starts from Jun 2022, 365-day limit per account; pass rate, median days, pass rate before / from 2024,
  funded average payout, value per account bought (pass rate x payout - fee).
- Back-to-back accounts for 2025 and 2026 for the current plan and for any set that passes the rule below.

## Rule and use
- The Prop page's preset numbers are replaced with the current plan's new figures.
- A set beats the current plan if, at the same account, risk and variant, its pass rate is higher in both halves
  (before and from 2024) and its value per account is higher, for at least 3 of the 4 Prop-page presets. If one does,
  it becomes the default prop plan (Ore's standing instruction 30 Nov 2026: put live what passes, labelled with its
  evidence); Ore can switch strategies back on the Prop page. If several pass, the one with the higher median value
  across the 4 presets.
- All strategies were chosen on this same history, so these are best-case figures; the live record is the real test.
