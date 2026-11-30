import numpy as np
import pandas as pd
import pytest

from engine import config as K
from engine import structure as S
from engine.candles import clean, load_m1_csv
from engine.setups import Market, find_orders
from engine.simulate import simulate


def arr(*rows):
    """rows of (o, h, l, c) -> four arrays"""
    a = np.array(rows, float)
    return a[:, 0], a[:, 1], a[:, 2], a[:, 3]


# ------------------------------------------------------------ structure

def test_bear_fvg():
    o, h, l, c = arr((10, 11, 9.5, 10.8), (10.8, 10.9, 8, 8.2), (8.2, 9.0, 7.5, 7.8))
    assert S.bear_fvg_at(h, l, 0) == (9.0, 9.5)
    o, h, l, c = arr((10, 11, 9.5, 10.8), (10.8, 10.9, 8, 8.2), (8.2, 9.6, 7.5, 7.8))
    assert S.bear_fvg_at(h, l, 0) is None


def test_cisd_uses_open_of_first_up_candle_in_run():
    #            down          up(run start)    up             up (top)        down          down (closes below 10.0)
    o, h, l, c = arr((11, 11.2, 9.8, 10.1), (10.0, 10.6, 9.9, 10.5), (10.5, 11, 10.4, 10.9),
                     (10.9, 12, 10.8, 11.8), (11.8, 11.9, 10.6, 10.7), (10.7, 10.8, 9.5, 9.7))
    assert S.cisd_level(o, c, top=3) == (10.0, 3)
    assert S.first_cisd(o, c, top=3, end=6) == 5
    assert S.first_cisd(o, c, top=3, end=5) == -1      # not visible before candle 5 exists


def test_swing_low_needs_confirmation():
    l = np.array([5, 4, 3, 4, 5, 6.0])
    assert S.last_swing_low(l, known_by=4, n=2, lookback=10) == 2
    assert S.last_swing_low(l, known_by=3, n=2, lookback=10) == -1   # candle 4 not closed yet


def test_mss_breaks_swing_low_formed_before_high():
    l = np.array([5, 4, 3, 4, 5, 6, 7, 6, 4, 2.5])
    c = l + 0.5
    c[9] = 2.8
    # swing low 3 at idx 2, high at idx 6, close 2.8 at idx 9 < 3 -> MSS at 9
    assert S.first_mss(l, c, top=6, end=9, n=2) == -1
    assert S.first_mss(l, c, top=6, end=10, n=2) == 9


def test_fresh_a_level_wick_and_body_rules():
    #   up then down -> A-level at 10.0 (close of candle 0)
    o, h, l, c = arr((9, 10.1, 8.9, 10.0), (10.0, 10.0, 9.0, 9.2), (9.2, 9.5, 9.0, 9.3), (9.3, 9.6, 9.1, 9.4))
    assert S.fresh_a_levels(o, h, l, c, i_range=3, lookback=10) == [10.0]
    h2 = h.copy(); h2[3] = 10.05                     # wick touches -> unfresh
    assert S.fresh_a_levels(o, h2, l, c, i_range=3, lookback=10) == []
    o3, c3 = o.copy(), c.copy(); h3 = h2.copy()
    o3 = np.append(o3, 9.4); h3 = np.append(h3, 10.6); l3 = np.append(l, 9.3); c3 = np.append(c3, 10.5)  # body crosses
    assert S.fresh_a_levels(o3, h3, l3, c3, i_range=4, lookback=10) == [10.0]


# ------------------------------------------------------------ simulator

def run_sim(h, l, c, **kw):
    h, l, c = (np.array(x, float) for x in (h, l, c))
    base = dict(entry=10.0, market=False, stop=11.0, targets={"T1": 9.0, "T2": 7.0, "T3": None}, t1=9.0,
                fill_shift=0.0, exit_shift=0.0)
    base.update(kw)
    return simulate(h, l, c, 0, len(h), lambda f: len(h), **base)


def test_stop_counts_when_stop_and_target_in_same_candle():
    r = run_sim([10.1, 11.5], [9.9, 6.0], [10, 8])
    assert r["results"]["M1_T2"]["reason"] == "stop" and r["results"]["M1_T2"]["R"] == -1


