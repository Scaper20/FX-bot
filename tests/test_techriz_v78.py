"""Spec v78 Techriz model on hand-built candles (buy space; sells are mirrored)."""
import numpy as np
import pandas as pd

from backtest.techriz_v78 import _space, find, nearest_high, plan

NEVER = np.iinfo(np.int64).max
STEP = pd.Timedelta("15min").value
#            o     h     l     c
BASE = [(2.00, 2.10, 1.90, 2.05),   # 0 above the zone
        (1.30, 1.40, 1.25, 1.38),   # 1 up-close
        (1.38, 1.38, 1.15, 1.20),   # 2 down-close, first touch (low 1.15 <= zone high 1.20)
        (1.20, 1.22, 1.05, 1.10),   # 3 down-close, the low
        (1.10, 1.30, 1.08, 1.25),   # 4 up, below the CISD line 1.38
        (1.25, 1.45, 1.24, 1.42)]   # 5 closes above 1.38: CISD


def arrays(bars):
    a = np.array(bars, float)
    return a[:, 0], a[:, 1], a[:, 2], a[:, 3], np.arange(len(bars), dtype=np.int64) * STEP + STEP


def run(bars, created=0, s_lvl=(1.08,), s_known=(0,), s_end=(NEVER,), **kw):
    o, h, l, c, op = arrays(bars)
    return find(o, h, l, c, np.array([1.0]), np.array([1.2]), np.array([created], np.int64), op,
                np.array(s_lvl, float), np.array(s_known, np.int64), np.array(s_end, np.int64), **kw)


def test_touch_low_cisd_source_and_sweep():
    (x,) = run(BASE)
    assert (x["touch"], x["low"], x["cisd"]) == (2, 3, 5)
    assert x["line"] == 1.38 and x["source"] == 1.20 and x["sweep"] is True


def test_session_low_must_be_untaken_before_and_above_the_low():
    assert run(BASE, s_lvl=(1.00,))[0]["sweep"] is False            # below the low: not taken
    assert run(BASE, s_known=(3 * STEP,))[0]["sweep"] is False       # not known 12 candles before the touch
    assert run(BASE, s_end=(0,))[0]["sweep"] is False                # already taken before


def test_lower_low_resets_the_run():
    bars = BASE[:5] + [(1.25, 1.26, 1.02, 1.03), (1.03, 1.30, 1.03, 1.28)]
    (x,) = run(bars)
    assert (x["low"], x["cisd"], x["line"], x["source"]) == (5, 6, 1.25, 1.25)


def test_zone_closed_through_or_too_slow_gives_nothing():
    assert run(BASE[:5] + [(1.25, 1.26, 0.90, 0.95), (0.95, 1.50, 0.95, 1.45)]) == []
    assert run(BASE, wait=2) == []


def test_only_touches_after_the_zone_exists():
    (x,) = run(BASE, created=5 * STEP)                                # known at candle 4's open (opens: k+1 steps)
    assert x["touch"] == 4 and x["cisd"] == 5


def test_mirrored_sell_is_the_same_setup():
    o, h, l, c, op = arrays(BASE)
    F = pd.DataFrame({"open": -o, "high": -l, "low": -h, "close": -c})
    so, sh, sl, sc = _space(F, -1)
    assert np.allclose(so, o) and np.allclose(sh, h) and np.allclose(sl, l) and np.allclose(sc, c)


def test_nearest_untaken_high_and_entry_choice():
    sw = pd.DataFrame({"level": [1.50, 1.45, 1.60, 2.40], "known": [10, 10, 50, 10], "taken": [NEVER, 20, NEVER, NEVER]})
    assert nearest_high(sw, 30, 1.38, 1) == 1.50                     # 1.45 taken at 20, 1.60 not known yet
    assert nearest_high(sw, 30, 1.38, 1, 0.5) == 2.40
    sells = sw.assign(level=-sw["level"])
    assert nearest_high(sells, 30, -1.38, -1) == -1.50
    r = {"dir": 1, "t_dec": 30, "stop": 1.40, "line": 1.46, "source": 1.42, "close": 1.48}
    sw2 = pd.DataFrame({"level": [1.62], "known": [10], "taken": [NEVER]})
    assert plan(r, "nearest", "line", sw2, None) == (1.42, 1.62, "source")   # line 1.46: 2.7R; source: 10R
    e, tg, lab = plan(r, "fixed3", "line", sw2, None)
    assert (e, lab) == (1.46, "line") and abs(tg - 1.64) < 1e-12
    assert plan({**r, "source": 1.458}, "nearest", "line", sw2, None) is None  # 2.7R and 2.8R: neither reaches 3R
