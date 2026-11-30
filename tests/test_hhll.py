import numpy as np

from engine.hhll import hhll_trend


def _zigzag(points, step=5):
    """Candles walking linearly between turning points (highs = lows + 0.2)."""
    c = np.concatenate([np.linspace(a, b, step, endpoint=False) for a, b in zip(points[:-1], points[1:])] + [[points[-1]]])
    return c + 0.1, c - 0.1, c


def test_higher_highs_and_lows_is_up_lower_is_down():
    h, l, c = _zigzag([10, 14, 12, 16, 14, 18, 16, 19])        # HH + HL
    assert hhll_trend(h, l, c)[-1] == 1
    h, l, c = _zigzag([19, 15, 17, 13, 15, 11, 13, 10])        # LH + LL
    assert hhll_trend(h, l, c)[-1] == -1


def test_close_below_the_last_higher_low_ends_the_uptrend():
    h, l, c = _zigzag([10, 14, 12, 16, 14, 18, 13])    # up, then straight down through the last higher low (14)
    assert hhll_trend(h, l, c, closes=True)[-1] == 0             # sideways until lower highs and lows line up
    assert hhll_trend(h, l, c, closes=False)[-1] == 1            # swings-only still waits for the new swing


def test_no_look_ahead():
    h, l, c = _zigzag([10, 14, 12, 16, 14, 18, 16, 19, 15, 17, 13])
    full = hhll_trend(h, l, c)
    for k in range(5, len(c)):
        assert hhll_trend(h[:k + 1], l[:k + 1], c[:k + 1])[-1] == full[k]
