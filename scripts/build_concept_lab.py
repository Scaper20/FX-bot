"""Data for Ore's Concept Lab page: real examples of every concept the scanner uses, drawn with the engine's own
functions, plus random H4/H1 windows for the 'mark the reversals' exercise (the scanner's reading kept for the reveal).

    python scripts/build_concept_lab.py docs/concept_lab/data.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.inducement_v74 import setups as v74_setups  # noqa: E402
from backtest.legsweep_v71 import load_pair  # noqa: E402
from engine import htf_bias as HB  # noqa: E402
from engine import structure as S  # noqa: E402
from engine.candles import resample  # noqa: E402
from engine.smc_poi import first_touch, htf_zones  # noqa: E402
from engine.smc_ranging import WINDOW, ranging_at  # noqa: E402
from engine.smc_structure import external_structure, irl_erl_bias, ore_order_block  # noqa: E402

PAIRS = ("GBPUSD", "XAUUSD", "EURUSD")
NAME = {"GBPUSD": "GBP/USD", "XAUUSD": "Gold", "EURUSD": "EUR/USD"}
DEC = {"GBPUSD": 5, "XAUUSD": 2, "EURUSD": 5}
SP = {"GBPUSD": 0.0001, "XAUUSD": 0.24, "EURUSD": 0.0001}
T25 = pd.Timestamp("2025-01-01", tz="UTC").value
RNG = np.random.default_rng(20261201)


def arr(F):
    return tuple(F[k].to_numpy(float) for k in ("open", "high", "low", "close"))


def ns(F):
    return F.index.as_unit("ns").asi8


def candles(F, a, b, pair):
    d = DEC[pair]
    sub = F.iloc[a:b + 1]
    return [[int(t // 10**9), round(o, d), round(h, d), round(lo, d), round(c, d)]
            for t, o, h, lo, c in zip(ns(sub), sub["open"], sub["high"], sub["low"], sub["close"])]


def r(pair, x):
    return round(float(x), DEC[pair])


def chart(pair, tf, F, a, b, marks, caption, extra=None):
    a, b = max(0, int(a)), min(len(F) - 1, int(b))
    t0, t1 = pd.Timestamp(int(ns(F)[a]), tz="UTC"), pd.Timestamp(int(ns(F)[b]), tz="UTC")
    span = f"{t0:%d %b} – {t1:%d %b %Y}" if t0.year == t1.year else f"{t0:%d %b %Y} – {t1:%d %b %Y}"
    out = {"pair": NAME[pair], "tf": tf, "span": span, "candles": candles(F, a, b, pair), "caption": caption,
           "marks": [{**m, **{k: m[k] - a for k in ("x", "x0", "x1") if k in m}} for m in marks]}
    out.update(extra or {})
    return out


def pick(cands, n=3, by_pair=True):
    """n candidates chosen at random (fixed seed), one per pair where possible."""
    cands = list(cands)
    RNG.shuffle(cands)
    out, used = [], set()
    for c in cands:
        if by_pair and c[0] in used and len(used) < len(PAIRS):
            continue
        out.append(c)
        used.add(c[0])
        if len(out) == n:
            break
    return out


# ------------------------------------------------------------------ concepts
def ex_swings(D):
    cands = []
    for p in PAIRS:
        H1 = D[p]["H1"]
        for k in RNG.choice(np.flatnonzero(ns(H1) >= T25)[100:-5], 6, replace=False):
            cands.append((p, int(k)))
    out = []
    for p, k in pick(cands):
        H1 = D[p]["H1"]
        o, h, l, c = arr(H1)
        sh, sl = S.swing_flags(h, l)
        a = k - 99
        m = [{"t": "dot", "x": i, "y": r(p, h[i]), "c": "bear", "pos": "above"} for i in range(a, k - 1) if sh[i]]
        m += [{"t": "dot", "x": i, "y": r(p, l[i]), "c": "bull", "pos": "below"} for i in range(a, k - 1) if sl[i]]
        out.append(chart(p, "H1", H1, a, k, m, "Dots = every swing high (red) and swing low (green) the scanner "
                         "counts: a candle with 2 lower highs (or 2 higher lows) on each side."))
    return out


def ex_structure(D):
    cands = []
    for p in PAIRS:
        H4 = D[p]["H4"]
        o, h, l, c = arr(H4)
        ev = external_structure(o, h, l, c, "close")
        js = np.array([e["j"] for e in ev])
        for b in np.flatnonzero(ns(H4) >= T25)[140::20]:
            inwin = [e for e in ev if b - 139 <= e["broken"] and e["j"] <= b]
            if len(inwin) >= 3 and any(e["kind"] == "MSS" for e in inwin):
                cands.append((p, int(b)))
        del js
    out = []
    for p, b in pick(cands):
        H4 = D[p]["H4"]
        o, h, l, c = arr(H4)
        a = b - 139
        m = []
        for e in external_structure(o, h, l, c, "close"):
            if not (a <= e["broken"] and e["j"] <= b):
                continue
            col = "bull" if e["dir"] == 1 else "bear"
            m.append({"t": "line", "x0": e["broken"], "x1": e["j"], "y0": r(p, e["level"]), "y1": r(p, e["level"]),
                      "c": col, "s": "solid" if e["kind"] == "MSS" else "dash", "label": e["kind"]})
            pv = e["protected"]
            if pv >= a:
                m.append({"t": "dot", "x": pv, "y": r(p, l[pv] if e["dir"] == 1 else h[pv]), "c": "struct",
                          "pos": "below" if e["dir"] == 1 else "above",
                          "label": "protected low" if e["dir"] == 1 else "protected high"})
        out.append(chart(p, "H4", H4, a, b, m, "BOS = a close beyond the last high (or low) while the trend continues. "
                         "MSS = a close beyond the protected swing: the trend turns. Purple dot = the swing that "
                         "launched each break (the protected low or high)."))
    return out


def ex_leg_pd(D):
    cands = []
    for p in PAIRS:
        H4 = D[p]["H4"]
        o, h, l, c = arr(H4)
        ev, rh, rl = external_structure(o, h, l, c, "close", track=True)
        for b in np.flatnonzero(ns(H4) >= T25)[::25]:
            last = [e for e in ev if e["j"] <= b]
            if last and b - 120 <= last[-1]["protected"] and np.isfinite(rh[b]):
                cands.append((p, int(b), last[-1]))
    out = []
    for p, b, e in pick(cands):
        H4 = D[p]["H4"]
        o, h, l, c = arr(H4)
        _, rh, rl = external_structure(o, h, l, c, "close", track=True)
        lo, hi = rl[b], rh[b]
        eq = (lo + hi) / 2
        s = e["protected"]
        a = max(0, min(s - 15, b - 89))
        up = e["dir"] == 1
        m = [{"t": "box", "x0": s, "x1": b, "y0": r(p, eq), "y1": r(p, hi), "c": "bear", "a": 0.10,
              "label": "premium (sell zone)"},
             {"t": "box", "x0": s, "x1": b, "y0": r(p, lo), "y1": r(p, eq), "c": "bull", "a": 0.10,
              "label": "discount (buy zone)"},
             {"t": "hline", "x0": s, "x1": b, "y": r(p, eq), "c": "struct", "s": "dot", "label": "50%"},
             {"t": "dot", "x": s, "y": r(p, l[s] if up else h[s]), "c": "struct", "pos": "below" if up else "above",
              "label": "leg start"}]
        out.append(chart(p, "H4", H4, a, b, m, f"The current H4 leg ({'up' if up else 'down'}) from the swing that "
                         "launched the last break to its extreme. Above the 50% line is premium, below is discount."))
    return out


def equal_levels(h, l, sh, sl, a, b, atr):
    out = []
    for flags, arrv, up in ((sh, h, True), (sl, l, False)):
        idx = [i for i in range(a, b - 1) if flags[i]]
        for i, s1 in enumerate(idx):
            for s2 in idx[i + 1:]:
                if s2 - s1 < 4 or abs(arrv[s1] - arrv[s2]) > 0.1 * atr:
                    continue
                lvl = max(arrv[s1], arrv[s2]) if up else min(arrv[s1], arrv[s2])
                mid = arrv[s1 + 1:s2]
                if (up and mid.max() > lvl) or (not up and mid.min() < lvl):
                    continue
                out.append((s1, s2, lvl, up))
                break
    return out


def atr14(h, l, c):
    pc = np.r_[c[0], c[:-1]]
    return pd.Series(np.maximum.reduce([h - l, np.abs(h - pc), np.abs(l - pc)])).rolling(14).mean().to_numpy()


def ex_liquidity(D):
    cands = []
    for p in PAIRS:
        H1 = D[p]["H1"]
        o, h, l, c = arr(H1)
        sh, sl = S.swing_flags(h, l)
        at = atr14(h, l, c)
        for b in RNG.choice(np.flatnonzero(ns(H1) >= T25)[120:-5], 40, replace=False):
            eqs = equal_levels(h, l, sh, sl, b - 99, b, at[b])
            if eqs:
                cands.append((p, int(b), eqs))
    out = []
    for p, b, eqs in pick(cands):
        H1, D1 = D[p]["H1"], D[p]["D1"]
        o, h, l, c = arr(H1)
        a = b - 99
        m = []
        for s1, s2, lvl, up in eqs[:3]:
            taken = [k for k in range(s2 + 1, b + 1) if (h[k] > lvl if up else l[k] < lvl)]
            x1 = taken[0] if taken else b
            m.append({"t": "hline", "x0": s1, "x1": x1, "y": r(p, lvl), "c": "liq", "s": "dot",
                      "label": "equal highs" if up else "equal lows"})
            if taken:
                m.append({"t": "dot", "x": taken[0], "y": r(p, h[taken[0]] if up else l[taken[0]]), "c": "liq",
                          "pos": "above" if up else "below", "label": "taken"})
        dts = pd.DatetimeIndex(D1.index)
        day = pd.Timestamp(int(ns(H1)[b]), tz="UTC").normalize()
        prev = D1[dts < day]
        if len(prev):
            pdh, pdl = prev["high"].iloc[-1], prev["low"].iloc[-1]
            x0 = int(np.searchsorted(ns(H1), day.value))
            if x0 <= b:
                m.append({"t": "hline", "x0": x0, "x1": b, "y": r(p, pdh), "c": "info", "s": "dash",
                          "label": "previous day high"})
                m.append({"t": "hline", "x0": x0, "x1": b, "y": r(p, pdl), "c": "info", "s": "dash",
                          "label": "previous day low"})
        out.append(chart(p, "H1", H1, a, b, m, "Liquidity the scanner looks at: equal highs / lows (two swing points "
                         "within 0.1 of an ATR, not taken in between) and the previous day's high and low."))
    return out


def ex_sweep(D):
    cands = []
    for p in PAIRS:
        H1 = D[p]["H1"]
        o, h, l, c = arr(H1)
        sh, sl = S.swing_flags(h, l)
        idx = np.flatnonzero(ns(H1) >= T25)
        for k in RNG.choice(idx[60:-25], 400, replace=False):
            for s in range(k - 40, k - 3):
                if sh[s] and h[s + 1:k].max() <= h[s] < h[k] and c[k] < h[s]:
                    cands.append((p, int(k), int(s), -1))
                    break
                if sl[s] and l[s + 1:k].min() >= l[s] > l[k] and c[k] > l[s]:
                    cands.append((p, int(k), int(s), 1))
                    break
    out = []
    for p, k, s, d in pick(cands):
        H1 = D[p]["H1"]
        o, h, l, c = arr(H1)
        lvl = h[s] if d == -1 else l[s]
        m = [{"t": "hline", "x0": s, "x1": k + 3, "y": r(p, lvl), "c": "liq", "s": "dot",
              "label": "swing high (liquidity)" if d == -1 else "swing low (liquidity)"},
             {"t": "dot", "x": k, "y": r(p, h[k] if d == -1 else l[k]), "c": "bear" if d == -1 else "bull",
              "pos": "above" if d == -1 else "below",
              "label": "sweep: wick through, close back" if d == -1 else "sweep: wick through, close back"}]
        out.append(chart(p, "H1", H1, k - 60, k + 20, m, "A sweep: a candle trades beyond an untaken swing point and "
                         "closes back on the other side of it (the stops above / below are taken)."))
    return out


def ex_inducement(D):
    cands = []
    for p in PAIRS:
        F = D[p]
        for d in (1, -1):
            for x in v74_setups(F["H4"], F["H1"], F["M15"], SP[p], d):
                if x["entry_type"] == "zone" and x["target_type"] == "leg" and x["t_arm"] >= T25:
                    cands.append((p, x))
    out = []
    for p, x in pick(cands):
        H1 = D[p]["H1"]
        t = ns(H1)
        ix = lambda v: int(np.searchsorted(t, int(v)))  # noqa: E731
        ls, ind, z, arm = ix(x["t_leg_start"]), ix(x["t_ind"]), ix(x["t_zone"]), ix(x["t_arm"])
        a = max(ls - 8, arm - 150)
        b = min(arm + 30, len(t) - 1)
        up = x["dir"] == 1
        m = [{"t": "box", "x0": ls, "x1": arm, "y0": r(p, x["leg_lo"]), "y1": r(p, x["leg_hi"]), "c": "struct",
              "a": 0.0, "label": "H4 leg"},
             {"t": "hline", "x0": ls, "x1": b, "y": r(p, x["eq"]), "c": "struct", "s": "dot", "label": "50%"},
             {"t": "hline", "x0": ind, "x1": b, "y": r(p, x["ind"]), "c": "liq", "s": "dot",
              "label": "inducement (liquidity)"},
             {"t": "dot", "x": ind, "y": r(p, x["ind"]), "c": "liq", "pos": "below" if up else "above"},
             {"t": "box", "x0": z, "x1": b, "y0": r(p, min(x["zone_bot"], x["zone_top"])),
              "y1": r(p, max(x["zone_bot"], x["zone_top"])), "c": "zone", "a": 0.25,
              "label": f"H1 {x['zone_kind']} beyond it"}]
        out.append(chart(p, "H1", H1, a, b, m, "Your v74 model: inside the H4 leg, a shallow H1 pullback that stays in "
                         f"{'premium' if up else 'discount'} is the inducement. The zone is the nearest untouched "
                         "order block or FVG beyond it, in the other half of the leg."))
    return out


def ob_events(H1):
    o, h, l, c = arr(H1)
    for e in external_structure(o, h, l, c, "close"):
        p = e["protected"]
        ob = ore_order_block(o, h, l, c, p, e["dir"], ahead=max(0, min(2, e["j"] - p)))
        if ob:
            yield e, ob


def ex_order_block(D):
    cands = []
    for p in PAIRS:
        H1 = D[p]["H1"]
        for e, ob in ob_events(H1):
            if e["kind"] == "MSS" and ns(H1)[e["j"]] >= T25:
                cands.append((p, e, ob))
    out = []
    for p, e, ob in pick(cands):
        H1 = D[p]["H1"]
        f, j = ob["first"], e["j"]
        lo, hi = sorted((ob["near"], ob["far"]))
        m = [{"t": "box", "x0": f, "x1": j + 25, "y0": r(p, lo), "y1": r(p, hi), "c": "zone", "a": 0.25,
              "label": f"order block ({ob['kind']})"},
             {"t": "line", "x0": e["broken"], "x1": j, "y0": r(p, e["level"]), "y1": r(p, e["level"]),
              "c": "bull" if e["dir"] == 1 else "bear", "s": "solid", "label": "MSS"}]
        out.append(chart(p, "H1", H1, min(f, e["broken"]) - 25, j + 30, m, "Your order block: a 2-candle engulfing or "
                         "3-candle formation at the swing that launched the break, boxed from its first candle "
                         "(near edge = where the limit order goes)."))
    return out


def ex_breaker(D):
    cands = []
    for p in PAIRS:
        H1 = D[p]["H1"]
        o, h, l, c = arr(H1)
        for e, ob in ob_events(H1):
            j = e["j"]
            if ns(H1)[j] < T25:
                continue
            lo, hi = sorted((ob["near"], ob["far"]))
            for k in range(j + 1, min(j + 60, len(c))):
                if (e["dir"] == 1 and c[k] < lo) or (e["dir"] == -1 and c[k] > hi):
                    cands.append((p, e, ob, k))
                    break
    out = []
    for p, e, ob, k in pick(cands):
        H1 = D[p]["H1"]
        f = ob["first"]
        lo, hi = sorted((ob["near"], ob["far"]))
        m = [{"t": "box", "x0": f, "x1": k, "y0": r(p, lo), "y1": r(p, hi), "c": "zone", "a": 0.22,
              "label": "order block"},
             {"t": "dot", "x": k, "y": r(p, H1["close"].iloc[k]), "c": "bear" if e["dir"] == 1 else "bull",
              "pos": "below" if e["dir"] == 1 else "above", "label": "closed through: it failed"},
             {"t": "box", "x0": k, "x1": k + 25, "y0": r(p, lo), "y1": r(p, hi), "c": "info", "a": 0.18,
              "label": "now a breaker (flipped)"}]
        out.append(chart(p, "H1", H1, f - 20, k + 28, m, "A breaker: an order block that price later closed through. "
                         "The same box is then expected to act the other way."))
    return out


def ex_fvg(D):
    cands = []
    for p in PAIRS:
        H1 = D[p]["H1"]
        for b in RNG.choice(np.flatnonzero(ns(H1) >= T25)[120:-5], 5, replace=False):
            cands.append((p, int(b)))
    out = []
    for p, b in pick(cands):
        H1 = D[p]["H1"]
        o, h, l, c = arr(H1)
        a = b - 89
        gaps = []
        for x in range(a, b - 1):
            if l[x + 2] > h[x]:
                gaps.append((x, h[x], l[x + 2], 1))
            elif h[x + 2] < l[x]:
                gaps.append((x, h[x + 2], l[x], -1))
        m = []
        for x, lo, hi, d in gaps[-8:]:
            seg = l[x + 3:b + 1] <= lo if d == 1 else h[x + 3:b + 1] >= hi       # filled = traded all the way through
            end = x + 3 + int(np.argmax(seg)) if len(seg) and seg.any() else b
            m.append({"t": "box", "x0": x, "x1": end, "y0": r(p, lo), "y1": r(p, hi), "c": "bull" if d == 1 else "bear",
                      "a": 0.22, "label": "FVG"})
        out.append(chart(p, "H1", H1, a, b, m, "Fair value gaps: 3 candles where the first candle's high and the third "
                         "candle's low don't overlap (or the reverse). Each box runs until price trades through it."))
    return out


def crt_events(H4):
    o, h, l, c = arr(H4)
    for i in range(len(c) - 1):
        x = i + 1
        if h[x] > h[i] and l[x] >= l[i] and S.crt_inside(o, h, l, c, i, c[x]):
            yield i, -1
        elif l[x] < l[i] and h[x] <= h[i] and S.crt_inside(o, h, l, c, i, c[x]):
            yield i, 1


def ex_crt(D):
    cands = [(p, i, d) for p in PAIRS for i, d in crt_events(D[p]["H4"]) if ns(D[p]["H4"])[i] >= T25]
    out = []
    for p, i, d in pick(cands):
        H4 = D[p]["H4"]
        o, h, l, c = arr(H4)
        x = i + 1
        mid = (h[i] + l[i]) / 2
        far = l[i] if d == -1 else h[i]
        m = [{"t": "box", "x0": i, "x1": x + 12, "y0": r(p, l[i]), "y1": r(p, h[i]), "c": "struct", "a": 0.07,
              "label": "C1 range"},
             {"t": "dot", "x": x, "y": r(p, h[x] if d == -1 else l[x]), "c": "bear" if d == -1 else "bull",
              "pos": "above" if d == -1 else "below", "label": "C2 sweeps, closes inside C1's body"},
             {"t": "hline", "x0": x, "x1": x + 12, "y": r(p, mid), "c": "info", "s": "dot", "label": "target 1: 50%"},
             {"t": "hline", "x0": x, "x1": x + 12, "y": r(p, far), "c": "info", "s": "dash",
              "label": "target 2: other side"}]
        out.append(chart(p, "H4", H4, i - 25, x + 15, m, "CRT: C1 sets the range. C2 trades beyond one side and closes "
                         "back inside C1's body (your rule). The expected move is back to the 50% and then the far "
                         "side."))
    return out


def ex_cisd(D):
    out = []
    cands = []
    for p in PAIRS:
        H4, M15 = D[p]["H4"], D[p]["M15"]
        t4, t15 = ns(H4), ns(M15)
        for i, d in crt_events(H4):
            if t4[i] < T25:
                continue
            x = i + 1
            a15 = int(np.searchsorted(t15, t4[x]))
            b15 = int(np.searchsorted(t15, t4[x] + pd.Timedelta("4h").value))
            if b15 - a15 < 12:
                continue
            o, h, l, c = arr(M15)
            if d == 1:
                o, h, l, c = S.mirror(o, h, l, c)
            top = a15 + int(np.argmax(h[a15:b15]))
            got = S.cisd_level(o, c, top)
            trig = S.first_cisd(o, c, top, min(len(c), b15 + 16))
            if got is None or trig < 0:
                continue
            cands.append((p, top, got, trig, d))
    for p, top, (lvl, last_up), trig, d in pick(cands):
        M15 = D[p]["M15"]
        o, h, l, c = arr(M15)
        sg = 1 if d == -1 else -1
        first = last_up
        oo, cc = (o, c) if d == -1 else (-o, -c)
        while first - 1 >= 0 and cc[first - 1] > oo[first - 1]:
            first -= 1
        m = [{"t": "dot", "x": top, "y": r(p, h[top] if d == -1 else l[top]), "c": "liq",
              "pos": "above" if d == -1 else "below", "label": "sweep extreme (inside C2)"},
             {"t": "hline", "x0": first, "x1": trig, "y": r(p, sg * lvl), "c": "struct", "s": "solid",
              "label": "CISD level"},
             {"t": "dot", "x": trig, "y": r(p, c[trig]), "c": "bear" if d == -1 else "bull",
              "pos": "below" if d == -1 else "above", "label": "close through it = trigger"}]
        out.append(chart(p, "M15", M15, top - 30, trig + 20, m, "CISD, the live CRT trigger: the level is the open of "
                         "the run of candles that made the sweep extreme. The first close back through it is the "
                         "entry signal (this is TTrades' definition)."))
    return out


def ex_htf_poi(D):
    cands = []
    for p in PAIRS:
        H4, H1 = D[p]["H4"], D[p]["H1"]
        z = htf_zones(H4, "H4")
        z = z[z["type"] != "BB"].reset_index(drop=True)
        z["touch"] = first_touch(z, H1)
        z = z[(z["touch"] < np.iinfo(np.int64).max) & (z["created"] >= T25)]
        t = ns(H1)
        for _, row in z.iterrows():
            gap = int(np.searchsorted(t, row["touch"])) - int(np.searchsorted(t, row["created"]))
            if 3 <= gap <= 110:                        # the zone's birth stays on the chart
                cands.append((p, row))
    out = []
    for p, row in pick(cands):
        H1 = D[p]["H1"]
        t = ns(H1)
        cr, tc = int(np.searchsorted(t, row["created"])), int(np.searchsorted(t, row["touch"]))
        kind = "order block" if row["type"] == "OB" else "FVG"
        side = "buy" if row["dir"] == 1 else "sell"
        m = [{"t": "box", "x0": cr, "x1": tc + 12, "y0": r(p, row["lo"]), "y1": r(p, row["hi"]), "c": "zone", "a": 0.25,
              "label": f"H4 {kind} ({side} zone)"},
             {"t": "dot", "x": tc, "y": r(p, H1["low"].iloc[tc] if row["dir"] == 1 else H1["high"].iloc[tc]),
              "c": "liq", "pos": "below" if row["dir"] == 1 else "above", "label": "first tap"}]
        a = cr - 20
        out.append(chart(p, "H1", H1, a, tc + 30, m, "Ore's model starts here: a fresh H4 order block or FVG, and the "
                         "first time price comes back to it (on H1). Then it waits for the M15 pattern."))
    return out


def ex_irl_erl(D):
    cands = []
    for p in PAIRS:
        H4 = D[p]["H4"]
        for b in RNG.choice(np.flatnonzero(ns(H4) >= T25)[120:-5], 6, replace=False):
            cands.append((p, int(b)))
    out = []
    for p, b in pick(cands):
        H4 = D[p]["H4"]
        o, h, l, c = arr(H4)
        _, rh, rl = external_structure(o, h, l, c, "close", track=True)
        bias, _ = irl_erl_bias(o, h, l, c)
        a = b - 119
        hi, lo = rh[b], rl[b]
        m = [{"t": "hline", "x0": a, "x1": b, "y": r(p, hi), "c": "liq", "s": "dash", "label": "ERL high (stops above)"},
             {"t": "hline", "x0": a, "x1": b, "y": r(p, lo), "c": "liq", "s": "dash", "label": "ERL low (stops below)"}]
        for x in range(a, b - 1):
            for d, glo, ghi in ((1, h[x], l[x + 2]), (-1, h[x + 2], l[x])):
                if ghi <= glo or not (lo < glo and ghi < hi):
                    continue
                after = slice(x + 3, b + 1)
                untouched = (l[after].min(initial=np.inf) > ghi) if d == 1 else (h[after].max(initial=-np.inf) < glo)
                if untouched:
                    m.append({"t": "box", "x0": x, "x1": b, "y0": r(p, glo), "y1": r(p, ghi),
                              "c": "bull" if d == 1 else "bear", "a": 0.2, "label": "IRL (open FVG)"})
        word = {1: "up (towards the ERL high)", -1: "down (towards the ERL low)", 0: "none yet"}[int(bias[b])]
        out.append(chart(p, "H4", H4, a, b, m[:8], f"IRL/ERL: price travels between the range's outer liquidity (ERL) "
                         f"and open gaps inside it (IRL). The scanner's draw at the last candle: {word}."))
    return out


def ex_ranging(D):
    picks = []
    for want, n in ((True, 2), (False, 1)):
        cands = []
        for p in PAIRS:
            D1 = D[p]["D1"]
            for k in np.flatnonzero(ns(D1) >= pd.Timestamp("2024-01-01", tz="UTC").value)[::3]:
                if ranging_at(D1, int(k), "ore", WINDOW["D1"]) is want:
                    cands.append((p, int(k), want))
        picks += pick(cands, n)
    out = []
    for p, k, want in picks:
        D1 = D[p]["D1"]
        o, h, l, c = arr(D1)
        a = k - WINDOW["D1"] + 1
        m = [{"t": "box", "x0": a, "x1": k, "y0": r(p, l[a:k + 1].min()), "y1": r(p, h[a:k + 1].max()), "c": "struct",
              "a": 0.06, "label": "ranging (your rule)" if want else "not ranging"}]
        out.append(chart(p, "D1", D1, k - 50, k, m, "Your ranging rule (v46): over the last 20 daily candles, no break "
                         "of structure and equal highs or lows still intact. The box marks the 20-day window."))
    return out


def ex_trend(D):
    cands = []
    for p in PAIRS:
        D1 = D[p]["D1"]
        for k in np.flatnonzero(ns(D1) >= T25)[::15]:
            cands.append((p, int(k)))
    out = []
    for p, k in pick(cands):
        D1 = D[p]["D1"]
        o, h, l, c = arr(D1)
        a = k - 119
        m, last = [], 0
        for e in external_structure(o, h, l, c, "close"):
            if e["j"] > k:
                break
            last = e["dir"]
            if a <= e["broken"]:
                m.append({"t": "line", "x0": e["broken"], "x1": e["j"], "y0": r(p, e["level"]), "y1": r(p, e["level"]),
                          "c": "bull" if e["dir"] == 1 else "bear", "s": "solid" if e["kind"] == "MSS" else "dash",
                          "label": e["kind"]})
        s = HB.sentiment(D1, int(ns(D1)[k] + pd.Timedelta("1D").value))
        wk = {1: "up", -1: "down", 0: "no clear direction"}[s.get("W", {}).get("structure", 0)]
        out.append(chart(p, "D1", D1, a, k, m, f"The daily trend is the last daily BOS / MSS: here {'up' if last == 1 else 'down'}. "
                         f"Weekly structure at that time (finished weeks): {wk}."))
    return out


CONCEPTS = [
    ("swings", "Swing highs and lows", "Structure", ex_swings,
     "Every structure decision starts from swing points. The scanner marks a swing high when a candle's high has two "
     "lower highs on each side (a swing low is the mirror). It only knows the swing two candles later.",
     ["every smart-money strategy"], ["Too many", "Too few", "Wrong candle", "Missed an obvious one", "Spot on"]),
    ("structure", "BOS and MSS", "Structure", ex_structure,
     "The scanner follows the external structure only: the leg high (or low) is fixed once price pulls away from it. A "
     "candle CLOSING beyond it is a BOS. A close beyond the protected swing that launched the last break is an MSS, "
     "the change of trend. Wicks don't count as breaks.",
     ["IRL/ERL", "Lingard", "Ore's model", "Order block", "Toni", "D1 trend"],
     ["Break too early", "Break too late", "Should count wicks", "Wrong protected swing", "Missed a break", "Spot on"]),
    ("leg_pd", "The leg, premium and discount", "Structure", ex_leg_pd,
     "The leg runs from the swing that launched the last break to the leg's extreme. Its 50% splits premium (top half) "
     "from discount (bottom half). Buys belong in discount, sells in premium.",
     ["v73 / v74 tests", "IRL/ERL"], ["Leg starts in the wrong place", "Leg ends in the wrong place",
                                       "Should use a higher timeframe", "Spot on"]),
    ("liquidity", "Liquidity", "Liquidity", ex_liquidity,
     "Liquidity is where stops rest: above swing highs and below swing lows, more so at equal highs or lows and at the "
     "previous day's high and low.",
     ["CRT", "Lingard", "v71-v74 tests"], ["Not real equal highs/lows", "Missed obvious liquidity",
                                            "These levels don't matter", "Spot on"]),
    ("sweep", "Sweep", "Liquidity", ex_sweep,
     "A sweep is a candle that trades beyond an untaken swing point and closes back on the other side of it.",
     ["CRT", "v71 / v72 tests"], ["Not a real sweep", "Needs a bigger sweep", "Should close further back",
                                   "Wrong swing", "Spot on"]),
    ("inducement", "Inducement", "Liquidity", ex_inducement,
     "Your rule from v74: inside the H4 leg, an H1 pullback that stays in premium (for a buy) is inducement, liquidity "
     "to be taken. The trade zone is the nearest untouched order block or FVG beyond it, in discount.",
     ["v74 test"], ["Not an inducement", "Wrong zone", "Zone should be further left", "Leg drawn wrong",
                    "Spot on"]),
    ("order_block", "Order block", "Zones", ex_order_block,
     "Your definition: a 2-candle engulfing, or a 3-candle formation (candle, pin bar, engulfing), at the swing that "
     "launched the break. The box is drawn from the first candle; its near edge is the limit entry.",
     ["IRL/ERL", "Lingard", "Ore's model", "Order block"],
     ["Not an order block", "Box too big", "Box too small", "Wrong candle", "Better block nearby", "Spot on"]),
    ("breaker", "Breaker block", "Zones", ex_breaker,
     "An order block that price later closes through. The scanner then treats the same box as a zone the other way "
     "(Ore's model uses M15 breakers).",
     ["Ore's model (M15)", "Toni (paused)"], ["Not a real failure", "Should need a body close",
                                               "Box drawn wrong", "Spot on"]),
    ("fvg", "Fair value gap", "Zones", ex_fvg,
     "Three candles where candle 1's high and candle 3's low leave a gap (bullish), or the reverse (bearish). Any size "
     "counts.",
     ["CRT (FVG rule)", "Ore's model", "IRL/ERL bias"], ["Too small to matter", "Missed one", "Should need displacement",
                                                          "Spot on"]),
    ("crt", "CRT", "Entry models", ex_crt,
     "Candle 1 sets the range. Candle 2 trades beyond one side and closes back inside candle 1's body. Targets are the "
     "50% and then the far side. The live CRT uses D1 and H4 ranges.",
     ["CRT"], ["Not a valid CRT", "Should close inside the range, not the body", "Sweep too small", "Spot on"]),
    ("cisd", "CISD trigger", "Entry models", ex_cisd,
     "On the entry timeframe: the CISD level is the open of the run of up candles that made the sweep high (mirror "
     "for lows). The first close back through it is the trigger.",
     ["CRT"], ["Level in the wrong place", "Trigger too early", "Trigger too late", "Spot on"]),
    ("htf_poi", "H4 zone and first tap", "Entry models", ex_htf_poi,
     "Ore's model: a fresh H4 order block or FVG, and the first time price comes back into it. Only then does the M15 "
     "pattern count.",
     ["Ore's model"], ["Not a zone I'd use", "Zone drawn wrong", "Already used before", "Spot on"]),
    ("irl_erl", "IRL / ERL", "Bias", ex_irl_erl,
     "External range liquidity (ERL) sits beyond the range high and low. Internal range liquidity (IRL) is open FVGs "
     "inside. After taking one side, price is expected to travel to the other.",
     ["IRL/ERL"], ["Range drawn wrong", "Draw points the wrong way", "Gaps don't matter", "Spot on"]),
    ("ranging", "Ranging market", "Bias", ex_ranging,
     "Your rule from v46: in the last 20 daily candles there is no break of structure and equal highs or lows are "
     "still intact. Ranging days are skipped by Lingard, the order block and Ore's model.",
     ["Lingard", "Order block", "Ore's model"], ["It's ranging", "It's trending", "Partly", "Spot on"]),
    ("trend", "Daily trend and weekly", "Bias", ex_trend,
     "The daily trend is the direction of the last daily BOS or MSS. The weekly structure uses finished weeks only. "
     "Most strategies need the daily trend on their side; CRT also skips trades against the weekly.",
     ["every strategy"], ["Trend is the other way", "Should use highs/lows (HH/HL)", "Weekly is wrong", "Spot on"]),
]


def reversal_windows(D, n_each=15):
    out = []
    for tf, wlen in (("H4", 120), ("H1", 120)):
        cands = []
        for p in PAIRS:
            F = D[p][tf]
            o, h, l, c = arr(F)
            ev = external_structure(o, h, l, c, "close")
            for b in RNG.choice(np.flatnonzero(ns(F) >= pd.Timestamp("2024-01-01", tz="UTC").value)[wlen:-5], 30,
                                replace=False):
                a = int(b) - wlen + 1
                inwin = [e for e in ev if a <= e["broken"] and e["j"] <= b]
                cands.append((p, int(b), a, inwin))
        for p, b, a, inwin in pick(cands, n_each):
            F = D[p][tf]
            o, h, l, c = arr(F)
            sc = [{"kind": e["kind"], "dir": e["dir"], "j": e["j"] - a, "broken": e["broken"] - a,
                   "level": r(p, e["level"]), "start": e["protected"] - a,
                   "start_y": r(p, l[e["protected"]] if e["dir"] == 1 else h[e["protected"]])} for e in inwin]
            ch = chart(p, tf, F, a, b, [], "")
            ch["scanner"] = sc
            out.append(ch)
    RNG.shuffle(out)
    for i, ch in enumerate(out):
        ch["id"] = f"rev{i + 1:02d}"
    return out


def main(path):
    D = {}
    for p in PAIRS:
        _, m1, F = load_pair(p)
        F["H1"] = resample(m1, "H1", "utc0")
        D[p] = F
    concepts = []
    for cid, name, group, fn, what, used, reasons in CONCEPTS:
        exs = fn(D)
        for i, e in enumerate(exs):
            e["id"] = f"{cid}-{i + 1}"
        concepts.append({"id": cid, "name": name, "group": group, "what": what, "used": used, "reasons": reasons,
                         "examples": exs})
        print(cid, len(exs), flush=True)
    data = {"built": "1 Dec 2026", "concepts": concepts, "reversals": reversal_windows(D)}
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, separators=(",", ":")))
    print("reversals", len(data["reversals"]), "bytes", Path(path).stat().st_size)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "docs/concept_lab/data.json")
