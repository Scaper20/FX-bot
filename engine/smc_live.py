"""Live SMC strategies (spec v22, 27 Nov 2026): order block, IRL/ERL, Toni Iyke, Lingard; Ore's model (spec v26).

The rules live in engine/smc_models.py and run on engine/smc_structure.external_structure, the same code as the
backtest (backtest/smc_v22.py). The old tiny-swing order-block detection (v16) is retired.
"""
from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from . import config as K
from .calendar import next_closes
from .sessions import friday_late, in_killzone, session_flags
from .setups import Market
from .smc_models import LOOK, lingard_setups, orderblock_setups, ore_poi_setups, toni_setups
from .smc_poi import first_touch, htf_zones
from .htf_bias import market_now, sentiment, sentiment_checks, sentiment_text
from .smc_ranging import strategy_ranging
from .smc_structure import external_structure, irl_erl_bias, style_for
from .strategies import STRATEGIES

STATS_FILE = Path(__file__).resolve().parent / "data" / "smc_v22_stats.json"
MODELS = {
    "smc_ob": {"tf": "H1", "mode": "close", "bias": ("D1", "H4"), "target": "3R", "recent": 6, "hold": 5},
    "toni": {"tf": "H1", "mode": "close", "bias": ("D1",), "target": "liq", "recent": 6, "hold": 5},
    "irl_erl": {"tf": "H1", "mode": "close", "bias": ("H4 IRL/ERL", "D1"), "target": "3R", "recent": 6, "hold": 5},
    "lingard": {"tf": "H4", "mode": "wick", "bias": ("D1",), "target": "5R", "recent": 2, "hold": 10,
                "session": True},
    "ore_poi": {"tf": "M15", "mode": "wick", "bias": ("D1",), "target": "3R", "recent": 4, "hold": 5},
}
RANGE_NOTE = {"ore": "equal highs or lows holding with no break of structure (your rule)",
              "fit": "flat highs and little drift"}
POI_TYPES = ("OB", "FVG")     # Ore: HTF breakers (failed order blocks) are ignored
POI_WORD = {"OB": "order block", "FVG": "fair value gap"}
MODEL = "smc_ob"            # kept for older imports
WORD = {1: "bullish", -1: "bearish", 0: "no clear trend"}
# Spec v83 rule C (Ore, 9 Dec 2026: "since we haven't confirmed a MSS on the daily we know it's just a pullback"):
# PULLBACK_POI=1 (env, default off) -> while the D1 trend is with the trade and the H4 trend against it, a setup counts
# only if its entry zone overlaps a fresh H4 order block / FVG of the trade's direction.
PULLBACK_POI = os.environ.get("PULLBACK_POI") == "1"
PULLBACK_KEYS = ("smc_ob", "toni", "irl_erl", "lingard", "ore_poi")


def pullback_poi(mkt: Market, d: int, t_ns: int, zlo: float, zhi: float, zones: pd.DataFrame | None = None):
    """None = not an H4 pullback against the D1 (rule C does not apply); else the H4 zone row the entry zone
    overlaps (dict), or False when there is none. Zones: created by t_ns, pointing d, OB or FVG, overlapping
    [zlo, zhi], and no H4 candle closed through them between their creation and t_ns."""
    if trend(mkt, "D1", t_ns) != d or trend(mkt, "H4", t_ns) != -d:
        return None
    H4 = mkt.frames["H4"]
    if zones is None:
        zones = htf_zones(H4, "H4") if len(H4) >= 25 else pd.DataFrame(columns=["created", "lo", "hi", "dir", "type"])
    z = zones[(zones["dir"] == d) & zones["type"].isin(POI_TYPES) & (zones["created"] <= t_ns)
              & (zones["lo"] <= zhi) & (zones["hi"] >= zlo)]
    if z.empty:
        return False
    cl = pd.DatetimeIndex(H4["close_time_utc"]).as_unit("ns").asi8
    hc = H4["close"].to_numpy(float)
    for _, r in z.iloc[::-1].iterrows():                   # newest first
        m = (cl > r["created"]) & (cl <= t_ns)
        broken = (hc[m] > r["hi"]).any() if d == -1 else (hc[m] < r["lo"]).any()
        if not broken:
            return {"type": r["type"], "lo": float(r["lo"]), "hi": float(r["hi"]), "created": int(r["created"])}
    return False


