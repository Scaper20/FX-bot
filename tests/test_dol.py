"""Spec v76: draws on liquidity (engine/dol.py) and the killzone trigger (backtest/dol_v76.py), on hand-built candles."""
import numpy as np
import pandas as pd

from engine import dol


def frame(rows, start="2025-03-03 00:00", freq="1h"):
    """rows: (open, high, low, close); index = open time (UTC), close_time_utc = open + freq."""
    idx = pd.date_range(start, periods=len(rows), freq=freq, tz="UTC")
    F = pd.DataFrame(rows, columns=["open", "high", "low", "close"], index=idx, dtype=float)
    F["close_time_utc"] = idx + pd.Timedelta(freq)
    return F


def ns(s):
    return pd.Timestamp(s, tz="UTC").value


def test_first_reach_matches_brute_force():
    rng = np.random.default_rng(1)
    v = rng.normal(size=500).cumsum()
    st = rng.integers(0, 500, 300)
    thr = v[st] + rng.uniform(0, 5, 300)
    got = dol._first_reach(v, st, thr)
    for s, t, g in zip(st, thr, got):
        hit = np.flatnonzero(v[s:] >= t)
        assert g == (s + hit[0] if len(hit) else 500)


def test_fvg_pool_lives_until_price_trades_up_to_its_near_edge():
    # bearish gap: candle 1 low 1.10, candle 3 high 1.09 -> pool above at 1.09
    rows = [(1.11, 1.12, 1.10, 1.105), (1.10, 1.10, 1.08, 1.085), (1.085, 1.09, 1.07, 1.075),
            (1.075, 1.08, 1.07, 1.075), (1.075, 1.0899, 1.07, 1.08), (1.08, 1.091, 1.07, 1.08)]
    F = frame(rows)
    rows_ = dol.fvg_pools(F, "H1")
    assert [(r[0], r[1]) for r in rows_] == [(1.09, 1)]
    P = dol.Pools(rows_, F)
    t3, t5 = int(F["close_time_utc"].iloc[2].value), int(F["close_time_utc"].iloc[4].value)
    assert P.nearest(t3, 1.075, 1)["level"] == 1.09              # known at the close of the third candle
    assert P.nearest(t3 - 1, 1.075, 1) is None                  # not before
    assert P.nearest(t5, 1.08, 1)["level"] == 1.09              # 1.0899 did not reach it
    assert P.nearest(t5 + 3600 * 10**9, 1.08, 1) is None        # the sixth candle traded to 1.091


def test_equal_highs_need_tolerance_and_nothing_higher_between():
    base = [(1.0, 1.01, 0.99, 1.0)] * 16                        # ATR 0.02 -> tolerance 0.002
    sw = lambda h: [(1.0, 1.01, 0.99, 1.0), (1.0, h, 0.99, 1.0), (1.0, 1.01, 0.99, 1.0)]  # noqa: E731
    F = frame(base + sw(1.050) + sw(1.051) + [(1.0, 1.01, 0.99, 1.0)])
    eq = [r for r in dol.eq_pools(F, "H1") if r[1] == 1]
    assert len(eq) == 1 and eq[0][0] == 1.051
    assert eq[0][2] == int(F["close_time_utc"].iloc[21].value)   # known when the second swing is confirmed
    F2 = frame(base + sw(1.050) + sw(1.060) + sw(1.051) + [(1.0, 1.01, 0.99, 1.0)])
    eq2 = [r for r in dol.eq_pools(F2, "H1") if r[1] == 1]
    assert eq2 == []                                            # 1.060 between them; 1.050 vs 1.060 too far apart
    F3 = frame(base + sw(1.050) + sw(1.056) + [(1.0, 1.01, 0.99, 1.0)])
    assert [r for r in dol.eq_pools(F3, "H1") if r[1] == 1] == []   # 0.006 apart > 0.1 ATR


def test_previous_day_expires_with_the_next_day():
    D = frame([(1.0, 1.02, 0.98, 1.0), (1.0, 1.01, 0.99, 1.0), (1.0, 1.01, 0.99, 1.0)], "2025-03-03", "1D")
    P = dol.Pools(dol.prev_range_pools(D, "PD"), D)
    assert P.nearest(ns("2025-03-04 12:00"), 1.0, 1)["level"] == 1.02
    assert P.nearest(ns("2025-03-05 12:00"), 1.0, 1)["level"] == 1.01      # Monday's high gone after Tuesday


