"""External market structure (draft for Ore's review, 27 Nov 2026).

Replaces "every 5-bar fractal is structure". Only the swings that matter are tracked:

Uptrend:
- the **external high** = the highest point of the current leg, fixed once price pulls back from it
  (2 lower highs after it);
- the **protected low** = the lowest point between the previous external high and the candle that broke it
  (the higher low that launched the break).
- **BOS (bullish)** = price breaks the external high (close or wick, per teacher) → a new protected low and a
  new leg.
- **MSS (bearish)** = price breaks the protected low → the trend turns down. The top of the move = the external
  high (or the leg high if it was never fixed).
Downtrend = mirror. Small swings inside a leg (internal structure) are ignored here.

Everything is known at the close of the candle that makes the event (no look-ahead).
"""
from __future__ import annotations

import os

import numpy as np

CONFIRM = 2          # lower highs after the leg high that fix it as the external high
# Spec v83 (Ore, 9 Dec 2026): "2 up or down candles in a row does not mean a swing ... 3 is the minimum, and size
# and TF matters". SWING_RULE (env, default off = the live rule above):
#   "shape" = a leg high counts only with 3 lower highs before AND after it; a BOS's new protected low only with
#             3 higher lows before and after it (up to the break candle), else the previous protected low stays;
#   "size"  = shape, and the move into OR out of the swing is at least 1x ATR(14) of that timeframe.
SWING_RULE = os.environ.get("SWING_RULE") or None
SWING_SIDE = 3
SWING_ATR = 14


def _atr_simple(h, l, c, n=SWING_ATR):
    """ATR(n) known at the close of each candle: plain mean of the last n true ranges (NaN before n candles)."""
    pc = np.concatenate([[c[0]], c[:-1]])
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    cs = np.concatenate([[0.0], np.cumsum(tr)])
    out = np.full(len(c), np.nan)
    if len(c) >= n:
        out[n - 1:] = (cs[n:] - cs[:-n]) / n
    return out


def _swing_high_ok(h, l, k, j, origin, rule, atr):
    """Spec v83: may the leg high at k (seen at the close of candle j) count as a swing high?
    origin = start of the leg (the protected low). Lows mirror by passing (-l, -h)."""
    if k < SWING_SIDE or j - k < SWING_SIDE:
        return False
    if not (h[k - SWING_SIDE:k].max() < h[k] and h[k + 1:j + 1].max() < h[k]):
        return False
    if rule != "size":
        return True
    a = atr[k]
    if not np.isfinite(a):
        return False
    into = h[k] - l[min(origin, k):k + 1].min()
    out = h[k] - l[k + 1:j + 1].min()
    return bool(into >= a or out >= a)


def _protected_low_ok(h, l, p, broken, j, rule, atr):
    """Spec v83: may the new protected low p (lowest low between the broken high and the break candle j) count?
    3 higher lows before it and 3 after it up to the break; with "size" the move into it (broken high - low) or
    out of it (highest high after it up to the break - low) is at least 1x ATR."""
    if p < SWING_SIDE or j - p < SWING_SIDE:
        return False
    if not (l[p - SWING_SIDE:p].min() > l[p] and l[p + 1:p + 1 + SWING_SIDE].min() > l[p]):
        return False
    if rule != "size":
        return True
    a = atr[p]
    if not np.isfinite(a):
        return False
    return bool(h[broken] - l[p] >= a or h[p + 1:j + 1].max() - l[p] >= a)