@lru_cache(maxsize=1)
def _stats() -> dict:
    return json.loads(STATS_FILE.read_text()) if STATS_FILE.exists() else {}


def _ts(t) -> str:
    return pd.Timestamp(t).isoformat() if not isinstance(t, (int, np.integer)) else pd.Timestamp(int(t), tz="UTC").isoformat()


def _ohlc(F):
    return tuple(F[k].to_numpy(float) for k in ("open", "high", "low", "close"))


def _atr(h, l, c, n=14):
    tr = np.maximum(h - l, np.abs(h - np.r_[c[0], c[:-1]]))
    tr = np.maximum(tr, np.abs(l - np.r_[c[0], c[:-1]]))
    return pd.Series(tr).rolling(n, min_periods=n).mean().to_numpy()


def trend(mkt: Market, tf: str, t_ns: int) -> int:
    """External trend (+1/-1/0) on timeframe tf known at t_ns (close breaks)."""
    F = mkt.frames[tf]
    if len(F) < 25:
        return 0
    ev = external_structure(*_ohlc(F), "close")
    cl = pd.DatetimeIndex(F["close_time_utc"]).as_unit("ns").asi8
    out = 0
    for e in ev:
        if cl[e["j"]] > t_ns:
            break
        out = e["dir"]
    return out


IE_TEXT = {"erl_high": "took the range high (buy-side ERL), next draw: IRL below",
           "erl_low": "took the range low (sell-side ERL), next draw: IRL above",
           "irl_bull": "traded into a bullish FVG (IRL), next draw: ERL high",
           "irl_bear": "traded into a bearish FVG (IRL), next draw: ERL low", "": "no liquidity event yet"}


def irl_erl(mkt: Market, tf: str, t_ns: int) -> dict:
    """IRL/ERL state on tf known at t_ns (spec v23): bias +1/-1/0 and the last liquidity event."""
    F = mkt.frames[tf]
    if len(F) < 25:
        return {"bias": 0, "event": "", "text": IE_TEXT[""]}
    b, last = irl_erl_bias(*_ohlc(F))
    cl = pd.DatetimeIndex(F["close_time_utc"]).as_unit("ns").asi8
    i = int(np.searchsorted(cl, t_ns, side="right")) - 1
    if i < 0:
        return {"bias": 0, "event": "", "text": IE_TEXT[""]}
    return {"bias": int(b[i]), "event": str(last[i]), "text": IE_TEXT[str(last[i])]}


def _ie_summary(mkt: Market, t_ns: int, d: int | None = None) -> dict:
    out = {}
    for tf in ("H4", "D1"):
        st = irl_erl(mkt, tf, t_ns)
        st["word"] = WORD[st["bias"]]
        st["trend"] = WORD[trend(mkt, tf, t_ns)]       # the structure trend, shown apart from the draw (Ore, 9 Dec 2026)
        if d is not None:
            st["agrees"] = st["bias"] == d
        out[tf] = st
    return out


def bias_value(mkt: Market, spec: str, t_ns: int) -> int:
    """A bias source: 'D1' / 'H4' = external trend on that timeframe; 'H4 IRL/ERL' = the IRL/ERL draw (spec v23)."""
    if spec.endswith(" IRL/ERL"):
        return irl_erl(mkt, spec.split()[0], t_ns)["bias"]
    return trend(mkt, spec, t_ns)


def _bias_label(spec: str, v: int) -> str:
    return f"{spec} {WORD[v]}" if spec.endswith("IRL/ERL") else f"{spec} trend {WORD[v]}"


def htf_poi(mkt: Market) -> pd.DataFrame:
    """Fresh H4 zones for Ore's model with the time of their first H1 touch (spec v26)."""
    H4 = mkt.frames["H4"]
    if len(H4) < 25:
        return pd.DataFrame(columns=["created", "lo", "hi", "dir", "type", "htf", "touch"])
    Z = htf_zones(H4, "H4")
    Z["touch"] = first_touch(Z, mkt.frames["H1"])
    return Z


