"""Unit tests for backtest/reversal_v75.py (spec v75) on hand-built candles (tests/v75_synth.py): an H4 uptrend with
the range low at 97.95 swept by a quick dip to ~97.55, then an H1 close above the last small swing high (99.65)."""
import numpy as np
import pandas as pd
import pytest

from backtest.reversal_v75 import setups
from tests.v75_synth import SEGMENTS, build

SP = 0.01


def mirror(F):
    G = F.copy()
    G["open"], G["high"], G["low"], G["close"] = -F["open"], -F["low"], -F["high"], -F["close"]
    return G


def run(F, d=1, react="none"):
    return [x for x in setups(F["H4"], F["H1"], F["M15"], SP, d, react) if x["target_type"] == "range"]


def test_finds_the_reversal():
    F = build()
    xs = run(F)
    assert len(xs) == 1
    x = xs[0]
    assert x["level"] == pytest.approx(97.95) and x["range_far"] == pytest.approx(112.05)
    assert x["swing"] == pytest.approx(99.65) and x["tgt"] == pytest.approx(112.05)
    H1, M15 = F["H1"], F["M15"]
    conf = pd.Timestamp(x["t_conf"], tz="UTC")
    assert H1.loc[conf, "close"] > x["swing"]                                     # the body close through the swing
    low = M15.loc[pd.Timestamp(x["t_ebottom"], tz="UTC"), "low"]
    assert low == pytest.approx(M15["low"].loc[pd.Timestamp(x["t_sweep"], tz="UTC"):conf].min())
    assert x["stop"] == pytest.approx(low - 2 * SP) and x["stop"] < x["entry"] < x["level"] + 1
    assert x["t_sweep"] <= x["t_low"] < x["t_conf"] < x["t_order"]


def test_no_setup_when_h4_closes_below_the_level():
    seg = SEGMENTS[:-3] + [(97.6, 5), (97.7, 20), (100.4, 6), (114, 70)]            # stays below through an H4 close
    assert all(abs(x["level"] - 97.95) > 1e-9 for x in run(build(seg)))


def test_no_setup_without_the_close_through():
    seg = SEGMENTS[:-2] + [(99.3, 6), (98.6, 30), (99.4, 40), (98.8, 40)]           # never closes above 99.65
    assert run(build(seg)) == []


def test_mirror_gives_the_same_sell():
    F = build()
    up = run(F)[0]
    G = {k: mirror(v) for k, v in F.items()}
    dn = run(G, -1)
    assert len(dn) == 1 and np.allclose([dn[0][k] for k in ("entry", "stop", "tgt", "level")],
                                        [-up[k] for k in ("entry", "stop", "tgt", "level")])


def test_reaction_filters():
    F = build()
    assert len(run(F, react="fast")) == 1                                          # confirmed 1 candle after the low
    for rc in ("fvg", "atr"):
        for x in run(F, react=rc):
            assert x["t_order"] >= x["t_low"] + 4 * 3600 * 10**9 - 1               # waited for 3 candles after the low


def test_no_look_ahead():
    F = build()
    for rc in ("none", "fast", "fvg", "atr"):
        for x in run(F, react=rc):
            cut = pd.Timestamp(int(x["t_order"]), tz="UTC")
            Fx = {k: v[pd.DatetimeIndex(v["close_time_utc"]) <= cut] for k, v in F.items()}
            same = [y for y in run(Fx, react=rc) if y["t_order"] == x["t_order"]]
            assert len(same) == 1 and all(same[0][k] == pytest.approx(x[k]) for k in ("entry", "stop", "tgt"))
