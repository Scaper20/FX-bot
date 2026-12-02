"""Ore's reversal model (spec v75, docs/spec-v75-reversal-model.md): a fixed range low on the level timeframe is
swept, a turn-timeframe candle BODY closes above the last small swing high before the low, buy the entry-timeframe zone
at the low (Ore's 2/3-candle block, else the first FVG of the move up), stop under the sweep, target the range high.
Sells run the same code on mirrored prices. Shared by the backtest (backtest/reversal_v75.py) and the live scanner
(engine/reversal_live.py, watch only: it failed every fair test, specs v75 / v75b / v75c)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import structure as S
from .smc_structure import external_structure, ore_order_block

TFS = {"A": ("H4", "H1", "M15"), "B": ("H1", "M15", "M15"), "C": ("D1", "H4", "H1")}   # C = v75b
TARGETS = ("range", "3R")
WITHIN, SWING_BACK, FIXED, E_VALID, MIN_RR = 24, 40, 3, 16, 3.0


class TF:
    """Candles of one timeframe in bull space (mirrored for sells)."""

    def __init__(self, F: pd.DataFrame, d: int):
        o, h, l, c = (F[k].to_numpy(float) for k in ("open", "high", "low", "close"))
        if d == -1:
            o, h, l, c = S.mirror(o, h, l, c)
        self.o, self.h, self.l, self.c = o, h, l, c
        self.to = F.index.as_unit("ns").asi8
        self.tc = pd.DatetimeIndex(F["close_time_utc"]).as_unit("ns").asi8
        self.n = len(c)

    def after(self, t_ns):
        """First candle that opens at or after t_ns."""
        return int(np.searchsorted(self.to, t_ns, side="left"))

    def closed_by(self, t_ns):
        """Last candle closed by t_ns (-1 if none)."""
        return int(np.searchsorted(self.tc, t_ns, side="right")) - 1


def swings3(h):
    s = np.zeros(len(h), bool)
    s[1:-1] = (h[1:-1] > h[:-2]) & (h[1:-1] > h[2:])
    return s


def atr14(h, l, c):
    pc = np.r_[c[0], c[:-1]]
    return pd.Series(np.maximum.reduce([h - l, np.abs(h - pc), np.abs(l - pc)])).rolling(14).mean().to_numpy()


def reaction_ok(TT, b, m, react, atr):
    """Ore's 'immediate reaction away' measures (turn timeframe, bull space). Returns the decision candle or -1."""
    if react == "none":
        return m
    if react == "fast":
        return m if m - b <= 3 else -1
    jd = max(m, b + 3)
    if jd >= TT.n:
        return -1
    if react == "fvg":
        ok = any(TT.l[x + 2] > TT.h[x] for x in range(max(0, b - 1), b + 2) if x + 2 <= b + 3)
    else:
        ok = np.isfinite(atr[b]) and TT.h[b + 1:b + 4].max() - TT.l[b] >= atr[b]
    if not ok or TT.l[m + 1:jd + 1].min(initial=np.inf) < TT.l[b]:     # no new low while waiting
        return -1
    return jd


def setups(L: pd.DataFrame, T: pd.DataFrame, E: pd.DataFrame, sp: float, d: int, react: str = "none"):
    """v75 orders in direction d (+1 turn up / -1 turn down), real prices out. Only candles closed by each decision."""
    sg = 1.0 if d == 1 else -1.0
    TL, TT, TE = TF(L, d), TF(T, d), TF(E, d)
    _, rh, rl = external_structure(TL.o, TL.h, TL.l, TL.c, "close", track=True)
    sh3, atr = swings3(TT.h), atr14(TT.h, TT.l, TT.c)
    iL = np.searchsorted(TL.tc, TT.to, side="right") - 1                 # last level candle closed before k opens
    used = set()
    for k in range(1, TT.n):
        i = int(iL[k])
        if i < FIXED - 1 or not np.isfinite(rl[i]) or not np.isfinite(rh[i]):
            continue
        lo, hi = rl[i], rh[i]
        if not TT.l[k] < lo or lo in used:
            continue
        used.add(lo)                                                     # only the first trade below a level counts
        if not np.all(rl[i - FIXED + 1:i + 1] == lo):                    # not a fixed range low yet: no setup
            continue
        below = np.flatnonzero(TL.c[i + 1:] < lo)                         # a level close below = a break, not a sweep
        void_t = TL.tc[i + 1 + below[0]] if len(below) else np.iinfo(np.int64).max
        bottom, conf = k, None
        for m in range(k, min(TT.n, k + WITHIN)):
            if TT.tc[m] >= void_t:
                break
            if TT.l[m] < TT.l[bottom]:
                bottom = m
            if m == bottom:
                continue
            qs = np.flatnonzero(sh3[max(1, bottom - SWING_BACK):bottom]) + max(1, bottom - SWING_BACK)
            if len(qs) and TT.c[m] > TT.h[qs[-1]]:
                conf = (m, int(qs[-1]))
                break
        if conf is None:
            continue
        m, q = conf
        jd = reaction_ok(TT, bottom, m, react, atr)
        if jd < 0 or TT.tc[jd] >= void_t:
            continue
        t_dec = TT.tc[jd]
        a, z = TE.after(TT.to[k]), TE.closed_by(t_dec)
        if z <= a:
            continue
        eb = a + int(np.argmin(TE.l[a:z + 1]))
        ob = ore_order_block(TE.o, TE.h, TE.l, TE.c, eb, 1, ahead=max(0, min(2, z - eb)))
        if ob and ob["last"] <= z:
            e, src, zf, zlo = float(ob["near"]), "OB", int(ob["first"]), float(ob["far"])
        else:
            gaps = [x for x in range(eb, z - 1) if TE.l[x + 2] > TE.h[x]]
            if not gaps:
                continue
            e, src, zf, zlo = float(TE.l[gaps[0] + 2]), "FVG", gaps[0], float(TE.h[gaps[0]])
        stop = float(TE.l[eb]) - 2 * sp
        if not (stop < e < TE.c[z]):
            continue
        risk = e - stop
        for tg in TARGETS:
            tgt = hi if tg == "range" else e + MIN_RR * risk
            if tgt - e < MIN_RR * risk - 1e-12:
                continue
            yield {"dir": d, "react": react, "target_type": tg, "src": src, "t_level": int(TL.to[i]),
                   "t_sweep": int(TT.to[k]), "t_low": int(TT.to[bottom]), "t_swing": int(TT.to[q]),
                   "t_conf": int(TT.to[m]), "t_order": int(t_dec), "t_zone": int(TE.to[zf]), "t_ebottom": int(TE.to[eb]),
                   "t_win_end": int(TE.tc[min(z + E_VALID, TE.n - 1)]), "level": sg * lo, "range_far": sg * hi,
                   "swing": sg * TT.h[q], "entry": sg * e, "stop": sg * stop, "tgt": sg * tgt, "rr": (tgt - e) / risk,
                   "zone_lo": min(sg * zlo, sg * e), "zone_hi": max(sg * zlo, sg * e), "t_zone_last": int(TE.to[z])}
