"""The candle story on setup cards (display only)."""
import numpy as np
import pandas as pd

from engine.candle_story import card_story, name_for, recent, weekly


def _days(start, n, step=1.0):
    idx = pd.bdate_range(start, periods=n, tz="UTC")
    o = 1.0 + np.arange(n) * step * 0.001
    return pd.DataFrame({"open": o, "high": o + 0.002, "low": o - 0.001, "close": o + 0.001}, index=idx)


def test_weekly_keeps_only_finished_weeks():
    D = _days("2025-01-06", 12)                       # Mon 6 Jan .. Tue 21 Jan
    W = weekly(D, pd.Timestamp("2025-01-21 12:00", tz="UTC"))
    assert list(W.index.strftime("%Y-%m-%d")) == ["2025-01-06", "2025-01-13"]
    assert W["open"].iat[0] == D["open"].iat[0] and W["close"].iat[0] == D["close"].iat[4]
    assert W["high"].iat[1] == D["high"].iloc[5:10].max()


def test_recent_words():
    D = _days("2024-01-01", 40, step=3)               # steady climb: all up, each close above the last high
    t = recent(D, 10, "day")
    assert t.startswith("Last 10: 10 up, 0 down, net up") and "near the top" in t
    assert "closed above the high of the previous 9" in t
    assert recent(D.head(15), 10, "day") == "Not enough history yet."


def test_names_follow_the_timeframe():
    assert name_for("breakout_up", "hour") == "closed above the previous hour's high"
    assert name_for("big", "week") == "big week (>= 1.5 ATR)"
    assert name_for("breakout_up") == "closed above yesterday's high"


def test_card_story_top_down():
    D = _days("2024-01-01", 200)
    s = card_story({"D1": D}, pd.Timestamp("2024-12-01", tz="UTC"))
    assert [t["tf"] for t in s["tfs"]] == ["W1", "D1"]
    assert "Context only" in s["note"] and all(t["last"] and t["recent"] for t in s["tfs"])
