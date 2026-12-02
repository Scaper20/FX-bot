"""Ore's reversal model on the live scanner: WATCH ONLY (Ore's choice, 2 Dec 2026).

H4 range low (high) held for 3+ H4 candles is swept, an H1 candle BODY closes through the last small swing before the
low (high), buy (sell) the M15 zone at the low: Ore's 2/3-candle block, else the first FVG of the move. Stop beyond the
sweep, target the far side of the H4 range (at least 3R). Only trades AGAINST the D1 trend are shown: that was the lead
in spec v75 (199 backtest trades +0.37R, t 1.90), found after seeing the results. Its fair tests one timeframe up failed
(v75b -0.09R, v75c -0.26R), so every card is shown for the forward record, never recommended and never emailed.
The rule is engine/reversal.setups, the same code as the backtest (backtest/reversal_v75.py).
"""
from __future__ import annotations

import pandas as pd

from .htf_bias import sentiment, sentiment_checks, sentiment_text
from .reversal import E_VALID, TFS, setups
from .sessions import friday_late, in_killzone, session_flags
from .setups import Market
from .smc_live import WORD, _ie_summary, _ts, trend
from .strategies import STRATEGIES

KEY = "reversal"
LEVEL_TF, TURN_TF, ENTRY_TF = TFS["A"]
RECENT = 4            # decisions on the last 4 closed H1 candles (the order is valid 16 M15 candles = 4 hours)
HOLD_DAYS = 5         # as in the v75 backtest


def reversal_setups(mkt: Market, spread: float) -> list[dict]:
    """v75 version A orders (no reaction filter, range target) in both directions, real prices."""
    L, T, E = (mkt.frames[tf] for tf in (LEVEL_TF, TURN_TF, ENTRY_TF))
    if len(L) < 30 or len(T) < 60 or len(E) < 30:
        return []
    out = []
    for d in (1, -1):
        out += [x for x in setups(L, T, E, spread, d, "none") if x["target_type"] == "range"]
    return out


