"""Prop simulator: a trade that fills and exits in the same candle is closed (fixed 29 Nov 2026)."""
import pandas as pd

from backtest.prop_sim import Plan, Rules, run


def _t(rows):
    d = pd.DataFrame(rows, columns=["strategy", "pair", "direction", "entry", "stop", "fill", "exit", "R"])
    d["fill"] = pd.to_datetime(d["fill"], utc=True)
    d["exit"] = pd.to_datetime(d["exit"], utc=True)
    d["mfe"] = d["R"].clip(lower=0)
    return d


def test_same_candle_loss_is_counted_and_does_not_block_a_pass():
    t = _t([("ore_poi", "GBPUSD", "long", 1.30, 1.29, "2025-01-06 10:00", "2025-01-06 10:00", -1.0),   # same candle
            ("ore_poi", "GBPUSD", "long", 1.30, 1.29, "2025-01-07 10:00", "2025-01-07 12:00", 3.0),
            ("ore_poi", "GBPUSD", "long", 1.30, 1.29, "2025-01-08 10:00", "2025-01-08 12:00", 3.0)])
    r = run(t, Rules(), Plan(0.02), pd.Timestamp("2025-01-06", tz="UTC"), 30)
    assert r["result"] == "pass" and r["trades"] == 3            # -2% + 6% + 6% = +10%, over the 8% target
    assert r["at"] == pd.Timestamp("2025-01-08 12:00", tz="UTC")


def test_same_candle_losses_can_fail_an_account():
    t = _t([("ore_poi", "GBPUSD", "long", 1.30, 1.29, f"2025-01-0{d} 10:00", f"2025-01-0{d} 10:00", -1.0)
            for d in range(6, 10)])
    r = run(t, Rules(), Plan(0.015), pd.Timestamp("2025-01-06", tz="UTC"), 30)
    assert r["result"] == "fail" and r["trades"] == 4             # 4 x -1.5% = -6% < the 5% trailing limit


def test_two_step_max_loss_is_static():
    """2-Step Swift: 8% max loss from the initial size, not trailing; an equity spike does not raise the floor."""
    t = _t([("ore_poi", "GBPUSD", "long", 1.30, 1.29, "2025-01-06 10:00", "2025-01-06 12:00", -1.0),
            ("ore_poi", "GBPUSD", "long", 1.30, 1.29, "2025-01-07 10:00", "2025-01-07 12:00", -1.0),
            ("ore_poi", "GBPUSD", "long", 1.30, 1.29, "2025-01-08 10:00", "2025-01-08 12:00", -1.0),
            ("ore_poi", "GBPUSD", "long", 1.30, 1.29, "2025-01-09 10:00", "2025-01-09 12:00", -1.0)])
    t.loc[:, "mfe"] = 2.5                                         # each went +2.5R first: would trip a 5% trailing
    two = Rules(target=0.08, daily=0.04, trailing=0.08, static_max=True)
    assert run(t, two, Plan(0.015), pd.Timestamp("2025-01-06", tz="UTC"), 30)["result"] == "open"   # -6% > -8%
    assert run(t, Rules(), Plan(0.015), pd.Timestamp("2025-01-06", tz="UTC"), 30)["result"] == "fail"
