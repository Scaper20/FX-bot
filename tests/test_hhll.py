import numpy as np

from engine.hhll import hhll_trend


def _zigzag(points, step=5):
    """Candles walking linearly between turning points (highs = lows + 0.2)."""
    c = np.concatenate([np.linspace(a, b, step, endpoint=False) for a, b in zip(points[:-1], points[1:])] + [[points[-1]]])
    return c + 0.1, c - 0.1, c


def test_higher_highs_and_lows_is_up_lower_is_down():
    h, l, c = _zigzag([10, 14, 12, 16, 14, 18, 16, 19])        # HH + HL
    assert hhll_trend(h, l, c)[-1] == 1
    h, l, c = _zigzag([19, 15, 17, 13, 15, 11, 13, 10])        # LH + LL
    assert hhll_trend(h, l, c)[-1] == -1


def test_close_below_the_last_higher_low_ends_the_uptrend():
    h, l, c = _zigzag([10, 14, 12, 16, 14, 18, 13])    # up, then straight down through the last higher low (14)
    assert hhll_trend(h, l, c, closes=True)[-1] == 0             # sideways until lower highs and lows line up
    assert hhll_trend(h, l, c, closes=False)[-1] == 1            # swings-only still waits for the new swing


def test_no_look_ahead():
    h, l, c = _zigzag([10, 14, 12, 16, 14, 18, 16, 19, 15, 17, 13])
    full = hhll_trend(h, l, c)
    for k in range(5, len(c)):
        assert hhll_trend(h[:k + 1], l[:k + 1], c[:k + 1])[-1] == full[k]


def test_hold_and_break_versions_always_give_a_direction_after_the_first_pattern():
    from engine.hhll import hhll_hold, swing_break_trend
    h, l, c = _zigzag([10, 14, 12, 16, 14, 18, 13])            # up, then a close through the last higher low
    assert hhll_hold(h, l, c)[-1] == 1                           # hold: still up (no lower high yet)
    assert swing_break_trend(h, l, c)[-1] == -1                  # break: the close below the swing low turns it down
    for f in (hhll_hold, swing_break_trend):
        full = f(h, l, c)
        assert all(f(h[:k + 1], l[:k + 1], c[:k + 1])[-1] == full[k] for k in range(len(c)))


def test_weekly_and_monthly_candles_group_days_correctly():
    import pandas as pd
    from engine.htf_bias import monthly, weekly
    idx = pd.DatetimeIndex(["2026-04-26", "2026-04-27", "2026-04-30", "2026-05-01", "2026-05-03", "2026-05-04"], tz="UTC")
    D = pd.DataFrame({"open": [1, 2, 3, 4, 5, 6], "high": [1, 2, 3, 4, 5, 6], "low": [1, 2, 3, 4, 5, 6],
                      "close": [1, 2, 3, 4, 5, 6]}, index=idx, dtype=float)
    D["close_time_utc"] = D.index + pd.Timedelta("1D")
    W = weekly(D)                       # Sun 26 Apr opens the week of Mon 27 Apr; Sun 3 May opens the next week
    assert list(W.index.strftime("%m-%d")) == ["04-27", "05-04"] and list(W["open"]) == [1, 5]
    M = monthly(D)                      # Thu 30 Apr stays in April; Fri 1 May and Sun 3 May are May
    assert list(M["close"]) == [3, 6] and list(M["open"]) == [1, 4]


def test_sentiment_uses_only_finished_weeks_and_gives_info_checks():
    import pandas as pd
    from engine.htf_bias import sentiment, sentiment_checks
    days = pd.bdate_range("2024-01-01", "2026-11-20", tz="UTC")
    import numpy as np
    c = np.linspace(1.0, 2.0, len(days))                       # steady rise: weekly + monthly structure up
    D = pd.DataFrame({"open": c - 0.001, "high": c + 0.002, "low": c - 0.003, "close": c}, index=days)
    D["close_time_utc"] = D.index + pd.Timedelta("1D")
    fri = sentiment(D, pd.Timestamp("2026-11-13 23:00", tz="UTC").value)    # Friday before its close
    sat = sentiment(D, pd.Timestamp("2026-11-14 00:00", tz="UTC").value)    # after the Friday candle closed
    assert fri["W"]["period"] == "2026-11-02" and sat["W"]["period"] == "2026-11-09"
    assert sat["W"]["structure"] == 1 and sat["M"]["structure"] == 1
    ck = sentiment_checks(sat, -1)
    assert [x["group"] for x in ck] == ["Info", "Info"] and not any(x["ok"] for x in ck)
    assert "not a rule" in ck[0]["label"]


def test_crt_weekly_rule_check():
    from engine.htf_bias import sentiment_checks
    s = {"W": {"structure": -1, "last": 0, "period": "2026-11-23"}, "M": {"structure": 1, "last": 0, "period": "2026-10-01"}}
    long_ck = sentiment_checks(s, 1, crt=True)
    assert long_ck[0]["group"] == "Ore" and long_ck[0]["ok"] is False          # long against a weekly downtrend
    assert sentiment_checks(s, -1, crt=True)[0]["ok"] is True
    assert sentiment_checks({"W": {**s["W"], "structure": 0}, "M": s["M"]}, 1, crt=True)[0]["ok"] is True   # no direction


def test_monthly_crt_rule():
    import pandas as pd
    from engine.htf_bias import crt_now, sentiment_checks
    F = pd.DataFrame({"open": [1.00, 1.08], "high": [1.12, 1.15], "low": [0.98, 1.03], "close": [1.10, 1.05]},
                     index=pd.DatetimeIndex(["2026-09-01", "2026-10-01"], tz="UTC"))
    assert crt_now(F) == -1                      # Oct swept Sep's high, closed back inside Sep's body -> down
    F.loc[F.index[1], "close"] = 1.11            # closed above Sep's body: no CRT
    assert crt_now(F) == 0
    s = {"W": {"structure": 0, "last": 0, "period": "x", "crt": 0}, "M": {"structure": 1, "last": 0, "period": "x", "crt": -1}}
    ck = sentiment_checks(s, 1, crt=True)
    m = [c for c in ck if "monthly CRT" in c["label"]][0]
    assert m["group"] == "Ore" and m["ok"] is False                   # a long against a monthly sell CRT
    assert [c for c in sentiment_checks(s, -1, crt=True) if "monthly CRT" in c["label"]][0]["ok"] is True
