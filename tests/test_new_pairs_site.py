"""GBP/AUD, AUD/JPY (28 Nov 2026), EUR/NZD and EUR/CAD (29 Nov) show on the whole site, not only in prop mode;
watched pairs carry the "watch closely" flag, others don't."""
import pandas as pd
import pytest

from engine import config as K
from tests.conftest import login
from web import service

CASES = [("GBPAUD", "2023-02-23 17:00", "GBPAUD-IRL_ERL-202302231700-long"),
         ("AUDJPY", "2023-03-16 13:30", "AUDJPY-ORE_POI-202303161330-short"),
         ("EURNZD", "2023-03-01 14:00", "EURNZD-IRL_ERL-202303011400-long"),
         ("EURCAD", "2023-03-30 11:00", "EURCAD-IRL_ERL-202303301100-long")]


@pytest.mark.parametrize("pair,t,sid", CASES)
def test_new_pair_setup_shows_on_the_site(env, pair, t, sid):
    app, store, clock = env
    clock["now"] = pd.Timestamp(t, tz="UTC")
    service.run_scan(store, app.extensions["feed_factory"](), clock["now"], trigger="test", counts_credits=False)
    s = store.get_setup(sid)
    assert s is not None and s["pair"] == pair                       # logged like any other setup
    c = app.test_client()
    login(c)
    name = K.pair_name(pair)
    home = c.get("/").get_data(as_text=True)
    assert name in home
    page = c.get(f"/setup/{sid}")
    html = page.get_data(as_text=True)
    assert page.status_code == 200 and name in html
    assert ("watch closely" in html) == (pair in K.WATCH_PAIRS)       # GBP/AUD passed v34: no flag
    assert c.get(f"/api/chart/setup/{sid}").status_code == 200
    j = c.get(f"/journal?pair={pair}").get_data(as_text=True)
    assert sid in j or name in j
    assert c.get("/performance").status_code == 200
    assert {"AUD"} <= set(service.usd_rates(store))                 # cross lot sizes use this scan's prices


def test_watch_flag_lists_and_alerts():
    from web import alerts
    assert {"EURUSD", "USDCHF", "AUDJPY", "EURNZD", "EURCAD"} == set(K.WATCH_PAIRS)
    assert not {"GBPUSD", "XAUUSD", "GBPAUD"} & set(K.WATCH_PAIRS)
    assert set(K.WATCH_PAIRS) <= set(K.LIVE_PAIRS)
    op = {"entry": 1.1, "stop": 1.09, "target": 1.13, "rr": 3.0, "chance": 0.25, "entry_tf": "H1", "trigger": "SMC",
          "decision_time": "2023-01-09T14:00:00+00:00"}
    card = {"id": "x", "pair": "EURCAD", "direction": "long", "recommended": True, "strategy": "irl_erl",
            "options": [op], "smc": {"tf": "H1"}}
    assert "watch this pair closely" in alerts.new_setup_line(card, "https://x", "UTC")[0]
    assert "watch this pair closely" not in alerts.new_setup_line({**card, "pair": "GBPAUD"}, "https://x", "UTC")[0]


def test_home_and_prop_pages_list_watched_pairs(env):
    app, store, clock = env
    c = app.test_client()
    login(c)
    for path in ("/", "/prop"):
        html = c.get(path).get_data(as_text=True)
        assert "watch closely" in html and "EUR/NZD" in html and "Did not pass spec v34" in html