def test_session_high_known_at_session_end_and_lasts_24h():
    # M5 candles 06:00-13:00 UTC on Mon 3 Mar 2025 (London = UTC in March before the clock change)
    idx = pd.date_range("2025-03-03 06:00", "2025-03-03 13:00", freq="5min", tz="UTC", inclusive="left")
    hi = np.where((idx.hour >= 7) & (idx.hour < 12), 1.01, 1.005)
    hi[(idx.hour == 9) & (idx.minute == 0)] = 1.03
    B = pd.DataFrame({"open": 1.0, "high": hi, "low": 0.99, "close": 1.0}, index=idx)
    B["close_time_utc"] = idx + pd.Timedelta("5min")
    lon = [r for r in dol.session_pools(B) if r[4] == "London" and r[1] == 1]
    assert len(lon) == 1 and lon[0][0] == 1.03 and lon[0][2] == ns("2025-03-03 12:00")
    assert lon[0][3] == ns("2025-03-04 12:00")
    cut = B[B["close_time_utc"] <= pd.Timestamp("2025-03-03 11:00", tz="UTC")]
    assert not [r for r in dol.session_pools(cut) if r[4] == "London"]    # unfinished session not used


def test_weekend_and_daily_opening_gaps():
    a = pd.date_range("2025-03-07 20:00", "2025-03-07 22:00", freq="5min", tz="UTC", inclusive="left")
    b = pd.date_range("2025-03-09 22:00", "2025-03-10 01:00", freq="5min", tz="UTC", inclusive="left")
    B = pd.DataFrame({"open": np.r_[np.full(len(a), 1.0), np.full(len(b), 1.02)],
                      "high": np.r_[np.full(len(a), 1.001), np.full(len(b), 1.021)],
                      "low": np.r_[np.full(len(a), 0.999), np.full(len(b), 1.019)],
                      "close": np.r_[np.full(len(a), 1.0), np.full(len(b), 1.02)]}, index=a.append(b))
    B["close_time_utc"] = B.index + pd.Timedelta("5min")
    g = dol.gap_pools(B, 0.0001)
    assert [(r[4], r[0], r[1]) for r in g] == [("NWOG", 1.02, -1)]       # gap up -> below price, near edge 1.02
    assert dol.gap_pools(B, 0.05) == []                                    # smaller than 1 spread: ignored
    # NDOG: Tuesday 17:00 NY = 21:00 UTC; the 18:00 NY candle opens 0.01 higher
    idx = pd.date_range("2025-03-11 19:00", "2025-03-11 23:00", freq="5min", tz="UTC", inclusive="left")
    px = np.where(idx >= pd.Timestamp("2025-03-11 22:00", tz="UTC"), 1.01, 1.0)
    C = pd.DataFrame({"open": px, "high": px + 0.0005, "low": px - 0.0005, "close": px}, index=idx)
    C["close_time_utc"] = idx + pd.Timedelta("5min")
    g = dol.gap_pools(C, 0.0001)
    assert [(r[4], r[0], r[1]) for r in g] == [("NDOG", 1.01, -1)]


def test_keep_last_five_gaps():
    rows = [(1.0 + i, 1, i * 10, dol.NEVER, "NDOG", "", False) for i in range(7)]
    kept = dol._keep_last(rows)
    assert kept[0][3] == 50 and kept[1][3] == 60 and kept[2][3] == dol.NEVER


def test_no_future_candles_used():
    rng = np.random.default_rng(3)
    n = 3000
    c = 1.2 + rng.normal(0, 0.0004, n).cumsum()
    o = np.r_[c[0], c[:-1]]
    h = np.maximum(o, c) + rng.uniform(0, 0.0004, n)
    lo = np.minimum(o, c) - rng.uniform(0, 0.0004, n)
    M5 = frame(np.c_[o, h, lo, c], "2025-03-03 00:00", "5min")
    from engine.candles import resample_from
    fr = lambda B: {tf: resample_from(B, tf, "utc0") for tf in ("M15", "H1", "H4", "D1")}  # noqa: E731
    full = dol.build(fr(M5), M5, M5, 0.0001)
    for t in M5["close_time_utc"].iloc[[700, 1500, 2600]]:
        cut = M5[M5["close_time_utc"] <= t]
        part = dol.build(fr(cut), cut, cut, 0.0001)
        px = float(cut["close"].iloc[-1])
        for side in (1, -1):
            for md in (0.0, 0.002):
                a, b = full.nearest(int(t.value), px, side, md), part.nearest(int(t.value), px, side, md)
                assert (a is None and b is None) or (a["level"] == b["level"] and a["kind"] == b["kind"])