def _setups(key: str, o, h, l, c, mkt: Market | None = None, t_open=None):
    m = MODELS[key]
    ev = external_structure(o, h, l, c, m["mode"])
    if key == "ore_poi":
        return ore_poi_setups(o, h, l, c, ev, htf_poi(mkt), t_open, 900, types=POI_TYPES), ev
    if key in ("smc_ob", "irl_erl"):
        out = orderblock_setups(o, h, l, c, ev, key=key)
        for x in out:
            x["model"] = key
        return out, ev
    if key == "toni":
        return toni_setups(o, h, l, c, ev), ev
    return lingard_setups(o, h, l, c, ev, _atr(h, l, c)), ev


def scan_smc_pair(mkt: Market, pair: str, spread: float, only: tuple | None = None) -> list[dict]:
    from .live import ENGINE_VERSION, _candles, all_tf_candles   # live imports this module

    out, pools = [], False                     # DOL pools: built once, only when a Lingard card appears
    h4z = None                                 # spec v83 H4 zones, built once when needed
    for key, m in MODELS.items():
        if only and key not in only:
            continue
        F = mkt.frames[m["tf"]]
        if len(F) < 60:
            continue
        o, h, l, c = _ohlc(F)
        n = len(c)
        to = F.index.as_unit("ns").asi8
        tc = pd.DatetimeIndex(F["close_time_utc"]).as_unit("ns").asi8
        setups, _ = _setups(key, o, h, l, c, mkt, to)
        paused = STRATEGIES[key].get("paused")             # spec v60: shown for information, never recommended
        for s in setups:
            j, d = s["decision"], s["dir"]
            if j < n - m["recent"]:
                continue
            t_dec = int(tc[j])
            biases = {tf: bias_value(mkt, tf, t_dec) for tf in m["bias"]}
            if any(v != d for v in biases.values()):
                continue
            pb = None
            if PULLBACK_POI and key in PULLBACK_KEYS:
                if h4z is None:
                    h4z = htf_zones(mkt.frames["H4"], "H4") if len(mkt.frames["H4"]) >= 25 else \
                        pd.DataFrame(columns=["created", "lo", "hi", "dir", "type"])
                pb = pullback_poi(mkt, d, t_dec, float(s["zone"][2]), float(s["zone"][3]), h4z)
                if pb is False:
                    continue
            rng = strategy_ranging(mkt, key, t_dec)             # spec v46: no setups in a ranging market
            if rng and rng["ranging"]:
                continue
            htf = sentiment(mkt.frames["D1"], t_dec)            # spec v53: weekly / monthly, information only
            dec = pd.Timestamp(t_dec, tz="UTC")
            session = session_flags(dec)
            if m.get("session") and not session:
                continue
            e, stop = float(s["entry"]), float(s["far"] + (-2 if d == 1 else 2) * spread)
            risk = abs(e - stop)
            if m["target"] == "liq":
                if s["liq"] is None or (d == 1 and s["liq"] <= e) or (d == -1 and s["liq"] >= e):
                    continue
                tgt = float(s["liq"])
            else:
                tgt = e + d * float(m["target"][0]) * risk
            rr = (abs(tgt - e) - spread) / (risk + spread)
            last = j + s["valid"]
            t_end = int(tc[last]) if last < n else next_closes(m["tf"], int(tc[-1]), last - (n - 1))[-1]
            side = "long" if d == 1 else "short"
            st_key = f"toni_{s['struct']}" if key == "toni" else key
            stats = (_stats().get(st_key) or {}).get(pair)
            trig = s["line"][3]
            mg = {"3R": "T3R", "5R": "T5R", "liq": "TLIQ"}[m["target"]]
            oid = f"{m['tf']}-{key}-Z-SZ-{mg}"
            option = {
                "id": oid, "entry_tf": m["tf"], "trigger": "SMC", "entry_type": "Z", "stop_type": "SZ", "mgmt": mg,
                "entry": e, "stop": stop, "target": tgt, "t1": None, "market": False, "rr": round(float(rr), 2),
                "risk": float(risk), "cost_share": round(float(spread / risk), 3),
                "chance": round(float(risk / (risk + abs(tgt - e))), 3),
                "p_target": round(float(risk / (risk + abs(tgt - e))), 3),
                "breakeven": round(float((risk + spread) / (risk + abs(tgt - e))), 3),
                "chance_avg_R": round(-float(spread / risk), 3), "decision_time": dec.isoformat(),
                "session": session, "killzone": in_killzone(dec) or "", "friday_late": bool(friday_late(dec)),
                "recommended": not paused,
                "rules": {"session_ok": True, "direction_ok": True, "backed": False, "strategy_ok": not paused},
                "rules_failed": ["strategy paused"] if paused else [],
                "stats": stats,
                # the tracker works on buys in mirrored (negated) prices, like the CRT orders (fixed 27 Nov 2026:
                # long SMC orders were stored unmirrored and could never fill)
                "order": {"t_dec": t_dec, "t_end": {"1": t_end, "2": t_end}, "entry": -d * e, "stop": -d * stop,
                          "market": False, "targets": {"T1": -d * (e + d * 1000 * risk), "T2": -d * tgt},
                          "hold_tf": "D1", "hold_n": m["hold"]},
            }
            zf, zl, zlo, zhi = s["zone"]
            lf, lt, lpx, llab = s["line"]
            if key in ("smc_ob", "irl_erl"):
                p = s["origin"]
                origin = {"time": _ts(to[p]), "price": float(h[p] if d == -1 else l[p]),
                          "label": "Top of the move" if d == -1 else "Bottom of the move"}
                zone_label = f"Order block ({s['variant']})"
            elif key == "ore_poi":
                p = s["top"]
                origin = {"time": _ts(to[p]), "price": float(h[p] if d == -1 else l[p]),
                          "label": "Top of the move (in the H4 zone)" if d == -1 else "Bottom of the move (in the H4 zone)"}
                zone_label = "Breaker block (M15)" if s["variant"] == "BB" else "Order block (M15)"
            elif key == "toni":
                origin = {"time": _ts(to[j]), "price": float(s["inducement"]), "label": "Inducement"}
                zone_label = s["variant"].split(" · ")[1].capitalize()
            else:
                origin = {"time": _ts(to[s["pullback"]]), "price": float(s["liquidity"]),
                          "label": "Liquidity (first pullback)"}
                zone_label = "Smart Risk order block (POI)" if style_for("lingard") in ("sr", "srq") else "Order block (POI)"
            bias_txt = " and ".join(_bias_label(tf, d) for tf in m["bias"])
            card = {
                "id": f"{pair}-{key.upper()}-{dec.strftime('%Y%m%d%H%M')}-{side}", "strategy": key, "model": key,
                "model_label": STRATEGIES[key]["long"], "model_note": STRATEGIES[key]["evidence"],
                "pair": pair, "range_tf": m["tf"], "k": 0, "direction": side,
                "range_open": _ts(to[zf]), "range_close": dec.isoformat(),
                "range_high": None, "range_low": None, "range_mid": None, "sweep_extreme": None,
                "sweep_open": None, "sweep_close": None, "window_end": _ts(t_end),
                "smc": {"bias": bias_txt, "tf": m["tf"], "variant": s["variant"],
                        "zone": {"start": _ts(to[zf]), "end": _ts(to[zl]), "low": float(zlo), "high": float(zhi),
                                 "label": zone_label},
                        "line": {"start": _ts(to[lf]), "end": _ts(to[lt]), "price": float(lpx), "label": llab},
                        "origin": origin, "irl_erl": _ie_summary(mkt, t_dec, d), **_poi_info(s)},
                "entry_status": {m["tf"]: "ok"}, "options": [option], "features": {}, "engine": ENGINE_VERSION,
                "htf": sentiment_text(htf),
                "state": "ready", "recommended": not paused, "best": oid, "decision_time": dec.isoformat(),
                "checks": [{"group": "Bias", "label": _bias_label(tf, d), "ok": True, "note": ""} for tf in m["bias"]]
                + ([{"group": "Bias", "label": f"{rng['tf']} not ranging", "ok": True,
                     "note": f"ranging = {RANGE_NOTE[rng['kind']]}" if rng["ranging"] is not None
                     else "not enough history to check"}] if rng else [])
                + _poi_checks(s, m)
                + ([{"group": "Bias", "label": "H4 pullback against the D1: entry at an H4 zone (spec v83)", "ok": True,
                     "note": f"H4 {POI_WORD[pb['type']]} {pb['lo']:.5g}-{pb['hi']:.5g}"}] if pb else [])
                + [{"group": "Structure", "label": f"{m['tf']} {trig}", "ok": True, "note": s["variant"]},
                   {"group": "Entry", "label": f"{zone_label} at the zone edge", "ok": True, "note": ""},
                   {"group": "Info", "label": "London / New York session",
                    "ok": session != "", "note": session or "outside both sessions"}]
                + [{"group": "Info", "label": f"IRL/ERL {tf} points the same way (not a rule yet, spec v23)",
                    "ok": v["agrees"], "note": v["text"]} for tf, v in _ie_summary(mkt, t_dec, d).items()]
                + sentiment_checks(htf, d)
                + ([{"group": "Ore", "label": "Strategy active (not paused)", "ok": False, "note": paused}] if paused else []),
                "chart": {"range": _candles(F.iloc[max(0, zf - 40):], None, 160),
                          "entry": _candles(F.iloc[max(0, zf - 40):], None, 160),
                          "entry_tf": m["tf"], "tfs": all_tf_candles(mkt)},
            }
            if key == "lingard":                         # spec v76 (Ore 3 Dec 2026): DOL target shown, not used
                pools = _dol_pools(mkt, spread) if pools is False else pools
                info = _dol_target(pools, t_dec, e, risk, d, spread)
                card["smc"]["dol_target"] = info
                card["checks"].append({"group": "Info", "label": "Nearest draw on liquidity at least 1:3 (not used yet)",
                                       "ok": info is not None, "note": info["text"] if info else "none found"})
            out.append(card)
    return out


