"""Ranging-market filters (spec v46; live since engine v2.7, Ore's decision 30 Nov 2026).

A setup is skipped when the market was ranging over the last N closed candles of a higher timeframe at its decision
time (D1: N = 20, H4: N = 30). Two definitions, both fitted to or taken from Ore's eye (70 labelled charts):
- "ore": Ore's rule: no BOS/MSS (external structure, close breaks) inside the window, and two 5-candle swing highs
  (or lows) within 0.25 x ATR(14) of each other that no later close in the window has broken.
- "fit": price drifted little (regression move over the window <= 0.504 of the box height) and the swing highs sit
  at about the same level (their spread <= 0.297 of the box height).
Same arithmetic as the backtests (backtest/range_label_v46.window_features, backtest/range_fit_v46.equal_levels);
tests/test_ranging.py checks they agree.
"""
from __future__ import annotations

import itertools

import numpy as np
import pandas as pd

from . import structure as S
from .smc_structure import external_structure

WINDOW = {"D1": 20, "H4": 30}
# strategy -> (timeframe, definition). Lingard and the order block passed spec v46's checks with Ore's rule; Ore's
# model with the fitted rule did not hold at a 15-day window but is live on Ore's decision.
LIVE_FILTER = {"lingard": ("D1", "ore"), "smc_ob": ("H4", "ore"), "ore_poi": ("D1", "fit")}
DRIFT_MAX, HS_SPREAD_MAX, EQ_TOL_ATR = 0.504, 0.297, 0.25


def _atr14(h, l, c):
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    return pd.Series(tr).rolling(14).mean().to_numpy()


def drift_and_hs_spread(h, l, c):
    """Window measures: regression move over the window / box height; spread of 5-candle swing highs / box height
    (NaN with fewer than two swing highs)."""
    n = len(c)
    box = h.max() - l.min()
    if box <= 0:
        return np.nan, np.nan
    slope = np.polyfit(np.arange(n), c, 1)[0]
    sh, _ = S.swing_flags(h, l)
    hs = h[sh]
    return abs(slope * n) / box, ((hs.max() - hs.min()) / box if len(hs) > 1 else np.nan)


def intact_equal_levels(h, l, c, atr, tol=EQ_TOL_ATR):
    """Two swing highs within tol x ATR with no later close above the higher one (or lows mirrored)."""
    sh, sl = S.swing_flags(h, l)

    def intact(idx, px, up):
        for a, b in itertools.combinations(idx, 2):
            if abs(px[a] - px[b]) <= tol * atr:
                lvl = max(px[a], px[b]) if up else min(px[a], px[b])
                after = c[b + 1:]
                if not len(after) or not ((after > lvl).any() if up else (after < lvl).any()):
                    return True
        return False
    return intact(np.flatnonzero(sh), h, True) or intact(np.flatnonzero(sl), l, False)


def ranging_at(F: pd.DataFrame, k: int, kind: str, n: int) -> bool | None:
    """Was the market ranging over candles k-n+1..k of frame F (open/high/low/close)? None if too little history."""
    if k < n + 13:
        return None
    o, h, l, c = (F[col].to_numpy(float) for col in ("open", "high", "low", "close"))
    a = k - n + 1
    if kind == "fit":
        drift, hs = drift_and_hs_spread(h[a:k + 1], l[a:k + 1], c[a:k + 1])
        return bool(drift <= DRIFT_MAX and np.isfinite(hs) and hs <= HS_SPREAD_MAX)
    atr = _atr14(h[:k + 1], l[:k + 1], c[:k + 1])[k]
    if not np.isfinite(atr):
        return None
    if any(a <= e["j"] <= k for e in external_structure(o[:k + 1], h[:k + 1], l[:k + 1], c[:k + 1], "close")):
        return False
    return intact_equal_levels(h[a:k + 1], l[a:k + 1], c[a:k + 1], atr)


def strategy_ranging(mkt, key: str, t_ns: int) -> dict | None:
    """For a strategy with a live filter: {tf, kind, ranging} using the higher-timeframe candles closed by t_ns."""
    if key not in LIVE_FILTER:
        return None
    tf, kind = LIVE_FILTER[key]
    F = mkt.frames.get(tf)
    if F is None or not len(F):
        return {"tf": tf, "kind": kind, "ranging": None}
    tc = pd.DatetimeIndex(F["close_time_utc"]).as_unit("ns").asi8
    k = int(np.searchsorted(tc, t_ns, side="right")) - 1
    return {"tf": tf, "kind": kind, "ranging": ranging_at(F, k, kind, WINDOW[tf]) if k >= 0 else None}
