"""Candle stories (spec v80): classify every candle by shape, by what it did against the candle
before, and by the three-candle formations, and say it in plain words.

Works on any OHLC frame (D1 in the spec, H4 in its part C). Everything for candle t uses only
candles up to t, plus the ATR of the 20 candles before t.

    flags = classify(F)           # one boolean column per story in STORIES, plus measures
    text  = narrate(F, k)         # plain-words story of candle k
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# story -> direction the books claim (+1 bullish, -1 bearish, 0 neutral / volatility)
STORIES: dict[str, int] = {
    # single shapes
    "marubozu_bull": +1, "marubozu_bear": -1, "strong_bull": +1, "strong_bear": -1,
    "doji": 0, "long_legged_doji": 0, "dragonfly": +1, "gravestone": -1, "spinning_top": 0,
    "hammer": +1, "hanging_man": -1, "shooting_star": -1, "inverted_hammer": +1,
    # size
    "big": 0, "small": 0, "nr4": 0, "nr7": 0, "wr7": 0,
    # today against yesterday
    "inside_day": 0, "outside_up": +1, "outside_down": -1,
    "crt_bull": +1, "crt_bear": -1, "crt_bull_body": +1, "crt_bear_body": -1,
    "breakout_up": +1, "breakout_down": -1,
    "engulf_bull": +1, "engulf_bear": -1, "harami_bull": +1, "harami_bear": -1,
    "piercing": +1, "dark_cloud": -1, "tweezer_bottom": +1, "tweezer_top": -1,
    # three candles
    "morning_star": +1, "evening_star": -1, "three_soldiers": +1, "three_crows": -1,
    "three_inside_up": +1, "three_inside_down": -1, "three_outside_up": +1, "three_outside_down": -1,
}

NAMES: dict[str, str] = {
    "marubozu_bull": "bullish marubozu", "marubozu_bear": "bearish marubozu",
    "strong_bull": "strong bullish body", "strong_bear": "strong bearish body",
    "doji": "doji", "long_legged_doji": "long-legged doji", "dragonfly": "dragonfly doji",
    "gravestone": "gravestone doji", "spinning_top": "spinning top", "hammer": "hammer",
    "hanging_man": "hanging man", "shooting_star": "shooting star", "inverted_hammer": "inverted hammer",
    "big": "big day (>= 1.5 ATR)", "small": "small day (<= 0.6 ATR)", "nr4": "NR4", "nr7": "NR7",
    "wr7": "widest of 7 (WR7)", "inside_day": "inside day", "outside_up": "outside day, closed up",
    "outside_down": "outside day, closed down", "crt_bull": "swept yesterday's low, closed back inside",
    "crt_bear": "swept yesterday's high, closed back inside",
    "crt_bull_body": "swept yesterday's low, closed inside its body",
    "crt_bear_body": "swept yesterday's high, closed inside its body",
    "breakout_up": "closed above yesterday's high", "breakout_down": "closed below yesterday's low",
    "engulf_bull": "bullish engulfing", "engulf_bear": "bearish engulfing", "harami_bull": "bullish harami",
    "harami_bear": "bearish harami", "piercing": "piercing line", "dark_cloud": "dark cloud cover",
    "tweezer_bottom": "tweezer bottom", "tweezer_top": "tweezer top", "morning_star": "morning star",
    "evening_star": "evening star", "three_soldiers": "three white soldiers", "three_crows": "three black crows",
    "three_inside_up": "three inside up", "three_inside_down": "three inside down",
    "three_outside_up": "three outside up", "three_outside_down": "three outside down",
}

SINGLE = ["marubozu_bull", "marubozu_bear", "strong_bull", "strong_bear", "doji", "long_legged_doji",
          "dragonfly", "gravestone", "spinning_top", "hammer", "hanging_man", "shooting_star", "inverted_hammer"]


def atr_before(F: pd.DataFrame, n: int = 20) -> pd.Series:
    """Mean true range of the n candles BEFORE each candle (known at its close)."""
    pc = F["close"].shift()
    tr = np.maximum(F["high"] - F["low"], np.maximum((F["high"] - pc).abs(), (F["low"] - pc).abs()))
    return tr.shift(1).rolling(n).mean()


def classify(F: pd.DataFrame, atr: pd.Series | None = None) -> pd.DataFrame:
    o, h, l, c = (F[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    a = (atr if atr is not None else atr_before(F)).to_numpy(float)
    R = h - l
    Rs = np.where(R > 0, R, np.nan)
    top, bot = np.maximum(o, c), np.minimum(o, c)
    B, U, W = (top - bot) / Rs, (h - top) / Rs, (bot - l) / Rs
    CL = (c - l) / Rs
    up, dn = c > o, c < o

    def sh(x, k=1):
        y = np.roll(x.astype(float), k)
        y[:k] = np.nan
        return y

    out = {"B": B, "U": U, "W": W, "CL": CL, "R_atr": R / a, "atr": a}
    # ---- single shape, first match wins
    taken = np.zeros(len(F), bool)

    def take(mask):
        nonlocal taken
        m = mask & ~taken & np.isfinite(B)
        taken |= m
        return m

    doji = take(B <= 0.10)
    out["dragonfly"] = doji & (U <= 0.10)
    out["gravestone"] = doji & (W <= 0.10) & ~out["dragonfly"]
    out["long_legged_doji"] = doji & (U >= 0.30) & (W >= 0.30)
    out["doji"] = doji & ~out["dragonfly"] & ~out["gravestone"] & ~out["long_legged_doji"]
    prior = sh(c, 1) - sh(c, 6)
    ham = take((B <= 0.35) & (W >= 2 * B) & (U <= 0.15))
    out["hammer"], out["hanging_man"] = ham & (prior < 0), ham & (prior > 0)
    star = take((B <= 0.35) & (U >= 2 * B) & (W <= 0.15))
    out["shooting_star"], out["inverted_hammer"] = star & (prior > 0), star & (prior < 0)
    out["spinning_top"] = take(B <= 0.35)
    mar = take(B >= 0.85)
    out["marubozu_bull"], out["marubozu_bear"] = mar & up, mar & dn
    stg = take(B >= 0.60)
    out["strong_bull"], out["strong_bear"] = stg & up, stg & dn
    # ---- size
    Rp = pd.Series(R)
    out["big"] = R >= 1.5 * a
    out["small"] = R <= 0.6 * a
    out["nr4"] = (R <= Rp.shift(1).rolling(3).min().to_numpy()) & (R > 0)
    out["nr7"] = (R <= Rp.shift(1).rolling(6).min().to_numpy()) & (R > 0)
    out["wr7"] = R >= Rp.shift(1).rolling(6).max().to_numpy()
    # ---- today vs yesterday
    po, ph, pl, pc = sh(o), sh(h), sh(l), sh(c)
    ptop, pbot = np.maximum(po, pc), np.minimum(po, pc)
    pR = np.where(ph - pl > 0, ph - pl, np.nan)
    pB = (ptop - pbot) / pR
    pup, pdn = pc > po, pc < po
    out["inside_day"] = (h <= ph) & (l >= pl)
    outside = (h > ph) & (l < pl)
    out["outside_up"], out["outside_down"] = outside & up, outside & dn
    out["crt_bear"] = (h > ph) & (l >= pl) & (c < ph)
    out["crt_bull"] = (l < pl) & (h <= ph) & (c > pl)
    out["crt_bear_body"] = out["crt_bear"] & (c <= ptop) & (c >= pbot)
    out["crt_bull_body"] = out["crt_bull"] & (c <= ptop) & (c >= pbot)
    out["breakout_up"], out["breakout_down"] = c > ph, c < pl
    covers = (bot <= pbot) & (top >= ptop) & ((bot < pbot) | (top > ptop))
    out["engulf_bull"] = up & pdn & (pB >= 0.10) & covers
    out["engulf_bear"] = dn & pup & (pB >= 0.10) & covers
    within = (top <= ptop) & (bot >= pbot)
    out["harami_bull"] = up & pdn & (pB >= 0.50) & within
    out["harami_bear"] = dn & pup & (pB >= 0.50) & within
    pmid = (po + pc) / 2
    out["piercing"] = pdn & (pB >= 0.50) & up & (c > pmid) & (c < po)
    out["dark_cloud"] = pup & (pB >= 0.50) & dn & (c < pmid) & (c > po)
    out["tweezer_bottom"] = pdn & up & (np.abs(l - pl) <= 0.05 * a)
    out["tweezer_top"] = pup & dn & (np.abs(h - ph) <= 0.05 * a)
    # ---- three candles (d2 = two days ago, d1 = yesterday)
    o2, c2 = sh(o, 2), sh(c, 2)
    B2 = sh(B, 2)
    B1 = sh(B, 1)
    mid2 = (o2 + c2) / 2
    out["morning_star"] = (c2 < o2) & (B2 >= 0.5) & (B1 <= 0.3) & up & (c > mid2)
    out["evening_star"] = (c2 > o2) & (B2 >= 0.5) & (B1 <= 0.3) & dn & (c < mid2)
    CLs = pd.Series(CL)
    strong_up = up & (B >= 0.5) & (CL >= 0.7) & (c > pc)
    strong_dn = dn & (B >= 0.5) & (CL <= 0.3) & (c < pc)
    su = pd.Series(strong_up.astype(float))
    sd = pd.Series(strong_dn.astype(float))
    out["three_soldiers"] = (su.rolling(3).sum() == 3).to_numpy()
    out["three_crows"] = (sd.rolling(3).sum() == 3).to_numpy()
    del CLs
    hb1 = sh(out["harami_bull"].astype(float)) == 1
    hs1 = sh(out["harami_bear"].astype(float)) == 1
    out["three_inside_up"] = hb1 & (c > o2)
    out["three_inside_down"] = hs1 & (c < o2)
    eb1 = sh(out["engulf_bull"].astype(float)) == 1
    es1 = sh(out["engulf_bear"].astype(float)) == 1
    out["three_outside_up"] = eb1 & (c > pc)
    out["three_outside_down"] = es1 & (c < pc)

    df = pd.DataFrame(out, index=F.index)
    for k in STORIES:
        df[k] = df[k].fillna(False).astype(bool) if df[k].dtype == object else df[k].astype(bool)
    ok = np.isfinite(a) & np.isfinite(B) & np.isfinite(sh(c, 6))
    df.loc[~ok, list(STORIES)] = False
    df["valid"] = ok
    return df


def stories_at(flags: pd.DataFrame, k: int) -> list[str]:
    row = flags.iloc[k]
    return [s for s in STORIES if bool(row[s])]


def narrate(F: pd.DataFrame, k: int, flags: pd.DataFrame | None = None, tf_word: str = "day") -> str:
    """Plain-words story of candle k: who controlled, what was rejected, what it did against the last one."""
    fl = flags if flags is not None else classify(F)
    r = fl.iloc[k]
    if not bool(r["valid"]):
        return "Not enough history to read this candle."
    o, h, l, c = (float(F[x].iloc[k]) for x in ("open", "high", "low", "close"))
    parts = []
    side = "buyers" if c > o else "sellers" if c < o else "neither side"
    cl = float(r["CL"])
    where = "near its high" if cl >= 0.75 else "near its low" if cl <= 0.25 else "in the middle of its range"
    parts.append(f"The {tf_word} moved {r['R_atr']:.1f}x a normal {tf_word}; {side} finished ahead, closing {where}.")
    if r["U"] >= 0.35:
        parts.append("Higher prices were tried and rejected (long upper wick).")
    if r["W"] >= 0.35:
        parts.append("Lower prices were tried and rejected (long lower wick).")
    rel = []
    if k > 0:
        ph, pl = float(F["high"].iloc[k - 1]), float(F["low"].iloc[k - 1])
        took_h, took_l = h > ph, l < pl
        if took_h and took_l:
            rel.append(f"It took both the previous {tf_word}'s high and low")
        elif took_h:
            rel.append(f"It took the previous {tf_word}'s high" + (" and closed above it" if c > ph else " but closed back below it"))
        elif took_l:
            rel.append(f"It took the previous {tf_word}'s low" + (" and closed below it" if c < pl else " but closed back above it"))
        else:
            rel.append(f"It stayed inside the previous {tf_word}'s range")
    if rel:
        parts.append(rel[0] + ".")
    named = [NAMES[s] for s in stories_at(fl, k)]
    if named:
        parts.append("Patterns: " + ", ".join(named) + ".")
    return " ".join(parts)