def _dol_pools(mkt, spread):
    from .dol import build, composite
    F = mkt.frames
    try:
        return build({k: F[k] for k in ("M15", "H1", "H4", "D1")}, composite(F["M5"], F["H1"]),
                     composite(F["M5"], F["H1"], F["D1"]), spread)
    except Exception as e:                                   # noqa: BLE001  information only: never break a scan
        print(f"dol pools: {e}")
        return None


DOL_KIND = {"FVG": "unfilled FVG", "EQ": "equal highs/lows", "PD": "previous day", "PW": "previous week",
            "Asia": "Asia session", "London": "London session", "NY": "New York session", "Data": "news candle",
            "NWOG": "new week opening gap", "NDOG": "new day opening gap"}


def _dol_target(pools, t, e, risk, d, spread):
    """Nearest DOL at least 3R from the entry, known at the decision (spec v76 Part B: Lingard's only pass)."""
    p = pools.nearest(t, e, d, 3.0 * risk) if pools is not None else None
    if p is None:
        return None
    rr = (abs(p["level"] - e) - spread) / (risk + spread)
    name = f"{p['tf'] + ' ' if p['tf'] else ''}{DOL_KIND.get(p['kind'], p['kind'])}"
    return {"level": p["level"], "kind": p["kind"], "tf": p["tf"], "rr": round(float(rr), 2),
            "text": f"{name} at {p['level']:.5g} (1:{rr:.1f} after spread); spec v76: on 56 replay trades this "
                    "target averaged +0.58R vs +0.41R for Lingard's own, a small, uncertain gain (t 0.9)"}


