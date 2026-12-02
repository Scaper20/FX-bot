"""The live reversal strategy (engine/reversal_live.py, spec v75, watch only) on the v75 hand-built candles: the card
matches the backtest rule, only appears against the D1 trend, is never recommended and is never emailed."""
import pandas as pd
import pytest

from engine import reversal_live as RL
from engine.reversal import setups
from engine.setups import Market
from tests.v74_synth import resample_from
from tests.v75_synth import build
from web import alerts

SP = 0.01


def market(F, now):
    base = F["M15"][["open", "high", "low", "close"]].assign(m1_count=15)
    fr = dict(F, M5=F["M15"].assign(m1_count=15), D1=resample_from(base, "D1", "utc0"))
    fr["M15"] = fr["M15"].assign(m1_count=15)
    fr = {tf: df[df["close_time_utc"] <= now] for tf, df in fr.items()}
    m = Market(None, frames=fr)
    m.live, m.now_ns, m.last_time = True, int(now.value), now
    return m


def expected(F):
    return [x for x in setups(F["H4"], F["H1"], F["M15"], SP, 1, "none") if x["target_type"] == "range"]


@pytest.fixture
def setup_and_now():
    F = build()
    x = expected(F)[0]
    return F, x, pd.Timestamp(int(x["t_order"]), tz="UTC")


def test_card_against_the_d1_trend(monkeypatch, setup_and_now):
    F, x, now = setup_and_now
    monkeypatch.setattr(RL, "trend", lambda mkt, tf, t: -1)          # D1 down: a buy turns against it
    cards = RL.scan_reversal_pair(market(F, now), "GBPUSD", SP)
    assert len(cards) == 1
    c, op = cards[0], cards[0]["options"][0]
    assert c["strategy"] == "reversal" and c["direction"] == "long"
    assert op["entry"] == pytest.approx(x["entry"]) and op["stop"] == pytest.approx(x["stop"])
    assert op["target"] == pytest.approx(x["tgt"])
    assert c["smc"]["zone"]["low"] <= op["entry"] <= c["smc"]["zone"]["high"]
    assert not c["recommended"] and not op["recommended"] and op["rules_failed"] == ["strategy watch only"]
    assert op["order"]["entry"] == pytest.approx(-op["entry"])        # tracker works in mirrored prices for buys
    for flt in (False, True):                                         # never emailed, even with filtered alerts on
        assert not alerts.wanted(c, alerts.prefs({"alerts": {"filtered": flt, "reversal": True}}))


def test_no_card_with_the_d1_trend_or_when_old(monkeypatch, setup_and_now):
    F, x, now = setup_and_now
    monkeypatch.setattr(RL, "trend", lambda mkt, tf, t: 1)
    assert RL.scan_reversal_pair(market(F, now), "GBPUSD", SP) == []
    monkeypatch.setattr(RL, "trend", lambda mkt, tf, t: -1)
    later = now + pd.Timedelta(hours=RL.RECENT + 1)
    assert RL.scan_reversal_pair(market(F, later), "GBPUSD", SP) == []


def test_no_card_before_the_decision(monkeypatch, setup_and_now):
    F, x, now = setup_and_now
    monkeypatch.setattr(RL, "trend", lambda mkt, tf, t: -1)
    assert RL.scan_reversal_pair(market(F, now - pd.Timedelta(hours=1)), "GBPUSD", SP) == []
