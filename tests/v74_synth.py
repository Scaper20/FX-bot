"""Hand-built M15 candles for the spec v74 tests (H1 / H4 built from them).

Warm-up range 100-102, drop to 98, rally to 112 with one fast H1 candle (102.5 -> 104.2: an H1 bullish FVG low in the
leg), pullback to 106.5 (inducement, premium of the 98-112 leg), bounce to 108.5, drop to 104.5 (sweeps 106.5, taps an
H1 FVG left in discount), rally to 109.5 (M15 shift above 108.5), back to 104.6, rally to 113."""
import numpy as np
import pandas as pd

from engine.candles import resample_from

WICK = 0.05


def path(points, start=100.0):
    """points: (target, n M15 candles). First candle of each move goes twice as far (so turns engulf)."""
    rows, last = [], start
    for target, n in points:
        step = (target - last) / (n + 1)
        for k in range(1, n + 1):
            c = last + step * (k + 1)
            o = rows[-1][3] if rows else last
            w_open = WICK * 0.4 if k == 1 else WICK          # the turn candle keeps the extreme to itself
            hi = max(o + (w_open if o >= c else 0), c + (WICK if c > o else 0), max(o, c) + (WICK if k > 1 else 0))
            lo = min(o - (w_open if o <= c else 0), c - (WICK if c < o else 0), min(o, c) - (WICK if k > 1 else 0))
            rows.append([o, hi, lo, c])
        last = target
    return rows


SEGMENTS = ([(102, 8), (100, 8)] * 30 + [(98, 24), (102.5, 40), (104.2, 4), (112, 62), (106.5, 40), (108.5, 16),
                                         (104.5, 28), (109.5, 25), (104.6, 41), (113, 60)])


def frames(segments=SEGMENTS, start="2025-03-03 00:00"):
    rows = path(segments)
    idx = pd.date_range(pd.Timestamp(start, tz="UTC"), periods=len(rows), freq="15min")
    M15 = pd.DataFrame(np.array(rows), index=idx, columns=["open", "high", "low", "close"])
    M15["close_time_utc"] = idx + pd.Timedelta("15min")
    base = M15[["open", "high", "low", "close"]].assign(m1_count=15)
    return {"M15": M15, "H1": resample_from(base, "H1", "utc0"), "H4": resample_from(base, "H4", "utc0")}
