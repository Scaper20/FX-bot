"""Spec v37 (docs/spec-v37-ob-quality.md): Smart Risk order-block quality model.

    python -m backtest.ob_quality_v37 PAIR   -> backtest/out/ob37_PAIR.csv (direct) + ob37b_PAIR.csv (model B)
    python -m backtest.ob_quality_v37        -> summary tables + verdict

Bullish logic is written out; bearish setups run the same code on mirrored prices (high <-> -low).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.advanced import START, Outcome  # noqa: E402
from backtest.ob_v21 import trend_lookup  # noqa: E402
from backtest.patterns import MAIN, MARKETS  # noqa: E402
from engine import structure as S  # noqa: E402
from engine.candles import clean, load_m1_csv, resample  # noqa: E402
from engine.smc_poi import htf_zones, tapped_zone  # noqa: E402
from engine.smc_structure import external_structure  # noqa: E402

OUT = ROOT / "backtest" / "out"
DIRECT_TFS = ("M15", "H1", "H4")
ZONE_TFS = ("M30", "H1")
HTF_OF = {"M15": "H4", "M30": "H4", "H1": "H4", "H4": "D1"}
VALID, RR, EQ_TOL, EQ_LOOK = 50, 3.0, 0.10, 150
SESSIONS = ((0, 7), (7, 12), (12, 20))          # Asia, London, New York (London time)


def ohlc(F):
    return tuple(F[k].to_numpy(float) for k in ("open", "high", "low", "close"))


def atr(h, l, c, n=14):
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    return pd.Series(tr).rolling(n, min_periods=n).mean().to_numpy()


# ------------------------------------------------------------------ liquidity levels (day and session highs/lows)

class Levels:
    """Previous day and previous session highs/lows, and whether price took them later (from M5 candles)."""

    def __init__(self, M5: pd.DataFrame):
        self.t = M5.index.as_unit("ns").asi8
        self.h, self.l = M5["high"].to_numpy(float), M5["low"].to_numpy(float)
        lon = M5.index.tz_convert("Europe/London")
        day = M5.index.floor("D")
        sess = np.full(len(M5), -1)
        for k, (a, b) in enumerate(SESSIONS):
            sess[(lon.hour >= a) & (lon.hour < b)] = k
        key = day.as_unit("ns").asi8 // 10**9 * 10 + np.maximum(sess, 0)
        df = pd.DataFrame({"t": self.t, "h": self.h, "l": self.l, "d": day.as_unit("ns").asi8, "k": key, "s": sess})
        dg = df.groupby("d").agg(h=("h", "max"), l=("l", "min"), end=("t", "max"))
        sg = df[df["s"] >= 0].groupby("k").agg(h=("h", "max"), l=("l", "min"), end=("t", "max")).sort_values("end")
        self.day_end, self.day_h, self.day_l = (dg["end"].to_numpy() + 300 * 10**9, dg["h"].to_numpy(),
                                                dg["l"].to_numpy())
        self.ses_end, self.ses_h, self.ses_l = (sg["end"].to_numpy() + 300 * 10**9, sg["h"].to_numpy(),
                                                sg["l"].to_numpy())

    def _prev(self, ends, t):
        i = int(np.searchsorted(ends, t, side="right")) - 1
        return i if i >= 0 else None

    def highs_untaken(self, t):
        """Previous day high and previous session high, if price hasn't traded above them since, at time t."""
        out = []
        for ends, hs in ((self.day_end, self.day_h), (self.ses_end, self.ses_h)):
            i = self._prev(ends, t)
            if i is None:
                continue
            a, b = int(np.searchsorted(self.t, ends[i])), int(np.searchsorted(self.t, t))
            if b <= a or self.h[a:b].max() <= hs[i]:
                out.append(float(hs[i]))
        return out

    def prev_lows(self, t):
        """Previous day low and previous session low known at t (for C1: did the OB sweep them?)."""
        out = []
        for ends, ls in ((self.day_end, self.day_l), (self.ses_end, self.ses_l)):
            i = self._prev(ends, t)
            if i is not None:
                out.append(float(ls[i]))
        return out


def mirrored(F: pd.DataFrame) -> pd.DataFrame:
    G = F.copy()
    G["open"], G["close"] = -F["open"], -F["close"]
    G["high"], G["low"] = -F["low"], -F["high"]
    return G


