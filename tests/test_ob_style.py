"""Spec v39: the "body" order-block style moves only the order block's near edge to the body; breakers keep it."""
import numpy as np

from engine import smc_structure as SS


def _sell_block():
    # candle 1: up close with an upper wick, candle 2: engulfing down close (Ore's 2-candle sell block)
    o = np.array([1.00, 1.10, 1.20, 1.15])
    c = np.array([1.10, 1.20, 1.05, 1.00])
    h = np.array([1.12, 1.25, 1.22, 1.16])
    l = np.array([0.98, 1.08, 1.03, 0.99])
    return o, h, l, c


def test_body_style_moves_near_edge_only(monkeypatch):
    o, h, l, c = _sell_block()
    monkeypatch.setattr(SS, "OB_STYLE", "ore")
    wick = SS.zone_block(o, h, l, c, 1, -1)
    monkeypatch.setattr(SS, "OB_STYLE", "body")
    body = SS.zone_block(o, h, l, c, 1, -1)
    bb = SS.zone_block(o, h, l, c, 1, -1, breaker=True)
    assert wick["near"] == l[1] and body["near"] == min(o[1], c[1])       # sell: wick low -> body bottom
    assert body["far"] == wick["far"] and body["near_wick"] == l[1]
    assert bb["near"] == l[1]                                             # breakers unchanged


def test_live_block_per_strategy(monkeypatch):
    """Engine v2.6 (spec v43): CRT keeps Smart Risk + checks, every other strategy Ore's block; OB_STYLE forces one."""
    monkeypatch.setattr(SS, "OB_STYLE", None)
    got = {k: SS.style_for(k) for k in ("smc_ob", "irl_erl", "toni", "lingard", "ore_poi", "crt")}
    assert got == {"smc_ob": "ore", "irl_erl": "ore", "toni": "ore", "lingard": "ore", "ore_poi": "ore", "crt": "srq"}
    monkeypatch.setattr(SS, "OB_STYLE", "ore")
    assert SS.style_for("smc_ob") == "ore"


def test_order_block_and_irl_erl_ask_for_their_own_block(monkeypatch):
    from engine import smc_models as M
    monkeypatch.setattr(SS, "OB_STYLE", None)
    seen = []
    real = SS.zone_block

    def spy(*a, **k):
        seen.append(k.get("style"))
        return real(*a, **k)
    monkeypatch.setattr(M, "zone_block", spy)
    o, h, l, c = _sell_block()
    ev = [{"kind": "MSS", "j": 3, "dir": -1, "protected": 1, "broken": 0, "level": 1.0}]
    M.orderblock_setups(o, h, l, c, ev)
    M.orderblock_setups(o, h, l, c, ev, key="irl_erl")
    assert seen == ["ore", "ore"]


def test_breakers_need_a_body_close_by_default():
    """Engine v2.5 (Ore, 29 Nov 2026): Ore's-model breakers count only after a body close through the block."""
    import os
    from engine import smc_models as M
    if "ORE_BB_CLOSE" not in os.environ:
        assert M.BB_CLOSE == "decision"


def test_ore_model_h4_poi_must_hold_by_default():
    """Engine v2.6 (spec v44): a close through the H4 zone between first touch and the order rules the setup out."""
    import os
    from engine import smc_models as M
    if "ORE_POI_BREAK" not in os.environ:
        assert M.POI_BREAK == "m15"
