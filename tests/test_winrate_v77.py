"""Spec v77 exit simulator on hand-built paths (R units: stop = -1, entry = 0)."""
import numpy as np

from backtest.winrate_v77 import exit_r


def path(bars):
    """bars: (best, worst, close) per bar in R."""
    a = np.array(bars, float)
    return a[:, 0], a[:, 1], a[:, 2]


def test_simple_target_and_stop_first_in_one_bar():
    assert exit_r(*path([(0.5, -0.5, 0), (3.2, 0, 3)]), "simple", 3.0, None)[:2] == (3.0, 1)
    assert exit_r(*path([(0.5, -0.5, 0), (3.2, -1.1, 3)]), "simple", 3.0, None)[:2] == (-1.0, 1)   # stop first
    assert exit_r(*path([(0.5, -0.5, 0.2), (0.6, -0.4, 0.4)]), "simple", 3.0, None)[:2] == (0.4, 1)  # time limit


def test_breakeven_after_one_r():
    bars = [(1.2, -0.3, 1.0), (0.5, -0.2, 0.1), (0.4, -1.5, -1.2)]
    assert exit_r(*path(bars), "be", 3.0, 1.0)[:2] == (0.0, 1)        # moved to entry; the next bar dips below it
    assert exit_r(*path(bars), "simple", 3.0, None)[:2] == (-1.0, 2)
    bars = [(0.9, -1.2, -1.0)]
    assert exit_r(*path(bars), "be", 3.0, 1.0)[:2] == (-1.0, 0)
    bars = [(1.1, -1.2, 0.0)]                                          # trigger and stop in one bar: stop first
    assert exit_r(*path(bars), "be", 3.0, 1.0)[:2] == (-1.0, 0)


def test_half_off_then_rest():
    bars = [(1.2, -0.3, 1.0), (3.5, 0.5, 3.0)]
    assert exit_r(*path(bars), "partial", 3.0, 1.0)[:2] == (2.0, 1)    # 0.5 x 1 + 0.5 x 3
    bars = [(1.2, -0.3, 1.0), (0.5, -0.1, 0.0)]
    assert exit_r(*path(bars), "partial", 3.0, 1.0)[:2] == (0.5, 1)    # 0.5 x 1 + 0.5 x 0
    r, k, mfe = exit_r(*path([(0.2, -0.3, 0.1), (2.5, 0.5, 2.0)]), "partial", 3.0, 2.0)
    assert (r, k) == (1.0 + 0.5 * 2.0, 1) and mfe == 2.5               # time limit: rest closed at 2.0
