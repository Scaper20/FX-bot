"""The strategies the scanner runs. Each card carries card["strategy"] = one of these ids.
Results quoted here come from the reports in backtest/reports (after Ore's spreads)."""
from __future__ import annotations

STRATEGIES = {
    "crt": {
        "name": "CRT",
        "long": "Candle Range Theory",
        "rules_word": "your CRT rules",
        "short": "D1/H4 range candle swept, C2 closes back inside C1's body, lower-timeframe trigger",
        "evidence": ("With the current rules (engine v2.13) the live scanner replayed on 8 pairs, Jun 2022 - Nov 2026: "
                     "408 trades, +0.46R a trade, 30% reached the target vs 14% by chance, positive every year "
                     "(specs v61/v62); without the 5 biggest winners +0.23R. Caveat: the weekly, monthly, spread and FVG "
                     "rules were chosen on this same history, and the old rules had no edge (specs v1–v12, 1,285 "
                     "replay trades +0.05R). The forward record is the real test."),
        "report": "backtest/reports/body_close_v12.md",
        "alert": "new",
        "practice": True,
    },
    "smc_ob": {
        "name": "Order block",
        "long": "H1 order block · D1+H4 trend",
        "rules_word": "the order-block rules",
        "short": "D1 and H4 trends agree, H4 not ranging, H1 market structure shift, Ore's 2/3-candle order block at the top/bottom, 3R",
        "evidence": ("Spec v22: 28 trades in 5 years on GBP/USD + gold, −0.59R a trade; −0.31R on EUR/USD + silver; "
                     "live-scanner replay 2025-26 on 8 pairs −0.40R over 39 (spec v43; the Smart Risk block did worse "
                     "there, −0.54R). Skips ranging H4 markets since 30 Nov 2026 (spec v46: loses less, −0.52 / −0.13 / −0.31R). "
                     "No edge found; live by Ore's decision."),
        "report": "backtest/reports/smc_v22.md",
        "alert": "smc",
        "practice": False,
        "paused": ("Paused 30 Nov 2026 (spec v60): about break-even or worse in every test (backtest 2021-26 -0.05R over "
                   "120 trades; live-scanner replay 2022-26 -0.07R over 92) and none of ~20 changes fixed it. Setups are "
                   "still shown for information, never recommended."),
    },
    "irl_erl": {
        "name": "IRL/ERL",
        "long": "IRL → ERL · H1 order block",
        "rules_word": "the IRL/ERL rules",
        "short": "H4 draw on liquidity (IRL → ERL) agrees with the D1 trend, H1 MSS, Ore's 2/3-candle order block, 3R",
        "evidence": ("Live scanner replayed on 8 pairs, Jun 2022 - Nov 2026: 108 trades, +0.45R a trade, 38% reached "
                     "3R vs 25% by chance, positive every year (specs v61/v62). Backtest spec v23: +0.46R on GBP/USD + "
                     "gold (24 trades), +0.10R on EUR/USD + silver (32). Few trades a year; walk-forward failed."),
        "report": "backtest/reports/irl_erl_v23.md",
        "alert": "irl_erl",
        "practice": False,
    },
    "toni": {
        "name": "Toni Iyke",
        "long": "Toni Iyke · structure → inducement → POI",
        "rules_word": "Toni's rules",
        "short": "D1 trend, H1 MSS or multiple BOS, inducement, closest untouched breaker/order block, target the swing point",
        "evidence": ("Spec v22 (real market structure): H1 multiple BOS with the D1 trend +0.03R over 155 trades "
                     "(4 of 5 years) on GBP/USD + gold but −0.15R on EUR/USD + silver; MSS setups −0.15R. "
                     "No edge found; live by Ore's decision."),
        "report": "backtest/reports/smc_v22.md",
        "alert": "toni",
        "practice": False,
        "paused": ("Paused 30 Nov 2026 (spec v60): negative in every test and all 22 variations (backtest 2021-26 -0.07R "
                   "over 1,399 trades; live-scanner replay 2022-26 -0.10R over 1,048, -101R), losing in both halves on "
                   "gold and EUR/USD. Setups are still shown for information, never recommended."),
    },
    "lingard": {
        "name": "Lingard",
        "long": "Lingard · first-pullback liquidity → order block",
        "rules_word": "Lingard's rules",
        "short": "D1 trend, D1 not ranging, H4 first BOS after an MSS, Ore's order block beyond the first pullback, London/NY, 5R",
        "evidence": ("Live scanner replayed on 8 pairs, Jun 2022 - Nov 2026: 56 trades, +0.42R a trade, 27% reached "
                     "5R vs 17% by chance (borderline, z +2.0); without the 5 biggest winners about zero (specs "
                     "v61/v62). Backtest spec v22: −0.39R on GBP/USD + gold (17), +0.38R on EUR/USD + silver (33). "
                     "Skips ranging D1 markets (spec v46). Too few trades to judge."),
        "report": "backtest/reports/smc_v22.md",
        "alert": "lingard",
        "practice": False,
    },
    "ore_poi": {
        "name": "Ore's model",
        "long": "Ore's model · H4 POI → M15 liquidity sweep",
        "rules_word": "Ore's model rules",
        "short": ("D1 trend, D1 not ranging, first tap of a fresh H4 order block or FVG (breakers ignored), M15 MSS → BOS → "
                  "liquidity taken, M15 breaker else order block, 3R"),
        "evidence": ("Live scanner replayed on 8 pairs, Jun 2022 - Nov 2026: 75 trades, +0.28R a trade, 32% reached "
                     "3R vs 25% by chance (z +1.4: not yet distinguishable from luck), positive 4 of 5 years (specs "
                     "v61/v62). Backtest spec v26: +0.32R over 34 trades on GBP/USD + gold, +0.50R over 30 on EUR/USD + "
                     "silver; the rules were picked after seeing spec v25. Skips ranging D1 markets (spec v46, Ore's decision)."),
        "report": "backtest/reports/ore_htf_poi_v25.md",
        "alert": "ore_poi",
        "practice": False,
    },
    "reversal": {
        "name": "Reversal",
        "long": "Reversal · H4 range swept → H1 close through the swing",
        "rules_word": "the reversal rules",
        "short": ("Against the D1 trend: H4 range low/high (held 3+ H4 candles) swept, an H1 candle body closes through "
                  "the last small swing, M15 order block else FVG at the low/high, target the far side of the H4 range"),
        "evidence": ("Spec v75 (backtest 2022-26, 24 markets): the full rule 361 trades +0.11R, fails (without the 5 "
                     "biggest winners -0.04R). Against the D1 trend 199 trades +0.37R (t 1.90) - a lead found after "
                     "seeing the results, not a proven edge; with the D1 trend -0.22R. Its fair tests one timeframe up "
                     "failed: D1/H4/H1 against the daily trend -0.09R over 58 (v75b, 5-day hold) and -0.26R (v75c, "
                     "28-day hold). The forward record here is the test."),
        "report": "backtest/reports/reversal_v75.md",
        "alert": "reversal",
        "practice": False,
        "watch_only": ("Watch only (Ore's choice, 2 Dec 2026): it failed every fair test (specs v75, v75b, v75c). Shown "
                       "to build a real forward record; never recommended and never emailed."),
    },
}
DEFAULT = "crt"


def strategy_of(card: dict) -> str:
    """Older cards have no 'strategy' field: CRT, unless they carry the order-block model id."""
    if card.get("strategy") in STRATEGIES:
        return card["strategy"]
    return "smc_ob" if card.get("model") == "smc_h1_ob" else DEFAULT


def name(card: dict) -> str:
    s = STRATEGIES[strategy_of(card)]
    return s["long"] if strategy_of(card) != "crt" else f"{card.get('range_tf', '')} CRT".strip()
