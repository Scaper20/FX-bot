import re

import pandas as pd
import pytest

from engine.strategies import STRATEGIES
from web import service
from tests.conftest import csrf, login


def test_login_required_and_wrong_password(env):
    app, store, clock = env
    c = app.test_client()
    assert c.get("/").status_code == 302
    tok = csrf(c)
    r = c.post("/login", data={"password": "nope", "csrf": tok})
    assert "Wrong password" in r.get_data(as_text=True)
    login(c)
    assert c.get("/").status_code == 200


def test_post_without_csrf_is_refused(env):
    app, store, clock = env
    c = app.test_client()
    login(c)
    assert c.post("/scan", data={}).status_code == 400


def test_scan_review_and_tracking_flow(env):
    app, store, clock = env
    c = app.test_client()
    login(c)
    tok = csrf(c, "/")
    r = c.post("/scan", data={"csrf": tok, "force": "1"}, follow_redirects=True)
    html = r.get_data(as_text=True)
    assert "Scan done" in html
    live = store.list_setups(source="live")
    assert live, "scan should log ready setups"
    sid = live[0]["id"]
    card_before = live[0]["card"]
    # setup page renders charts, options and the review form
    page = c.get(f"/setup/{sid}").get_data(as_text=True)
    assert "<svg" in page and "Entry options, ranked" in page and "Your decision" in page
    # the candle story is saved with the card when it is first shown, and displayed
    cs = card_before.get("candles")
    assert cs and cs["tfs"] and cs["tfs"][-1]["tf"] == "M15" and "What the candles said" in page
    opt = card_before["options"][0]["id"]
    r = c.post(f"/setup/{sid}/review", data={"csrf": tok, "decision": "take", "option_id": opt,
                                             "reasons": ["with_trend", "bogus"], "confidence": "4", "notes": "clean"})
    assert r.status_code == 302
    rv = store.list_reviews(sid)
    assert rv[-1]["decision"] == "take" and rv[-1]["reasons"] == ["with_trend"] and rv[-1]["confidence"] == 4
    # later scans: snapshot unchanged, outcomes tracked to the end
    for t in ("2023-06-07 14:00", "2023-06-09 15:00", "2023-06-20 12:00"):
        clock["now"] = pd.Timestamp(t, tz="UTC")
        service.run_scan(store, app.extensions["feed_factory"](), clock["now"], trigger="test", counts_credits=False)
    after = store.get_setup(sid)
    assert after["card"] == card_before
    assert after["final"] is True
    assert all(service.is_final(s) for s in after["status"].values())
    # journal, csv, performance render
    assert sid in c.get("/journal").get_data(as_text=True)
    csv_text = c.get("/journal.csv").get_data(as_text=True)
    assert csv_text.splitlines()[0].startswith("setup_id") and sid in csv_text
    perf = c.get("/performance").get_data(as_text=True)
    assert "Your Takes" in perf
    # actual result on a Take
    rid = rv[-1]["id"]
    c.post(f"/review/{rid}/result", data={"csrf": tok, "actual_entry": "1.2", "actual_exit": "1.19", "actual_r": "2.5", "closed": "1"})
    assert store.list_reviews(sid)[-1]["actual_r"] == 2.5


def test_practice_flow_hides_outcome_until_review(env):
    app, store, clock = env
    if not service.practice_items():
        pytest.skip("practice set not built")
    c = app.test_client()
    login(c)
    page = c.get("/practice").get_data(as_text=True)
    pid = re.search(r'action="/practice/(P-[^"]+)"', page).group(1)
    assert "target +" not in page and "stop -" not in page     # no outcome pills before review
    tok = csrf(c, "/practice")
    r = c.post(f"/practice/{pid}", data={"csrf": tok, "decision": "skip", "reasons": ["news"]})
    assert r.status_code == 302 and r.headers["Location"].endswith(f"/practice/{pid}/result")
    res = c.get(f"/practice/{pid}/result").get_data(as_text=True)
    assert "What happened" in res
    assert store.get_setup(pid)["source"] == "practice"
    assert service.practice_progress(store)["done"] == 1