def test_killzone_trigger_and_mirrored_sell():
    from backtest.dol_v76 import triggers
    # London killzone 07:00-10:00 London = UTC in early March. Flat at 1.1000, a swing high 1.1010 at 07:20,
    # a sweep to 1.0980 at 07:45, then an M5 body close at 1.1015 at 08:00.
    idx = pd.date_range("2025-03-03 06:00", "2025-03-03 09:00", freq="5min", tz="UTC", inclusive="left")
    o = np.full(len(idx), 1.1)
    c, h, lo = o.copy(), o + 0.0003, o - 0.0003
    t = {k: idx.get_loc(pd.Timestamp(f"2025-03-03 {k}", tz="UTC")) for k in ("07:20", "07:45", "08:00")}
    h[t["07:20"]] = 1.1010
    lo[t["07:45"]] = 1.0980
    c[t["08:00"]], h[t["08:00"]] = 1.1015, 1.1016
    M5 = pd.DataFrame({"open": o, "high": h, "low": lo, "close": c}, index=idx)
    M5["close_time_utc"] = idx + pd.Timedelta("5min")
    tr = triggers(M5, 0.0001, 1)
    assert len(tr) == 1
    x = tr[0]
    assert x["swing"] == 1.1010 and x["low"] == 1.0980 and x["entry"] == 1.1015
    assert abs(x["stop"] - (1.0980 - 0.0002)) < 1e-12
    assert x["t_dec"] == ns("2025-03-03 08:05")
    Mm = M5.copy()
    Mm["open"], Mm["close"], Mm["high"], Mm["low"] = 3 - M5["open"], 3 - M5["close"], 3 - M5["low"], 3 - M5["high"]
    sh = triggers(Mm, 0.0001, -1)
    assert len(sh) == 1 and abs(sh[0]["entry"] - (3 - 1.1015)) < 1e-12 and abs(sh[0]["stop"] - (3 - 1.0978)) < 1e-12
    assert triggers(M5, 0.0001, -1) == []
    # the same pattern 4 hours later: the sweep at 11:45 UTC is outside both killzones -> nothing
    late = M5.copy()
    late.index = late.index + pd.Timedelta("4h")
    late["close_time_utc"] = late.index + pd.Timedelta("5min")
    assert triggers(late, 0.0001, 1) == []


def test_sunday_candle_does_not_finish_a_week():
    """Monday morning: the short Sunday candle belongs to the new week, so the previous week stays 'previous'."""
    D = frame([(1.0, 1.02, 0.98, 1.0)] * 5 + [(1.0, 1.005, 0.995, 1.0)], "2025-03-03", "1D")   # Mon-Fri + Sat
    D = D.iloc[:5]
    sun = frame([(1.0, 1.003, 0.997, 1.0)], "2025-03-09", "1D")
    W = dol.finished_weeks(pd.concat([D, sun]))
    assert len(W) == 1 and W["high"].iloc[0] == 1.02
    assert len(dol.finished_weeks(D)) == 1                      # ends on Friday: finished
    assert len(dol.finished_weeks(D.iloc[:3])) == 0             # ends on Wednesday: not finished


def test_lingard_card_dol_target_info():
    from engine.smc_live import _dol_target
    rows = [(1.0300, 1, 0, dol.NEVER, "EQ", "H1", True), (1.0500, 1, 0, dol.NEVER, "FVG", "H4", False),
            (1.0200, 1, 0, dol.NEVER, "London", "", True)]
    F = frame([(1.0, 1.001, 0.999, 1.0)] * 3)
    P = dol.Pools(rows, F)
    t = int(F["close_time_utc"].iloc[-1].value)
    x = _dol_target(P, t, 1.0, 0.01, 1, 0.0)                     # needs >= 1.03: the H1 equal highs
    assert x["level"] == 1.03 and x["rr"] == 3.0 and "H1 equal highs/lows" in x["text"]
    assert _dol_target(P, t, 1.0, 0.02, 1, 0.0) is None          # needs >= 1.06: none
    assert _dol_target(None, t, 1.0, 0.01, 1, 0.0) is None
