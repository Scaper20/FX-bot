"""Unit tests for backtest/obreturn_v72.py (spec v72) on Ore's real EUR/USD trade (live candles, 30 Nov - 1 Dec 2026)."""
import pandas as pd
import pytest

from backtest.obreturn_v72 import BASE, setups
from tests.test_legsweep_v71 import load, mirror

SP = 0.0001
T = lambda s: pd.Timestamp(s, tz="UTC").value  # noqa: E731


@pytest.fixture
def data():
    return load("m15.csv", "15min"), load("h4.csv", "4h")


def ore(found):
    return [x for x in found if x["t_top"] == T("2026-11-30 09:15")]


def test_finds_ores_trade(data):
    M15, H4 = data
    got = ore(setups(M15, H4, SP, BASE, -1))
    assert len(got) == 1
    x = got[0]
    assert x["t_zone"] == T("2026-11-30 09:00") and x["zone_lo"] == pytest.approx(1.09143)
    assert x["zone_hi"] == pytest.approx(1.09255) and x["swing_low"] == pytest.approx(1.09108)
    assert x["t_break"] == T("2026-11-30 09:45") and x["t_order"] == T("2026-11-30 10:00")
    assert x["t_fill"] == T("2026-12-01 08:00")
    assert x["entry"] == pytest.approx(1.09143) and x["stop"] == pytest.approx(1.09275)
    assert x["L"] == pytest.approx(1.08643) and x["tgt"] == pytest.approx(1.08643)
    assert x["rr"] == pytest.approx(0.00500 / 0.00132, rel=1e-3)


def test_mirror_is_a_buy(data):
    M15, H4 = data
    x = ore(setups(mirror(M15), mirror(H4), SP, BASE, 1))[0]
    assert x["entry"] == pytest.approx(-1.09143) and x["stop"] == pytest.approx(-1.09275) and x["tgt"] == pytest.approx(-1.08643)


def test_no_trade_without_the_sweep(data):
    M15, H4 = data
    M = M15.copy()
    M.loc[pd.Timestamp("2026-11-30 04:45", tz="UTC"), "high"] = 1.09262      # earlier high now above the top
    assert ore(setups(M, H4, SP, BASE, -1)) == []
    assert len(ore(setups(M, H4, SP, {**BASE, "sweep": False}, -1))) == 1


def test_no_trade_without_the_break(data):
    M15, H4 = data
    M = M15.copy()
    late = M.index[(M.index >= pd.Timestamp("2026-11-30 09:30", tz="UTC")) &
                   (M.index <= pd.Timestamp("2026-11-30 14:15", tz="UTC"))]
    M.loc[late, "close"] = M.loc[late, "close"].clip(lower=1.0911)            # no close below the 1.09108 swing low
    M.loc[late, "high"] = M.loc[late, ["high", "close"]].max(axis=1)
    assert ore(setups(M, H4, SP, BASE, -1)) == []


def test_no_trade_below_three_r(data):
    M15, H4 = data
    assert ore(setups(M15, H4, 0.0007, BASE, -1)) == []                      # stop 14 pips above the top -> < 3R


def test_no_look_ahead(data):
    M15, H4 = data
    cut = pd.Timestamp("2026-12-01 08:15", tz="UTC")                            # fill candle's close
    a = ore(setups(M15, H4, SP, BASE, -1))[0]
    b = ore(setups(M15[pd.DatetimeIndex(M15["close_time_utc"]) <= cut],
                   H4[pd.DatetimeIndex(H4["close_time_utc"]) <= cut], SP, BASE, -1))
    assert len(b) == 1 and all(b[0][k] == pytest.approx(a[k]) for k in ("entry", "stop", "tgt", "t_fill"))


def test_fvg_entry_on_ores_trade(data):
    M15, H4 = data
    x = ore(setups(M15, H4, SP, {**BASE, "entry": "fvg"}, -1))[0]
    assert x["t_gap"] == T("2026-11-30 09:15") and x["gap_lo"] == pytest.approx(1.09157)
    assert x["gap_hi"] == pytest.approx(1.09192) and x["entry"] == pytest.approx(1.09157)
    assert x["t_fill"] == T("2026-12-01 08:15") and x["stop"] == pytest.approx(1.09275)
    assert x["rr"] == pytest.approx(0.00514 / 0.00118, rel=1e-3)
    m = ore(setups(M15, H4, SP, {**BASE, "entry": "fvg_mid"}, -1))[0]
    assert m["entry"] == pytest.approx((1.09157 + 1.09192) / 2)
    last = ore(setups(M15, H4, SP, {**BASE, "entry": "fvg_last"}, -1))[0]
    # the 09:30 gap completes at 10:00, after the order (09:45 close): not known yet, so first = last here
    assert last["t_gap"] == T("2026-11-30 09:15") and last["entry"] == pytest.approx(1.09157)
    b = ore(setups(mirror(M15), mirror(H4), SP, {**BASE, "entry": "fvg"}, 1))[0]
    assert b["entry"] == pytest.approx(-1.09157) and b["gap_hi"] == pytest.approx(-1.09192)


def test_fvg_entry_needs_a_gap(data):
    M15, H4 = data
    M = M15.copy()
    for hm in ("09:45", "10:00"):                     # fill both gaps: 09:45 high to 1.09195, 10:00 high to 1.09140
        M.loc[pd.Timestamp(f"2026-11-30 {hm}", tz="UTC"), "high"] = {"09:45": 1.09195, "10:00": 1.09140}[hm]
    assert ore(setups(M, H4, SP, {**BASE, "entry": "fvg"}, -1)) == []
    assert len(ore(setups(M, H4, SP, BASE, -1))) == 1     # the block entry is unaffected