def external_structure(o, h, l, c, mode: str = "close", warmup: int = 20, track: bool = False,
                       rule: str | None = "env"):
    """Events in time order. Each: kind ('BOS'/'MSS'), dir (+1 bull / -1 bear), j (break candle),
    broken (index of the swing that was broken), protected (index of the new protected swing = origin of the
    move that broke), level (broken price)."""
    n = len(c)
    if n <= warmup + 2:
        return ([], np.full(n, np.nan), np.full(n, np.nan)) if track else []
    rule = SWING_RULE if rule == "env" else rule
    if rule not in (None, "", "shape", "size"):
        raise ValueError(f"unknown SWING_RULE {rule!r}")
    if rule:
        atr = _atr_simple(h, l, c)
        nh, nl = -l, -h                                        # mirrored series for the low side
    rng_hi, rng_lo = np.full(n, np.nan), np.full(n, np.nan)
    up_px = c if mode == "close" else h
    dn_px = c if mode == "close" else l
    hi = int(np.argmax(h[:warmup]))
    lo = int(np.argmin(l[:warmup]))
    trend = 0
    hi_fixed, lo_fixed = True, True      # warm-up range edges act as fixed levels
    events = []
    for j in range(warmup, n):
        # extend the running leg extreme until it is fixed by a pullback
        if trend >= 0 and not hi_fixed:
            if h[j] >= h[hi]:
                hi = j
            elif not rule:
                if j - hi >= CONFIRM and h[hi + 1:j + 1].max() < h[hi]:
                    hi_fixed = True
            elif _swing_high_ok(h, l, hi, j, lo, rule, atr):
                hi_fixed = True
        if trend <= 0 and not lo_fixed:
            if l[j] <= l[lo]:
                lo = j
            elif not rule:
                if j - lo >= CONFIRM and l[lo + 1:j + 1].min() > l[lo]:
                    lo_fixed = True
            elif _swing_high_ok(nh, nl, lo, j, hi, rule, atr):
                lo_fixed = True
        bull_break = hi_fixed and up_px[j] > h[hi] and hi != j
        bear_break = lo_fixed and dn_px[j] < l[lo] and lo != j
        if bull_break and not bear_break:
            kind = "MSS" if trend == -1 else "BOS"
            prot = int(hi + np.argmin(l[hi:j + 1]))          # higher low that launched the break
            if trend == -1:
                prot = lo if l[lo] <= l[prot] else prot       # after an MSS the low of the move is the origin
            elif rule and not _protected_low_ok(h, l, prot, hi, j, rule, atr):
                prot = lo                                     # spec v83: not a real swing, the old protected low stays
            events.append({"kind": kind, "dir": 1, "j": j, "broken": hi, "protected": prot, "level": float(h[hi])})
            trend, lo, lo_fixed, hi, hi_fixed = 1, prot, True, j, False
        elif bear_break and not bull_break:
            kind = "MSS" if trend == 1 else "BOS"
            prot = int(lo + np.argmax(h[lo:j + 1]))
            if trend == 1:
                prot = hi if h[hi] >= h[prot] else prot
            elif rule and not _protected_low_ok(nh, nl, prot, lo, j, rule, atr):
                prot = hi
            events.append({"kind": kind, "dir": -1, "j": j, "broken": lo, "protected": prot, "level": float(l[lo])})
            trend, hi, hi_fixed, lo, lo_fixed = -1, prot, True, j, False
        rng_hi[j], rng_lo[j] = h[hi], l[lo]
    return (events, rng_hi, rng_lo) if track else events


def trend_at(events: list[dict], t_close_ns, frame_close_ns) -> int:
    """External trend (+1/-1/0) known at time t from a list of events on another timeframe.
    frame_close_ns[j] = close time of candle j of that timeframe."""
    out = 0
    for ev in events:
        if frame_close_ns[ev["j"]] > t_close_ns:
            break
        out = ev["dir"]
    return out


def order_block(o, h, l, c, origin: int, direction: int, back: int = 5):
    """Order block at the origin of a move. direction=-1 (sell): the last up-close candle(s) at or just before
    the origin high (consecutive up-close candles count as one block, from the first). direction=+1: mirror.
    Returns dict(first, last, low, high, body_edge) where body_edge is the block's near body edge
    (sell: lowest open of the run; buy: highest open) or None."""
    up = (lambda k: c[k] > o[k]) if direction == -1 else (lambda k: c[k] < o[k])
    k = origin
    while k >= 0 and origin - k <= back and not up(k):
        k -= 1
    if k < 0 or origin - k > back:
        return None
    last = k
    while k - 1 >= 0 and up(k - 1):
        k -= 1
    first = k
    lo, hi = float(l[first:last + 1].min()), float(h[first:last + 1].max())
    edge = float(o[first:last + 1].min()) if direction == -1 else float(o[first:last + 1].max())
    return {"first": first, "last": last, "low": lo, "high": hi, "body_edge": edge}


