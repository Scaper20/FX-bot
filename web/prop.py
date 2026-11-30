"""Prop mode (Ore's request, 27 Nov 2026): run the site for a prop-firm challenge.

Plan from spec v29 (docs/spec-v29-prop-eval.md): Equity Edge 1-Step "Swift" 5K, trade only Ore's model + IRL/ERL at
1.5% risk. This module holds the account rules, lot sizes under the firm's leverage, the challenge tracker (target,
daily limit, trailing floor, the most the next trade may risk) and high-impact news windows.
"""
from __future__ import annotations

import json
import math
import urllib.request

import pandas as pd

from engine import config as K

DEFAULTS = {
    "on": False,
    "firm": "Equity Edge · 1-Step Swift",
    "size": 5000.0,
    "target_pct": 8.0,
    "daily_pct": 3.0,
    "trailing_pct": 5.0,
    "risk_pct": 1.5,
    "leverage": {"GBPUSD": 30, "XAUUSD": 10, "EURUSD": 30, "XAGUSD": 10, "USDCHF": 30, "GBPAUD": 30, "AUDJPY": 30,
                 "EURNZD": 30, "EURCAD": 30},
    "strategies": ["ore_poi", "irl_erl"],
    "news_min": 2,                       # no opening or closing within this many minutes of high-impact news
    "reset": "22:00 London",
    # risk plan switch (spec v35, 29 Nov 2026): a preset sets the account rules, risk and protection rules at once
    "risk_plan": "1s_fast", "account": "1step", "phase": "1",
    "halve": False, "taper": False, "max_open": 0, "static_max": False,
    # tracker (Ore types these in on the Prop page)
    "balance": 5000.0, "peak": 5000.0, "day_start": 5000.0, "days_traded": 0, "started": "",
}
NEWS_URL = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"   # ForexFactory weekly calendar (public)
NEWS_KEY = "news_week"
NEWS_EVERY = pd.Timedelta("6h")
CURRENCIES = {"GBPUSD": {"USD", "GBP"}, "XAUUSD": {"USD"}, "EURUSD": {"USD", "EUR"}, "XAGUSD": {"USD"},
              "USDCHF": {"USD", "CHF"}, "GBPAUD": {"GBP", "AUD"}, "AUDJPY": {"AUD", "JPY"},
              "EURNZD": {"EUR", "NZD"}, "EURCAD": {"EUR", "CAD"}}
# USD news affects every pair (firm rule); a pair's own currencies are added for FX pairs


# Equity Edge Swift 5K accounts (rules page dated 24 Feb 2026, read 29 Nov 2026)
ACCOUNTS = {
    "1step": {"name": "1-Step Swift", "targets": {"1": 8.0}, "daily_pct": 3.0, "max_pct": 5.0, "static": False,
              "fee": 19},
    "2step": {"name": "2-Step Swift", "targets": {"1": 8.0, "2": 5.0}, "daily_pct": 4.0, "max_pct": 8.0,
              "static": True, "fee": 22},
}
HALVE_AT = 2.5          # % below the highest balance/equity at which the risk is halved
TAPER_MIN = 0.25        # % of the account: the smallest risk when lowering it near the target
# Presets from spec v35 (docs/spec-v35-risk-management.md), numbers rerun in spec v64 (30 Nov 2026, engine v2.13
# live-scanner replay, docs/spec-v64-prop-rerun-v213.md): pass = share of simulated accounts funded within a
# year (Jun 2022 - Nov 2025 starts, 8 live pairs, Ore's model + IRL/ERL); days = median days to funded.
RISK_PLANS = {
    "1s_fast": {"label": "1-Step · fast", "account": "1step", "risk_pct": 1.5, "halve": False, "taper": False,
                "max_open": 0, "pass": 32, "days": 39, "rules": "1.5% on every setup"},
    "1s_protect": {"label": "1-Step · fast with protection", "account": "1step", "risk_pct": 1.5, "halve": True,
                   "taper": True, "max_open": 0, "pass": 55, "days": 66,
                   "rules": "1.5%, halved while 2.5% below your high, lowered near the target"},
    "1s_safe": {"label": "1-Step · safe", "account": "1step", "risk_pct": 1.0, "halve": True, "taper": True,
                "max_open": 0, "pass": 74, "days": 121,
                "rules": "1.0%, halved while 2.5% below your high, lowered near the target"},
    "2s_one": {"label": "2-Step · one trade at a time", "account": "2step", "risk_pct": 1.5, "halve": False,
               "taper": False, "max_open": 1, "pass": 84, "days": 171,
               "rules": "1.5%, never more than one trade open"},
}
PHASES = {"1": "Phase 1", "2": "Phase 2", "funded": "Funded"}