def test_cron_endpoint_requires_token(env):
    app, store, clock = env
    c = app.test_client()
    assert c.post("/api/cron/scan").status_code == 401
    assert c.post("/api/cron/scan", headers={"Authorization": "Bearer wrong"}).status_code == 401
    r = c.post("/api/cron/scan", headers={"Authorization": "Bearer cron-token-123"})
    assert r.status_code == 200 and r.get_json()["ok"] is True
    clock["now"] = pd.Timestamp("2023-06-10 12:00", tz="UTC")       # Saturday
    r = c.post("/api/cron/scan", headers={"Authorization": "Bearer cron-token-123"})
    assert "skipped" in r.get_json()
    clock["now"] = pd.Timestamp("2023-06-07 02:00", tz="UTC")       # Wednesday, Asian session: scans now
    r = c.post("/api/cron/scan", headers={"Authorization": "Bearer cron-token-123"})
    assert "skipped" not in r.get_json()


def test_credit_budget_blocks_scans(env):
    app, store, clock = env

    class CountingFeed:
        calls = 0

        def frames(self, pair, now):
            raise AssertionError("must not be called")
    st = store.get_settings()
    st["daily_credit_limit"] = 10
    store.save_settings(st)
    store.add_credits(8)
    with pytest.raises(service.ScanError, match="budget"):
        service.run_scan(store, CountingFeed(), clock["now"], trigger="test", counts_credits=True)


def test_settings_and_lot_size(env):
    app, store, clock = env
    c = app.test_client()
    login(c)
    tok = csrf(c, "/settings")
    c.post("/settings", data={"csrf": tok, "spread_GBPUSD_pips": "1.2", "spread_XAUUSD": "0.25", "balance": "5000",
                              "risk_pct": "0.5", "contract_GBPUSD": "100000", "contract_XAUUSD": "100",
                              "tz": "Africa/Lagos", "daily_credit_limit": "780"})
    st = store.get_settings()
    assert st["spreads"]["GBPUSD"] == pytest.approx(0.00012) and st["balance"] == 5000
    lot = service.lot_size(st, "XAUUSD", 2000.0, 2005.0)          # $25 risk, $500 per lot -> 0.05 lots
    assert lot["lots"] == 0.05 and lot["risk_amount"] == 25.0
    lot = service.lot_size(st, "GBPUSD", 1.25, 1.2520)            # 20 pips, $200 per lot -> 0.12 lots
    assert lot["lots"] == 0.12


def test_health_reveals_no_secrets(env, monkeypatch):
    app, store, clock = env
    monkeypatch.setenv("TWELVEDATA_API_KEY", "super-secret")
    body = app.test_client().get("/api/health").get_data(as_text=True)
    assert "super-secret" not in body and '"feed_key_set":true' in body.replace(" ", "")


def test_all_pages_render(env):
    app, store, clock = env
    c = app.test_client()
    login(c)
    service.run_scan(store, app.extensions["feed_factory"](), clock["now"], trigger="test", counts_credits=False)
    for path in ("/", "/journal", "/journal?source=practice", "/performance", "/practice", "/strategy",
                 "/backtest", "/help", "/settings"):
        r = c.get(path)
        assert r.status_code == 200, path
        assert "guaranteed" not in r.get_data(as_text=True).lower()


# ------------------------------------------------------------ public practice (community)

def p_start(client, name, its_me=False):
    tok = csrf(client, "/p")
    data = {"csrf": tok, "username": name}
    if its_me:
        data["its_me"] = "1"
    return client.post("/p", data=data)


