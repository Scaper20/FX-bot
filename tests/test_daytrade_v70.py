"""Unit tests for backtest/daytrade_v70.py (spec v70) on synthetic candles with hand-worked answers."""
import numpy as np
import pandas as pd
import pytest

from backtest.daytrade_v70 import (Bars, asia_sweep, bracket_trade, fix_models, london, london_orb, timed_trade,
                                   usd_side)

SP = 0.0001


def bars(start_utc: str, rows, width="5min") -> Bars:
    """rows: list of (open, high, low, close) or a single close (flat candle)."""
    rows = [(r, r, r, r) if np.isscalar(r) else r for r in rows]
    idx = pd.date_range(pd.Timestamp(start_utc, tz="UTC"), periods=len(rows), freq=width)
    df = pd.DataFrame(rows, index=idx, columns=["open", "high", "low", "close"])
    return Bars.from_df(df, pd.Timedelta(width))


def test_london_time_handles_daylight_saving():
    assert pd.Timestamp(london(pd.Timestamp("2026-07-01"), "13:00"), tz="UTC") == pd.Timestamp("2026-07-01 12:00", tz="UTC")
    assert pd.Timestamp(london(pd.Timestamp("2026-01-15"), "13:00"), tz="UTC") == pd.Timestamp("2026-01-15 13:00", tz="UTC")
    # UK clocks go forward on 29 Mar 2026: the day before is GMT, that day BST
    assert pd.Timestamp(london(pd.Timestamp("2026-03-28"), "08:00"), tz="UTC").hour == 8
    assert pd.Timestamp(london(pd.Timestamp("2026-03-30"), "08:00"), tz="UTC").hour == 7


def test_usd_side():
    assert usd_side("USDJPY") == 1 and usd_side("USDCHF") == 1
    assert usd_side("GBPUSD") == -1 and usd_side("XAUUSD") == -1
    assert usd_side("EURGBP") == 0


def test_timed_long_pays_spread_on_entry_only():
    B = bars("2026-01-15 12:00", [1.0] * 12 + [1.001] * 25)
    t0, t1 = pd.Timestamp("2026-01-15 13:00", tz="UTC").value, pd.Timestamp("2026-01-15 15:00", tz="UTC").value
    r = timed_trade(B, t0, t1, 1, 0.002, SP)
    assert r["exit"] == "time" and r["R"] == pytest.approx((1.001 - 1.0001) / 0.002)


def test_timed_short_pays_spread_on_exit():
    B = bars("2026-01-15 12:00", [1.0] * 12 + [0.999] * 25)
    t0, t1 = pd.Timestamp("2026-01-15 13:00", tz="UTC").value, pd.Timestamp("2026-01-15 15:00", tz="UTC").value
    r = timed_trade(B, t0, t1, -1, 0.002, SP)
    assert r["R"] == pytest.approx((1.0 - 0.9991) / 0.002)


def test_timed_stop_and_gap():
    rows = [1.0] * 12 + [(1.0, 1.0, 0.9985, 0.999)] + [0.999] * 20     # long e=1.0001, stop 0.9981: not hit
    B = bars("2026-01-15 12:00", rows)
    t0, t1 = pd.Timestamp("2026-01-15 13:00", tz="UTC").value, pd.Timestamp("2026-01-15 14:00", tz="UTC").value
    assert timed_trade(B, t0, t1, 1, 0.002, SP)["exit"] == "time"
    rows = [1.0] * 12 + [(0.997, 0.997, 0.996, 0.996)] + [0.996] * 20   # gap below the stop: fill at the open
    B = bars("2026-01-15 12:00", rows)
    r = timed_trade(B, t0, t1, 1, 0.002, SP)
    assert r["exit"] == "stop" and r["R"] == pytest.approx((0.997 - 1.0001) / 0.002)


def test_timed_missing_price_gives_no_trade():
    B = bars("2026-01-15 10:00", [1.0] * 12)                          # nothing near 13:00
    t0, t1 = pd.Timestamp("2026-01-15 13:00", tz="UTC").value, pd.Timestamp("2026-01-15 14:00", tz="UTC").value
    assert timed_trade(B, t0, t1, 1, 0.002, SP) is None