def _poi_info(s: dict) -> dict:
    z = s.get("htf_poi")
    if not z:
        return {}
    return {"htf_poi": {"type": z["type"], "htf": z["htf"], "low": z["lo"], "high": z["hi"],
                        "start": _ts(z["created"]), "touch": _ts(z["touch"]),
                        "label": f"{z['htf']} {POI_WORD[z['type']]} (HTF POI)"}}


def _poi_checks(s: dict, m: dict) -> list[dict]:
    z = s.get("htf_poi")
    if not z:
        return []
    return [{"group": "HTF POI", "label": f"Fresh {z['htf']} {POI_WORD[z['type']]} tapped for the first time",
             "ok": True, "note": f"first touch {pd.Timestamp(z['touch'], tz='UTC'):%a %d %b %H:%M} GMT+0; "
                                 "H4 breakers are ignored"},
            {"group": "Structure", "label": f"Pattern done within 30 {m['tf']} candles of the top", "ok": True,
             "note": f"{s['decision'] - s['top']} candles"},
            {"group": "Entry", "label": "Entry sits beyond the liquidity (the BOS pullback)", "ok": True,
             "note": "price must take it to fill the order"}]


# ------------------------------------------------------------------ tracking status ("what it's waiting for")

PLAN = {     # one line per step, then the final card (shown as chat messages on Find a setup)
    "smc_ob": ["Bias: the D1 and H4 trends agree, and H4 is not ranging", "H1 market structure shift (MSS) with the bias",
               "Limit order at your order block at the top/bottom of the move (setup card)"],
    "irl_erl": ["Bias: the H4 IRL/ERL draw agrees with the D1 trend", "H1 market structure shift (MSS) with the bias",
                "Limit order at your order block at the top/bottom of the move (setup card)"],
    "toni": ["Bias: the D1 trend", "H1 MSS or multiple BOS, then the inducement",
             "Limit order at the closest untouched breaker / order block (setup card)"],
    "lingard": ["Bias: the D1 trend, and D1 is not ranging", "H4 first BOS after an MSS (first-pullback liquidity)",
                "Limit order at the order block beyond the liquidity (setup card)"],
    "ore_poi": ["Bias: the D1 trend, and D1 is not ranging", "Price taps a fresh H4 order block or FVG for the first time and it holds (breakers ignored)",
                "M15 MSS → BOS → liquidity (the BOS pullback) taken",
                "Limit order at the M15 breaker (closed through by a candle body), else order block (setup card)"],
}
ZONE, LINE, MARK = "#D99A1E", "#2F5D9E", "#0F1B2D"