def test_public_practice_is_separate_from_ore(env):
    app, store, clock = env
    if not service.practice_items():
        pytest.skip("practice set not built")
    c = app.test_client()
    assert c.get("/p/practice").status_code == 302                       # needs a username
    assert "letters" in p_start(c, "x!").get_data(as_text=True)          # invalid name
    r = p_start(c, "Trader_One")
    assert r.status_code == 302 and r.headers["Location"].endswith("/p/practice")
    page = c.get("/p/practice").get_data(as_text=True)
    assert "Find a setup" not in page and "Settings" not in page          # no private navigation
    pid = re.search(r'action="/p/practice/(P-[^"]+)"', page).group(1)
    other = next(p for p in service.practice_items() if p["id"] != pid)["id"]
    assert c.get(f"/p/practice/{other}/result").status_code == 302      # no peeking before answering
    tok = csrf(c, "/p/practice")
    r = c.post(f"/p/practice/{pid}", data={"csrf": tok, "decision": "take", "reasons": ["gut"]})
    assert r.headers["Location"].endswith(f"/p/practice/{pid}/result")
    assert "What happened" in c.get(f"/p/practice/{pid}/result").get_data(as_text=True)
    # stored only in community tables
    assert len(store.community_reviews("trader_one")) == 1
    assert store.list_reviews() == [] and store.list_setups() == []
    # answering the same setup twice does not add a second answer
    c.post(f"/p/practice/{pid}", data={"csrf": tok, "decision": "skip"})
    assert len(store.community_reviews("trader_one")) == 1
    # a public username never opens the private site
    assert c.get("/").status_code == 302 and c.get("/journal").status_code == 302
    assert "My results" in c.get("/p/me").get_data(as_text=True)


def test_username_from_another_browser_needs_confirmation(env):
    app, store, clock = env
    a, b = app.test_client(), app.test_client()
    p_start(a, "Ade")
    r = p_start(b, "ADE")                                                 # same name, other browser
    assert r.status_code == 200 and "already in use" in r.get_data(as_text=True)
    r = p_start(b, "ade", its_me=True)
    assert r.status_code == 302
    r = p_start(a, "ade")                                                 # original browser: no question
    assert r.status_code == 302


def test_each_trader_gets_own_order_and_daily_limit(env, monkeypatch):
    app, store, clock = env
    from web import community
    if not service.practice_items():
        pytest.skip("practice set not built")
    o1, o2 = community.order_for("a"), community.order_for("b")
    assert [p["id"] for p in o1] != [p["id"] for p in o2]
    assert sorted(p["id"] for p in o1) == sorted(p["id"] for p in o2)
    monkeypatch.setattr(community, "DAILY_LIMIT", 2)
    store.community_add_user("lim", "lim", "h")
    rv = {"decision": "skip", "option_id": None, "reasons": [], "notes": "", "confidence": None}
    res = [community.save(store, "lim", it, rv) for it in o1[:3]]
    assert res == ["saved", "saved", "limit"]


def test_ore_sees_community_stats(env):
    app, store, clock = env
    if not service.practice_items():
        pytest.skip("practice set not built")
    from web import community
    store.community_add_user("kemi", "Kemi", "h")
    for it in community.order_for("kemi")[:5]:
        community.save(store, "kemi", it, {"decision": "take", "option_id": None, "reasons": [], "notes": "",
                                           "confidence": None})
    c = app.test_client()
    login(c)
    page = c.get("/performance").get_data(as_text=True)
    assert "Community practice" in page and "Kemi" in page and "/p" in page


# ------------------------------------------------------------ interactive chart data

TF_SECONDS = {"M5": 300, "M15": 900, "H1": 3600, "H4": 14400, "D1": 86400}


