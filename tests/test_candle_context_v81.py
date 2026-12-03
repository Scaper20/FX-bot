"""Spec v81: candle-context votes on hand-made candles."""
import numpy as np
import pandas as pd

from backtest.candle_context_v81 import candle_votes, frame, labels


def _frame(rows):
    idx = pd.date_range("2025-01-06", periods=len(rows), freq="D", tz="UTC")
    F = pd.DataFrame(rows, columns=["open", "high", "low", "close"], index=idx)
    F["complete"] = True
    return F


def test_week_and_day_labels_put_sunday_into_monday():
    idx = pd.DatetimeIndex(["2025-01-05 22:00", "2025-01-06 10:00", "2025-01-10 21:00"], tz="UTC")
    d, _ = labels(idx, "D1")
    w, dur = labels(idx, "W1")
    assert list(d.strftime("%a %d")) == ["Mon 06", "Mon 06", "Fri 10"]
    assert set(w.strftime("%Y-%m-%d")) == {"2025-01-06"} and dur == pd.Timedelta("5D")


def test_votes_close_location_wick_sweep_and_failed_pattern():
    base = [[1.0, 1.1, 0.9, 1.0]] * 25
    rows = base + [
        [1.00, 1.02, 0.88, 1.01],   # hammer-like: swept the low, closed near the top
        [1.01, 1.03, 0.85, 0.86],   # closed below the hammer's low: failed pattern, breakdown
    ]
    V = candle_votes(_frame(rows))
    k = len(rows) - 2
    assert V["L1"].iat[k] == 1 and V["L2"].iat[k] == 1 and V["L4"].iat[k] == 1     # swept low, back inside
    j = len(rows) - 1
    assert V["L1"].iat[j] == -1 and V["L4"].iat[j] == -1                            # closed below the low
    assert V["L6"].iat[j] == -1                                                     # bullish story failed


def test_incomplete_candle_has_no_votes():
    rows = [[1.0, 1.1, 0.9, 1.0]] * 25 + [[1.0, 1.2, 0.99, 1.19]]
    F = _frame(rows)
    F.iloc[-1, F.columns.get_loc("complete")] = False
    V = candle_votes(F)
    assert (V[["L1", "L2", "L3", "L4", "L5", "L6"]].iloc[-1] == 0).all()


def test_frame_maps_every_bar_to_its_candle():
    idx = pd.date_range("2025-01-06 00:00", periods=48, freq="15min", tz="UTC")
    raw = pd.DataFrame({"open": np.arange(48.0), "high": np.arange(48.0) + 1, "low": np.arange(48.0) - 1,
                        "close": np.arange(48.0) + 0.5}, index=idx)
    F, num = frame(raw, "H4")
    assert len(F) == 3 and list(np.bincount(num)) == [16, 16, 16]
    assert F["open"].iat[1] == 16.0 and F["close"].iat[1] == 31.5
