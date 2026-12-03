"""Spec v80 classifier on hand-made candles."""
import pandas as pd

from engine.candle_story import STORIES, classify, narrate


def frame(rows):
    """rows: (open, high, low, close); 25 plain warm-up candles of range 1.0 come first."""
    warm = [(100.0, 100.6, 99.6, 100.2)] * 25
    # alternate the warm-up so the prior move is not exactly zero
    warm = [(o, h + i * 0.001, l, c + (i % 2) * 0.01) for i, (o, h, l, c) in enumerate(warm)]
    allr = warm + rows
    return pd.DataFrame(allr, columns=["open", "high", "low", "close"],
                        index=pd.date_range("2024-01-01", periods=len(allr), freq="D", tz="UTC"))


def last(rows):
    F = frame(rows)
    return classify(F).iloc[-1], F


def test_shapes():
    r, _ = last([(100.0, 101.0, 99.0, 100.05)])            # body 5% of range, wicks both ~half
    assert r["long_legged_doji"] and not r["doji"]
    r, _ = last([(100.0, 100.02, 99.0, 100.0)])             # dragonfly
    assert r["dragonfly"]
    r, _ = last([(100.0, 101.0, 99.98, 100.0)])             # gravestone
    assert r["gravestone"]
    r, _ = last([(99.0, 101.0, 98.98, 101.0)])              # marubozu up
    assert r["marubozu_bull"] and not r["strong_bull"]


def test_hammer_needs_prior_fall():
    falling = [(100 - i, 100.3 - i, 99.6 - i, 99.7 - i) for i in range(6)]
    r, _ = last(falling + [(94.6, 94.82, 93.5, 94.8)])      # small body at the top, long lower wick
    assert r["hammer"] and not r["hanging_man"]
    rising = [(100 + i, 100.6 + i, 99.9 + i, 100.5 + i) for i in range(6)]
    r, _ = last(rising + [(105.6, 105.82, 104.5, 105.8)])
    assert r["hanging_man"] and not r["hammer"]


def test_two_candle_stories():
    r, _ = last([(100.0, 101.0, 99.0, 100.8), (100.8, 101.3, 99.5, 100.5)])   # swept high, closed inside body
    assert r["crt_bear"] and r["crt_bear_body"] and not r["breakout_up"]
    r, _ = last([(100.0, 101.0, 99.0, 100.8), (100.8, 101.3, 99.5, 101.2)])   # closed above
    assert r["breakout_up"] and not r["crt_bear"]
    r, _ = last([(100.0, 101.0, 99.0, 100.8), (100.7, 100.9, 99.2, 100.2)])   # inside
    assert r["inside_day"]
    r, _ = last([(100.6, 100.8, 99.6, 99.8), (99.7, 101.0, 99.5, 100.9)])     # engulfing up
    assert r["engulf_bull"] and not r["harami_bull"]
    r, _ = last([(101.0, 101.1, 99.0, 99.2), (99.4, 100.3, 99.3, 100.2)])     # piercing (past the middle, below open)
    assert r["piercing"] and r["harami_bull"]


def test_three_candle_stories():
    r, _ = last([(101.0, 101.1, 99.0, 99.2), (99.2, 99.5, 98.9, 99.25), (99.3, 100.8, 99.2, 100.7)])
    assert r["morning_star"]
    r, _ = last([(100.0, 100.9, 99.95, 100.85), (100.85, 101.8, 100.8, 101.75), (101.75, 102.7, 101.7, 102.65)])
    assert r["three_soldiers"]


def test_no_look_ahead_and_narrate():
    F = frame([(100.0, 101.0, 99.0, 100.8), (100.8, 101.3, 99.5, 100.5), (100.5, 102.0, 100.4, 101.9)])
    full = classify(F)
    cut = classify(F.iloc[:-1])
    assert full.iloc[:-1][list(STORIES)].equals(cut[list(STORIES)])
    txt = narrate(F, len(F) - 2, full)
    assert "took the previous day's high but closed back below it" in txt