def test_practice_chart_hides_outcome_until_answered(env):
    app, store, clock = env
    if not service.practice_items():
        pytest.skip("practice set not built")
    c = app.test_client()
    p_start(c, "Chartist")
    page = c.get("/p/practice").get_data(as_text=True)
    pid = re.search(r'action="/p/practice/(P-[^"]+)"', page).group(1)
    assert f'data-src="/p/api/chart/{pid}"' in page
    data = c.get(f"/p/api/chart/{pid}").get_json()
    assert set(data["tfs"]) == {"M5", "M15", "H1", "H4", "D1"} and data["after"] == {}
    item = service.practice_item(pid)
    trigger = pd.Timestamp(item["card"]["decision_time"]).value // 10**9
    for tf, rows in data["tfs"].items():
        assert rows[-1][0] + TF_SECONDS[tf] <= trigger + 1, tf        # last candle closed by the trigger
    other = next(p for p in service.practice_items() if p["id"] != pid)["id"]
    assert c.get(f"/p/api/chart/{other}").get_json()["after"] == {}     # unanswered: still hidden
    tok = csrf(c, "/p/practice")
    c.post(f"/p/practice/{pid}", data={"csrf": tok, "decision": "skip"})
    after = c.get(f"/p/api/chart/{pid}").get_json()["after"]
    assert after and after["M5"] and after["M5"][0][0] >= data["tfs"]["M5"][-1][0]