def _story(key: str, w: dict) -> list[dict]:
    """Chat-style steps: done ones, the current one (with the live description), the ones still to come."""
    out = []
    for i, txt in enumerate(PLAN[key], 1):
        if i < w["step"]:
            out.append({"state": "done", "text": w["bias"] + " ✓" if i == 1 else txt + " ✓"})
        elif i == w["step"]:
            out.append({"state": "now", "title": txt, "text": w.get("text", "")})
        else:
            out.append({"state": "next", "text": txt})
    return out


def _finish(key: str, w: dict, draw: dict | None = None) -> dict:
    w["draw"] = draw or {"levels": [], "marks": []}
    w["story"] = _story(key, w)
    return w


def _leg_extreme(h, l, j, d):
    return (j + int(np.argmax(h[j:]))) if d == 1 else (j + int(np.argmin(l[j:])))


def watch_smc_pair(mkt: Market, pair: str) -> list[dict]:
    """One heads-up per strategy and pair: which step it is on. Never logged as a setup."""
    out = []
    M5 = mkt.frames["M5"]
    if M5.empty:
        return out
    price = float(M5["close"].iloc[-1])
    htf = sentiment_text(sentiment(mkt.frames["D1"], market_now(mkt)))    # spec v53, information only
    for key, m in MODELS.items():
        F = mkt.frames[m["tf"]]
        if len(F) < 60:
            continue
        o, h, l, c = _ohlc(F)
        n = len(c)
        tc = pd.DatetimeIndex(F["close_time_utc"]).as_unit("ns").asi8
        now = int(tc[-1])
        forming = M5[M5.index.as_unit("ns").asi8 >= now]
        biases = {tf: bias_value(mkt, tf, now) for tf in m["bias"]}
        bias_txt = " · ".join(_bias_label(tf, v) for tf, v in biases.items())
        ie = _ie_summary(mkt, now)
        to = F.index.as_unit("ns").asi8
        w = {"pair": pair, "strategy": key, "tf": m["tf"], "price": price, "bias": bias_txt, "direction": None, "step": 1,
             "irl_erl": " · ".join(f"{tf} {v['text']}" for tf, v in ie.items()) if key in ("smc_ob", "irl_erl") else "",
             "steps": len(PLAN[key]), "title": "Bias", "htf": htf, "level": None, "beyond_now": False, "distance": None,
             "closes_at": _ts(next_closes(m["tf"], now, 1)[0])}
        vals = set(biases.values())
        if len(vals) != 1 or 0 in vals:
            w["text"] = (f"{' and '.join(m['bias'])} don't agree, so there is no trade direction." if len(m["bias"]) > 1
                         else "No clear D1 trend, so there is no trade direction.")
            out.append(_finish(key, w))
            continue
        d = vals.pop()
        w["direction"] = "long" if d == 1 else "short"
        rng = strategy_ranging(mkt, key, now)                  # spec v46: wait while the market is ranging
        if rng and rng["ranging"]:
            w["direction"] = None                              # step 1 until the range ends: no trade direction yet
            w["text"] = (f"{rng['tf']} is ranging ({RANGE_NOTE[rng['kind']].split(' (')[0]}), so this strategy waits "
                         "for the market to start moving.")
            out.append(_finish(key, w))
            continue
        if key == "ore_poi":
            w, draw = _watch_ore(mkt, pair, w, d, price, F, now)
            out.append(_finish(key, w, draw))
            continue
        ev = external_structure(o, h, l, c, m["mode"])
        last = ev[-1] if ev else None
        up, word = d == 1, ("above" if d == 1 else "below")
        brk = "close" if m["mode"] == "close" else "trade"
        draw = {"levels": [], "marks": []}
        if last is not None:
            draw["marks"].append({"time": _ts(to[last["j"]]), "text": "B"})
        if last is None:
            w["text"] = f"Not enough {m['tf']} structure yet."
        elif last["dir"] != d:
            p = last["protected"]
            lvl = float(h[p] if up else l[p])
            draw["levels"].append({"price": lvl, "title": f"Must {brk} {word} (MSS)", "color": LINE, "from": _ts(to[p])})
            draw["marks"].append({"time": _ts(to[p]), "text": "S"})
            w.update(step=2, title=f"Waiting for the {m['tf']} MSS", level=lvl, distance=abs(price - lvl),
                     beyond_now=bool(len(forming)) and (price > lvl if up else price < lvl))
            w["text"] = (f"{m['tf']} is still moving against the bias. A {m['tf']} candle must {brk} {word} "
                         f"{K.fmt_price(pair, lvl)} (the swing that protects that move).")
        else:
            x = _leg_extreme(h, l, last["j"], d)
            lvl = float(h[x] if up else l[x])
            draw["levels"].append({"price": lvl, "title": "High of the move" if up else "Low of the move",
                                   "color": LINE, "from": _ts(to[x])})
            if key == "toni" and n - 1 - last["j"] < LOOK:
                draw["levels"].append({"price": float(c[last["j"]]), "title": "Structure candle close",
                                       "color": ZONE, "from": _ts(to[last["j"]])})
                w.update(step=2, title="Waiting for the inducement", level=float(c[last["j"]]))
                w["text"] = (f"{m['tf']} {last['kind']} in the bias direction. Next: a pullback, then a candle "
                             f"closing {word} the structure candle's close; then the closest untouched breaker or "
                             f"order block becomes the entry.")
            elif key == "lingard" and last["kind"] == "MSS":
                w.update(step=2, title="Waiting for the first BOS", level=lvl, distance=abs(price - lvl))
                w["text"] = (f"{m['tf']} trend just turned with the bias. The first break {word} the new high/low "
                             f"marks the first pullback as liquidity; the order block beyond it is the entry.")
            else:
                w.update(step=2, title=f"Waiting for a pullback on {m['tf']}", level=lvl)
                w["text"] = (f"{m['tf']} is already moving with the bias. The setup needs a pullback against it "
                             f"and then a shift back.")
        out.append(_finish(key, w, draw))
    return out