def scan_reversal_pair(mkt: Market, pair: str, spread: float) -> list[dict]:
    from .live import ENGINE_VERSION, _candles, all_tf_candles   # live imports this module

    T = mkt.frames[TURN_TF]
    if len(T) < 60:
        return []
    tcT = pd.DatetimeIndex(T["close_time_utc"]).as_unit("ns").asi8
    since = int(tcT[-RECENT])
    s = STRATEGIES[KEY]
    out = []
    for x in reversal_setups(mkt, spread):
        t_dec = int(x["t_order"])
        if t_dec < since:
            continue
        d = int(x["dir"])
        d1 = trend(mkt, "D1", t_dec)
        if d1 != -d:                                   # only against the D1 trend (the v75 lead)
            continue
        dec = pd.Timestamp(t_dec, tz="UTC")
        side = "long" if d == 1 else "short"
        e, stop, tgt = float(x["entry"]), float(x["stop"]), float(x["tgt"])
        risk = abs(e - stop)
        rr = (abs(tgt - e) - spread) / (risk + spread)
        session = session_flags(dec)
        htf = sentiment(mkt.frames["D1"], t_dec)
        oid = f"{ENTRY_TF}-{KEY}-Z-SW-TRANGE"
        t_end = int(x["t_win_end"])
        option = {
            "id": oid, "entry_tf": ENTRY_TF, "trigger": "Reversal", "entry_type": "Z", "stop_type": "SW", "mgmt": "TRANGE",
            "entry": e, "stop": stop, "target": tgt, "t1": None, "market": False, "rr": round(float(rr), 2),
            "risk": float(risk), "cost_share": round(float(spread / risk), 3),
            "chance": round(float(risk / (risk + abs(tgt - e))), 3),
            "p_target": round(float(risk / (risk + abs(tgt - e))), 3),
            "breakeven": round(float((risk + spread) / (risk + abs(tgt - e))), 3),
            "chance_avg_R": round(-float(spread / risk), 3), "decision_time": dec.isoformat(),
            "session": session, "killzone": in_killzone(dec) or "", "friday_late": bool(friday_late(dec)),
            "recommended": False,
            "rules": {"session_ok": True, "direction_ok": True, "backed": False, "strategy_ok": False},
            "rules_failed": ["strategy watch only"],
            "stats": None,
            # the tracker works on buys in mirrored (negated) prices, like the other strategies
            "order": {"t_dec": t_dec, "t_end": {"1": t_end, "2": t_end}, "entry": -d * e, "stop": -d * stop,
                      "market": False, "targets": {"T1": -d * (e + d * 1000 * risk), "T2": -d * tgt},
                      "hold_tf": "D1", "hold_n": HOLD_DAYS},
        }
        low_word = "low" if d == 1 else "high"
        zone_label = f"{'Order block' if x['src'] == 'OB' else 'FVG'} ({ENTRY_TF})"
        bias_txt = f"D1 trend {WORD[d1]} (this trade turns against it)"
        first = max(0, int((T.index.as_unit("ns").asi8 < x["t_sweep"]).sum()) - 40)    # 40 H1 candles before the sweep
        card = {
            "id": f"{pair}-REVERSAL-{dec.strftime('%Y%m%d%H%M')}-{side}", "strategy": KEY, "model": KEY,
            "model_label": s["long"], "model_note": s["evidence"],
            "pair": pair, "range_tf": TURN_TF, "k": 0, "direction": side,
            "range_open": _ts(x["t_sweep"]), "range_close": dec.isoformat(),
            "range_high": None, "range_low": None, "range_mid": None, "sweep_extreme": None,
            "sweep_open": None, "sweep_close": None, "window_end": _ts(t_end),
            "smc": {"bias": bias_txt, "tf": TURN_TF, "variant": x["src"],
                    "zone": {"start": _ts(x["t_zone"]), "end": _ts(x["t_zone_last"]), "low": float(x["zone_lo"]),
                             "high": float(x["zone_hi"]), "label": zone_label},
                    "line": {"start": _ts(x["t_swing"]), "end": _ts(x["t_conf"]), "price": float(x["swing"]),
                             "label": "MSS"},
                    "origin": {"time": _ts(x["t_level"]), "price": float(x["level"]),
                               "label": f"{LEVEL_TF} range {low_word} swept"},
                    "irl_erl": _ie_summary(mkt, t_dec, d)},
            "entry_status": {ENTRY_TF: "ok"}, "options": [option], "features": {}, "engine": ENGINE_VERSION,
            "htf": sentiment_text(htf),
            "state": "ready", "recommended": False, "best": oid, "decision_time": dec.isoformat(),
            "checks": [
                {"group": "Bias", "label": f"Against the D1 trend ({WORD[d1]})", "ok": True,
                 "note": "the v75 lead: only reversals of the daily direction"},
                {"group": "Liquidity", "label": f"{LEVEL_TF} range {low_word} held for 3+ {LEVEL_TF} candles, then swept",
                 "ok": True, "note": f"first trade beyond it; no {LEVEL_TF} close beyond it before the decision"},
                {"group": "Structure", "label": f"{TURN_TF} body close through the last small swing within 24 candles",
                 "ok": True, "note": "your rule (Concept Lab)"},
                {"group": "Entry", "label": f"{zone_label} at the {low_word}, limit at its edge", "ok": True,
                 "note": f"valid {E_VALID} {ENTRY_TF} candles"},
                {"group": "Target", "label": f"Far side of the {LEVEL_TF} range, at least 3R", "ok": True,
                 "note": f"1:{rr:.1f} after spread"},
                {"group": "Info", "label": "London / New York session", "ok": session != "",
                 "note": session or "outside both sessions"}]
            + sentiment_checks(htf, d)
            + [{"group": "Ore", "label": "Strategy recommended", "ok": False, "note": s["watch_only"]}],
            "chart": {"range": _candles(T.iloc[first:], None, 160), "entry": _candles(T.iloc[first:], None, 160),
                      "entry_tf": TURN_TF, "tfs": all_tf_candles(mkt)},
        }
        out.append(card)
    return out