def test_fill_candle_only_checks_stop():
    r = run_sim([10.2, 9.5], [6.5, 8.5], [9, 9])      # target 7 touched on fill candle: ignored
    assert r["results"]["M1_T2"]["reason"] == "time"
    r = run_sim([11.2], [9.9], [10])                  # stop on fill candle counts
    assert r["results"]["M1_T2"]["reason"] == "stop"


def test_pending_cancelled_if_t1_reached_first():
    r = run_sim([9.5, 10.5], [8.9, 9.5], [9, 10])
    assert r["status"] == "cancelled"


def test_spread_shifts_stop_for_shorts():
    r = run_sim([10.1, 10.95, 9], [9.9, 9.9, 6.9], [10, 10, 7], exit_shift=0.1)
    assert r["results"]["M1_T2"]["reason"] == "stop"          # ask = 10.95 + 0.1 >= 11
    r = run_sim([10.1, 10.85, 9], [9.9, 9.9, 6.85], [10, 10, 7], exit_shift=0.1)
    assert r["results"]["M1_T2"]["reason"] == "target"


def test_half_off_then_breakeven():
    r = run_sim([10.1, 9.5, 10.2], [9.9, 8.9, 9.5], [10, 9, 10])
    m2 = r["results"]["M2_T2"]
    assert m2["reason"] == "breakeven" and m2["R"] == pytest.approx(0.5)


def test_market_entry_long_pays_spread():
    # short space; long real -> fill_shift = spread. Market entry at close 10 becomes 9.9
    r = run_sim([10, 9.5], [10, 6.9], [10, 7], market=True, fill_shift=0.1, entry=10.0)
    assert r["entry_px"] == pytest.approx(9.9)


# ------------------------------------------------------------ setups on real data

@pytest.fixture(scope="module")
def gbp():
    m1, _ = clean(load_m1_csv(K.PAIRS["GBPUSD"]["file"]))
    return m1[m1.index < "2022-02-15"]


def _sample_orders(mkt, n=25):
    found = []
    R = mkt.view[("H4", False)]
    for i in range(30, len(R.o)):
        for mir in (False, True):
            orders, _ = find_orders(mkt, "H4", "M15", i, 1, mir, 0.0001)
            if orders:
                found.append((i, mir, orders))
        if len(found) >= n:
            break
    return found


def test_no_look_ahead_future_prices_do_not_change_setups(gbp):
    mkt = Market(gbp, data_end=pd.Timestamp("2022-02-15", tz="UTC"))
    rng = np.random.default_rng(0)
    for i, mir, orders in _sample_orders(mkt, 8):
        t_dec = orders[0]["decision_time"]
        mut = gbp.copy()
        after = mut.index >= t_dec
        f = rng.uniform(0.97, 1.03, after.sum())
        for col in ("open", "high", "low", "close"):
            mut.loc[after, col] = mut.loc[after, col] * f
        mut["high"] = mut[["open", "high", "low", "close"]].max(axis=1)
        mut["low"] = mut[["open", "high", "low", "close"]].min(axis=1)
        mkt2 = Market(mut, data_end=pd.Timestamp("2022-02-15", tz="UTC"))
        orders2, _ = find_orders(mkt2, "H4", "M15", i, 1, mir, 0.0001)
        key = lambda o: (o["trigger"], o["entry_type"], o["stop_type"], round(o["entry"], 6), round(o["stop"], 6),
                         o["decision_time"], o["has_fvg"], o["has_ob"], o["htf_fvg"], o["msnr"], o["mtf_mss"],
                         o["trend_struct"], o["trend_ema"], o["session"], round(o["sweep_ratio"], 6))
        first = sorted(key(o) for o in orders if o["decision_time"] == t_dec)
        again = sorted(key(o) for o in orders2 if o["decision_time"] == t_dec)
        assert first == again


def test_mirror_symmetry(gbp):
    """A long setup on real prices = the same short setup on upside-down prices."""
    flip = gbp.copy()
    flip["open"], flip["close"] = -gbp["open"] + 3, -gbp["close"] + 3
    flip["high"], flip["low"] = -gbp["low"] + 3, -gbp["high"] + 3
    end = pd.Timestamp("2022-02-15", tz="UTC")
    a, b = Market(gbp, end), Market(flip, end)
    n = 0
    R = a.view[("H4", False)]
    for i in range(30, len(R.o)):
        oa, _ = find_orders(a, "H4", "M15", i, 1, True, 0.0001)
        ob, _ = find_orders(b, "H4", "M15", i, 1, False, 0.0001)
        assert [(o["entry_type"], o["stop_type"], o["trigger"]) for o in oa] == \
               [(o["entry_type"], o["stop_type"], o["trigger"]) for o in ob]
        n += len(oa)
    assert n > 0


