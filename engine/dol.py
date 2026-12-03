"""Draws on liquidity (DOL), spec v76 (docs/spec-v76-draw-on-liquidity.md). Shared by the backtest
(backtest/dol_v76.py) and the live site (the 'Draws on liquidity' table on Find a setup).

A pool is a price that price has not reached since it formed:
  side +1 = above price (buy-side: targets for buys), side -1 = below price (sell-side: targets for sells).
Kinds: FVG (unmitigated fair value gap, level = near edge), EQ (relatively equal highs / lows, level = the outer one),
PD (previous GMT+0 day high / low), PW (previous week high / low), Asia / London / NY (session high / low, 24 hours),
Data (H1 candle of a high-impact USD release, 30 days), NWOG / NDOG (opening gaps, level = the new open = near edge).
LRLR is not coded (no definition precise enough to compute).

Each pool has `known` (time it exists: the close of the candle that completed it) and `end` = min(time it was
reached, time it expires). It is a DOL at time t when known <= t < end. `end` uses later candles only in the form
"not reached by the candles closed by t", so asking at t never uses candles after t.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .htf_bias import weekly
from .sessions import LONDON, NEW_YORK

TFS = ("W1", "D1", "H4", "H1", "M15")
HTF = ("W1", "D1", "H4")
EQ_TOL = 0.1               # equal highs: within 0.1 ATR(14) of their timeframe
SESSIONS = (("Asia", LONDON, 0, 7), ("London", LONDON, 7, 12), ("NY", NEW_YORK, 8, 12))   # local hours [a, b)
SESSION_LIFE = pd.Timedelta("24h").value
DATA_LIFE = pd.Timedelta("30D").value
GAPS_KEPT = 5              # last 5 NWOGs / NDOGs
NEVER = np.iinfo(np.int64).max
GROUPS = ("W1", "D1", "H4", "H1", "M15", "Timed", "Gaps")


def _ns(idx) -> np.ndarray:
    return pd.DatetimeIndex(idx).as_unit("ns").asi8


def _arr(F: pd.DataFrame):
    return (F["high"].to_numpy(float), F["low"].to_numpy(float), F["close"].to_numpy(float),
            _ns(F["close_time_utc"]))


def _atr14(h, l, c):
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    return pd.Series(tr).rolling(14).mean().to_numpy()


# ------------------------------------------------------------------ pools from candles
def fvg_pools(F: pd.DataFrame, tf: str) -> list[tuple]:
    """Bearish gap (high[x+2] < low[x]) -> pool above at high[x+2]; bullish (low[x+2] > high[x]) -> below at low[x+2].
    Known at the close of candle x+2."""
    h, l, _, tc = _arr(F)
    out = []
    if len(h) < 3:
        return out
    x = np.arange(len(h) - 2)
    for i in x[h[x + 2] < l[x]]:
        out.append((h[i + 2], 1, tc[i + 2], NEVER, "FVG", tf, False))
    for i in x[l[x + 2] > h[x]]:
        out.append((l[i + 2], -1, tc[i + 2], NEVER, "FVG", tf, False))
    return out


def _eq_side(h, tc, atr, tf, side):
    """Equal highs on `h` (pass -low for lows): two 3-candle swing highs within EQ_TOL ATR, nothing between them
    above the pair. Level = the higher one, known when the second swing is confirmed (close of the next candle)."""
    n = len(h)
    if n < 4:
        return []
    j = np.arange(1, n - 1)
    sw = j[(h[j] > h[j - 1]) & (h[j] > h[j + 1])]
    out = []
    for a, jj in enumerate(sw):
        tol = EQ_TOL * atr[jj + 1] if not np.isnan(atr[jj + 1]) else np.nan
        if np.isnan(tol):
            continue
        between, upto = -np.inf, jj                              # max high strictly between ii and jj
        for ii in sw[:a][::-1]:
            between = max(between, h[ii + 1:upto].max(initial=-np.inf))
            upto = ii + 1
            top = max(h[ii], h[jj])
            if between > top:                                    # something between them took the pair
                break
            if abs(h[ii] - h[jj]) <= tol:
                out.append((side * top, side, tc[jj + 1], NEVER, "EQ", tf, True))
                break
    return out


def eq_pools(F: pd.DataFrame, tf: str) -> list[tuple]:
    h, l, c, tc = _arr(F)
    atr = _atr14(h, l, c)
    return _eq_side(h, tc, atr, tf, 1) + _eq_side(-l, tc, atr, tf, -1)


def finished_weeks(D1: pd.DataFrame) -> pd.DataFrame:
    """Weekly candles from GMT+0 days (engine.htf_bias.weekly); an unfinished last week (no Friday yet) is dropped."""
    W = weekly(D1)
    if len(W) and len(D1):
        day = D1.index[-1]
        trading = day + pd.Timedelta("1D") if day.dayofweek == 6 else day      # the Sunday candle opens next week
        if trading.dayofweek < 4:                                               # no Friday yet: unfinished
            W = W.iloc[:-1]
    return W


def prev_range_pools(F: pd.DataFrame, kind: str) -> list[tuple]:
    """High / low of each candle of F, valid until the next candle closes (previous day / previous week)."""
    h, l, _, tc = _arr(F)
    out = []
    for i in range(len(h)):
        exp = tc[i + 1] if i + 1 < len(h) else NEVER
        out += [(h[i], 1, tc[i], exp, kind, "", True), (l[i], -1, tc[i], exp, kind, "", True)]
    return out


def session_pools(B: pd.DataFrame) -> list[tuple]:
    """Asia / London / New York session high and low, from finished sessions only (scheduled end <= last close)."""
    if not len(B):
        return []
    opens = pd.DatetimeIndex(B.index)
    h, l = B["high"].to_numpy(float), B["low"].to_numpy(float)
    last_close = int(_ns(B["close_time_utc"])[-1])
    out = []
    for name, tz, a, b in SESSIONS:
        loc = opens.tz_convert(tz)
        m = (loc.hour >= a) & (loc.hour < b)
        if not m.any():
            continue
        day = loc[m].normalize()
        df = pd.DataFrame({"h": h[m], "l": l[m], "day": day.tz_localize(None)})
        g = df.groupby("day").agg(h=("h", "max"), l=("l", "min"))
        ends = _ns(pd.DatetimeIndex(g.index).tz_localize(tz) + pd.Timedelta(hours=b))
        for (hi, lo), e in zip(g[["h", "l"]].to_numpy(), ends):
            if e <= last_close:
                out += [(hi, 1, e, e + SESSION_LIFE, name, "", True), (lo, -1, e, e + SESSION_LIFE, name, "", True)]
    return out


def _gap(c0, o1, known, kind, spread):
    if abs(o1 - c0) < spread:
        return None
    return (o1, 1 if o1 < c0 else -1, known, NEVER, kind, "", False)


def _keep_last(rows: list[tuple], k: int = GAPS_KEPT) -> list[tuple]:
    """Each gap expires when the k-th later gap of the same kind appears."""
    rows = sorted(rows, key=lambda r: r[2])
    return [r[:3] + ((rows[i + k][2] if i + k < len(rows) else NEVER),) + r[4:] for i, r in enumerate(rows)]


def gap_pools(B: pd.DataFrame, spread: float) -> list[tuple]:
    """NWOG: last close before the weekend vs the first open after it. NDOG: last close before 17:00 New York vs the
    first open at or after 18:00 New York, Monday to Thursday. Known at the close of the first new candle."""
    if len(B) < 2:
        return []
    op = _ns(B.index)
    tc = _ns(B["close_time_utc"])
    o, c = B["open"].to_numpy(float), B["close"].to_numpy(float)
    wk = []
    for j in np.where(op[1:] - tc[:-1] > pd.Timedelta("24h").value)[0] + 1:
        g = _gap(c[j - 1], o[j], tc[j], "NWOG", spread)
        if g:
            wk.append(g)
    dy = []
    ny = pd.DatetimeIndex(B.index).tz_convert(NEW_YORK)
    for day in np.unique(ny.normalize()[ny.dayofweek <= 3]):
        d = pd.Timestamp(day)
        t17 = int((d + pd.Timedelta(hours=17)).value)
        t18 = int((d + pd.Timedelta(hours=18)).value)
        i = int(np.searchsorted(tc, t17, side="right")) - 1
        j = int(np.searchsorted(op, t18, side="left"))
        if i < 0 or j >= len(op) or tc[i] <= t17 - pd.Timedelta("1h").value or op[j] >= t18 + pd.Timedelta("1h").value:
            continue
        g = _gap(c[i], o[j], tc[j], "NDOG", spread)
        if g:
            dy.append(g)
    return _keep_last(wk) + _keep_last(dy)


def data_pools(H1: pd.DataFrame, news: pd.DataFrame | None) -> list[tuple]:
    """High / low of the H1 candle holding each release (news: date, time, tz), valid 30 days."""
    if news is None or not len(news) or not len(H1):
        return []
    op = _ns(H1.index)
    h, l, _, tc = _arr(H1)
    out = []
    for r in news.itertuples():
        t = pd.Timestamp(f"{r.date} {r.time}").tz_localize(r.tz).value
        k = int(np.searchsorted(op, t, side="right")) - 1
        if k < 0 or tc[k] <= t:
            continue
        out += [(h[k], 1, tc[k], tc[k] + DATA_LIFE, "Data", "", True),
                (l[k], -1, tc[k], tc[k] + DATA_LIFE, "Data", "", True)]
    return out


def uses_usd_news(pair: str) -> bool:
    return "USD" in pair or pair.startswith(("XAU", "XAG"))


# ------------------------------------------------------------------ when each pool is reached
def composite(*frames: pd.DataFrame) -> pd.DataFrame:
    """Finest frame first; each coarser frame only fills the time before the finer ones start (live history)."""
    parts, start = [], None
    for F in frames:
        if F is None or not len(F):
            continue
        part = F if start is None else F[_ns(F["close_time_utc"]) <= start]
        if len(part):
            parts.append(part[["open", "high", "low", "close", "close_time_utc"]])
            start = int(_ns(part.index)[0]) if start is None else min(start, int(_ns(part.index)[0]))
    return pd.concat(parts[::-1]).sort_index() if parts else pd.DataFrame()


def _first_reach(vals: np.ndarray, starts: np.ndarray, thr: np.ndarray) -> np.ndarray:
    """For each pool: first index p >= start with vals[p] >= thr (len(vals) if none). Sparse table + binary lifting."""
    n = len(vals)
    tables = [vals]
    while (1 << len(tables)) <= n:
        prev, step = tables[-1], 1 << (len(tables) - 1)
        tables.append(np.maximum(prev[:-step], prev[step:]))
    pos = starts.astype(np.int64).copy()
    for k in range(len(tables) - 1, -1, -1):
        T = tables[k]
        ok = pos < len(T)
        m = np.full(len(pos), np.inf)
        m[ok] = T[pos[ok]]
        pos[ok & (m < thr)] += 1 << k
    return pos


def reached(pools: pd.DataFrame, base: pd.DataFrame) -> np.ndarray:
    """Close time of the first base candle (opening at or after the pool is known) that reaches the pool."""
    out = np.full(len(pools), NEVER, dtype=np.int64)
    if not len(pools) or not len(base):
        return out
    op, tc = _ns(base.index), _ns(base["close_time_utc"])
    H, L = base["high"].to_numpy(float), base["low"].to_numpy(float)
    lv, sd = pools["level"].to_numpy(float), pools["side"].to_numpy(int)
    strict = pools["strict"].to_numpy(bool)
    st = np.searchsorted(op, pools["known"].to_numpy(np.int64), side="left")
    for side, vals in ((1, H), (-1, -L)):
        m = sd == side
        thr = side * lv[m]
        thr = np.where(strict[m], np.nextafter(thr, np.inf), thr)        # highs / lows: traded THROUGH
        p = _first_reach(vals, st[m], thr)
        out[np.where(m)[0]] = np.where(p < len(vals), tc[np.minimum(p, len(vals) - 1)], NEVER)
    return out


# ------------------------------------------------------------------ the pool table
class Pools:
    def __init__(self, rows: list[tuple], taken_base: pd.DataFrame):
        df = pd.DataFrame(rows, columns=["level", "side", "known", "expire", "kind", "tf", "strict"])
        df["taken"] = reached(df, taken_base)
        df["end"] = np.minimum(df["expire"].to_numpy(np.int64), df["taken"].to_numpy(np.int64))
        df = df[df["end"] > df["known"]].sort_values("known").reset_index(drop=True)
        self.df = df
        self.level = df["level"].to_numpy(float)
        self.side = df["side"].to_numpy(int)
        self.known = df["known"].to_numpy(np.int64)
        self.end = df["end"].to_numpy(np.int64)
        self.kind = df["kind"].to_numpy(object)
        self.tf = df["tf"].to_numpy(object)
        self.group = np.array([t if t else ("Gaps" if k in ("NWOG", "NDOG") else "Timed")
                               for k, t in zip(self.kind, self.tf)], dtype=object)

    def live_at(self, t: int) -> np.ndarray:
        """Indices of pools that are DOLs at time t (known by t, not reached by candles closed by t, not expired)."""
        k = int(np.searchsorted(self.known, t, side="right"))
        idx = np.arange(k)
        return idx[self.end[:k] > t]

    def nearest(self, t: int, price: float, side: int, min_dist: float = 0.0, groups=None) -> dict | None:
        """Nearest pool on `side` of `price` at least `min_dist` away (optionally only in `groups`)."""
        idx = self.live_at(t)
        idx = idx[self.side[idx] == side]
        if groups is not None:
            idx = idx[np.isin(self.group[idx], list(groups))]
        dist = side * (self.level[idx] - price)
        ok = dist >= min_dist
        if not ok.any():
            return None
        i = idx[ok][int(np.argmin(dist[ok]))]
        return {"level": float(self.level[i]), "kind": str(self.kind[i]), "tf": str(self.tf[i]),
                "group": str(self.group[i]), "known": int(self.known[i])}

    def table(self, t: int, price: float) -> list[dict]:
        """For each group: the nearest pool above and below price (the live 'Draws on liquidity' table)."""
        out = []
        for g in GROUPS:
            row = {"group": g}
            for side, key in ((1, "above"), (-1, "below")):
                row[key] = self.nearest(t, price, side, 0.0, (g,))
            if row["above"] or row["below"]:
                out.append(row)
        return out


def build(frames: dict, intraday: pd.DataFrame, taken_base: pd.DataFrame, spread: float,
          news: pd.DataFrame | None = None) -> Pools:
    """frames: M15, H1, H4, D1 candles (GMT+0 days); intraday: the finest candles (sessions and gaps);
    taken_base: candles used to find when each pool was reached (backtest: M5; live: M5 + older H1 + older D1)."""
    F = dict(frames)
    F["W1"] = finished_weeks(F["D1"])
    rows = []
    for tf in TFS:
        if tf in F and len(F[tf]):
            rows += fvg_pools(F[tf], tf) + eq_pools(F[tf], tf)
    rows += prev_range_pools(F["D1"], "PD") + prev_range_pools(F["W1"], "PW")
    rows += session_pools(intraday) + gap_pools(intraday, spread)
    rows += data_pools(F.get("H1"), news)
    return Pools(rows, taken_base)


def load_news(path) -> pd.DataFrame:
    df = pd.read_csv(path)
    return df[df["currency"] == "USD"]


# ------------------------------------------------------------------ live: the 'Draws on liquidity' table
def live_map(mkt, spread: float) -> dict:
    """Nearest untaken pool above and below the last price, per group, for one live market (information only).
    Sessions and gaps come from M5 (older: H1, same hours); 'reached' uses M5, then H1, then D1 for older history."""
    from .htf_bias import market_now
    F = mkt.frames
    M5 = F["M5"]
    if not len(M5):
        return {}
    P = build({k: F[k] for k in ("M15", "H1", "H4", "D1")}, composite(M5, F["H1"]), composite(M5, F["H1"], F["D1"]),
              spread)
    t = market_now(mkt)
    price = float(M5["close"].iloc[-1])
    rows = []
    for r in P.table(t, price):
        row = {"group": r["group"]}
        for key in ("above", "below"):
            p = r[key]
            row[key] = None if p is None else {
                "level": p["level"], "kind": p["kind"], "tf": p["tf"], "distance": abs(p["level"] - price),
                "since": pd.Timestamp(p["known"], tz="UTC").isoformat()}
        rows.append(row)
    return {"price": price, "time": pd.Timestamp(t, tz="UTC").isoformat(), "rows": rows}
