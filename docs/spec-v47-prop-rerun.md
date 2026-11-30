# Spec v47: prop simulations rerun for every strategy, with the current settings (pre-registered 30 Nov 2026)

## Why
Ore, 30 Nov 2026: "With everything we've done so far ... rerun the prop simulations for all the strategies." Since the
last prop runs (specs v29-v35) the rules changed: Ore's block for order block and Lingard (v43), Smart Risk block for
CRT's order-block entries (v38), breakers need a body close (v40), Ore's model's H4 POI must hold (v44), and the
ranging filters (engine v2.7: Lingard D1, order block H4, Ore's model D1).

## Trades (the live scanner itself, engine v2.7)
- 1 Jun 2022 - 31 Dec 2024: new live-scanner replays, all six strategies, all 8 live pairs
  (`backtest.replay_live`, engine v2.7, ranging filters applied by the scanner).
- 1 Jan 2025 - 18 Nov 2026: the spec v41 replays (engine v2.5: CRT, Toni, IRL/ERL, Ore's model) and the spec v43
  Ore's-block replays (order block, Lingard), with the v2.7 ranging filter applied to their setups afterwards (spec
  v46 showed this gives exactly what the scanner does: 47 setups, the 6 ranging ones removed, 41 unchanged).
- Each trade's best point between fill and exit from the price data (for the equity-based trailing floor), as before.

## Simulated (fixed now)
- Strategy sets: each of the six alone; the current prop plan (Ore's model + IRL/ERL); all six; the smart-money five
  (all but CRT); and Ore's model + IRL/ERL + Lingard (the three positive on the 8-pair live replay, spec v41).
- Accounts: Equity Edge 1-Step Swift 5K ($19) and 2-Step Swift 5K ($22), rules as in spec v35.
- Risk 1.0% and 1.5% per trade; variants: every trade ("base"), at most one open ("open1"), halve below -2.5% from the
  high + taper near the target ("halve+taper"). That covers the four Prop-page presets.
- Monday starts from Jun 2022, 365-day limit per account (as spec v35); pass rate, median days to pass, funded
  account's average payout, value per account bought (pass rate x payout - fee), pass rate in each half (before and
  from 2024).
- Back-to-back accounts (`backtest/prop_chain.py` logic) for 2025 and 2026 for the current plan at the preset risks.

## Use
A report. The Prop page's preset numbers are replaced with the new ones. If a different strategy set beats the current
plan on pass rate in both halves and on value per account, it is shown to Ore as an option; he decides. All of these
strategies were chosen on this same history, so these are best-case figures; the live record is the real test.

## Results (run 30 Nov 2026; `backtest/out/v47_prop.csv`, trades `backtest/out/v47_trades_replay.csv`)
2,636 trades on the 8 live pairs, Jun 2022 - 17 Nov 2026 (2025-26: 93 ranging setups removed). Average R per trade:
IRL/ERL +0.45 (108), Lingard +0.42 (56), Ore's model +0.28 (75), CRT +0.06 (1,260), order block -0.07 (92), Toni -0.09
(1,045). 182 Monday starts, 365-day limit.

**Prop-page presets (current plan, Ore's model + IRL/ERL):**

| Preset | Pass | Median days | Pass before / from 2024 | Funded avg paid | Value per account |
|---|---|---|---|---|---|
| 1-Step 1.5% every trade (`1s_fast`) | 31.9% (was 30%) | 39 | 25% / 37% | $184 | +$40 |
| 1-Step 1.5% halve + taper (`1s_protect`) | 54.4% (was 51%) | 66 | 58% / 52% | $209 | +$95 |
| 1-Step 1.0% halve + taper (`1s_safe`) | 73.6% (was 74%) | 121 | 76% / 72% | $226 | +$147 |
| 2-Step 1.5% one trade at a time (`2s_one`) | 82.4% (was 92%) | 170 | 84% / 81% | $348 | +$265 |
| (2-Step 1.5% every trade) | 86.8% | 160 | 88% / 86% | $394 | +$320 |

**Other sets:** no set beats the current plan on pass rate in both halves and on value per account at the same
account/risk/variant (pre-set rule) -> no alternative to show. Closest: IRL/ERL alone (1-Step 1.0% every trade 67.6% vs
60.4%, but value $95 vs $121); Ore's model + IRL/ERL + Lingard (1-Step 1.0% halve+taper 48.9%, 2-Step 1.0% 68.7%). All
six / smart-money five / CRT / Toni / order block: 3-33% pass, mostly negative value.

**Back-to-back accounts, current plan (base risk, no protection):**
- 2025: 1-Step 1.5% 13 accounts ($247 fees), 4 funded, 8 lost, funded paid $410; 1-Step 1.0% 6 accounts ($114), 2
  funded, paid $79; 2-Step 1.5% 3 accounts ($66), 1 funded, paid $410; 2-Step 1.0% 2 accounts ($44), 1 funded, $79.
- 2026 (to 18 Nov): 1-Step 1.5% 10 accounts ($190), 3 funded, 6 lost, paid $740; 1-Step 1.0% 6 ($114), 2 funded, $465;
  2-Step 1.5% 5 ($110), 2 funded, $680; 2-Step 1.0% 2 ($44), 1 funded, $0 yet.

The Prop page presets now show these pass rates and days. Best-case figures: the strategies were chosen on this history.