def test_time_stop_counts_trading_candles_not_weekend_hours(gbp):
    """A trade decided at Friday's close must still run into the next week."""
    from engine.setups import simulate_order
    mkt = Market(gbp, data_end=pd.Timestamp("2022-02-15", tz="UTC"))
    M = mkt.view[("M1", False)]
    fri_close = pd.Timestamp("2022-01-14 22:00", tz="UTC").value      # last minute closes 22:00 UTC
    order = dict(t_dec=fri_close, t_end={1: fri_close, 2: fri_close}, entry=float(M.c[np.searchsorted(M.t_close, fri_close) - 1]),
                 market=True, stop=10.0, targets={"T1": 0.1, "T2": 0.05, "T3": None})
    out = simulate_order(mkt, order, "H4", False, 0.0001)
    exit_t = pd.Timestamp(out["results"]["M1_T2"]["exit_time"], tz="UTC")
    assert out["results"]["M1_T2"]["reason"] == "time"
    assert exit_t >= pd.Timestamp("2022-01-17 10:00", tz="UTC")   # ~5 H4 candles after Sunday open


def test_structure_direction_flips_on_swing_breaks():
    # swing high 12 at idx 2 (confirmed idx 4); close 13 at idx 6 -> up.
    # swing low 9 at idx 8 (confirmed idx 10); close 8.5 at idx 12 -> down.
    h = np.array([10, 11, 12, 11, 10.5, 11, 13.5, 12, 11, 12, 12.5, 11, 10.0])
    l = np.array([9.5, 10, 11, 10, 10.2, 10, 12.5, 11, 9.0, 10, 11, 10, 8.0])
    c = np.array([10, 10.5, 11.5, 10.5, 10.4, 10.8, 13.0, 11.5, 9.5, 11, 12, 10.5, 8.5])
    d = S.structure_direction(h, l, c, n=2)
    assert d[5] == 0 and d[6] == 1 and d[11] == 1 and d[12] == -1


def test_session_flags_follow_daylight_saving():
    from engine.sessions import friday_late, session_flags
    ts = lambda s: pd.Timestamp(s, tz="UTC")
    assert session_flags(ts("2024-01-10 07:30")) == "london"      # winter: London 07:00 = 07:00 UTC
    assert session_flags(ts("2024-01-10 14:00")) == "overlap"     # NY 09:00
    assert session_flags(ts("2024-01-10 19:00")) == "newyork"     # NY 14:00, London closed
    assert session_flags(ts("2024-07-10 06:30")) == "london"      # summer: London 07:30 BST
    assert session_flags(ts("2024-07-10 02:00")) == ""
    assert friday_late(ts("2024-01-12 20:30")) and not friday_late(ts("2024-01-11 20:30"))


# ------------------------------------------------------------ live market

def _frames_from_m1(m1, now):
    from engine.candles import resample
    past = m1[m1.index < now]
    return {tf: resample(past, tf, "utc0")[["open", "high", "low", "close"]] for tf in ("H1", "M15", "M5")}


def test_live_market_finds_the_same_setups_as_backtest_market(gbp):
    """Same engine code, live inputs (H1/M15/M5 only) -> same orders as the 1-minute backtest market."""
    now = pd.Timestamp("2022-02-10 14:00", tz="UTC")
    a = Market(gbp, data_end=now)
    b = Market.from_frames(_frames_from_m1(gbp, now), now)
    n = 0
    for range_tf, etf in (("H4", "M15"), ("H4", "M5"), ("D1", "H1")):
        R = a.view[(range_tf, False)]
        assert len(R.o) == len(b.view[(range_tf, False)].o)
        for i in range(len(R.o) - 40, len(R.o) - 3):
            for mir in (False, True):
                oa, ra = find_orders(a, range_tf, etf, i, 1, mir, 0.0001)
                ob, rb = find_orders(b, range_tf, etf, i, 1, mir, 0.0001)
                ka = [(o["trigger"], o["entry_type"], o["stop_type"], round(o["entry"], 6), round(o["stop"], 6),
                       o["decision_time"], o["htf_fvg"], o["trend_struct"]) for o in oa]
                kb = [(o["trigger"], o["entry_type"], o["stop_type"], round(o["entry"], 6), round(o["stop"], 6),
                       o["decision_time"], o["htf_fvg"], o["trend_struct"]) for o in ob]
                assert ka == kb
                n += len(oa)
    assert n > 0