def _fmt(pair: str, v: float) -> str:
    return K.fmt_price(pair, v)


TAP_RECENT = 50          # M15 candles: 20 (tap before the top) + 30 (pattern after the top)


def _watch_ore(mkt: Market, pair: str, w: dict, d: int, price: float, F: pd.DataFrame, now: int):
    """Ore's model (spec v26): step 2 = waiting for a fresh H4 OB/FVG tap, step 3 = tapped, waiting for the M15
    pattern (MSS, BOS, liquidity taken). Breakers are ignored."""
    Z = htf_poi(mkt)
    never = np.iinfo(np.int64).max
    side = "sell" if d == -1 else "buy"
    if len(Z):
        Z = Z[(Z["dir"] == d) & Z["type"].isin(POI_TYPES)]
    open_ns = F.index.as_unit("ns").asi8
    since = int(open_ns[max(0, len(open_ns) - TAP_RECENT)])
    tapped = Z[(Z["touch"] != never) & (Z["touch"] >= since)] if len(Z) else Z
    M15 = mkt.frames.get("M15")
    if len(tapped) and M15 is not None and len(M15):
        tapped = live_tapped(tapped, d, M15.index.as_unit("ns").asi8, M15["close"].to_numpy(float), price)
    if len(tapped):
        z = tapped.iloc[0]
        lvl = float(z["hi"] if d == -1 else z["lo"])
        draw = _zone_draw(z, "Tapped H4 " + POI_WORD[z["type"]])
        draw["marks"].append({"time": _ts(int(z["touch"])), "text": "T"})
        w.update(step=3, title="H4 zone tapped: waiting for the M15 pattern", level=lvl, distance=abs(price - lvl))
        w["text"] = (f"Price tapped a fresh H4 {POI_WORD[z['type']]} ({side} zone {_fmt(pair, z['lo'])}–"
                     f"{_fmt(pair, z['hi'])}) at {pd.Timestamp(int(z['touch']), tz='UTC'):%a %H:%M} GMT+0. Next on M15: "
                     f"an MSS, then a BOS the same way; the BOS pullback is the liquidity and the entry sits beyond it. "
                     f"The pattern must finish within 30 M15 candles of the {'top' if d == -1 else 'bottom'}.")
        return w, draw
    fresh = Z[Z["touch"] == never] if len(Z) else Z
    fresh = fresh[fresh["lo"] > price] if d == -1 else fresh[fresh["hi"] < price] if len(fresh) else fresh
    if not len(fresh):
        w.update(step=2, title="Waiting for a fresh H4 zone")
        w["text"] = (f"No untouched H4 order block or fair value gap on the {side} side of price right now "
                     f"(H4 breakers are ignored). Waiting for one to form or for price to reach one.")
        return w, None
    near = fresh["lo"] if d == -1 else fresh["hi"]
    fresh = fresh.assign(_dist=(near - price).abs()).sort_values("_dist")
    z = fresh.iloc[0]
    lvl = float(z["lo"] if d == -1 else z["hi"])
    w.update(step=2, title="Waiting for price to reach a fresh H4 zone", level=lvl, distance=abs(price - lvl))
    # Ore 30 Nov 2026: every untouched zone stays in play, not only the nearest one (spec v63)
    w["zones"] = [{"type": POI_WORD[r["type"]], "lo": float(r["lo"]), "hi": float(r["hi"])} for _, r in fresh.iterrows()]
    more = fresh.iloc[1:7]
    also = ("" if not len(more) else
            f" Also watching {len(fresh) - 1} more untouched H4 zone{'s' if len(fresh) > 2 else ''}, any of which "
            f"counts if price reaches it first: " +
            "; ".join(f"{_fmt(pair, r['lo'])}–{_fmt(pair, r['hi'])} ({POI_WORD[r['type']]})" for _, r in more.iterrows()) +
            (" …" if len(fresh) > 7 else "") + ".")
    w["text"] = (f"Nearest untouched H4 {POI_WORD[z['type']]} for a {side}: {_fmt(pair, z['lo'])}–{_fmt(pair, z['hi'])}. "
                 f"Price must {'rise' if d == -1 else 'fall'} into it first (H4 breakers are ignored); then the M15 "
                 f"pattern is the entry model.{also}")
    return w, _zone_draw(z, "Fresh H4 " + POI_WORD[z["type"]])


