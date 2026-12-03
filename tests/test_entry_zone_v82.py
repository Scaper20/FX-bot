"""Spec v82 part B: the exit walk used for the confirmation entry."""
import numpy as np

from backtest.entry_zone_v82 import sim


def test_buy_stop_first_when_both_in_one_bar():
    h, l, c = np.array([1.2]), np.array([0.8]), np.array([1.0])
    assert sim(h, l, c, 0, 1, 1, 1.0, 0.9, 1.1, 0.0) == (-1.0, 0, "stop")


def test_sell_exits_at_the_ask():
    h = np.array([1.00, 0.99]); l = np.array([0.95, 0.69]); c = np.array([0.97, 0.70])
    R, i, why = sim(h, l, c, 0, 2, -1, 1.0, 1.1, 0.7, 0.01)
    assert why == "target" and i == 1 and abs(R - 3.0) < 1e-12


def test_time_exit_at_last_close():
    h = np.array([1.05, 1.06]); l = np.array([0.95, 0.96]); c = np.array([1.02, 1.04])
    R, i, why = sim(h, l, c, 0, 2, 1, 1.0, 0.9, 1.3, 0.0)
    assert why == "time" and i == 1 and abs(R - 0.4) < 1e-9