def plan(settings: dict) -> dict:
    p = {**DEFAULTS, **(settings.get("prop") or {})}
    p["leverage"] = {k: int(v) for k, v in {**DEFAULTS["leverage"], **(p.get("leverage") or {})}.items()}
    rp = RISK_PLANS.get(p.get("risk_plan"))
    if rp:                                                   # a preset: its account rules, risk and protection
        p.update({k: rp[k] for k in ("account", "risk_pct", "halve", "taper", "max_open")})
        acc = ACCOUNTS[p["account"]]
        phase = p["phase"] if p["phase"] in acc["targets"] or p["phase"] == "funded" else "1"
        p.update({"phase": phase, "firm": f"Equity Edge · {acc['name']}", "daily_pct": acc["daily_pct"],
                  "trailing_pct": acc["max_pct"], "static_max": acc["static"],
                  "target_pct": acc["targets"].get(phase, 0.0)})
    else:
        p["risk_plan"] = "custom"
    return p


def risk_now(p: dict) -> tuple[float, list[str]]:
    """Dollars to risk on the next trade under the plan's protection rules, and why it differs from the usual."""
    size, bal = float(p["size"]), float(p["balance"])
    high = max(float(p["peak"]), bal)
    r, why = size * float(p["risk_pct"]) / 100, []
    if p.get("halve") and high - bal >= size * HALVE_AT / 100:
        r /= 2
        why.append(f"halved: {HALVE_AT}% or more below your high")
    if p.get("taper") and float(p["target_pct"]) > 0:
        need = (size * (1 + float(p["target_pct"]) / 100) - bal) / 3          # what one 3R win needs
        low = max(need, size * TAPER_MIN / 100)
        if low < r:
            r = low
            why.append("lowered: one 3R win reaches the target")
    return r, why


def in_plan(settings: dict, strategy: str) -> bool:
    return strategy in plan(settings)["strategies"]


def lot(settings: dict, pair: str, entry: float, stop: float) -> dict:
    """Lots for the prop account at the plan's risk, capped by the firm's leverage on the current balance."""
    p = plan(settings)
    contract = float(settings["contract"][pair])
    bal = float(p["balance"]) or float(p["size"])
    risk_amt = risk_now(p)[0]
    rates = settings.get("usd_rates")
    per_lot = K.to_usd(pair, abs(entry - stop) * contract, entry, rates) if entry > 0 else 0.0
    if per_lot <= 0 or entry <= 0:
        return {"lots": 0.0, "risk_amount": 0.0, "capped": False, "margin": 0.0, "too_small": True}
    want = risk_amt / per_lot
    max_lots = bal * float(p["leverage"].get(pair, 30)) / K.notional_usd(pair, entry, contract, rates)
    lots = math.floor(round(min(want, max_lots) * 100, 6)) / 100
    return {"lots": lots, "risk_amount": round(lots * per_lot, 2), "target_risk": round(risk_amt, 2),
            "capped": want > max_lots, "max_lots": round(max_lots, 2),
            "margin": round(lots * K.notional_usd(pair, entry, contract, rates) / float(p["leverage"].get(pair, 30)), 2), "too_small": lots < 0.01}