def test_bracket_conventions():
    end = pd.Timestamp("2026-01-15 16:00", tz="UTC").value
    # intrabar fill: stop touched on the fill candle -> loss even if the target is touched later
    B = bars("2026-01-15 12:00", [(1.0, 1.001, 0.998, 1.0), (1.0, 1.01, 1.0, 1.01)])
    assert bracket_trade(B, 0, 1, 1.0, 0.9985, 1.003, end, SP, intrabar_fill=True)["R"] == -1.0
    # market at the close: the entry candle is not checked; target next candle
    assert bracket_trade(B, 0, 1, 1.0, 0.9985, 1.003, end, SP, intrabar_fill=False)["R"] == pytest.approx(2.0)
    # stop and target in one candle: stop first
    B = bars("2026-01-15 12:00", [1.0, (1.0, 1.01, 0.99, 1.0)])
    assert bracket_trade(B, 0, 1, 1.0, 0.9985, 1.003, end, SP, intrabar_fill=False)["R"] == -1.0


def test_fix_rev_trades_against_the_dollar_move():
    day = pd.Timestamp("2026-01-15")                                   # GMT: London = UTC
    rows = [1.25] * 12 + list(np.linspace(1.25, 1.26, 36)) + [1.26] * 30   # GBP/USD rises 13:00 -> 16:00
    B = bars("2026-01-15 12:00", rows)
    rev = [t for t in fix_models(B, day, "GBPUSD", 0.005, SP) if t["model"] == "FIX-REV"]
    assert rev and rev[0]["dir"] == -1                                   # dollar fell -> buy dollar = sell GBP/USD
    pre = [t for t in fix_models(B, day, "GBPUSD", 0.005, SP) if t["model"] == "FIX-PRE"][0]
    assert pre["dir"] == -1                                              # buying the dollar = selling GBP/USD


def test_asia_sweep_short():
    day = pd.Timestamp("2026-01-15")
    asia = [(1.0, 1.005, 1.0, 1.002)] * 84                             # 00:00-07:00: range 1.0000-1.0050
    pre = [1.003] * 6                                                  # 07:00-07:30
    sweep = [(1.003, 1.006, 1.003, 1.0055), (1.0055, 1.0056, 1.0044, 1.0045)]   # 07:30 sweep, 07:35 close back in
    after = [1.004] * 4 + [(1.004, 1.004, 0.9995, 0.9998)] + [0.9998] * 30
    B = bars("2026-01-15 00:00", asia + pre + sweep + after)
    t = asia_sweep(B, B, day, SP)
    assert len(t) == 1 and t[0]["dir"] == -1
    e, stop = 1.0045, 1.006 + 2 * SP
    assert t[0]["exit"] == "target" and t[0]["R"] == pytest.approx((e - 1.0) / (stop - e))


def test_london_orb_long():
    day = pd.Timestamp("2026-01-15")
    rows = [1.001] * 84 + [(1.0, 1.002, 1.0, 1.001)] * 12             # 07:00-08:00 range 1.0000-1.0020
    rows += [1.001] * 6 + [(1.001, 1.0021, 1.001, 1.002)]              # 08:30 buy stop at 1.0021 fills
    rows += [1.003] * 3 + [(1.003, 1.007, 1.003, 1.0065)] + [1.0065] * 10
    B = bars("2026-01-15 00:00", rows)
    t = london_orb(B, B, day, SP)
    assert t[0]["dir"] == 1 and t[0]["exit"] == "target" and t[0]["R"] == pytest.approx(2.0)


def test_no_lookahead_in_timed_trade():
    rng = np.random.default_rng(1)
    closes = 1 + np.cumsum(rng.normal(0, 0.0002, 200))
    B = bars("2026-01-15 12:00", list(closes))
    t0, t1 = pd.Timestamp("2026-01-15 13:00", tz="UTC").value, pd.Timestamp("2026-01-15 16:00", tz="UTC").value
    full = timed_trade(B, t0, t1, 1, 0.002, SP)
    cut = Bars(*(x[:int(np.searchsorted(B.t_close, t1, side="right"))] for x in
                 (B.t_open, B.t_close, B.o, B.h, B.l, B.c)))
    assert timed_trade(cut, t0, t1, 1, 0.002, SP) == full


def test_exit_uses_last_price_when_the_exit_time_has_no_candle():
    """A missing candle at the exit time (market closed early) must not drop the trade: exit at the last price."""
    B = bars("2026-01-15 12:00", [1.0] * 12 + [1.001] * 12)          # data stops at 14:00
    t0, t1 = pd.Timestamp("2026-01-15 13:00", tz="UTC").value, pd.Timestamp("2026-01-15 16:00", tz="UTC").value
    r = timed_trade(B, t0, t1, 1, 0.002, SP)
    assert r is not None and r["R"] == pytest.approx((1.001 - 1.0001) / 0.002)
