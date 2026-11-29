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
