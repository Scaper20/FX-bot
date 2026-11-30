"""Engine v2.7 ranging filters (spec v46): engine.smc_ranging."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from engine import smc_ranging as R

OUT = Path(__file__).resolve().parents[1] / "backtest" / "out"


def _frame(c, wick=0.002):
    c = np.asarray(c, float)
    o = c + 0.001 * (-1) ** np.arange(len(c))              # own opens, so neighbouring highs never tie
    return pd.DataFrame({"open": o, "high": np.maximum(o, c) + wick, "low": np.minimum(o, c) - wick, "close": c})


def test_flat_market_is_ranging_and_a_trend_is_not():
    t = np.arange(80)
    flat = _frame(1.10 + 0.02 * np.sin(t / 1.2))          # sideways: several equal swing highs in 20 candles
    trend = _frame(1.10 + 0.004 * t + 0.003 * np.sin(t / 1.5))
    assert R.ranging_at(flat, 79, "fit", 20) is True
    assert R.ranging_at(trend, 79, "fit", 20) is False
    assert R.ranging_at(trend, 79, "ore", 20) is False


def test_too_little_history_gives_none():
    assert R.ranging_at(_frame(np.linspace(1, 1.1, 30)), 25, "fit", 20) is None


def test_live_filters_are_the_v46_choices():
    assert R.LIVE_FILTER == {"lingard": ("D1", "ore"), "smc_ob": ("H4", "ore"), "ore_poi": ("D1", "fit")}
    assert R.WINDOW == {"D1": 20, "H4": 30}


@pytest.mark.skipif(not (OUT / "rt46_GBPUSD.csv").exists(), reason="spec v46 backtest flags not built here")
def test_engine_matches_the_backtest_flags():
    f = pd.read_csv(OUT / "rd45_GBPUSD.csv")
    g = pd.read_csv(OUT / "rt46_GBPUSD.csv")
    for tf, n in (("D1", 20), ("H4", 30)):
        x = f[f["tf"] == tf].reset_index(drop=True).rename(columns={"o": "open", "h": "high", "l": "low", "c": "close"})
        y = g[g["tf"] == tf].reset_index(drop=True)
        for k in np.linspace(n + 40, len(x) - 1, 40).astype(int):
            for kind in ("fit", "ore"):
                assert bool(R.ranging_at(x, int(k), kind, n)) == bool(y[f"{kind}_{n}"][k]), (tf, kind, k)


def test_tracker_drops_a_tapped_zone_price_closed_through():
    """Ore, 30 Nov 2026 (gold): two sell FVGs tapped in the same candle; price closed above the small one, so the
    tracker must show the one still holding, not the broken one."""
    from engine.smc_live import live_tapped
    t0 = pd.Timestamp("2026-11-29 23:00", tz="UTC").value
    Z = pd.DataFrame({"type": ["FVG", "FVG"], "lo": [3691.26, 3657.13], "hi": [3720.51, 3659.00], "dir": [-1, -1],
                      "created": [1, 2], "touch": [t0, t0]})
    opens = np.array([t0 + i * 900 * 10**9 for i in range(4)])
    closes = np.array([3655.0, 3693.5, 3689.8, 3674.7])          # closes above 3,659: the small zone is dead
    out = live_tapped(Z, -1, opens, closes, 3674.66)
    assert out[["lo", "hi"]].values.tolist() == [[3691.26, 3720.51]]
    out = live_tapped(Z, -1, opens, np.array([3655.0, 3656.0, 3654.0, 3655.0]), 3658.0)
    assert out.iloc[0]["lo"] == 3657.13                          # both hold: the one price is in comes first
