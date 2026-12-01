"""Unit tests for backtest/everyleg_v73.py (spec v73) on a hand-built H1 uptrend (tests/v73_synth.py):
leg 1 to 110, discount pullback to 103, BOS to 115, premium pullback to 112 (inducement), BOS to 118, deep pullback to
106 that takes the 112 low, BOS to 125, pullback to 106.4 into the valid higher low's block, rally to 131."""
import numpy as np
import pandas as pd
import pytest

from backtest.everyleg_v73 import bos_stats, bull_arrays, legs, setups, structure_pd
from engine.smc_structure import external_structure
from tests.v73_synth import WAYPOINTS, frame, path

SP = 0.01


@pytest.fixture
def F():
    return frame(path(WAYPOINTS))


def mirror(F):
    G = F.copy()
    G["open"], G["high"], G["low"], G["close"] = -F["open"], -F["low"], -F["high"], -F["close"]
    return G


def at(F, t):
    return F.index.get_loc(pd.Timestamp(int(t), tz="UTC"))


def test_premium_and_discount_pullbacks_are_classified(F):
    o, h, l, c, *_ = bull_arrays(F, 1)
    g = list(legs(o, h, l, c))
    assert [(x["j"], x["disc"]) for x in g[:2]] == [(51, True), (62, False)]
    assert l[g[0]["prot"]] == pytest.approx(102.9) and g[0]["eq"] == pytest.approx((97.9 + 110.1) / 2)
    assert l[g[1]["prot"]] == pytest.approx(111.9) and g[1]["eq"] == pytest.approx((102.9 + 115.1) / 2)


def test_premium_trade_fills_then_the_inducement_is_taken(F):
    a = [x for x in setups(F, SP, 1) if x["version"] == "A"]
    assert len(a) == 1 and a[0]["pd"] == "premium" and a[0]["hl"] == pytest.approx(111.9)
    f = at(F, a[0]["t_fill"])
    assert F["low"].iloc[f:].min() < a[0]["stop"]                     # price went on to take the stop below 111.9
    st = {x["pd"]: x for x in bos_stats(F, 1) if x["pd"] == "premium"}
    assert st["premium"]["swept20"] is True


def test_b_keeps_the_valid_higher_low_through_the_inducement_sweep(F):
    o, h, l, c, *_ = bull_arrays(F, 1)
    eng = [(e["kind"], e["dir"]) for e in external_structure(o, h, l, c, "close")]
    pd_ = structure_pd(o, h, l, c)
    assert ("MSS", -1) in eng                                         # the standard structure calls the sweep a turn
    assert all(e["dir"] == 1 for e in pd_ if e["j"] > 28)             # Ore's structure stays bullish
    second = [e for e in pd_ if e["j"] == 62][0]
    assert second["kind"] == "BOS" and second["valid_new"] is False and l[second["protected"]] == pytest.approx(102.9)


def test_b_trade_at_the_valid_zone(F):
    b = [x for x in setups(F, SP, 1) if x["version"] == "B"]
    assert len(b) == 1 and b[0]["pd"] == "new valid HL" and b[0]["hl"] == pytest.approx(105.9)
    f = at(F, b[0]["t_fill"])
    assert b[0]["tgt"] == pytest.approx(F["high"].iloc[at(F, b[0]["t_bos"]):f].max())
    assert b[0]["stop"] == pytest.approx(105.9 - 2 * SP) and b[0]["rr"] >= 3
    after = F.iloc[f:]
    hit_t = after.index[after["high"] >= b[0]["tgt"]][0]
    assert after.loc[:hit_t, "low"].min() > b[0]["stop"]              # target before stop


def test_mirror_gives_the_same_trades_as_sells(F):
    up = sorted((x["version"], x["entry"], x["stop"], x["tgt"]) for x in setups(F, SP, 1))
    dn = sorted((x["version"], -x["entry"], -x["stop"], -x["tgt"]) for x in setups(mirror(F), SP, -1))
    assert len(up) == 2 and np.allclose([u[1:] for u in up], [v[1:] for v in dn])


def test_no_look_ahead(F):
    for x in setups(F, SP, 1):
        cut = pd.Timestamp(int(x["t_fill_end"]), tz="UTC")
        part = [y for y in setups(F[pd.DatetimeIndex(F["close_time_utc"]) <= cut], SP, 1)
                if y["version"] == x["version"] and y["t_fill"] == x["t_fill"]]
        assert len(part) == 1 and all(part[0][k] == pytest.approx(x[k]) for k in ("entry", "stop", "tgt"))