def ore_order_block(o, h, l, c, origin: int, direction: int, ahead: int = 2):
    """Ore's order block (27 Nov 2026): a 2-candle engulfing or a 3-candle formation (candle, pin bar, engulfing)
    whose last candle closes beyond the bodies of the one or two before it, containing the origin candle.
    direction=-1: sell block at a top; +1: buy block at a bottom (mirror). The box is drawn from the first candle:
    from its near edge (sell: its low) to the formation's far extreme (sell: highest high).
    Returns dict(first, last, kind, near, far, body_edge) or None."""
    if direction == 1:                                     # mirror so the code below is always the sell case
        o, h, l, c = -o, -l, -h, -c
    n = len(c)
    found = None
    for k in range(max(origin, 1), min(origin + ahead, n - 1) + 1):
        if not c[k] < o[k]:
            continue
        if k >= 2 and k - 2 <= origin:
            pb = k - 1
            rng = h[pb] - l[pb]
            body = abs(c[pb] - o[pb])
            upper = h[pb] - max(o[pb], c[pb])
            if rng > 0 and upper >= 2 * body and upper >= 0.5 * rng and \
                    c[k] < min(o[k - 2], c[k - 2], o[pb], c[pb]):
                found = (k - 2, k, "3-candle")
                break
        if k - 1 <= origin and c[k - 1] > o[k - 1] and c[k] < o[k - 1]:
            found = (k - 1, k, "2-candle")
            break
    if found is None:
        return None
    f, last, kind = found
    sg = -1.0 if direction == 1 else 1.0
    return {"first": f, "last": last, "kind": kind, "near": float(sg * l[f]),
            "far": float(sg * h[f:last + 1].max()), "body_edge": float(sg * min(o[f], c[f]))}


def dealing_range(o, h, l, c, mode: str = "close", warmup: int = 20):
    """The external range known at the close of each candle, straight from external_structure's own state:
    rng_hi[k] = the external high (fixed, or the running leg high), rng_lo[k] = the external / protected low."""
    _, rng_hi, rng_lo = external_structure(o, h, l, c, mode, warmup, track=True)
    return rng_hi, rng_lo


def irl_erl_bias(o, h, l, c, mode: str = "close"):
    """ICT 'price moves from internal to external range liquidity and back' as a bias, known at each close.

    ERL = the dealing range's extremes (beyond them rest the stops); IRL = unfilled FVGs inside the range.
    The last liquidity event decides the next draw:
      took the range high (buy-side ERL)  -> bias -1 (next draw: IRL below)
      took the range low (sell-side ERL)  -> bias +1 (next draw: IRL above)
      traded into an unfilled bullish FVG -> bias +1 (next draw: ERL high)
      traded into an unfilled bearish FVG -> bias -1 (next draw: ERL low)
    Returns (bias, last_event) arrays; last_event codes: 'erl_high', 'erl_low', 'irl_bull', 'irl_bear', ''."""
    n = len(c)
    rng_hi, rng_lo = dealing_range(o, h, l, c, mode)
    bias = np.zeros(n, dtype=int)
    last = np.array([""] * n, dtype=object)
    bull, bear = [], []                           # unfilled FVGs: (top, bottom)
    cur_b, cur_e = 0, ""
    for k in range(3, n):
        # FVGs completed by candle k-1 are known now (made by candles k-3, k-2, k-1)
        x = k - 3
        if l[x + 2] > h[x]:
            bull.append((l[x + 2], h[x]))
        if h[x + 2] < l[x]:
            bear.append((l[x], h[x + 2]))
        prev_hi, prev_lo = rng_hi[k - 1], rng_lo[k - 1]
        ev = ""
        if not np.isnan(prev_hi) and h[k] > prev_hi:
            ev = "erl_high"
        elif not np.isnan(prev_lo) and l[k] < prev_lo:
            ev = "erl_low"
        else:
            inside = lambda top, bot: (np.isnan(prev_lo) or bot >= prev_lo) and (np.isnan(prev_hi) or top <= prev_hi)
            if any(l[k] <= top and inside(top, bot) for top, bot in bull):
                ev = "irl_bull"
            elif any(h[k] >= bot and inside(top, bot) for top, bot in bear):
                ev = "irl_bear"
        # gaps that were traded into or closed through are used up
        bull = [(t, b) for t, b in bull if l[k] > t]
        bear = [(t, b) for t, b in bear if h[k] < b]
        if ev:
            cur_e = ev
            cur_b = {"erl_high": -1, "erl_low": 1, "irl_bull": 1, "irl_bear": -1}[ev]
        bias[k], last[k] = cur_b, cur_e
    return bias, last