def test_live_setup_chart_has_all_timeframes_and_levels(env):
    app, store, clock = env
    c = app.test_client()
    login(c)
    service.run_scan(store, app.extensions["feed_factory"](), clock["now"], trigger="test", counts_credits=False)
    sid = store.list_setups(source="live")[0]["id"]
    assert f'data-src="/api/chart/setup/{sid}' in c.get(f"/setup/{sid}").get_data(as_text=True)
    data = c.get(f"/api/chart/setup/{sid}").get_json()
    assert set(data["tfs"]) == {"M5", "M15", "H1", "H4", "D1"}
    titles = {lv["title"] for lv in data["levels"]}
    assert {"Range high", "Range low", "Entry", "Stop", "Target"} <= titles
    assert data["tz_offset"] == 0                                      # GMT+0, same candles as Exness MT5
    lv = {x["title"]: x for x in data["levels"]}
    row = store.get_setup(sid)
    r0 = int(pd.Timestamp(row["card"]["range_open"]).value // 10**9)
    assert lv["Range high"]["from"] == r0 and lv["Range low"]["from"] == r0   # range lines start at the range candle
    mk = {m["kind"]: m for m in data["markers"]}
    assert mk["range"]["time"] == r0 and mk["sweep"]["end"] > mk["sweep"]["time"]
    # the trigger marker is the trigger candle (its open), not the candle after it
    trig_candles = [b[0] for b in data["tfs"][data["default_tf"]]]
    assert mk["trigger"]["time"] in trig_candles
    assert mk["trigger"]["time"] < lv["Entry"]["from"] + 1 and data["direction"] in ("long", "short")
    assert c.get("/api/chart/setup/does-not-exist").status_code == 404
    anon = app.test_client()
    assert anon.get(f"/api/chart/setup/{sid}").status_code == 302      # private: login needed


def test_smc_strategies_logged_and_shown_separately(env):
    app, store, clock = env
    c = app.test_client()
    login(c)
    feed = app.extensions["feed_factory"]()
    for t in pd.date_range("2023-03-01", "2023-06-28", freq="5h", tz="UTC"):
        if t.weekday() >= 5:
            continue
        service.run_scan(store, feed, t, trigger="test", counts_credits=False)
        kinds = {r["card"].get("strategy") for r in store.list_setups(source="live")}
        if {"smc_ob", "toni"} <= kinds:
            break
    rows = [r for r in store.list_setups(source="live") if r["card"].get("model")]
    assert rows, "expected SMC setups to be logged"
    for strat in sorted({r["card"]["strategy"] for r in rows}):
        sid = next(r["id"] for r in rows if r["card"]["strategy"] == strat)
        name = STRATEGIES[strat]["name"]
        page = c.get(f"/setup/{sid}").get_data(as_text=True)
        assert name in page and "Range high" not in page and STRATEGIES[strat]["evidence"][:30] in page   # honest evidence
        data = c.get(f"/api/chart/setup/{sid}").get_json()
        titles = {lv["title"] for lv in data["levels"]}
        assert {"Entry (zone edge)", "Stop", "Target"} <= titles
        assert any(t.endswith(" level") for t in titles) and "zone" in data["marker_key"]
        jr = c.get(f"/journal?strategy={strat}").get_data(as_text=True)
        assert sid in jr and sid not in c.get("/journal?strategy=crt").get_data(as_text=True)
        assert c.get(f"/?strategy={strat}").status_code == 200
    perf = c.get("/performance").get_data(as_text=True)
    for s in ("Live · Order block", "Live · IRL/ERL", "Live · Toni Iyke", "Live · Lingard", "Live · CRT",
              "Live · all strategies together"):
        assert s in perf
    total = sum(service.performance(store, "live", k)["rows"] for k in STRATEGIES)
    assert total == service.performance(store, "live")["rows"]                    # split adds up, nothing lost
    home = c.get("/").get_data(as_text=True)
    assert "Smart-money strategies: what they're waiting for" in home and "Step " in home
    assert "Smart-money strategies" not in c.get("/?strategy=crt").get_data(as_text=True)
    toni_home = c.get("/?strategy=toni").get_data(as_text=True)
    assert "Toni Iyke" in toni_home and "CRT armed" not in toni_home
    assert c.get("/plan").status_code == 301                         # My test removed: old link redirects


def test_zone_trainer_hides_outcome_until_labelled(env):
    from web import zones
    app, store, clock = env
    c = app.test_client()
    login(c)
    assert zones.items(), "zone set missing (scripts/build_zone_training.py)"
    r = c.get("/train")
    assert r.status_code == 302 and "/train/Z" in r.headers["Location"]
    zid = r.headers["Location"].rsplit("/", 1)[-1]
    z = zones.item(zid)
    page = c.get(f"/train/{zid}").get_data(as_text=True)
    assert "Your call" in page and "What happened" not in page
    assert page.count("<g opacity") == len(z["candles"])           # only candles before the return are drawn
    assert zones.chart(z, reveal=True).count("<g opacity") == len(z["candles"]) + len(z["after"])
    assert all(pd.Timestamp(cc[0]) < pd.Timestamp(z["touch"]) for cc in z["candles"])
    assert c.get(f"/train/{zid}/result").status_code == 404       # no reveal before a label
    tok = csrf(c, f"/train/{zid}")
    assert c.post(f"/train/{zid}", data={"csrf": tok, "label": "nonsense"}).status_code == 400
    r = c.post(f"/train/{zid}", data={"csrf": tok, "label": "good", "tags": ["took_liquidity", "bogus"],
                                      "notes": "clean engulfing"})
    assert r.status_code == 302 and r.headers["Location"].endswith(f"/train/{zid}/result")
    lab = store.list_zone_labels()
    assert lab[0]["item_id"] == zid and lab[0]["tags"] == ["took_liquidity"]
    res = c.get(f"/train/{zid}/result").get_data(as_text=True)
    assert "What happened" in res and "you said" in res
    st = zones.stats(store)
    assert st["done"] == 1 and st["by_label"]["good"]["n"] == 1
    assert "What your zone labels show" in c.get("/train/stats").get_data(as_text=True)
    # relabelling replaces, never duplicates
    c.post(f"/train/{zid}", data={"csrf": tok, "label": "weak"})
    assert len(store.list_zone_labels()) == 1 and store.list_zone_labels()[0]["label"] == "weak"


def test_watch_chart_endpoint_and_chat(env):
    app, store, clock = env
    service.run_scan(store, app.extensions["feed_factory"](), clock["now"], trigger="test", counts_credits=False)
    c = app.test_client()
    login(c)
    page = c.get("/").get_data(as_text=True)
    assert "Chart and step-by-step" in page and 'class="msg now"' in page
    w = store.last_scan()["result"]["smc_watch"][0]
    r = c.get(f"/api/chart/watch/{w['pair']}/{w['strategy']}")
    assert r.status_code == 200
    j = r.get_json()
    assert j["default_tf"] == w["tf"] and j["tfs"].get(w["tf"]) and isinstance(j["levels"], list)
    assert c.get("/api/chart/watch/GBPUSD/nope").status_code == 404


def test_practice_strategy_picker(env):
    """Practice tab: each strategy with practice setups has a button; the choice is remembered; a review of a
    smart-money setup reveals its outcome; public practice still serves CRT setups only."""
    from engine.strategies import STRATEGIES
    from web import community
    app, store, clock = env
    menu = service.practice_menu(store)
    if len(menu) < 2:
        pytest.skip("smart-money practice set not built")
    c = app.test_client()
    login(c)
    for m in menu:
        page = c.get(f"/practice?strategy={m['id']}").get_data(as_text=True)
        assert all(STRATEGIES[x["id"]]["name"].replace("'", "&#39;") in page for x in menu)
        pid = re.search(r'action="/practice/(P-[^"]+)"', page).group(1)
        assert service.practice_strategy(service.practice_item(pid)) == m["id"]
    sid = next(m["id"] for m in menu if m["id"] != "crt")
    c.get(f"/practice?strategy={sid}")
    page = c.get("/practice").get_data(as_text=True)                       # remembered
    pid = re.search(r'action="/practice/(P-[^"]+)"', page).group(1)
    item = service.practice_item(pid)
    assert service.practice_strategy(item) == sid and "CRT</span>" not in page
    tok = csrf(c, "/practice")
    c.post(f"/practice/{pid}", data={"csrf": tok, "decision": "take", "option_id": item["card"]["best"]})
    res = c.get(f"/practice/{pid}/result").get_data(as_text=True)
    assert "What happened" in res and f"strategy={sid}" in res
    assert service.practice_progress(store, sid)["done"] == 1 and service.practice_progress(store, "crt")["done"] == 0
    assert all(service.practice_strategy(p) == "crt" for p in community.order_for("someone"))


def test_scan_stores_and_reuses_d1_history(env):
    app, store, clock = env
    service.run_scan(store, app.extensions["feed_factory"](), clock["now"], trigger="test", counts_credits=False)
    h1 = service.d1_history(store, "GBPUSD")
    assert h1 is not None and len(h1) > 50
    clock["now"] = clock["now"] + pd.Timedelta("1D")
    service.run_scan(store, app.extensions["feed_factory"](), clock["now"], trigger="test", counts_credits=False)
    h2 = service.d1_history(store, "GBPUSD")
    assert h2.index[0] <= h1.index[0] and len(h2) >= len(h1)                  # history kept (and backfilled)


def test_short_d1_history_is_backfilled_one_call_per_scan(env):
    app, store, clock = env
    feed = app.extensions["feed_factory"]()
    service.run_scan(store, feed, clock["now"], trigger="test", counts_credits=False)
    n0 = {p: len(service.d1_history(store, p)) for p in ("GBPUSD", "XAUUSD")}
    assert all(n < service.D1_HIST_MIN for n in n0.values())                  # replay data starts 2023-01
    service.run_scan(store, feed, clock["now"] + pd.Timedelta("15min"), trigger="test", counts_credits=False)
    n1 = {p: len(service.d1_history(store, p)) for p in ("GBPUSD", "XAUUSD")}
    grew = [p for p in n0 if n1[p] > n0[p]]
    assert len(grew) == 1                                                       # one backfill call per scan
    h = service.d1_history(store, grew[0])
    assert h.index.is_monotonic_increasing and not h.index.has_duplicates


def test_losses_review_flow(env):
    from web import losses
    app, store, clock = env
    if not losses.items():
        pytest.skip("losses set not built")
    c = app.test_client()
    login(c)
    page = c.get("/losses").get_data(as_text=True)
    assert "Losses to review" in page and "0 of" in page
    x = losses.items()[0]
    page = c.get(f"/losses/{x['id']}?strategy={x['strategy']}").get_data(as_text=True)
    assert "Why did it lose?" in page and f'data-src="/api/chart/loss/{x["id"]}"' in page
    j = c.get(f"/api/chart/loss/{x['id']}").get_json()
    assert set(j["tfs"]) >= {"M5", "M15", "H1", "H4", "D1"} and any(j["after"].values())
    assert {lv["title"] for lv in j["levels"]} >= {"Stop", "Target"}
    tok = csrf(c, f"/losses/{x['id']}")
    r = c.post(f"/losses/{x['id']}?strategy={x['strategy']}",
               data={"csrf": tok, "verdict": "invalid", "reasons": ["against_htf", "bogus"], "notes": "late", "go": "next"})
    assert r.status_code == 302 and "saved=1" in r.headers["Location"] and x["id"] not in r.headers["Location"]
    fb = losses.feedback(store)[x["id"]]
    assert fb["verdict"] == "invalid" and fb["reasons"] == ["against_htf"] and fb["notes"] == "late"
    st = c.get("/losses/stats").get_data(as_text=True)
    assert "1 of" in st and "Against the higher-timeframe direction" in st
    assert c.post(f"/losses/{x['id']}", data={"csrf": tok, "verdict": "nope"}).status_code == 400
    assert c.get("/losses/L-nope").status_code == 404


def test_reversal_card_is_watch_only_and_rendered(env):
    """The Reversal strategy (spec v75, watch only): logged and shown, never recommended (a v75 backtest trade against
    the D1 trend on GBP/USD decided on 9 Mar 2023 00:00 GMT+0)."""
    app, store, clock = env
    c = app.test_client()
    login(c)
    feed = app.extensions["feed_factory"]()
    service.run_scan(store, feed, pd.Timestamp("2023-03-09 00:05", tz="UTC"), trigger="test", counts_credits=False)
    rows = [r for r in store.list_setups(source="live") if r["card"].get("strategy") == "reversal"]
    assert rows, "expected the reversal setup to be logged"
    r = rows[0]
    op = r["card"]["options"][0]
    assert not r["recommended"] and r["card"]["direction"] == "long"            # a buy against the bearish D1 trend
    assert (op["entry"], op["stop"], op["target"]) == pytest.approx((1.18371, 1.18004, 1.21473))   # = the backtest
    page = c.get(f"/setup/{r['id']}").get_data(as_text=True)
    assert "Reversal" in page and "strategy watch only" in page and STRATEGIES["reversal"]["evidence"][:30] in page
    titles = {lv["title"] for lv in c.get(f"/api/chart/setup/{r['id']}").get_json()["levels"]}
    assert {"Entry (zone edge)", "Stop", "Target", "MSS level"} <= titles
    assert "Reversal" in c.get("/strategy").get_data(as_text=True)
    assert r["id"] in c.get("/journal?strategy=reversal").get_data(as_text=True)
    for path in ("/?strategy=reversal", "/performance", "/settings"):
        assert c.get(path).status_code == 200


def test_draws_on_liquidity_table_on_home(env):
    """Spec v76 Part C: every scanned pair gets the nearest untaken pool above / below price, shown on Find a setup."""
    app, store, clock = env
    c = app.test_client()
    login(c)
    feed = app.extensions["feed_factory"]()
    res = service.run_scan(store, feed, pd.Timestamp("2023-03-09 00:05", tz="UTC"), trigger="test", counts_credits=False)
    dol = store.last_scan()["result"]["dol"]
    assert dol, res
    for pair, m in dol.items():
        assert m["rows"] and {r["group"] for r in m["rows"]} <= {"W1", "D1", "H4", "H1", "M15", "Timed", "Gaps"}
        for r in m["rows"]:
            if r["above"]:
                assert r["above"]["level"] > m["price"]
            if r["below"]:
                assert r["below"]["level"] < m["price"]
    page = c.get("/").get_data(as_text=True)
    assert "Draws on liquidity" in page and "unfilled FVG" in page


def test_quick_call_from_journal(env):
    app, store, clock = env
    c = app.test_client()
    login(c)
    tok = csrf(c, "/")
    c.post("/scan", data={"csrf": tok, "force": "1"})
    live = store.list_setups(source="live")
    assert live
    sid = live[0]["id"]
    # before any call the outcome is hidden behind "answer first"
    page = c.get("/journal").get_data(as_text=True)
    assert "answer first" in page and 'class="qout" hidden' in page
    # one click from the Journal, sent by the page script
    r = c.post(f"/setup/{sid}/quick", data={"csrf": tok, "decision": "take"},
               headers={"X-Requested-With": "fetch"})
    assert r.status_code == 200 and r.get_json() == {"ok": True, "decision": "take"}
    revs = store.list_reviews(sid)
    assert revs and revs[-1]["decision"] == "take" and revs[-1]["option_id"]
    page = c.get("/journal").get_data(as_text=True)
    assert 'value="take" class="q take" aria-pressed="true"' in page
    # a plain form post (no script) redirects back; skip stores no option
    r = c.post(f"/setup/{sid}/quick", data={"csrf": tok, "decision": "skip", "back": "/journal"})
    assert r.status_code == 302
    assert store.list_reviews(sid)[-1]["decision"] == "skip"
    assert store.list_reviews(sid)[-1]["option_id"] is None
    # bad input and missing csrf are refused
    assert c.post(f"/setup/{sid}/quick", data={"csrf": tok, "decision": "buy"}).status_code == 400
    assert c.post(f"/setup/{sid}/quick", data={"decision": "take"}).status_code in (400, 403)
    assert c.post("/setup/nope/quick", data={"csrf": tok, "decision": "take"}).status_code == 404
    # the back target can only be a same-site path
    r = c.post(f"/setup/{sid}/quick", data={"csrf": tok, "decision": "unsure", "back": "https://evil.example/"})
    assert r.status_code == 302 and r.headers["Location"].endswith("/journal")


def test_candle_read_is_saved_and_measured(env):
    app, store, clock = env
    c = app.test_client()
    login(c)
    tok = csrf(c, "/")
    c.post("/scan", data={"csrf": tok, "force": "1"})
    live = store.list_setups(source="live")
    sid = live[0]["id"]
    # the review form asks for the read as one choice and keeps it out of the reasons list
    page = c.get(f"/setup/{sid}").get_data(as_text=True)
    assert "Your candle read" in page and 'name="candle_read" value="confirm"' in page
    assert 'name="reasons" value="candles_confirm"' not in page
    c.post(f"/setup/{sid}/review", data={"csrf": tok, "decision": "skip", "candle_read": "against",
                                         "reasons": ["news", "candles_confirm"]})
    assert store.list_reviews(sid)[-1]["reasons"] == ["news", "candles_against"]
    # the Journal chips: one tick is saved, both ticked is no read
    jp = c.get("/journal").get_data(as_text=True)
    assert 'name="candle_read" value="confirm"' in jp and "Candles ✓" in jp
    c.post(f"/setup/{sid}/quick", data={"csrf": tok, "decision": "take", "candle_read": "confirm"},
           headers={"X-Requested-With": "fetch"})
    assert store.list_reviews(sid)[-1]["reasons"] == ["candles_confirm"]
    assert 'value="confirm" checked' in c.get("/journal").get_data(as_text=True)
    c.post(f"/setup/{sid}/quick", data={"csrf": tok, "decision": "take", "candle_read": ["confirm", "against"]},
           headers={"X-Requested-With": "fetch"})
    assert store.list_reviews(sid)[-1]["reasons"] == []
    c.post(f"/setup/{sid}/quick", data={"csrf": tok, "decision": "take", "candle_read": "confirm"},
           headers={"X-Requested-With": "fetch"})
    # performance groups reviewed setups by the read
    perf = service.performance(store)
    rows = {r["tag"]: r for r in perf["candle_read"]}
    assert rows["candles_confirm"]["setups"] == 1 and rows["candles_against"]["setups"] == 0
    assert "Your candle read" in c.get("/performance").get_data(as_text=True)


def test_candle_tag_helpers():
    assert service.candle_tag(["confirm"]) == "candles_confirm"
    assert service.candle_tag(["against", ""]) == "candles_against"
    assert service.candle_tag(["confirm", "against"]) is None and service.candle_tag([]) is None
    assert service.candle_read_of(["news", "candles_against"]) == "candles_against"
    assert service.candle_read_of(["news"]) is None
