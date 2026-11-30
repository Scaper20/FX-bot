# Spec v62: what causes the wins and the losses, and do the strategies work?

Pre-registered 30 Nov 2026, before the engine v2.13 replay results were looked at. Ore: "I want to know what is causing
the losses on all the lost trades and what causes the wins, whether the strategies actually work ... I am human and
prone to errors but you can build something consistent ... make sure the strategies are foolproof so I can say for
certain it's just market behaviour that causes losses."

Honest frame: no rule set can avoid losing trades. What can be shown is (1) every trade followed the rules exactly
and was scored correctly, so no loss comes from an error; (2) the losses that remain are what the market's normal
variation produces (compared with chance); (3) which measurable conditions separate winners from losers.

Trades: the engine v2.13 live-scanner replay (spec v61: every 15 minutes, 8 live pairs, Jun 2022 - Nov 2026), active
strategies CRT, Ore's model, IRL/ERL, Lingard; paused Toni / order block reported for reference.

## Part 1: rule and execution audit (every trade)
For every filled trade:
- **Determinism / no look-ahead**: rebuild the card with only the candles that existed at the moment it was first shown
  (the replay already does this) and again with one extra day of candles cut off after that moment: the card must be
  identical (same direction, entry, stop, target).
- **Rules**: independent checks from the raw candles - entry, stop and target on the right side; stop beyond the zone /
  sweep extreme + spread buffer; CRT: range candle and sweep, C2 closed inside C1's body, FVG present, spread <= 30% of
  risk, London/NY, weekly / monthly rules, not GBP/AUD; smart money: D1 trend agrees at the decision, not ranging
  where the rule applies, Lingard London/NY, decision after the structure break.
- **Scoring**: an independent 1-minute replay of each order (fill, stop, target, time stop, cancel rules) must give the
  same result as the live tracker. Count the trades whose result depends on the "stop and target in the same minute =
  stop first" convention.
Pass = 0 rule violations and 0 scoring differences; anything else is a bug and gets fixed before Part 2 is believed.

## Part 2: does each strategy work?
- Target hit rate vs the chance rate (risk / (risk + reward)) -> z.
- Average R with a 95% bootstrap interval; share of years and pairs positive; result without the 5 biggest winners.
- Random baselines on the same trades: (a) the same entry, stop and distance traded the **other way**; (b) the same
  trade entered at a **random time** in the same week. A strategy "works" if its average R beats both baselines and
  its interval is above 0.

## Part 3: why trades win or lose
Each loss gets one cause, from the price path after the fill (1-minute data):
A stopped, then price went on to the target within the hold (stop too tight / too early); B reached +1R or more, then
stopped; C reached +0.5-1R, then stopped; D never reached +0.5R (wrong idea); E time stop below 0; F instant
(stopped within 15 minutes of the fill). Winners: clean (never below -0.5R) or rough (went below -0.5R first).
Conditions known at the decision, compared for winners vs losers: pair, session / hour, day, D1 and H4 trend with
or against, weekly structure, D1 ranging, volatility (ATR percentile), stop size in ATR and in spreads, time from
decision to fill, distance to the nearest opposite liquidity, zone type (CRT entry type / smart-money zone), news day.

## Part 4: weak spots -> rule changes
Any condition from Part 3 whose winners-vs-losers gap is large is turned into a filter and judged by the spec v60 rule
(at least as good on all three sets and both halves, pooled +0.05R, total not lower, at least 20 trades a set) on the
backtest trades where they exist and on the replay. Passes are put live (Ore's standing instruction 30 Nov 2026:
"put live what the performance needs"), each labelled with its evidence. A pair that loses in both halves with 15+
trades in each is turned off for that strategy (the spec v60 misfit rule).