class MirLevels:
    """Levels for the mirrored (bearish) side: highs <-> lows, negated."""

    def __init__(self, L: Levels):
        self.L = L

    def highs_untaken(self, t):
        out = []
        L = self.L
        for ends, ls in ((L.day_end, L.day_l), (L.ses_end, L.ses_l)):
            i = L._prev(ends, t)
            if i is None:
                continue
            a, b = int(np.searchsorted(L.t, ends[i])), int(np.searchsorted(L.t, t))
            if b <= a or L.l[a:b].min() >= ls[i]:
                out.append(-float(ls[i]))
        return out

    def prev_lows(self, t):
        L = self.L
        out = []
        for ends, hs in ((L.day_end, L.day_h), (L.ses_end, L.ses_h)):
            i = L._prev(ends, t)
            if i is not None:
                out.append(-float(hs[i]))
        return out


# ------------------------------------------------------------------ detector (bullish space)

def ob_run(o, c, origin, j):
    """Last down-close candle at or up to 3 before the origin, extended back over consecutive down-close candles."""
    k = origin
    while k >= 0 and origin - k <= 3 and not c[k] < o[k]:
        k -= 1
    if k < 1 or origin - k > 3 or k >= j:
        return None
    last = k
    while k - 1 >= 0 and c[k - 1] < o[k - 1]:
        k -= 1
    return k, last


def equal_levels(h, sh, lo_i, hi_i, tol):
    """Equal highs among confirmed swing highs with index in [lo_i, hi_i): list of (level, later swing index)."""
    idx = [k for k in range(max(0, lo_i), hi_i) if sh[k]]
    out = []
    for a in range(len(idx)):
        for b in range(a + 1, len(idx)):
            if abs(h[idx[a]] - h[idx[b]]) <= tol:
                out.append((max(h[idx[a]], h[idx[b]]), idx[b]))
    return out


def detect(F: pd.DataFrame, lev, Z: pd.DataFrame, d: int):
    """All order blocks in bullish space on frame F (pre-mirrored for bears). d = real direction for zone lookup.
    Returns a list of dicts with zone, flags and indexes."""
    o, h, l, c = ohlc(F)
    n = len(c)
    to = F.index.as_unit("ns").asi8
    tc = pd.DatetimeIndex(F["close_time_utc"]).as_unit("ns").asi8
    sh, sl = S.swing_flags(h, l)
    A = atr(h, l, c)
    out, last_sh, consumed = [], None, set()
    for j in range(5, n - 4):
        if sh[j - 2]:
            last_sh = j - 2
        s = last_sh
        if s is None or s in consumed or j <= s + 2:
            continue
        lvl = h[s]
        if c[j] > lvl:
            kind, dec = "body", j
        elif h[j] > lvl:
            if any(c[j + 1:j + 4] > lvl):
                continue                                   # the body break comes later and is recorded then
            kind, dec = "wick", j + 3
        else:
            continue
        consumed.add(s)
        origin = s + 1 + int(np.argmin(l[s + 1:j + 1]))
        run = ob_run(o, c, origin, j)
        if run is None or np.isnan(A[dec]):
            continue
        f0, f1 = run
        top, bot = float(h[f0:f1 + 1].max()), float(l[f0:f1 + 1].min())
        btop = float(np.maximum(o[f0:f1 + 1], c[f0:f1 + 1]).max())
        far = min(bot, float(l[origin]))
        if top >= c[dec] or far >= top:
            continue                                       # the limit must sit below price; a real zone
        q1 = any(l[x + 2] > h[x] for x in range(f1, j - 1))
        q2 = bool(f0 >= 1 and bot < l[f0 - 1])
        t_dec = int(tc[dec])
        # Q4: nearest untaken buy-side liquidity above the entry
        liq = list(lev.highs_untaken(t_dec))
        liq += [x for x, k in equal_levels(h, sh, dec - EQ_LOOK, dec - 1, EQ_TOL * A[dec])
                if h[k + 1:dec + 1].max() <= x]
        above = sorted(x for x in liq if x > top)
        tgt_liq = above[0] if above else None
        # C1: OB low inside an earlier bullish HTF zone, or the run swept the previous day / session low
        t_first = int(to[f0])
        inz = False
        if Z is not None and len(Z):
            zz = Z[(Z["dir"] == d) & (Z["created"] <= t_first)]
            lo_, hi_ = (zz["lo"], zz["hi"]) if d == 1 else (-zz["hi"], -zz["lo"])
            inz = bool(((lo_ <= far) & (far <= hi_)).any())
        swept = any(far < x for x in lev.prev_lows(t_first))
        # first return to the zone (mitigation) and C2
        m = next((k for k in range(dec + 1, min(dec + 200, n)) if l[k] <= top), None)
        c2f = c2b = None
        if m is not None:
            c2f = any(sl[k] and k + 2 < m and l[k] > top for k in range(dec + 1, m))
            eq = equal_levels(-l, sl, m - EQ_LOOK, m - 2, EQ_TOL * A[m])
            c2b = any((-x) < far and (-x) >= far - 2 * A[m] and l[k + 1:m + 1].min() >= -x for x, k in eq)
        out.append({"kind": kind, "dec": dec, "f0": f0, "f1": f1, "origin": origin, "top": top, "btop": btop,
                    "far": far, "q1": q1, "q2": q2, "liq": tgt_liq, "c1": inz or swept, "c1_zone": inz,
                    "c1_sweep": swept, "m": m, "c2f": c2f, "c2b": c2b, "t_dec": t_dec})
    return out