def test_live_reasons_waiting_and_projected_window(gbp):
    from engine.calendar import next_closes
    # Friday H4 candle closing 20:00 UTC -> next H4 closes are Fri 24:00 (market closes 22:00) and Sun 24:00
    fri = pd.Timestamp("2022-01-14 20:00", tz="UTC").value
    nxt = [pd.Timestamp(x, tz="UTC") for x in next_closes("H4", fri, 2)]
    assert nxt == [pd.Timestamp("2022-01-15 00:00", tz="UTC"), pd.Timestamp("2022-01-17 00:00", tz="UTC")]
    d1 = [pd.Timestamp(x, tz="UTC") for x in next_closes("D1", pd.Timestamp("2022-01-15 00:00", tz="UTC").value, 2)]
    assert d1 == [pd.Timestamp("2022-01-17 00:00", tz="UTC"), pd.Timestamp("2022-01-18 00:00", tz="UTC")]


def test_track_order_reports_pending_then_final(gbp):
    from engine.setups import track_order
    full = Market(gbp, data_end=pd.Timestamp("2022-02-15", tz="UTC"))
    R = full.view[("H4", False)]
    for i in range(30, len(R.o) - 10):
        orders, _ = find_orders(full, "H4", "M15", i, 1, False, 0.0001)
        lim = [o for o in orders if not o["market"]]
        if lim:
            o = lim[0]
            break
    early = Market(gbp, data_end=pd.Timestamp(o["t_dec"], tz="UTC") + pd.Timedelta("5min"))
    st = track_order(early, o, "H4", False, 0.0001)
    assert st["status"] in ("pending", "filled")
    final = track_order(full, o, "H4", False, 0.0001)
    assert final["status"] in ("filled", "expired", "cancelled")
    if final["status"] == "filled":
        assert all(r["state"] in ("stop", "target", "breakeven", "time") for r in final["results"].values())


def test_crt_close_must_be_inside_c1_body(monkeypatch):
    from engine import config as K
    o, c = np.array([10.0]), np.array([12.0])           # C1 body 10-12, wick 9-14
    h, l = np.array([14.0]), np.array([9.0])
    assert S.crt_inside(o, h, l, c, 0, 11.0)             # inside the body
    assert not S.crt_inside(o, h, l, c, 0, 13.0)         # inside the wick only: not a CRT (Ore, 23 Nov 2026)
    assert not S.crt_inside(o, h, l, c, 0, 9.5)
    monkeypatch.setattr(K, "CRT_CLOSE", "range")         # old, looser rule still available for comparison
    assert S.crt_inside(o, h, l, c, 0, 13.0)


