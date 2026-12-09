"""Spec v83: Ore's swing rules (3 candles each side, leg >= 1x ATR) and the H4-pullback POI rule."""
from pathlib import Path

import numpy as np
import pandas as pd

from engine import smc_live
from engine.smc_poi import htf_zones
from engine.smc_structure import _atr_simple, external_structure

DATA = Path(__file__).parent / "data" / "gbpusd_h1_2026-12-09.csv"


def _mk(rows):
    h = np.array([r[0] for r in rows])
    lo = np.array([r[1] for r in rows])
    c = np.array([r[2] for r in rows])
    return (h + lo) / 2, h, lo, c


BASE = [(1.010, 0.990, 1.000)] * 20
LEG = BASE + [(1.012, 1.000, 1.011), (1.020, 1.010, 1.019), (1.030, 1.018, 1.029), (1.040, 1.028, 1.039),
              (1.035, 1.030, 1.031), (1.033, 1.025, 1.027),          # a 2-candle dip
              (1.045, 1.027, 1.044), (1.050, 1.040, 1.049), (1.048, 1.042, 1.044), (1.046, 1.041, 1.043),
              (1.044, 1.039, 1.040), (1.060, 1.045, 1.058)]
SMALL = LEG + [(1.062, 1.057, 1.061), (1.061, 1.056, 1.058), (1.0605, 1.0555, 1.057), (1.0600, 1.0550, 1.056),
               (1.0603, 1.0553, 1.058), (1.0606, 1.0556, 1.059), (1.0610, 1.0558, 1.060), (1.0625, 1.0590, 1.0622)]


def _ev(rows, rule):
    return [(e["kind"], e["dir"], e["j"], e["broken"], e["protected"])
            for e in external_structure(*_mk(rows), "close", rule=rule)]


def test_two_candle_dip_is_not_a_swing():
    live = _ev(LEG + [(1.059, 1.030, 1.035)], None)
    assert ("BOS", 1, 26, 23, 25) in live                  # today: 2 lower highs fix the high, the dip is protected
    assert live[-1][:3] == ("MSS", -1, 32)                  # and a close under the 1-candle low at 30 is an MSS
    shape = _ev(LEG + [(1.059, 1.030, 1.035)], "shape")
    assert shape == [("BOS", 1, 20, 0, 0), ("BOS", 1, 31, 27, 0)]   # no BOS at 26; low 30 not a swing; no MSS


def test_size_rule_drops_a_small_protected_low():
    assert _atr_simple(*_mk(SMALL)[1:])[35] > 0.0075
    assert _ev(SMALL, "shape")[-1] == ("BOS", 1, 39, 32, 35)    # 3 higher lows each side: a swing by shape
    assert _ev(SMALL, "size")[-1] == ("BOS", 1, 39, 32, 0)      # 7 / 7.5 pip move < ATR: the old low stays


def test_default_is_the_live_rule(monkeypatch):
    import engine.smc_structure as S
    rows = SMALL
    monkeypatch.setattr(S, "SWING_RULE", None)
    assert _ev(rows, "env") == _ev(rows, None)
    monkeypatch.setattr(S, "SWING_RULE", "size")
    assert _ev(rows, "env") == _ev(rows, "size")


def test_swings_on_random_candles_have_three_each_side():
    rng = np.random.default_rng(83)
    for _ in range(20):
        c = 100 + np.cumsum(rng.normal(0, 1, 600))
        o = np.concatenate([[c[0]], c[:-1]])
        h = np.maximum(o, c) + rng.uniform(0, 0.6, 600)
        lo = np.minimum(o, c) - rng.uniform(0, 0.6, 600)
        for rule in ("shape", "size"):
            atr = _atr_simple(h, lo, c)
            for e in external_structure(o, h, lo, c, "close", rule=rule):
                k, j = e["broken"], e["j"]
                if k < 20:                                    # warm-up range edges are not swings
                    continue
                hh, ll = (h, lo) if e["dir"] == 1 else (-lo, -h)
                assert hh[k - 3:k].max() < hh[k] and j - k >= 4 and hh[k + 1:k + 4].max() < hh[k]
                if rule == "size":                            # the move out of the swing before the break, or into it
                    out = hh[k] - ll[k + 1:j].min()
                    into = hh[k] - ll[:k + 1][-200:].min()
                    assert out >= atr[k] or into >= atr[k]


