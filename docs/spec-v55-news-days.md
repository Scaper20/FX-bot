# Spec v55: do high-impact news releases help or hurt the trades?

Pre-registered 30 Nov 2026, before any result was looked at. Ore: "check news days, whether news impacts markets,
whether it helps you to win or helps you to lose generally."

## News calendar (official sources, read 30 Nov 2026)
- USD: non-farm payrolls and CPI (BLS, 08:30 New York), FOMC rate decisions (Federal Reserve, 14:00 New York).
- GBP: Bank of England rate decisions. EUR: ECB rate decisions. (Times as published by each bank.)
- Jan 2022 - Nov 2026. A release is relevant to a pair if its currency is in the pair (USD for gold and silver too).
  AUD, NZD, CAD, CHF and JPY releases are not included (not collected); pairs without USD/GBP/EUR are covered only
  by the releases of their EUR/GBP leg.

## Trades
The live-scanner replay used for the prop rerun (spec v47, `backtest/out/v47_trades_replay.csv`: orders placed and
filled, all six strategies, 8 live pairs, Jun 2022 - Nov 2026), plus each trade's fill and exit time.

## Groups compared (per strategy and all together)
1. **News during the trade**: a relevant release happened between the fill and the exit.
2. **News day**: the setup was shown on a day (New York date) with a relevant release, whether or not the trade was
   still open at release time.
3. **Filled within 2 hours before a release** (the order was live into the number).
4. Everything else.
Reported: trades, win rate, average R, total R; the difference to "everything else" with a Welch t.

## Decision rule
News **hurts** a strategy if group 1 (or 3) averages lower R than "everything else" with t <= -2 (pooled over all
strategies: t <= -2 too); it **helps** if t >= 2. Otherwise no measurable effect. If news hurts, a rule is offered to
Ore (for example: no new orders that would be live through a release); nothing changes live without his decision.
The prop firm's own rule (no trades within 2 minutes of high-impact news) already shows on the site.

## Amendment before the run (30 Nov 2026)
The official BoE and ECB pages read gave only 2026 dates, so the test uses the **US releases only** (FOMC 39, NFP 58,
CPI 58, Jan 2022 - Nov 2026; `data/news/`). Pairs with no USD leg (GBP/AUD, AUD/JPY, EUR/NZD, EUR/CAD) therefore have
no news days in this test; their trades count as "no news".

## Result (run 30 Nov 2026; `backtest/reports/news_v55.md`, `backtest/news_v55.py`, `backtest/out/v55_trades.csv`)
**No measurable effect for any strategy or all together.** Only 59 of 2,696 trades (2%) were open when an NFP, CPI or
FOMC came out; those did better, not worse (41% win, +0.58R vs +0.01R; t +1.8, below the t >= 2 bar): NFP 27 trades
+0.59R, FOMC 13 +1.05R, CPI 22 +0.29R. Trades shown on a news day: 180, +0.10R (t +0.5). Filled within 2 hours before a
release: 23, +0.54R (t +0.9). Ore's model: 4 trades shown on news days, all lost (too few to mean anything; none were
open during a release). Caveat: the backtest uses a fixed spread, so the wider spreads and slippage around a release
are not in these numbers (real results at news would be somewhat worse than shown). Nothing changes live; the prop
firm's 2-minute news rule stays on the site.
