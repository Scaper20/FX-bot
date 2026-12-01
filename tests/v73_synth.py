"""Hand-built H1 uptrend for the spec v73 tests: path of closes through waypoints, each candle with small wicks."""
import numpy as np
import pandas as pd


def path(points):
    """points: list of (close, n_candles to reach it). Returns OHLC rows."""
    rows, last = [], points[0][0]
    for target, n in points[1:]:
        step = (target - last) / (n + 1)
        for k in range(1, n + 1):
            c = last + step * (k + 1)                    # first candle of each leg moves twice as far (engulfs)
            o = rows[-1][3] if rows else last
            rows.append([o, max(o, c) + 0.1, min(o, c) - 0.1, c])
        last = target
    return rows


def frame(rows, start="2025-03-03 00:00"):
    idx = pd.date_range(pd.Timestamp(start, tz="UTC"), periods=len(rows), freq="1h")
    F = pd.DataFrame(np.array(rows), index=idx, columns=["open", "high", "low", "close"])
    F["close_time_utc"] = idx + pd.Timedelta("1h")
    return F


# warm-up range, MSS up, then: leg 1 to 110, discount pullback to 103 (eq of 100-110 = 105), BOS to 115,
# premium pullback to 112 (eq of 103-115 = 109), BOS to 118, deep pullback to 106 (takes the 112 inducement), BOS 125,
# pullback to 106.4 (back to the valid HL block), rally to 131
WAYPOINTS = [(100, 0), (101, 6), (99, 6), (101.5, 6), (98, 6), (100, 4), (110, 10), (103, 7), (115, 12), (112, 3),
             (118, 6), (106, 12), (125, 14), (106.4, 12), (131, 12)]
