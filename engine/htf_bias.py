"""Weekly and monthly candles and direction signals (spec v53, Ore 30 Nov 2026).

Built from GMT+0 daily candles (index = open time, UTC). A week runs from the Sunday open to the Friday close: the short
Sunday candle belongs to the week it opens. A month is the calendar month. Each candle's close_time_utc is the close of
its last daily candle, so it can only be used after that (no look-ahead).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .hhll import hhll_hold
from .smc_structure import external_structure

AGG = {"open": "first", "high": "max", "low": "min", "close": "last", "close_time_utc": "last"}


def _group(D: pd.DataFrame, key) -> pd.DataFrame:
    d = D[["open", "high", "low", "close"]].copy()
    d["close_time_utc"] = D["close_time_utc"] if "close_time_utc" in D else D.index + pd.Timedelta("1D")
    out = d.groupby(key).agg(AGG)
    out.index = pd.DatetimeIndex(out.index, name="time_utc")
    return out


def _trading_day(D: pd.DataFrame) -> pd.DatetimeIndex:
    """The day each daily candle trades for: the short Sunday candle belongs to Monday; every other day to itself."""
    day = D.index.normalize()
    return day + pd.to_timedelta((day.dayofweek == 6).astype(int), unit="D")


def weekly(D: pd.DataFrame) -> pd.DataFrame:
    day = _trading_day(D)
    return _group(D, day - pd.to_timedelta(day.dayofweek, unit="D"))


def monthly(D: pd.DataFrame) -> pd.DataFrame:
    return _group(D, _trading_day(D).tz_convert(None).to_period("M").to_timestamp().tz_localize("UTC"))


def signals(F: pd.DataFrame, warmup: int = 20) -> pd.DataFrame:
    """Per closed candle of F (weekly or monthly): direction +1/-1/0 of each signal, known at its close."""
    o, h, l, c = (F[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    n = len(c)
    candle = np.sign(c - o).astype(int)
    brk = np.zeros(n, dtype=int)
    brk[1:] = np.where(c[1:] > h[:-1], 1, np.where(c[1:] < l[:-1], -1, 0))
    struct = np.zeros(n, dtype=int)
    cur = 0
    ev = {e["j"]: e["dir"] for e in external_structure(o, h, l, c, "close", warmup=warmup)}
    for k in range(n):
        cur = ev.get(k, cur)
        struct[k] = cur
    swings = hhll_hold(h, l, c, 2, True)
    return pd.DataFrame({"candle": candle, "break": brk, "structure": struct, "swings": swings,
                         "close_time_utc": F["close_time_utc"].to_numpy()}, index=F.index)


def at(sig: pd.DataFrame, t_ns: int) -> pd.Series | None:
    """The signals of the last candle closed by t_ns (None before the first)."""
    ct = pd.DatetimeIndex(sig["close_time_utc"]).as_unit("ns").asi8
    i = int(np.searchsorted(ct, t_ns, side="right")) - 1
    return sig.iloc[i] if i >= 0 else None


WORD = {1: "up", -1: "down", 0: "no clear direction"}
LAST = {1: "closed above the previous {p}'s high", -1: "closed below the previous {p}'s low",
        0: "closed inside the previous {p}'s range"}


def _closed(F: pd.DataFrame, kind: str, t_ns: int) -> pd.DataFrame:
    """Only weeks / months that had fully ended by t_ns (the running one is left out)."""
    end = F.index + (pd.Timedelta("5D") if kind == "W" else pd.offsets.MonthBegin(1))
    return F[end.as_unit("ns").asi8 <= t_ns]


def sentiment(D: pd.DataFrame, t_ns: int) -> dict:
    """Weekly and monthly direction known at t_ns, for display only (spec v53: no proven edge except as a CRT filter):
    {"W": {"structure": +1/-1/0, "last": +1/-1/0, "period": start date}, "M": {...}} (empty dict if too little data)."""
    out = {}
    for kind, F, wu in (("W", weekly(D), 20), ("M", monthly(D), 6)):
        F = _closed(F.iloc[1:], kind, t_ns)                     # the first period may be partial
        if len(F) < wu + 3:
            continue
        s = signals(F, warmup=wu).iloc[-1]
        out[kind] = {"structure": int(s["structure"]), "last": int(s["break"]), "period": F.index[-1].date().isoformat(),
                     "crt": crt_now(F)}
    return out


def crt_now(F: pd.DataFrame) -> int:
    """CRT bias for the running period (spec v56): the last two finished candles C1, C2 - C2 swept one side of C1 and
    closed back inside C1's body -> +1 (swept the low) / -1 (swept the high); 0 if not, or if both sides were swept."""
    if len(F) < 2:
        return 0
    c1, c2 = F.iloc[-2], F.iloc[-1]
    lo, hi = sorted((float(c1["open"]), float(c1["close"])))
    if not (lo < float(c2["close"]) < hi):
        return 0
    up, dn = float(c2["low"]) < float(c1["low"]), float(c2["high"]) > float(c1["high"])
    return 0 if up == dn else (1 if up else -1)


def sentiment_text(s: dict) -> str:
    parts = []
    for kind, name, p in (("W", "Weekly", "week"), ("M", "Monthly", "month")):
        if kind in s:
            parts.append(f"{name} structure {WORD[s[kind]['structure']]} (last {p} {LAST[s[kind]['last']].format(p=p)})")
    return " · ".join(parts)


def sentiment_checks(s: dict, d: int, crt: bool = False) -> list[dict]:
    """Card 'Info' lines: does the weekly / monthly structure point the trade's way? Information, not a rule."""
    out = []
    for kind, name, p in (("W", "Weekly", "week"), ("M", "Monthly", "month")):
        if kind not in s:
            continue
        v = s[kind]["structure"]
        note = f"{name.lower()} structure {WORD[v]}; last {p} {LAST[s[kind]['last']].format(p=p)}"
        if crt and kind == "M":                     # CRT rule since 30 Nov 2026 (Ore's decision, spec v56)
            m = s["M"].get("crt", 0)
            out.append({"group": "Ore", "label": "Not against an active monthly CRT (rule since 30 Nov 2026)",
                        "ok": m != -d,
                        "note": ("no monthly CRT this month" if m == 0 else
                                 f"last month swept the month before's {'low' if m == 1 else 'high'} and closed back "
                                 f"inside its body: monthly CRT points {WORD[m]}")
                        + "; CRT replay 2022-26: trades against it averaged -0.13R on top of the weekly rule"})
        if crt and kind == "W":                     # a CRT rule since 30 Nov 2026 (Ore's decision, spec v53 Part C)
            note += "; CRT replay 2022-26: trades against it averaged -0.09R, the rest +0.17R"
            out.append({"group": "Ore", "label": "Not against the weekly structure (rule since 30 Nov 2026)",
                        "ok": v != -d, "note": note})
            continue
        out.append({"group": "Info", "label": f"{name} direction with this trade (information, not a rule)",
                    "ok": v == d, "note": note})
    return out


def market_now(mkt) -> int:
    """The scan time of a live market, else (backtest markets) the close of its last H1 candle."""
    if getattr(mkt, "now_ns", None) is not None:
        return int(mkt.now_ns)
    return int(pd.Timestamp(mkt.frames["H1"]["close_time_utc"].iloc[-1]).value)