def zone_frame(F, tf):
    """HTF zones for C1 with prices in real space."""
    return htf_zones(F, tf) if len(F) > 30 else None


# ------------------------------------------------------------------ run one market

def run_pair(pair: str):
    mk = MARKETS[pair]
    sp = mk["spread"]
    m1, _ = clean(load_m1_csv(ROOT / mk["file"]))
    m1 = m1[m1.index >= START - pd.Timedelta("400D")]
    fr = {tf: resample(m1, tf, "utc0") for tf in ("D1", "H4", "H1", "M30", "M15", "M5")}
    d1 = trend_lookup(fr["D1"])
    lev = Levels(fr["M5"])
    zones = {tf: zone_frame(fr[tf], tf) for tf in ("H4", "D1")}
    rows, brows = [], []
    for tf in sorted(set(DIRECT_TFS) | set(ZONE_TFS)):
        F = fr[tf]
        Eo = F.index.as_unit("ns").asi8
        Ec = pd.DatetimeIndex(F["close_time_utc"]).as_unit("ns").asi8
        n = len(F)
        oc = Outcome(m1, sp, tf)
        oc.hold = pd.Timedelta("5D").value
        for d, G, L in ((1, F, lev), (-1, mirrored(F), MirLevels(lev))):
            side = "long" if d == 1 else "short"
            for x in detect(G, L, zones[HTF_OF[tf]], d):
                t = x["t_dec"]
                if t < START.value:
                    continue
                e, far = d * x["top"], d * x["far"]
                stop = far - d * 2 * sp
                risk = abs(e - stop)
                tl = d * x["liq"] if x["liq"] is not None else None
                q4 = tl is not None and abs(tl - e) >= 2.5 * risk
                rec = {"pair": pair, "tf": tf, "side": side, "kind": x["kind"], "t_dec": t, "q1": x["q1"],
                       "q2": x["q2"], "q4": q4, "c1": x["c1"], "c1_zone": x["c1_zone"], "c1_sweep": x["c1_sweep"],
                       "c2f": x["c2f"], "c2b": x["c2b"], "d1": d1(t) == d, "e": e, "stop": stop,
                       "zlo": min(d * x["top"], d * x["far"]), "zhi": max(d * x["top"], d * x["far"])}
                if tf in DIRECT_TFS:
                    win = (int(Eo[x["dec"] + 1]), int(Ec[min(x["dec"] + VALID, n - 1)]))
                    r3 = oc(side, e, stop, None, e + d * RR * risk, None, win)
                    rl = oc(side, e, stop, None, tl, None, win) if q4 else None
                    # body-only zone variant
                    eb = d * x["btop"]
                    rb = oc(side, eb, stop, None, eb + d * RR * abs(eb - stop), None, win) if abs(eb - stop) > 0 else None
                    rows.append({**rec, "R": r3["R"] if r3 else None, "hit": r3["hit_T2"] if r3 else None,
                                 "R_liq": rl["R"] if rl else None, "R_body": rb["R"] if rb else None})
                if tf in ZONE_TFS and x["kind"] == "body":
                    brows.append({**rec, "created": int(Ec[x["dec"]])})
        print(pair, tf, "direct", sum(r["tf"] == tf for r in rows), "zones", sum(r["tf"] == tf for r in brows),
              flush=True)
    pd.DataFrame(rows).to_csv(OUT / f"ob37_{pair}.csv", index=False)
    # ---------------- model B: zone (M30 / H1) -> M5 MSS -> M5 OB
    E = fr["M5"]
    o, h, l, c = ohlc(E)
    n = len(c)
    Eo, Ec = E.index.as_unit("ns").asi8, pd.DatetimeIndex(E["close_time_utc"]).as_unit("ns").asi8
    oc = Outcome(m1, sp, "M5")
    oc.hold = pd.Timedelta("2D").value
    Zall = pd.DataFrame(brows)
    out = []
    if len(Zall):
        Zall["grade"] = np.where(Zall["q1"] & Zall["q2"] & Zall["q4"],
                                 np.where(Zall["c1"] & Zall["c2f"].fillna(False).astype(bool)
                                          & ~Zall["c2b"].fillna(True).astype(bool), "A+", "tradable"), "other")
        Zall["dir"] = np.where(Zall["side"] == "long", 1, -1)
        Zall["lo"], Zall["hi"], Zall["type"] = Zall["zlo"], Zall["zhi"], "OB"
        ev = external_structure(o, h, l, c, "close")
        for ztf in ZONE_TFS:
            Z = Zall[Zall["tf"] == ztf].reset_index(drop=True)
            Z["touch"] = first_touch_m5(Z, E)
            for e_ in ev:
                if e_["kind"] != "MSS":
                    continue
                j, d, p = e_["j"], e_["dir"], e_["protected"]
                px = float(l[p] if d == 1 else h[p])
                z = tapped_zone(Z, d, int(Eo[p]), px, 20 * 300 * 10**9, ("OB",))
                if z is None or j + 1 >= n:
                    continue
                if d == 1:
                    run = ob_run(o, c, p, j)
                    if run is None:
                        continue
                    ent = float(h[run[0]:run[1] + 1].max())
                    far = min(float(l[run[0]:run[1] + 1].min()), float(l[p]))
                    ok = ent < c[j]
                else:
                    run = ob_run(-o, -c, p, j)
                    if run is None:
                        continue
                    ent = float(l[run[0]:run[1] + 1].min())
                    far = max(float(h[run[0]:run[1] + 1].max()), float(h[p]))
                    ok = ent > c[j]
                if not ok:
                    continue
                side = "long" if d == 1 else "short"
                stop = far - d * 2 * sp
                risk = abs(ent - stop)
                t = int(Ec[j])
                if t < START.value or risk <= 0:
                    continue
                win = (int(Eo[j + 1]), int(Ec[min(j + 12, n - 1)]))
                r = oc(side, ent, stop, None, ent + d * RR * risk, None, win)
                out.append({"pair": pair, "zone_tf": ztf, "side": side, "t_dec": t, "grade": z["grade"],
                            "d1": d1(t) == d, "R": r["R"] if r else None, "hit": r["hit_T2"] if r else None})
    pd.DataFrame(out).to_csv(OUT / f"ob37b_{pair}.csv", index=False)
    print(pair, "model B", len(out), flush=True)


