# Spec v63: keep every open zone, and market entry on the candle close

Pre-registered 30 Nov 2026, before any result was looked at. Ore:

> "It kept saying fresh H4 fair value gap ... there are multiple fair value gaps that price might not reach, but it
> doesn't mean price is not going to reach them at some point. So it should not just discard the previous fair value
> gap ... it has access to all the fair value gaps in case one gets respected and it's still in the direction of the
> analysis. And then even applies to other blocks."
>
> "For all the strategies, I want to test market execution on candle close ... and test the various stop loss
> positions."

## What the live rules do now (engine v2.13)
- **Ore's model** already watches every untouched H4 order block / FVG in the bias direction, not only the newest.
  But a zone is used only on its **first tap**: once price has touched it, it is dropped for good, even if it was never
  broken. The waiting card names only the nearest untouched zone.
- **Order block, IRL/ERL, Toni, Lingard**: each setup's limit stays open for a fixed number of candles (12 H1 for order
  block / IRL/ERL, 20 for Toni / Lingard), then the block is dropped, even if it was never broken.
- **Entries**: every smart-money strategy enters with a limit at the zone edge. CRT offers a market entry at the trigger
  close (E1) next to its limit entries (E2-E5); the live ranking picks among them.

## Part A: keep every open zone (Ore's model)
Each H4 zone's taps = separate runs of H1 candles that reach it. A zone is **broken** at the first H4 close beyond its far
side (sell zone: above its high). The M15 reversal's top must form inside the zone during a tap that started at most 20
M15 candles before the top (as now), and the zone must not be broken before the top. Variants:
- A0 live: first tap only.
- A1: any tap of an unbroken zone.
- A2: first or second tap only.
- A3: any tap, but the zone is dropped once an H1 wick goes beyond its far side (stricter "broken").
- A4: A1 with FVGs only / A5: A1 with order blocks only (where the gain or loss comes from).
The existing rule that the zone must hold (no M15 close through it between the tap and the order) applies to the tap
in use.

## Part A for the other strategies: keep the block until it is broken
Limit stays open until a candle closes beyond the block's far side, capped at 5 days (live: 12 or 20 candles). Variants:
V0 live; V1 until broken (max 5 days); V2 twice the live life.

## Part B: market entry on the candle close, with stop positions
**Smart-money strategies:** enter at market at the close of the decision candle (the candle that confirms the setup)
instead of the limit; target = the same R multiple as live (3R; Lingard 5R; Toni the structure target). Stops:
- SZ: beyond the zone + 2 spreads (the live stop),
- SX: beyond the setup's swing extreme (highest high / lowest low from the zone to the decision) + 2 spreads,
- SA1 / SA15: 1.0 / 1.5 ATR(14) of the setup timeframe from the entry,
- SC: beyond the decision candle's own high / low + 2 spreads (tightest).
Also the live limit entry with stops SX, SA1, SA15 (stop change only).

**CRT:** every CRT card the replay showed (spec v61, Jun 2022 - Nov 2026, 8 pairs), with each option re-scored by the
v62 independent simulator (it matched the live tracker on all 295 audited trades): market at the trigger close (E1)
vs the live choice, with stops S1p (sweep + 2 spreads), S1a (sweep + 0.1 ATR), S2 (tight), SW (sweep + 0.5 entry-TF
ATR, wider), all with the live rules (session, direction, FVG, spread cap, weekly, monthly, pair, 1:3).

## Judging (the spec v60 rule)
Against the live rules on the same markets: at least as good on all three sets (main GBP/USD + gold; fresh EUR/USD +
silver for the smart-money backtest; other five pairs) and both halves (before 2024 / from 2024), pooled +0.05R or more
a trade, total R not lower, at least 20 trades a set. Smart money: backtest Nov 2021 - Nov 2026 on 1-minute data, 9
markets, live bias / ranging / session rules. Passes are put live under Ore's standing instruction (30 Nov 2026), each
labelled with its evidence; the waiting card for Ore's model will list every open zone either way (a display change).

## Results (30 Nov 2026)
Reports: `backtest/reports/open_zones_v63.md` (smart money, 9 markets, Nov 2021 - Nov 2026) and
`backtest/reports/crt_market_v63.md` (CRT, live-scanner replay Jun 2022 - Nov 2026, 8 pairs).

**Part A, Ore's model.** Live (first tap) 106 trades +0.40R (+42.0R). Any tap of an unbroken zone (A1) 230 trades
+0.11R (+24.3R); first or second tap (A2) 146 +0.25R (+36.1R); wick-broken (A3) 194 +0.11R (+22.0R). The extra re-tap
trades: 124, 23% won, -0.14R (-17.7R); before 2024 -0.40R, from 2024 +0.39R (not stable). FVG re-taps -0.17R (102),
OB re-taps ~0 (22). **No variant passes.**
**Part A, other strategies.** Keep the block until broken (max 5 days, V1): IRL/ERL 320 trades +0.09R (live 137,
+0.37R); Lingard 101 +0.19R (live 78, +0.28R); Ore's model 210 +0.10R. **None passes.**
**Part B, smart money.** Market on the decision close, best stop per strategy: Ore's model -0.04R (250), IRL/ERL
+0.01R (455), Lingard -0.03R (222). **None passes.** On setups where the live limit filled, market lost (Ore's model
-0.46R vs +0.40R); market made money only on setups whose limit never filled (+0.28R), which cannot be known at the
decision. Lead only: Lingard limit with a 1-ATR stop +0.52R vs +0.28R, but worse on the fresh set and 15 main trades.
**Part B, CRT (full period).** Live choice 408 trades +0.46R (+188.8R). Market at the trigger close: S1 380 trades
-0.07R, S1p 330 -0.05R, S1a 380 -0.06R, SW 327 -0.06R; all negative from 2024 and on the fresh and other sets. On the
same 209 filled cards: live +0.66R vs market -0.25 to -0.33R. The tight stop (S2) does not exist for a market entry in
the live engine (it is the FVG / block edge of a limit), so it was not tested. **No stop passes.**

**Verdict: nothing goes live.** Live rules unchanged. Display change only: Ore's model's waiting card lists every
untouched H4 zone (all stay in play until tapped; the nearest is drawn).
