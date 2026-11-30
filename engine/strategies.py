"""The strategies the scanner runs. Each card carries card["strategy"] = one of these ids.
Results quoted here come from the reports in backtest/reports (after Ore's spreads)."""
from __future__ import annotations

STRATEGIES = {
    "crt": {
        "name": "CRT",
        "long": "Candle Range Theory",
        "rules_word": "your CRT rules",
        "short": "D1/H4 range candle swept, C2 closes back inside C1's body, lower-timeframe trigger",
        "evidence": ("No edge found: targets reached at the chance rate in every test, about zero before costs "
                     "and negative after the spread (specs v1–v12). Order-block entries use the Smart Risk block "
                     "with checks since 29 Nov 2026 (spec v38: less negative, still negative)."),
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
        "evidence": ("Spec v23: +0.46R a trade on GBP/USD + gold (24 trades in 5 years) and +0.10R on EUR/USD + "
                     "silver (32 trades); market entries with the same bias +0.20R over 177 trades. Promising but "
                     "few trades and not proven (walk-forward failed). Live by Ore's decision."),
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
        "evidence": ("Spec v22: H4 with the D1 trend 17 trades in 5 years on GBP/USD + gold, −0.39R; +0.38R over 33 "
                     "on EUR/USD + silver; live-scanner replay 2025-26 on 8 pairs +0.13R over 34 (spec v43). Too few "
                     "trades to judge; not proven. Skips ranging D1 markets since 30 Nov 2026 (spec v46: −0.31 / +0.49 / "
                     "+0.32R). Live by Ore's decision."),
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
        "evidence": ("Spec v26 (the exact live rules, entry chosen when the order is placed): +0.32R a trade over 34 "
                     "trades in 5 years on GBP/USD + gold (gold +0.56R over 19, GBP/USD +0.02R over 15) and +0.50R "
                     "over 30 on EUR/USD + silver. The best result so far, but few trades and the rules were picked "
                     "after seeing the spec v25 results; not proven. Skips ranging D1 markets since 30 Nov 2026 by Ore's "
                     "decision (spec v46: +0.66 / +0.60 / +0.26R at 20 days, but not robust at 15). Live by Ore's decision."),
        "report": "backtest/reports/ore_htf_poi_v25.md",
        "alert": "ore_poi",
        "practice": False,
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