def live_tapped(tapped: pd.DataFrame, d: int, m15_open_ns, m15_close, price: float) -> pd.DataFrame:
    """Tapped H4 zones that still hold (spec v44, Ore 30 Nov 2026: a zone price has closed through since its tap is
    dead), best first: the zone price is in, then the nearest, then the latest tapped."""
    if not len(tapped):
        return tapped
    keep = []
    for _, z in tapped.iterrows():
        after = m15_close[m15_open_ns >= int(z["touch"])]
        far = float(z["hi"] if d == -1 else z["lo"])
        keep.append(not ((after > far).any() if d == -1 else (after < far).any()))
    t = tapped[np.array(keep, bool)].copy()
    if not len(t):
        return t
    inside = (t["lo"] <= price) & (price <= t["hi"])
    gap = np.where(inside, 0.0, np.minimum((t["lo"] - price).abs(), (t["hi"] - price).abs()))
    return t.assign(_in=~inside, _gap=gap).sort_values(["_in", "_gap", "touch"], ascending=[True, True, False]) \
        .drop(columns=["_in", "_gap"])


def _zone_draw(z, label: str) -> dict:
    t = _ts(int(z["created"]))
    return {"levels": [{"price": float(z["hi"]), "title": f"{label} top", "color": ZONE, "dashed": True, "from": t},
                       {"price": float(z["lo"]), "title": f"{label} bottom", "color": ZONE, "dashed": True, "from": t}],
            "marks": [{"time": t, "text": "Z"}]}