def first_touch_m5(Z: pd.DataFrame, E: pd.DataFrame) -> np.ndarray:
    ho = E.index.as_unit("ns").asi8
    hh, hl = E["high"].to_numpy(float), E["low"].to_numpy(float)
    res = np.full(len(Z), np.iinfo(np.int64).max, dtype=np.int64)
    for i, (cr, lo, hi, d) in enumerate(zip(Z["created"], Z["lo"], Z["hi"], Z["dir"])):
        a = int(np.searchsorted(ho, cr, side="left"))
        seg = hl[a:] <= hi if d == 1 else hh[a:] >= lo
        if len(seg):
            k = int(np.argmax(seg))
            if seg[k]:
                res[i] = ho[a + k]
    return res


# ------------------------------------------------------------------ summary

def grades(d: pd.DataFrame) -> pd.DataFrame:
    d = d.copy()
    body = d["kind"] == "body"
    d["tradable"] = body & d["q1"] & d["q2"] & d["q4"]
    c2f = d["c2f"].fillna(False).astype(bool)
    c2b = d["c2b"].fillna(True).astype(bool)
    d["aplus"] = d["tradable"] & d["c1"] & c2f & ~c2b
    return d


def stat(x, col="R"):
    x = x[x[col].notna()]
    yr = x.groupby("year")[col].mean()
    return (len(x), round(x[col].mean(), 3) if len(x) else np.nan, round(x[col].sum(), 1),
            f"{int((yr > 0).sum())}/{len(yr)}")