# ------------------------------------------------------------------ Smart Risk order blocks (spec v38, 29 Nov 2026)

# Styles: "ore" = Ore's 2/3-candle block; "sr" = Smart Risk; "srq" = Smart Risk + Q1/Q2; "body" = Ore's, body entry.
# OB_STYLE (env) forces one style on every strategy (backtests, specs v38/v39). Unset = each strategy's live style.
OB_STYLE = os.environ.get("OB_STYLE") or None
LIVE_OB = {"crt": "srq"}   # spec v43 (30 Nov 2026): CRT keeps Smart Risk + checks; every other strategy uses Ore's block


def style_for(key: str) -> str:
    """The order-block style strategy `key` uses (smc_ob, irl_erl, toni, lingard, ore_poi, crt)."""
    return OB_STYLE or LIVE_OB.get(key, "ore")


def sr_order_block(o, h, l, c, origin: int, direction: int, j: int | None = None, quality: bool = False):
    """Smart Risk order block (docs/ob_quality_pack): the last opposite-close candle, or run of them, at or up to 3
    candles before the origin of the move. direction=-1 (sell, origin = the top): last up-close run; the zone is the
    run's high to low; near edge = the run's low. direction=+1: mirror. quality=True also needs Q1 (an FVG in the
    move away, complete by candle j) and Q2 (the run took the high/low of the candle before it).
    Returns dict(first, last, kind, near, far, body_edge) like ore_order_block, or None."""
    if direction == 1:
        o, h, l, c = -o, -l, -h, -c
    k = origin
    while k >= 0 and origin - k <= 3 and not c[k] > o[k]:
        k -= 1
    if k < 1 or origin - k > 3:
        return None
    last = k
    while k - 1 >= 1 and c[k - 1] > o[k - 1]:
        k -= 1
    first = k
    hi, lo = float(h[first:last + 1].max()), float(l[first:last + 1].min())
    if quality:
        end = (j if j is not None else origin + 3)
        q1 = any(h[x + 2] < l[x] for x in range(last, min(end - 1, len(c) - 2)))
        q2 = hi > h[first - 1]
        if not (q1 and q2):
            return None
    sg = -1.0 if direction == 1 else 1.0
    body = float(np.minimum(o[first:last + 1], c[first:last + 1]).min())
    return {"first": first, "last": last, "kind": "Smart Risk, FVG + sweep" if quality else "Smart Risk",
            "near": sg * lo, "far": sg * hi,
            "body_edge": sg * body}


def zone_block(o, h, l, c, origin: int, direction: int, ahead: int = 2, j: int | None = None,
               breaker: bool = False, style: str | None = None):
    """The order block a strategy uses, in `style` (from style_for; default: OB_STYLE, else Ore's).
    "body" (spec v39): Ore's block with the near edge at the first candle's body (his H4 drawing); breakers
    (breaker=True) and the wick edge (near_wick) stay as in "ore"."""
    style = style or OB_STYLE or "ore"
    if style in ("ore", "body"):
        ob = ore_order_block(o, h, l, c, origin, direction, ahead=ahead)
        if ob:
            ob["near_wick"] = ob["near"]
            if style == "body" and not breaker:
                ob["near"] = ob["body_edge"]
        return ob
    return sr_order_block(o, h, l, c, origin, direction, j=j, quality=style == "srq")
