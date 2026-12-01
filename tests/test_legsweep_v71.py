"""Unit tests for backtest/legsweep_v71.py (spec v71) on Ore's real EUR/USD trade of 1 Dec 2026 (live candles)."""
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from backtest.legsweep_v71 import BASE, frame, setups

D = Path(__file__).resolve().parents[1] / "docs" / "ore_trade_eurusd_2026-12-01"
SP = 0.00008


def load(name, width):
    rows = [r.split(",") for r in (D / name).read_text().strip().split(";")]
    df = pd.DataFrame(rows, columns=["t", "open", "high", "low", "close"]).astype(float)
    df.index = pd.to_datetime(df.t.astype(int), unit="s", utc=True)
    return frame(df.drop(columns="t"), width)


def mirror(F):
    G = F.copy()
    G["open"], G["high"], G["low"], G["close"] = -F["open"], -F["low"], -F["high"], -F["close"]
    return G


@pytest.fixture
def data():
    return load("h4.csv", "4h"), load("m15.csv", "15min")


def ore(found):
    return [x for x in found if x["t_H"] == pd.Timestamp("2026-11-30 08:00", tz="UTC").value]


def test_finds_ores_trade_with_exact_levels(data):
    H4, M15 = data
    got = ore(setups(H4, M15, SP, BASE, -1))
    assert len(got) == 1
    x = got[0]
    assert x["H"] == pytest.approx(1.09255) and x["L"] == pytest.approx(1.08643)
    assert pd.Timestamp(x["t_sweep"], tz="UTC") == pd.Timestamp("2026-12-01 10:30", tz="UTC")
    assert pd.Timestamp(x["t_order"], tz="UTC") == pd.Timestamp("2026-12-01 10:45", tz="UTC")   # 10:30 candle closes
    assert pd.Timestamp(x["t_zone"], tz="UTC") == pd.Timestamp("2026-12-01 10:15", tz="UTC")
    assert x["zone_lo"] == pytest.approx(1.09179) and x["zone_hi"] == pytest.approx(1.09259)
    assert x["entry"] == pytest.approx(1.09219) and x["stop"] == pytest.approx(1.09259 + 2 * SP)
    assert x["tgt"] == pytest.approx(1.08643) and x["rr"] == pytest.approx((1.09219 - 1.08643) / (0.00056), rel=1e-3)


def test_mirror_gives_the_same_trade_as_a_buy(data):
    H4, M15 = data
    got = ore(setups(mirror(H4), mirror(M15), SP, BASE, 1))
    assert len(got) == 1
    x = got[0]
    assert x["entry"] == pytest.approx(-1.09219) and x["stop"] == pytest.approx(-(1.09259 + 2 * SP))
    assert x["tgt"] == pytest.approx(-1.08643) and x["dir"] == 1


def test_no_setup_when_price_stays_above_h(data):
    H4, M15 = data
    M = M15.copy()
    t = [pd.Timestamp(f"2026-12-01 {hm}", tz="UTC") for hm in ("10:30", "10:45", "11:00", "11:15")]
    M.loc[t, "close"] = 1.0927
    M.loc[t, "high"] = M.loc[t, ["high", "close"]].max(axis=1)
    assert ore(setups(H4, M, SP, BASE, -1)) == []


def test_no_setup_when_a_swing_high_sits_between_h_and_the_low(data):
    H4, M15 = data
    G = H4.copy()
    G.loc[pd.Timestamp("2026-11-30 16:00", tz="UTC"), "high"] = 1.0915   # 12:00 1.09099 < it > 20:00 1.09031
    assert ore(setups(G, M15, SP, BASE, -1)) == []


def test_no_setup_below_three_r(data):
    H4, M15 = data
    assert ore(setups(H4, M15, 0.001, BASE, -1)) == []          # wide spread: stop 20 pips higher -> < 3R


def test_market_and_near_entries(data):
    H4, M15 = data
    m = ore(setups(H4, M15, SP, {**BASE, "entry": "market"}, -1))[0]
    n = ore(setups(H4, M15, SP, {**BASE, "entry": "near"}, -1))[0]
    assert m["entry"] == pytest.approx(1.09245) and n["entry"] == pytest.approx(1.09179)


def test_no_look_ahead(data):
    H4, M15 = data
    cut = pd.Timestamp("2026-12-01 10:45", tz="UTC")
    H4x = H4[pd.DatetimeIndex(H4["close_time_utc"]) <= cut]
    M15x = M15[pd.DatetimeIndex(M15["close_time_utc"]) <= cut]
    full, part = ore(setups(H4, M15, SP, BASE, -1)), ore(setups(H4x, M15x, SP, BASE, -1))
    assert len(part) == 1 and all(np.isclose(full[0][k], part[0][k]) for k in ("entry", "stop", "tgt", "t_order"))
