"""GBP/AUD and AUD/JPY (live 28 Nov 2026) show on the whole site, not only in prop mode."""
import pandas as pd
import pytest

from engine import config as K
from tests.conftest import login
from web import service

CASES = [("GBPAUD", "2023-02-23 17:00", "GBPAUD-IRL_ERL-202302231700-long"),
         ("AUDJPY", "2023-03-16 13:30", "AUDJPY-ORE_POI-202303161330-short")]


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
    assert page.status_code == 200 and name in page.get_data(as_text=True)
    assert c.get(f"/api/chart/setup/{sid}").status_code == 200
    j = c.get(f"/journal?pair={pair}").get_data(as_text=True)
    assert sid in j or name in j
    assert c.get("/performance").status_code == 200
    assert {"AUD"} <= set(service.usd_rates(store))                 # cross lot sizes use this scan's prices
