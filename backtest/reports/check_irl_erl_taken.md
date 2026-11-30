# Check: IRL/ERL trades taken after their ERL was already taken?

Trades: current IRL/ERL rules (spec v51 backtest, 9 markets, Nov 2021 - Nov 2026). ERL = the dealing-range extreme the bias points to when the bias was set. Cells: trades · avg R · total R.

| Case | Trades |
|---|---|
| All IRL/ERL trades | 137 · +0.37 · +50.3R |
| (1) ERL taken on a closed H4 candle before the decision | 1 · -1.00 · -1.0R |
| (2) ERL taken inside the H4 candle still forming at the decision | 13 · +0.21 · +2.8R |
| (3) ERL taken after the decision, before the order filled | 13 · +0.48 · +6.3R |
| Any of these | 15 · +0.55 · +8.3R |
| None of these | 122 · +0.34 · +42.0R |

Notes:
- Case (1) is one EUR/USD trade (2 Feb 2024) where the dealing-range high was redrawn 2 pips higher (1.08854 -> 1.08874)
  after the bias was set; price reached 1.08869, beyond the old high but not the current one. Against the current ERL
  the rule held on every trade: **0 trades were taken after a closed H4 candle took the ERL.**
- Cases (2) and (3) are allowed by the live rule: the bias is read from closed H4 candles only, and a pending limit
  order (valid 12 H1 candles) is not cancelled if the ERL is taken while it waits. 15 of 137 trades (11%); they made
  +0.55R a trade vs +0.34R for the rest, so cancelling them would have removed winners on this history (small sample).