def _gu():
    d = pd.read_csv(DATA, parse_dates=["time"]).set_index("time")
    return d


def test_gu_9_dec_h1_mss_stands_under_every_rule():
    d = _gu()
    o, h, lo, c = (d[k].to_numpy() for k in ("open", "high", "low", "close"))
    t = [x.strftime("%m-%d %H:%M") for x in d.index]
    for rule in (None, "shape", "size"):
        e = external_structure(o, h, lo, c, "close", rule=rule)[-1]
        assert (e["kind"], e["dir"], t[e["j"]], t[e["broken"]]) == ("MSS", -1, "12-09 06:00", "12-08 22:00")


def test_gu_9_dec_h4_mss_is_not_a_swing_under_the_shape_rule():
    d = _gu()
    H4 = d.resample("4h").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    o, h, lo, c = (H4[k].to_numpy() for k in ("open", "high", "low", "close"))
    t = [x.strftime("%m-%d %H:%M") for x in H4.index]
    live = external_structure(o, h, lo, c, "close")
    assert [(e["kind"], e["dir"], t[e["j"]]) for e in live[-2:]] == [("MSS", 1, "12-04 12:00"), ("BOS", 1, "12-08 16:00")]
    shape = external_structure(o, h, lo, c, "close", rule="shape")
    assert shape[-1]["dir"] == -1                             # 3 Dec 12:00 high had only 2 lower highs before it


class _Mkt:
    def __init__(self, H4):
        self.frames = {"H4": H4}


def test_pullback_poi_rule(monkeypatch):
    idx = pd.date_range("2026-12-01", periods=30, freq="4h", tz="UTC")
    H4 = pd.DataFrame({"open": 1.0, "high": 1.01, "low": 0.99, "close": 1.0}, index=idx)
    H4["close_time_utc"] = idx + pd.Timedelta("4h")
    ns = lambda i: int(H4["close_time_utc"].iloc[i].value)  # noqa: E731
    Z = pd.DataFrame([(ns(5), 1.020, 1.030, -1, "FVG"), (ns(6), 1.040, 1.050, -1, "OB"), (ns(7), 0.950, 0.960, 1, "OB")],
                     columns=["created", "lo", "hi", "dir", "type"])
    tr = {"D1": -1, "H4": 1}
    monkeypatch.setattr(smc_live, "trend", lambda mkt, tf, t: tr[tf])
    m, t = _Mkt(H4), ns(20)
    assert smc_live.pullback_poi(m, -1, t, 1.025, 1.028, Z)["type"] == "FVG"    # sell from an H4 sell FVG: allowed
    assert smc_live.pullback_poi(m, -1, t, 1.031, 1.039, Z) is False             # between zones: dropped
    assert smc_live.pullback_poi(m, -1, t, 0.951, 0.955, Z) is False             # only a buy zone there: dropped
    assert smc_live.pullback_poi(m, -1, ns(5) - 1, 1.025, 1.028, Z) is False     # zone not made yet
    H4.iloc[10, H4.columns.get_loc("close")] = 1.031                            # an H4 close above the FVG
    assert smc_live.pullback_poi(_Mkt(H4), -1, t, 1.025, 1.028, Z) is False
    tr["H4"] = -1                                                              # D1 and H4 agree: rule not used
    assert smc_live.pullback_poi(m, -1, t, 1.031, 1.039, Z) is None
    tr["D1"], tr["H4"] = 1, -1                                                 # buy in an H4 pullback: mirror
    assert smc_live.pullback_poi(m, 1, t, 0.952, 0.955, Z)["type"] == "OB"


def test_gu_9_dec_card_zone_is_not_at_an_h4_sell_zone(monkeypatch):
    d = _gu()
    H4 = d.resample("4h").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    H4["close_time_utc"] = H4.index + pd.Timedelta("4h")
    monkeypatch.setattr(smc_live, "trend", lambda mkt, tf, t: {"D1": -1, "H4": 1}[tf])
    t = int(pd.Timestamp("2026-12-09 07:00", tz="UTC").value)
    # the IRL/ERL short's order block was 1.30169-1.30248; the nearest H4 sell zones sat above (1.30301+) or below
    assert smc_live.pullback_poi(_Mkt(H4), -1, t, 1.30169, 1.30248, htf_zones(H4, "H4")) is False
