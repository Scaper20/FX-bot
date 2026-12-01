# Spec v70: day-trading setups that form (almost) every day

Pre-registered 1 Dec 2026, before any result was looked at. Ore: "a working/winning day trading strategy that forms
almost every day, so we see and take a trade very regularly, even more than twice a day ... extensive research,
build and test, make sure your code is tight."

## Research summary (sources in the report)
- Krohn, Mueller & Whelan, "Foreign Exchange Fixings and Returns Around the Clock" (Journal of Finance 2024; G9
  currencies 1999-2019): the US dollar rises before the Tokyo, ECB and London (16:00 London) fixes and reverts after;
  large before costs, net profitability not established.
- Gao et al. intraday momentum (first half-hour predicts last half-hour): strong in US stocks, weak in currencies;
  a 2024 thesis on 20 futures finds it not tradable after costs in currencies.
- Opening-range / London breakouts and previous-day high/low breakouts: independent FX backtests negative or flat
  after costs; the Zarattini-Aziz ORB paper is on US stocks and a replication on indices is "gross reproduced, net
  zero".
- Gold: one student study finds gold rises in Asian hours and falls the rest of the day.
- Our own earlier tests: Asia-range breakouts, support/resistance breakouts, turtle soup, intraday sweeps back into a
  range (PR7, v57) and the London-session models all failed after spread.

## Candidates (each can form every trading day; fixed now, no tuning)
Times in London time (daylight saving handled by the time zone). Risk unit R = 0.5 x the D1 ATR(14) known at the
previous day's close; protective stop 1R from the entry; time exit at the stated end; spread paid on entry and exit.
1. **FIX-PRE** (dollar into the London fix): buy the dollar at 13:00, exit 16:00.
2. **FIX-POST** (reversal after the fix): sell the dollar at 16:00, exit 17:00.
3. **FIX-REV** (conditional, the paper's mechanism): at 16:00, trade against the dollar's move from 13:00 to 16:00
   (it rose -> sell the dollar), exit 17:00.
   (FIX: USD pairs only. "Buy the dollar" = buy USD/xxx, sell xxx/USD; gold and silver are xxx/USD.)
4. **MOM** (intraday momentum): the London first hour (08:00-09:00) return sets the direction of a trade from 15:00
   to 16:00 (the last London hour).
5. **GOLD-ASIA** (gold and silver): buy at 00:00, exit 08:00; and **GOLD-DAY**: sell at 08:00, exit 16:00.
6. **ASIA-SWEEP** (the ICT "Judas swing"): Asian range 00:00-07:00; between 07:00 and 10:00 the first 5-minute candle
   that trades beyond one side, then the first 5-minute close back inside the range before 11:00 -> market order the
   other way; stop beyond the sweep extreme + 2 spreads; target the far side of the Asian range (at least 1:1 after
   spread, else no trade); time exit 16:00.
7. **LONDON-ORB**: range 07:00-08:00; stop orders 1 spread beyond each side, valid until 11:00, first fill only;
   stop at the other side of the range; target 2R; time exit 16:00.

## Markets and sets
Main GBP/USD + gold, fresh EUR/USD + silver (1-minute Dukascopy, Nov 2021 - Nov 2026), other USD/CHF, GBP/AUD,
AUD/JPY, EUR/NZD, EUR/CAD, and 15 never-used pairs (USD/JPY, AUD/USD, GBP/JPY, EUR/JPY, USD/CAD, NZD/USD, EUR/GBP,
GBP/CHF, GBP/NZD, AUD/CHF, NZD/CHF, GBP/CAD, CAD/JPY, CAD/CHF, AUD/CAD; 5-minute Twelve Data, mid-2022 - Nov 2026).
FIX models run on the USD pairs only (GBP/USD, gold, EUR/USD, silver, USD/CHF + USD/JPY, AUD/USD, USD/CAD, NZD/USD).

## Judging (a candidate "works" only if ALL hold)
- average R after spread > 0 on every set it runs on (main, fresh, other, new 15) and in both halves (before 2024 /
  from 2024);
- t-statistic of the pooled average R >= 2.5 (a stricter bar because 8 candidates are tested);
- it forms at least once on 80% of trading days per market (the frequency Ore asked for).
A candidate that works goes live as a new strategy (Ore's standing instruction), labelled with its evidence, after
the live-feed version reproduces the backtest on recent data.

## Code checks (before results are read)
Unit tests on synthetic candles for every model (sessions across daylight-saving changes, entry and exit prices with
the spread, stop hits, no trade when the window is missing); a look-ahead test (results identical when every candle
after each trade's exit is deleted); an independent re-check of 100 random trades from the raw candles.

## Results (run 1 Dec 2026; `backtest/daytrade_v70.py PAIR` then no args, report `backtest/reports/daytrade_v70.md`,
unit tests `tests/test_daytrade_v70.py`, audit `backtest/out/v70_audit.csv`)
**Code checks:** 12 unit tests pass. The first audit flagged 5 of 100 trades: a timed trade needed a price at its
planned exit time even when its stop had already hit, so a later data gap (early close) could drop a trade - a
selection on the future. Fixed (exit = last price available by the exit time; test added), all markets re-run;
audit then 0 problems in 100 trades, and it flagged all 16 trades when results were deliberately corrupted.
**No candidate works.** All eight are negative after spread on almost every set and in both halves, though they form
on 97-100% of trading days (ASIA-SWEEP 63%):
FIX-PRE -0.012 to -0.068R, FIX-POST -0.015 to -0.059R, FIX-REV -0.024 to -0.057R, MOM -0.008 to -0.077R,
GOLD-ASIA +0.018R gold / -0.055R silver, GOLD-DAY -0.012 / -0.057R, ASIA-SWEEP -0.15 to -0.21R, LONDON-ORB -0.04 to
-0.14R; pooled t from -1.4 to -24.
**Before spread:** the London-fix trades and intraday momentum are about zero (gross -0.005 to +0.001R a trade, t
-1.9 to +0.4 over 11,000-31,000 trades): the 1999-2019 fix pattern is not present in 2021-26 data, so cheaper costs
would not help. Gold in Asian hours is the only gross positive (+0.026R, t 2.0) and the spread turns it negative.