def _flat_market(drop_to=None):
    """Synthetic live market: flat GBP/USD around 1.3000 on M5 for 3 weekdays, optionally dipping to drop_to."""
    idx = pd.date_range("2026-11-23 00:00", "2026-11-25 23:55", freq="5min", tz="UTC")
    px = np.full(len(idx), 1.3000)
    lo = px - 0.0005
    if drop_to is not None:
        lo[len(idx) // 2] = drop_to                      # one candle dips mid-way, no candle goes up to the entry
    m5 = pd.DataFrame({"open": px, "high": px + 0.0005, "low": lo, "close": px}, index=idx)
    agg = {"open": "first", "high": "max", "low": "min", "close": "last"}
    frames = {"M5": m5, "M15": m5.resample("15min").agg(agg), "H1": m5.resample("1h").agg(agg)}
    return Market.from_frames(frames, idx[-1] + pd.Timedelta("5min"))


def _short_order(t1, t2):
    t_dec = pd.Timestamp("2026-11-23 01:00", tz="UTC").value
    far = pd.Timestamp("2026-12-04", tz="UTC").value
    return {"t_dec": t_dec, "t_end": {1: far, 2: far}, "entry": 1.3020, "stop": 1.3040, "market": False,
            "targets": {"T1": t1, "T2": t2}, "hold_tf": "D1", "hold_n": 5}


def test_tracker_cancels_at_50_percent_before_any_fill():
    # Live audit 30 Nov 2026: the CRT cancel level reached while the limit is unfilled -> cancelled now,
    # not 'waiting for fill' until the window ends.
    from engine.setups import track_order
    o = _short_order(t1=1.2960, t2=1.2940)
    assert track_order(_flat_market(), o, "H4", False, 0.0001)["status"] == "pending"
    assert track_order(_flat_market(drop_to=1.2950), o, "H4", False, 0.0001)["status"] == "cancelled"


def test_tracker_flags_target_reached_before_fill_for_smc_orders():
    # Smart-money orders keep their limit when price reaches the target first (spec v48), but the card says so.
    from engine.setups import track_order
    o = _short_order(t1=1.3020 - 1000 * 0.002, t2=1.2960)
    st = track_order(_flat_market(drop_to=1.2950), o, "H4", False, 0.0001)
    assert st["status"] == "pending" and st.get("target_seen") is True
    assert not track_order(_flat_market(), o, "H4", False, 0.0001).get("target_seen")


def test_dedupe_cards_keeps_one_copy_of_the_same_order():
    from engine.live import dedupe_cards
    op = {"id": "M5-CISD-E4-S1a-M1_T3", "entry_tf": "M5", "entry": 1.2, "stop": 1.21, "decision_time": "2025-01-01T12:00:00+00:00"}
    k1 = {"id": "A-k1", "k": 1, "direction": "short", "best": op["id"], "options": [dict(op)]}
    k2 = {"id": "A-k2", "k": 2, "direction": "short", "best": op["id"], "options": [dict(op)]}
    other = {"id": "B-k2", "k": 2, "direction": "short", "best": op["id"], "options": [dict(op, entry=1.19)]}
    out = dedupe_cards([k2, other, k1])
    assert [c["id"] for c in out] == ["A-k1", "B-k2"]
    armed = {"id": "C-k1", "k": 1, "direction": "long", "best": None, "options": []}
    assert dedupe_cards([armed, armed.copy()]) == [armed, armed]


def _crt_order(**kw):
    import pandas as pd
    o = {"stop_type": "S1a", "entry": 1.0, "stop": 1.01, "targets": {"T1": 0.99, "T2": 0.96, "T3": None},
         "rr": {"T1": 0.9, "T2": 3.5, "T3": None}, "trigger": "CISD", "entry_type": "E4", "market": False,
         "decision_time": pd.Timestamp("2025-03-04 10:00", tz="UTC"), "session": "london", "killzone": "london",
         "friday_late": False, "t_dec": 1, "t_end": {1: 2, 2: 3}, "htf_fvg": False, "htf_ob": False,
         "trend_struct": "with", "has_fvg": True}
    o.update(kw)
    return o


def test_crt_rules_spec_v60_fvg_and_spread_cap():
    from engine.live import _options
    ok = _options("GBPUSD", "H4", "M5", _crt_order(), False, 0.0001)
    assert ok and all(op["recommended"] and op["rules"]["fvg_ok"] and op["rules"]["cost_ok"] for op in ok)
    no_fvg = _options("GBPUSD", "H4", "M5", _crt_order(has_fvg=False), False, 0.0001)
    assert no_fvg and not any(op["recommended"] for op in no_fvg)
    # spread 0.004 on a 0.01 stop = 40% of the risk
    tight = _options("GBPUSD", "H4", "M5", _crt_order(rr={"T1": 0.9, "T2": 3.1, "T3": None}), False, 0.004)
    assert tight and not any(op["recommended"] or op["rules"]["cost_ok"] for op in tight)


def test_rules_failed_words():
    from engine.live import rules_failed
    assert rules_failed({"session_ok": True, "fvg_ok": False, "cost_ok": False, "pair_ok": True}) == \
        ["no FVG in the entry move", "spread over 30% of the risk"]


def test_paused_strategies_are_listed():
    from engine.strategies import STRATEGIES
    assert STRATEGIES["toni"].get("paused") and STRATEGIES["smc_ob"].get("paused")
    assert not any(STRATEGIES[k].get("paused") for k in ("crt", "irl_erl", "lingard", "ore_poi"))
