"""Trend from swing highs and lows (Ore, 30 Nov 2026: "is the market creating higher highs and higher lows or lower
highs and lower lows?"; spec v51).

Uptrend = the last swing high is above the one before AND the last swing low is above the one before (HH + HL).
Downtrend = lower high AND lower low. Anything else = sideways (0).
Swings are fractals with `n` candles on each side, known only once those candles have closed.
With closes=True a close above the last swing high already counts as a higher high (and below the last swing low
as a lower low), without waiting for the next swing to confirm.
"""
from __future__ import annotations

import numpy as np


def hhll_trend(h: np.ndarray, l: np.ndarray, c: np.ndarray, n: int = 2, closes: bool = True) -> np.ndarray:
    """Trend known at the close of each candle: +1 up, -1 down, 0 sideways / not enough swings."""
    N = len(c)
    out = np.zeros(N, dtype=int)
    hs, ls = [], []                 # confirmed swings: (index, price)
    max_c = min_c = None            # extreme close since the last swing high / low
    for k in range(N):
        i = k - n                   # a swing at i is confirmed when candle i + n closes
        if i >= n:
            win_h, win_l = h[i - n:i + n + 1], l[i - n:i + n + 1]
            if h[i] == win_h.max() and (win_h == h[i]).sum() == 1:
                hs.append((i, h[i]))
                max_c = c[i + 1:k + 1].max()
            if l[i] == win_l.min() and (win_l == l[i]).sum() == 1:
                ls.append((i, l[i]))
                min_c = c[i + 1:k + 1].min()
        if hs and max_c is not None and hs[-1][0] < k:
            max_c = max(max_c, c[k])
        if ls and min_c is not None and ls[-1][0] < k:
            min_c = min(min_c, c[k])
        if len(hs) < 2 or len(ls) < 2:
            continue
        (_, h1), (_, h0) = hs[-2], hs[-1]
        (_, l1), (_, l0) = ls[-2], ls[-1]
        above = closes and max_c is not None and max_c > h0
        below = closes and min_c is not None and min_c < l0
        hh, lh = h0 > h1 or above, h0 < h1 and not above
        ll, hl = l0 < l1 or below, l0 > l1 and not below
        out[k] = 1 if hh and hl else -1 if ll and lh else 0
    return out


def hhll_hold(h: np.ndarray, l: np.ndarray, c: np.ndarray, n: int = 2, closes: bool = True) -> np.ndarray:
    """hhll_trend without sideways (spec v52): a mixed state keeps the last up/down trend until the opposite pattern
    (LH + LL to turn down, HH + HL to turn up) forms. 0 only before the first clear pattern."""
    t = hhll_trend(h, l, c, n, closes)
    out = np.zeros(len(t), dtype=int)
    cur = 0
    for k, v in enumerate(t):
        cur = v if v != 0 else cur
        out[k] = cur
    return out


def swing_break_trend(h: np.ndarray, l: np.ndarray, c: np.ndarray, n: int = 2) -> np.ndarray:
    """Trend = the side of the last daily close through the latest confirmed swing (spec v52): a close above the last
    swing high -> up, below the last swing low -> down; it stays until the other side is closed through."""
    N = len(c)
    out = np.zeros(N, dtype=int)
    sh = sl = None
    cur = 0
    for k in range(N):
        i = k - n
        if i >= n:
            wh, wl = h[i - n:i + n + 1], l[i - n:i + n + 1]
            if h[i] == wh.max() and (wh == h[i]).sum() == 1:
                sh = h[i]
            if l[i] == wl.min() and (wl == l[i]).sum() == 1:
                sl = l[i]
        if sh is not None and c[k] > sh:
            cur, sh = 1, None          # broken: wait for the next swing high before it can count again
        elif sl is not None and c[k] < sl:
            cur, sl = -1, None
        out[k] = cur
    return out
