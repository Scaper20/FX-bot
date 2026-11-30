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