def status(settings: dict) -> dict:
    """The challenge in numbers, from what Ore entered: room to the target, the daily limit and the max-loss floor
    (trailing for the 1-Step, fixed at the start for the 2-Step), and what the next trade may risk under the plan."""
    p = plan(settings)
    size, bal, peak, day0 = float(p["size"]), float(p["balance"]), float(p["peak"]), float(p["day_start"])
    funded = p["phase"] == "funded" or float(p["target_pct"]) <= 0
    target = None if funded else size * (1 + p["target_pct"] / 100)
    daily_floor = day0 - size * p["daily_pct"] / 100
    trail_floor = (size if p.get("static_max") else max(peak, bal)) - size * p["trailing_pct"] / 100
    floor = max(daily_floor, trail_floor)
    usual = size * p["risk_pct"] / 100
    risk_amt, why = risk_now(p)
    room = bal - floor
    out = {"target": round(target, 2) if target else None, "to_target": round(target - bal, 2) if target else 0.0,
           "daily_floor": round(daily_floor, 2), "daily_room": round(bal - daily_floor, 2),
           "trail_floor": round(trail_floor, 2), "trail_room": round(bal - trail_floor, 2),
           "static": bool(p.get("static_max")),
           "binding": "daily" if daily_floor >= trail_floor else ("max loss" if p.get("static_max") else "trailing"),
           "room": round(room, 2), "risk_amt": round(usual, 2), "plan_risk": round(risk_amt, 2), "why": why,
           "next_risk": round(max(0.0, min(risk_amt, room * 0.9)), 2),           # keep 10% of the room as a buffer
           "losses_left": int(room // risk_amt) if risk_amt > 0 else 0,
           "progress": max(0.0, min(1.0, (bal - size) / (target - size))) if target and target > size else 0.0,
           "days_traded": int(p["days_traded"]), "funded": funded, "max_open": int(p.get("max_open") or 0),
           "passed": bool(target) and bal >= target and int(p["days_traded"]) >= 2}
    out["warn"] = (out["next_risk"] < risk_amt * 0.999)
    return out


# ------------------------------------------------------------------ news windows

def parse_news(payload) -> list[dict]:
    """ForexFactory weekly JSON -> high-impact events [{time (UTC ISO), currency, title}]."""
    out = []
    for e in payload or []:
        if str(e.get("impact", "")).lower() != "high":
            continue
        try:
            t = pd.Timestamp(e["date"]).tz_convert("UTC")
        except Exception:
            continue
        out.append({"time": t.isoformat(), "currency": str(e.get("country", "")).upper(), "title": str(e.get("title", ""))})
    return sorted(out, key=lambda x: x["time"])


def fetch_news(opener=urllib.request.urlopen, timeout: float = 10.0) -> list[dict]:
    req = urllib.request.Request(NEWS_URL, headers={"User-Agent": "setup-scanner/1.0"})
    with opener(req, timeout=timeout) as r:
        return parse_news(json.loads(r.read().decode("utf-8")))


def refresh_news(store, now: pd.Timestamp, opener=urllib.request.urlopen) -> str | None:
    """At most every 6 hours; never raises (news is a helper, not part of the scan)."""
    try:
        c = store.get_cache(NEWS_KEY)
        if c and now - pd.Timestamp(c["fetched"]) < NEWS_EVERY:
            return None
        events = fetch_news(opener)
        store.set_cache(NEWS_KEY, {"fetched": now.isoformat(), "events": events})
        return f"news calendar: {len(events)} high-impact events"
    except Exception as e:
        return f"news calendar not refreshed ({type(e).__name__})"


def upcoming(store, now: pd.Timestamp, hours: float = 36, pair: str | None = None) -> list[dict]:
    try:
        c = store.get_cache(NEWS_KEY) or {}
    except Exception:
        return []
    cur = CURRENCIES.get(pair, {"USD"}) if pair else set().union(*(CURRENCIES.get(p, {"USD"}) for p in K.LIVE_PAIRS))
    out = []
    for e in c.get("events", []):
        t = pd.Timestamp(e["time"])
        if now - pd.Timedelta("5min") <= t <= now + pd.Timedelta(hours=hours) and e["currency"] in cur:
            out.append({**e, "in_min": int((t - now).total_seconds() // 60)})
    return out


def news_fetched(store) -> str | None:
    try:
        return (store.get_cache(NEWS_KEY) or {}).get("fetched")
    except Exception:
        return None