def summary() -> int:
    d = grades(pd.concat([pd.read_csv(OUT / f"ob37_{p}.csv") for p in MARKETS], ignore_index=True))
    d["set"] = np.where(d["pair"].isin(list(MAIN)), "main", "fresh")
    d["year"] = pd.to_datetime(d["t_dec"], unit="ns", utc=True).dt.year
    groups = {"all OBs": d["kind"] == "body", "wick-only": d["kind"] == "wick", "Q1": (d["kind"] == "body") & d["q1"],
              "Q2": (d["kind"] == "body") & d["q2"], "Q4": (d["kind"] == "body") & d["q4"],
              "C1": (d["kind"] == "body") & d["c1"], "tradable": d["tradable"], "A+": d["aplus"]}
    rows = []
    for tf in ("pooled",) + DIRECT_TFS:
        for flt in ("none", "D1"):
            for g, mask in groups.items():
                for s in ("main", "fresh"):
                    x = d[mask & (d["set"] == s) & ((d["tf"] == tf) if tf != "pooled" else True)
                          & (d["d1"] if flt == "D1" else True)]
                    n, a, tot, yp = stat(x)
                    rows.append({"tf": tf, "filter": flt, "grade": g, "set": s, "trades": n, "avg_R": a,
                                 "total_R": tot, "years+": yp})
    r = pd.DataFrame(rows)
    r.to_csv(OUT / "ob37_summary.csv", index=False)
    piv = r.pivot_table(index=["tf", "filter", "grade"], columns="set", values=["trades", "avg_R"], aggfunc="first")
    print(piv.to_string())
    b = pd.concat([pd.read_csv(OUT / f"ob37b_{p}.csv") for p in MARKETS], ignore_index=True)
    b["set"] = np.where(b["pair"].isin(list(MAIN)), "main", "fresh")
    b["year"] = pd.to_datetime(b["t_dec"], unit="ns", utc=True).dt.year
    brows = []
    for ztf in ZONE_TFS:
        for flt in ("none", "D1"):
            for g in ("all", "tradable+", "A+"):
                for s in ("main", "fresh"):
                    x = b[(b["zone_tf"] == ztf) & (b["set"] == s) & (b["d1"] if flt == "D1" else True)]
                    x = x if g == "all" else (x[x["grade"].isin(["A+", "tradable"])] if g == "tradable+"
                                             else x[x["grade"] == "A+"])
                    n, a, tot, yp = stat(x)
                    brows.append({"zone_tf": ztf, "filter": flt, "grade": g, "set": s, "trades": n, "avg_R": a,
                                  "total_R": tot, "years+": yp})
    br = pd.DataFrame(brows)
    br.to_csv(OUT / "ob37b_summary.csv", index=False)
    print("\nMODEL B")
    print(br.pivot_table(index=["zone_tf", "filter", "grade"], columns="set", values=["trades", "avg_R", "years+"],
                         aggfunc="first").to_string())
    # verdict
    P = r[(r.tf == "pooled") & (r["filter"] == "none")].set_index(["grade", "set"])
    rule1 = all(P.loc[("A+", s), "avg_R"] > P.loc[("all OBs", s), "avg_R"]
                and not P.loc[("wick-only", s), "avg_R"] > P.loc[("all OBs", s), "avg_R"] for s in ("main", "fresh"))
    cands = []
    for (tf, flt), g in r[(r.grade == "A+") & (r.tf != "pooled")].groupby(["tf", "filter"]):
        m, f = g[g.set == "main"].iloc[0], g[g.set == "fresh"].iloc[0]
        if m.trades >= 30 and m.avg_R > 0 and f.avg_R > 0 and int(m["years+"].split("/")[0]) >= 4:
            cands.append(f"direct {tf} {flt}")
    for (ztf, flt), g in br[br.grade == "A+"].groupby(["zone_tf", "filter"]):
        m, f = g[g.set == "main"].iloc[0], g[g.set == "fresh"].iloc[0]
        if m.trades >= 30 and m.avg_R > 0 and f.avg_R > 0 and int(m["years+"].split("/")[0]) >= 4:
            cands.append(f"model B {ztf} {flt}")
    print("\nRULE 1 (quality filter works):", rule1)
    print("RULE 2 (live candidates):", cands if rule1 and cands else "none")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        run_pair(sys.argv[1])
    else:
        raise SystemExit(summary())
