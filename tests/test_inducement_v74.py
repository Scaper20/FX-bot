"""Unit tests for backtest/inducement_v74.py (spec v74) on hand-built candles (tests/v74_synth.py): a bullish H4 leg
97.95 -> 112.05 (EQ 105), an H1 inducement at 106.45 (premium), an untouched H1 FVG 104.25-104.77 in discount below it,
a sweep into the FVG, an M15 shift above the 108.5 bounce."""
import numpy as np
import pandas as pd
import pytest

from backtest.inducement_v74 import TF, armed, h4_legs, setups
from tests.v74_synth import SEGMENTS, frames

SP = 0.01


def mirror(F):
    G = F.copy()
    G["open"], G["high"], G["low"], G["close"] = -F["open"], -F["low"], -F["high"], -F["close"]
    return G


@pytest.fixture
def F():
    return frames()


def arm(F, d=1):
    T4, T1 = TF(F["H4"], d), TF(F["H1"], d)
    return list(armed(T4, T1, h4_legs(T4)))


def test_inducement_in_premium_and_zone_in_discount(F):
    z = arm(F)
    assert len(z) == 1
    z = z[0]
    assert z["leg_lo"] == pytest.approx(97.95) and z["leg_hi"] == pytest.approx(112.05) and z["eq"] == pytest.approx(105)
    assert z["ind"] == pytest.approx(106.45) and z["eq"] < z["ind"] < z["leg_hi"]
    H1 = F["H1"]
    x = H1.index.get_loc(pd.Timestamp(z["t_zone"], tz="UTC"))
    assert z["zone_kind"] == "FVG" and z["zone_top"] == pytest.approx(H1["low"].iloc[x + 2])
    assert z["zone_bot"] == pytest.approx(H1["high"].iloc[x]) and z["zone_top"] < z["eq"]
    assert z["t_leg_start"] <= z["t_zone"] < z["t_leg_hi"] < z["t_ind"] < z["t_arm"]


def test_three_entries_and_two_targets(F):
    o = {(x["entry_type"], x["target_type"]): x for x in setups(F["H4"], F["H1"], F["M15"], SP, 1)}
    assert set(o) == {(e, t) for e in ("zone", "shift", "m15ob") for t in ("leg", "3R")}
    zl = o[("zone", "leg")]
    assert zl["entry"] == pytest.approx(zl["zone_top"]) and zl["stop"] == pytest.approx(zl["zone_bot"] - 2 * SP)
    assert zl["tgt"] == pytest.approx(112.05)
    z3 = o[("zone", "3R")]
    assert z3["tgt"] == pytest.approx(z3["entry"] + 3 * (z3["entry"] - z3["stop"]))
    sh = o[("shift", "leg")]
    M15 = F["M15"]
    i = M15.index.get_loc(pd.Timestamp(sh["t_order"], tz="UTC") - pd.Timedelta("15min"))
    t_ind, t_low = pd.Timestamp(sh["t_ind"], tz="UTC"), pd.Timestamp(sh["t_low"], tz="UTC")
    bounce = M15["high"].loc[t_ind:t_low].max()                                  # the 108.5 bounce before the sweep
    after_low = M15["close"].loc[t_low:].iloc[:-1]
    first = after_low.index[after_low > bounce][0]
    assert M15.index[i] == first                                                  # the first close above it
    low = M15["low"].loc[pd.Timestamp(sh["t_low"], tz="UTC")]
    assert sh["stop"] == pytest.approx(low - 2 * SP) and sh["zone_bot"] <= low <= sh["zone_top"]
    mo = o[("m15ob", "leg")]
    assert mo["entry"] < M15["close"].loc[pd.Timestamp(mo["t_order"], tz="UTC") - pd.Timedelta("15min")]


def test_no_setup_when_the_pullback_reaches_discount():
    seg = [(t if t != 106.5 else 104.9, n) for t, n in SEGMENTS]               # first pullback low below EQ 105
    assert arm(frames(seg)) == []


def test_no_setup_on_a_zone_already_traded_into(F):
    z = arm(F)[0]
    H1 = F["H1"].copy()
    k = H1.index.get_loc(pd.Timestamp(z["t_zone_formed"], tz="UTC")) + 3
    H1.iloc[k, H1.columns.get_loc("low")] = z["zone_top"] - 0.01                 # a wick into the FVG later on
    assert all(abs(x["zone_top"] - z["zone_top"]) > 1e-9 for x in arm({**F, "H1": H1}))


def test_mirror_gives_the_same_sells(F):
    up = sorted((x["entry_type"], x["target_type"], x["entry"], x["stop"], x["tgt"])
                for x in setups(F["H4"], F["H1"], F["M15"], SP, 1))
    G = {k: mirror(v) for k, v in F.items()}
    dn = sorted((x["entry_type"], x["target_type"], -x["entry"], -x["stop"], -x["tgt"])
                for x in setups(G["H4"], G["H1"], G["M15"], SP, -1))
    assert [u[:2] for u in up] == [v[:2] for v in dn] and np.allclose([u[2:] for u in up], [v[2:] for v in dn])


def test_no_look_ahead(F):
    for x in setups(F["H4"], F["H1"], F["M15"], SP, 1):
        cut = pd.Timestamp(int(x["t_order"]), tz="UTC")
        Fx = {k: v[pd.DatetimeIndex(v["close_time_utc"]) <= cut] for k, v in F.items()}
        same = [y for y in setups(Fx["H4"], Fx["H1"], Fx["M15"], SP, 1) if y["entry_type"] == x["entry_type"]
                and y["target_type"] == x["target_type"]]
        assert len(same) == 1 and all(same[0][k] == pytest.approx(x[k]) for k in ("entry", "stop", "tgt", "t_order"))


def test_order_block_only_zones(F):
    """v74b lead 1: with FVGs switched off, the zone is Ore's block below the inducement (here at the leg start)."""
    xs = list(setups(F["H4"], F["H1"], F["M15"], SP, 1, kinds=("OB",)))
    assert xs and all(x["zone_kind"] == "OB" and x["zone_top"] < x["eq"] < x["ind"] for x in xs)
