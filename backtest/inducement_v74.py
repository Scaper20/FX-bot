"""Spec v74 (docs/spec-v74-inducement-zone.md): H4 leg, H1 inducement in premium swept, H1 zone beyond it in discount,
three M15 entries x two targets. Buy logic; sells run the same code on mirrored candles.

    python -m backtest.inducement_v74 PAIR    -> backtest/out/v74_PAIR.csv
    python -m backtest.inducement_v74 audit   -> backtest/out/v74_audit.csv (+ corrupted-row check)
    python -m backtest.inducement_v74         -> backtest/reports/inducement_v74.md
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.legsweep_v71 import NEW, ORIGINAL, _cell, _t, _z  # noqa: E402
from engine import structure as S  # noqa: E402
from engine.smc_structure import external_structure, ore_order_block  # noqa: E402

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "inducement_v74.md"
ARM_VALID, SHIFT_WITHIN, M15_VALID, HOLD, MIN_RR = "5D", "24h", 16, "5D", 3.0
ENTRIES, TARGETS = ("zone", "shift", "m15ob"), ("leg", "3R")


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
        self.sh, self.sl = S.swing_flags(h, l)

    def after(self, t_ns):
        """First candle that opens at or after t_ns."""
        return int(np.searchsorted(self.to, t_ns, side="left"))

    def closed_by(self, t_ns):
        """Last candle closed by t_ns (-1 if none)."""
        return int(np.searchsorted(self.tc, t_ns, side="right")) - 1


def h4_legs(T4: TF):
    """Per H4 candle: trend (+1 up / -1 down / 0), the index of the last event, leg low / high, leg start candle."""
    ev = external_structure(T4.o, T4.h, T4.l, T4.c, "close")
    _, rng_hi, rng_lo = external_structure(T4.o, T4.h, T4.l, T4.c, "close", track=True)
    n = T4.n
    trend, last_ev, start = np.zeros(n, int), np.full(n, -1), np.full(n, -1)
    k = 0
    for i in range(n):
        while k < len(ev) and ev[k]["j"] <= i:
            k += 1
        if k:
            trend[i], last_ev[i], start[i] = ev[k - 1]["dir"], k - 1, ev[k - 1]["protected"]
    ev_j = np.array([e["j"] for e in ev], dtype=np.int64)
    return trend, last_ev, start, rng_lo, rng_hi, ev_j


def h1_zones(T1: TF, a: int, s: int, kinds=("FVG", "OB")):
    """Bullish H1 zones formed from candle a up to the inducement candle s: FVGs and Ore's blocks at H1 swing lows.
    Each: (top, bottom, formed_at, kind, first_candle)."""
    o, h, l, c = T1.o, T1.h, T1.l, T1.c
    out = []
    for x in range(a, s - 1) if "FVG" in kinds else ():
        if x + 2 <= s and l[x + 2] > h[x]:
            out.append((float(l[x + 2]), float(h[x]), x + 2, "FVG", x))
    for q in range(max(a, 2), s) if "OB" in kinds else ():
        if T1.sl[q] and q + 2 <= s:
            ob = ore_order_block(o, h, l, c, q, 1, ahead=min(2, s - q))
            if ob and ob["last"] <= s:
                out.append((float(ob["near"]), float(ob["far"]), int(ob["last"]), "OB", int(ob["first"])))
    return out


def armed(T4: TF, T1: TF, legs, kinds=("FVG", "OB")):
    """Every armed setup (bull space): premium H1 inducement in a bullish H4 leg + nearest untouched discount zone."""
    trend, last_ev, start, rng_lo, rng_hi, ev_j = legs
    seen = set()
    for s in np.flatnonzero(T1.sl):
        k = s + 2
        if k >= T1.n:
            continue
        t_arm = T1.tc[k]
        i4 = T4.closed_by(t_arm)
        if i4 < 0 or trend[i4] != 1 or not np.isfinite(rng_hi[i4]):
            continue
        lo, hi = rng_lo[i4], rng_hi[i4]
        eq = (lo + hi) / 2
        a = T1.after(T4.to[start[i4]])                       # first H1 candle of the leg start's H4 candle
        if a >= s or T1.h[a:k + 1].max() > hi + 1e-12:        # the leg is still extending: not a pullback yet
            continue
        top_i = a + int(np.argmax(T1.h[a:k + 1]))
        ind = T1.l[s]
        if not (top_i < s and eq < ind < hi):
            continue
        best = None
        for top, bot, formed, kind, first in h1_zones(T1, a, s, kinds):
            if not (top < eq and top < ind and bot < top):
                continue
            if formed + 1 <= k and T1.l[formed + 1:k + 1].min() <= top:      # already traded into
                continue
            if best is None or top > best[0]:
                best = (top, bot, formed, kind, first)
        if best is None or (best[2], best[3]) in seen:
            continue
        seen.add((best[2], best[3]))
        nxt = last_ev[i4] + 1
        t_end = T1.tc[k] + pd.Timedelta(ARM_VALID).value
        if nxt < len(ev_j):
            t_end = min(t_end, T4.tc[ev_j[nxt]])
        below = np.flatnonzero(T1.c[k + 1:] < best[1])
        if len(below):
            t_end = min(t_end, T1.tc[k + 1 + below[0]])
        yield {"s": int(s), "k": int(k), "i4": int(i4), "t_arm": int(t_arm), "t_end": int(t_end), "ind": float(ind),
               "eq": float(eq), "leg_lo": float(lo), "leg_hi": float(hi), "t_leg_start": int(T4.to[start[i4]]),
               "t_leg_hi": int(T1.to[top_i]), "t_ind": int(T1.to[s]), "zone_top": best[0], "zone_bot": best[1],
               "zone_kind": best[3], "t_zone": int(T1.to[best[4]]), "t_zone_formed": int(T1.to[best[2]])}


def m15_entries(T15: TF, z: dict, sp: float, valid: int = M15_VALID, look: int = 60):
    """The two M15 entries of one armed setup (bull space). Yields (entry_type, dict)."""
    top, bot = z["zone_top"], z["zone_bot"]
    m0 = T15.after(z["t_arm"])
    m_end = T15.after(z["t_end"])
    hit = np.flatnonzero(T15.l[m0:m_end] <= top)
    if not len(hit):
        return
    touch = m0 + int(hit[0])
    o, h, l, c = T15.o, T15.h, T15.l, T15.c
    # E-shift: close above the latest swing high before the running low, within 24h of the touch
    lim = min(m_end, T15.after(T15.to[touch] + pd.Timedelta(SHIFT_WITHIN).value))
    bottom = touch
    for m in range(touch, lim):
        if l[m] < l[bottom]:
            bottom = m
        if c[m] < bot:
            break
        if m == bottom:
            continue
        sws = np.flatnonzero(T15.sh[max(0, bottom - look):bottom]) + max(0, bottom - look)
        sws = sws[sws + 2 <= m]
        if not len(sws) or not c[m] > h[sws[-1]]:
            continue
        ob = ore_order_block(o, h, l, c, bottom, 1, ahead=min(2, m - bottom))
        e = None
        if ob and ob["last"] <= m:
            e, src = float(ob["near"]), "OB"
        else:
            gaps = [x for x in range(bottom, m - 1) if l[x + 2] > h[x]]
            if gaps:
                e, src = float(l[gaps[0] + 2]), "FVG"
        if e is not None and e < c[m]:
            yield "shift", {"t_order": int(T15.tc[m]), "entry": e, "stop": float(l[bottom]) - 2 * sp,
                            "t_win_end": int(min(T15.tc[min(m + valid, T15.n - 1)], z["t_end"])),
                            "t_touch": int(T15.to[touch]), "t_low": int(T15.to[bottom]), "src": src}
        break
    # E-m15ob: first M15 swing low inside the zone after the touch, with Ore's block at it
    for q in range(touch, m_end):
        if q + 2 >= T15.n or T15.tc[q + 2] > z["t_end"]:
            break
        if not (T15.sl[q] and bot <= l[q] <= top):
            continue
        ob = ore_order_block(o, h, l, c, q, 1, ahead=2)
        if not ob:
            continue
        j = max(q + 2, ob["last"])
        e = float(ob["near"])
        if e < c[j]:
            yield "m15ob", {"t_order": int(T15.tc[j]), "entry": e, "stop": float(ob["far"]) - 2 * sp,
                            "t_win_end": int(min(T15.tc[min(j + valid, T15.n - 1)], z["t_end"])),
                            "t_touch": int(T15.to[touch]), "t_low": int(T15.to[q]), "src": "OB"}
        break


def setups(H4, H1, M15, sp, d, kinds=("FVG", "OB"), valid=M15_VALID, look=60, entries=ENTRIES):
    """All v74 orders in direction d, real prices out (before the fill). Uses only candles closed by each decision."""
    sg = 1.0 if d == 1 else -1.0
    T4, T1, T15 = TF(H4, d), TF(H1, d), TF(M15, d)
    legs = h4_legs(T4)
    for z in armed(T4, T1, legs, kinds):
        orders = [("zone", {"t_order": z["t_arm"], "entry": z["zone_top"], "stop": z["zone_bot"] - 2 * sp,
                            "t_win_end": z["t_end"], "t_touch": None, "t_low": None, "src": z["zone_kind"]})]
        orders += list(m15_entries(T15, z, sp, valid, look))
        orders = [(e, x) for e, x in orders if e in entries]
        for etype, x in orders:
            risk = x["entry"] - x["stop"]
            if risk <= 0:
                continue
            for tg in TARGETS:
                tgt = z["leg_hi"] if tg == "leg" else x["entry"] + MIN_RR * risk
                if (tgt - x["entry"]) < MIN_RR * risk - 1e-12:
                    continue
                yield {"dir": d, "entry_type": etype, "target_type": tg, **{k: v for k, v in z.items() if k not in
                       ("s", "k", "i4")}, **x, "rr": (tgt - x["entry"]) / risk,
                       **{f: sg * v for f, v in (("entry", x["entry"]), ("stop", x["stop"]), ("tgt", tgt),
                                                  ("ind", z["ind"]), ("eq", z["eq"]), ("leg_lo", z["leg_lo"]),
                                                  ("leg_hi", z["leg_hi"]), ("zone_top", z["zone_top"]),
                                                  ("zone_bot", z["zone_bot"]))}}


# -------------------------------------------------------------------- run
def load(pair):
    from backtest.legsweep_v71 import load_pair
    from engine.candles import resample
    sp, m1, F = load_pair(pair)
    F["H1"] = resample(m1, "H1", "utc0")
    return sp, m1, F


def weekly_lookup(D):
    """Weekly structure (+1/-1/0) of finished weeks known at t (engine.htf_bias, as on the live cards)."""
    from engine import htf_bias as HB
    W = HB.weekly(D).iloc[1:]
    sig = HB.signals(W, warmup=20)
    ends = (W.index + pd.Timedelta("5D")).as_unit("ns").asi8
    st = sig["structure"].to_numpy()

    def at(t):
        i = int(np.searchsorted(ends, t, side="right")) - 1
        return int(st[i]) if i >= 20 else 0
    return at


def run_pair(pair: str):
    from backtest.advanced import Outcome
    from backtest.ob_v21 import trend_lookup
    sp, m1, F = load(pair)
    d1, wk = trend_lookup(F["D1"]), weekly_lookup(F["D1"])
    oc = Outcome(m1, sp, "H1")
    oc.hold = pd.Timedelta(HOLD).value
    t22 = pd.Timestamp("2022-01-01", tz="UTC").value
    rows = []
    for d in (1, -1):
        for x in setups(F["H4"], F["H1"], F["M15"], sp, d):
            if x["t_order"] < t22:
                continue
            res = oc("long" if d == 1 else "short", x["entry"], x["stop"], None, x["tgt"], None,
                     (x["t_order"], x["t_win_end"]))
            if not res or res["R"] is None:
                continue
            rows.append({"pair": pair, **x, "time": int(res["time"]), "R": res["R"], "hit": res["hit_T2"],
                         "chance": res["p_T2"], "spread": sp, "d1": d1(x["t_order"]) * d, "wk": wk(x["t_order"]) * d})
    out = pd.DataFrame(rows)
    OUT.mkdir(exist_ok=True)
    out.to_csv(OUT / f"v74_{pair}.csv", index=False)
    print(pair, len(out), flush=True)
    return out


# -------------------------------------------------------------------- v74b: the two leads on new trades
VARIANTS_B = {"OB zones only": {"kinds": ("OB",), "tf": "M15"},
              "M5 shift": {"kinds": ("FVG", "OB"), "tf": "M5", "valid": 48, "look": 180, "entries": ("shift",)}}


def run_pair_b(pair: str):
    from backtest.advanced import Outcome
    from backtest.ob_v21 import trend_lookup
    from engine.candles import resample
    sp, m1, F = load(pair)
    F["M5"] = resample(m1, "M5", "utc0")
    d1, wk = trend_lookup(F["D1"]), weekly_lookup(F["D1"])
    oc = Outcome(m1, sp, "H1")
    oc.hold = pd.Timedelta(HOLD).value
    t22 = pd.Timestamp("2022-01-01", tz="UTC").value
    rows = []
    for vname, v in VARIANTS_B.items():
        kw = {k: v[k] for k in ("kinds", "valid", "look", "entries") if k in v}
        for d in (1, -1):
            for x in setups(F["H4"], F["H1"], F[v["tf"]], sp, d, **kw):
                if x["t_order"] < t22:
                    continue
                res = oc("long" if d == 1 else "short", x["entry"], x["stop"], None, x["tgt"], None,
                         (x["t_order"], x["t_win_end"]))
                if not res or res["R"] is None:
                    continue
                rows.append({"pair": pair, "variant": vname, **x, "time": int(res["time"]), "R": res["R"],
                             "hit": res["hit_T2"], "chance": res["p_T2"], "spread": sp,
                             "d1": d1(x["t_order"]) * d, "wk": wk(x["t_order"]) * d})
    out = pd.DataFrame(rows)
    out.to_csv(OUT / f"v74b_{pair}.csv", index=False)
    print(pair, len(out), flush=True)
    return out


def luck(pool: pd.Series, n: int, observed: float, draws: int = 10000, seed: int = 1) -> float:
    """Share of random subsets of `pool` with n trades whose average is at least `observed`."""
    rng = np.random.default_rng(seed)
    v = pool.to_numpy(float)
    means = np.array([v[rng.choice(len(v), n, replace=False)].mean() for _ in range(draws)])
    return float((means >= observed - 1e-12).mean())


def report_b() -> int:
    allp = list(sum(ORIGINAL.values(), ())) + list(NEW)
    a = pd.concat([pd.read_csv(OUT / f"v74_{p}.csv") for p in allp], ignore_index=True)
    b = pd.concat([pd.read_csv(OUT / f"v74b_{p}.csv") for p in allp if (OUT / f"v74b_{p}.csv").exists()],
                  ignore_index=True)
    setof = {p: s for s, ps in ORIGINAL.items() for p in ps}
    for x in (a, b):
        x["year"] = pd.to_datetime(x["t_order"], unit="ns", utc=True).dt.year
        x["set"] = x["pair"].map(setof).fillna("new")
    names = {"zone": "limit at the H1 zone", "shift": "shift, then its OB/FVG", "m15ob": "M15 block inside zone"}
    L = ["", "## v74b: the two leads tested on trades they were not picked from", "",
         "Pre-registered addendum in `docs/spec-v74-inducement-zone.md`.", "",
         "### Lead 1: order-block zones only (FVGs never considered)", "",
         "| Entry | Target | main | fresh | other | new 15 | all | t | z | holds |", "|---|---|---|---|---|---|---|---|---|---|"]
    ob = b[b["variant"] == "OB zones only"]
    for e in ENTRIES:
        for tg in TARGETS:
            g = ob[(ob["entry_type"] == e) & (ob["target_type"] == tg)]
            if not len(g):
                continue
            ok, sv, _, _ = verdict(g)
            L.append(f"| {names[e]} | {'H4 leg high' if tg == 'leg' else 'fixed 3R'} | " +
                     " | ".join(_cell(sv[s]) for s in ("main", "fresh", "other", "new")) +
                     f" | {_cell(g['R'])} | {_t(g['R']):+.2f} | {_z(g):+.1f} | {'yes' if ok else 'no'} |")
    prim = ob[(ob["entry_type"] == "zone") & (ob["target_type"] == "leg")]
    pool = a[(a["entry_type"] == "zone") & (a["target_type"] == "leg")]
    lead1 = pool[pool["zone_kind"] == "OB"]
    p1 = luck(pool["R"], len(lead1), lead1["R"].mean())
    ok1, _, h1, h2 = verdict(prim)
    new_setups = len(set(prim["t_order"]) - set(lead1["t_order"]))
    L += ["", f"Primary (limit at the zone, H4-leg target): {_cell(prim['R'])}; before 2024 {_cell(h1)}; from 2024 "
          f"{_cell(h2)}; {new_setups} of {len(prim)} trades are setups the v74 lead did not contain. Luck check of the "
          f"v74 lead (+{lead1['R'].mean():.2f}R on {len(lead1)}): {p1 * 100:.1f}% of random subsets do as well. "
          f"**Lead 1 {'HOLDS' if ok1 and p1 < 0.05 else 'FAILS'}.**", "",
          "### Lead 2: shift entry, H4-leg target, D1 agrees + weekly not against - on M5 instead of M15", "",
          "| Version | main | fresh | other | new 15 | all | t | z |", "|---|---|---|---|---|---|---|---|"]
    m5 = b[(b["variant"] == "M5 shift") & (b["target_type"] == "leg")]
    rows = {"M5 shift, leg target, all": m5, "**M5 shift, leg target, D1 + weekly not against (test)**":
            m5[(m5["d1"] == 1) & (m5["wk"] >= 0)]}
    for name, g in rows.items():
        sv = {s: g[g["set"] == s]["R"] for s in ("main", "fresh", "other", "new")}
        L.append(f"| {name} | " + " | ".join(_cell(sv[s]) for s in ("main", "fresh", "other", "new")) +
                 f" | {_cell(g['R'])} | {_t(g['R']):+.2f} | {_z(g):+.1f} |")
    test2 = rows["**M5 shift, leg target, D1 + weekly not against (test)**"]
    pool2 = a[(a["entry_type"] == "shift") & (a["target_type"] == "leg")]
    lead2 = pool2[(pool2["d1"] == 1) & (pool2["wk"] >= 0)]
    p2 = luck(pool2["R"], len(lead2), lead2["R"].mean())
    ok2, _, h1b, h2b = verdict(test2)
    L += ["", f"Test before 2024 {_cell(h1b)}; from 2024 {_cell(h2b)}. Luck check of the v74 lead "
          f"(+{lead2['R'].mean():.2f}R on {len(lead2)}): {p2 * 100:.1f}% of random subsets do as well. "
          f"**Lead 2 {'HOLDS' if ok2 and p2 < 0.05 else 'FAILS'}.**"]
    txt = REPORT.read_text().split("\n## v74b")[0].rstrip("\n") + "\n" + "\n".join(L) + "\n"
    REPORT.write_text(txt)
    print("\n".join(L))
    return 0


# -------------------------------------------------------------------- audit
def _check(r, F, m1, sp, kw=None):
    """Re-derive one trade from the raw candles with separate code. Returns a list of problems."""
    pr = []
    d = int(r["dir"])
    g = (lambda v: v) if d == 1 else (lambda v: -v)
    H1 = F["H1"]
    hi1 = g(H1["high"] if d == 1 else H1["low"]).to_numpy(float)
    lo1 = g(H1["low"] if d == 1 else H1["high"]).to_numpy(float)
    t1 = H1.index.as_unit("ns").asi8
    ix = lambda v: int(np.searchsorted(t1, int(v)))  # noqa: E731
    s, a, top_i, zf = ix(r["t_ind"]), ix(r["t_leg_start"]), ix(r["t_leg_hi"]), ix(r["t_zone_formed"])
    k = s + 2
    if not (all(lo1[s] < lo1[s - 2:s]) and all(lo1[s] < lo1[s + 1:s + 3])):
        pr.append("inducement not a swing low")
    if int(t1[k]) + pd.Timedelta("1h").value != r["t_arm"]:
        pr.append("arm time")
    eq = (g(r["leg_lo"]) + g(r["leg_hi"])) / 2
    if abs(eq - g(r["eq"])) > 1e-9 or not (eq < lo1[s] < g(r["leg_hi"])):
        pr.append("inducement not in premium")
    if not (a <= top_i < s and abs(hi1[a:k + 1].max() - hi1[top_i]) < 1e-12 and hi1[top_i] <= g(r["leg_hi"]) + 1e-12):
        pr.append("leg high")
    zt, zb = g(r["zone_top"]), g(r["zone_bot"])
    if not (zb < zt < eq and zt < lo1[s] and a <= ix(r["t_zone"]) and zf <= s):
        pr.append("zone place")
    if zf + 1 <= k and lo1[zf + 1:k + 1].min() <= zt:
        pr.append("zone touched before")
    if r["zone_kind"] == "FVG":
        x = zf - 2
        if not (abs(lo1[zf] - zt) < 1e-9 and abs(hi1[x] - zb) < 1e-9):
            pr.append("FVG edges")
    e, st, tg = g(r["entry"]), g(r["stop"]), g(r["tgt"])
    risk = e - st
    if r["target_type"] == "leg":
        if abs(tg - g(r["leg_hi"])) > 1e-9 or (tg - e) < 3 * risk - 1e-9:
            pr.append("target / rr")
    elif abs(tg - (e + 3 * risk)) > 1e-9:
        pr.append("3R target")
    if r["entry_type"] == "zone" and (abs(e - zt) > 1e-9 or abs(st - (zb - 2 * sp)) > 1e-9):
        pr.append("zone entry/stop")
    # fill: first 1-minute touch of the entry inside the order window
    ft = m1.index.as_unit("ns").asi8
    fl = g(m1["low"] if d == 1 else m1["high"]).to_numpy(float)
    a1, b1 = int(np.searchsorted(ft, r["t_order"])), int(np.searchsorted(ft, r["t_win_end"]))
    hit = np.flatnonzero(fl[a1:b1] <= e)
    if not len(hit) or ft[a1 + hit[0]] != r["time"]:
        pr.append("fill")
    # look-ahead: drop every candle that closes after the order time -> the same order must be found
    cut = pd.Timestamp(int(r["t_order"]), tz="UTC")
    Fx = {tf: F[tf][pd.DatetimeIndex(F[tf]["close_time_utc"]) <= cut] for tf in ("H4", "H1", "M15")}
    same = [y for y in setups(Fx["H4"], Fx["H1"], Fx["M15"], sp, d, **(kw or {})) if y["entry_type"] == r["entry_type"]
            and y["target_type"] == r["target_type"] and y["t_order"] == r["t_order"]]
    if not (len(same) == 1 and abs(same[0]["entry"] - r["entry"]) < 1e-9 and abs(same[0]["stop"] - r["stop"]) < 1e-9
            and abs(same[0]["tgt"] - r["tgt"]) < 1e-9):
        pr.append("look-ahead")
    return pr


def audit_b(n_trades: int = 60, seed: int = 4) -> pd.DataFrame:
    """The v74 checker on a random sample of v74b trades (with each variant's settings and entry timeframe)."""
    from engine.candles import resample
    allp = list(sum(ORIGINAL.values(), ())) + list(NEW)
    dd = pd.concat([pd.read_csv(OUT / f"v74b_{p}.csv") for p in allp], ignore_index=True)
    pick = dd.sample(n_trades, random_state=seed)
    out = []
    for pair, gp in pick.groupby("pair"):
        sp, m1, F = load(pair)
        F["M5"] = resample(m1, "M5", "utc0")
        for _, r in gp.iterrows():
            v = VARIANTS_B[r["variant"]]
            kw = {k: v[k] for k in ("kinds", "valid", "look", "entries") if k in v}
            try:
                pr = ", ".join(_check(r, {**F, "M15": F[v["tf"]]}, m1, sp, kw))
            except (ValueError, IndexError) as e:
                pr = f"check failed ({type(e).__name__})"
            out.append({"pair": pair, "variant": r["variant"], "entry_type": r["entry_type"], "problems": pr})
    res = pd.DataFrame(out)
    res.to_csv(OUT / "v74b_audit.csv", index=False)
    return res


def audit(n_trades: int = 100, seed: int = 9, corrupt: int = 0) -> pd.DataFrame:
    allp = list(sum(ORIGINAL.values(), ())) + list(NEW)
    dd = pd.concat([pd.read_csv(OUT / f"v74_{p}.csv") for p in allp if (OUT / f"v74_{p}.csv").exists()],
                   ignore_index=True)
    pick = dd.sample(n_trades, random_state=seed).copy()
    if corrupt:
        rng = np.random.default_rng(seed)
        for i, ix in enumerate(rng.choice(pick.index, corrupt, replace=False)):
            col = ("entry", "tgt", "eq", "t_ind")[i % 4]
            pick.loc[ix, col] = pick.loc[ix, col] + (pd.Timedelta("1h").value if col == "t_ind"
                                                     else 3 * pick.loc[ix, "spread"])
    out = []
    for pair, gp in pick.groupby("pair"):
        sp, m1, F = load(pair)
        for _, r in gp.iterrows():
            try:
                pr = ", ".join(_check(r, F, m1, sp))
            except (ValueError, IndexError) as e:
                pr = f"check failed ({type(e).__name__})"
            out.append({"pair": pair, "entry_type": r["entry_type"], "t_order": r["t_order"], "dir": r["dir"],
                        "problems": pr})
    res = pd.DataFrame(out)
    res.to_csv(OUT / ("v74_audit_corrupt.csv" if corrupt else "v74_audit.csv"), index=False)
    return res


# -------------------------------------------------------------------- report
def verdict(g):
    sets = {s: g[g["set"] == s]["R"] for s in ("main", "fresh", "other", "new")}
    h1, h2 = g[g["year"] < 2024]["R"], g[g["year"] >= 2024]["R"]
    ok = (all(len(x) and x.mean() > 0 for x in sets.values()) and len(h1) and h1.mean() > 0 and len(h2)
          and h2.mean() > 0 and len(sets["main"]) >= 30 and _t(g["R"]) >= 2.5 and _z(g) >= 2)
    return bool(ok), sets, h1, h2


def report() -> int:
    allp = list(sum(ORIGINAL.values(), ())) + list(NEW)
    d = pd.concat([pd.read_csv(OUT / f"v74_{p}.csv") for p in allp if (OUT / f"v74_{p}.csv").exists()],
                  ignore_index=True)
    setof = {p: s for s, ps in ORIGINAL.items() for p in ps}
    d["year"] = pd.to_datetime(d["t_order"], unit="ns", utc=True).dt.year
    d["set"] = d["pair"].map(setof).fillna("new")
    L = ["# Spec v74: H4 leg, H1 inducement swept, H1 zone beyond it, M15 entry", "",
         "Spec: `docs/spec-v74-inducement-zone.md` (written before the run). After spread. Cells: trades · avg R · "
         "total R · win rate. z = wins (R > 0) vs chance (risk / (risk + reward)). t = pooled t-statistic.", "",
         "## The six versions (all trades; direction is context only)", "",
         "| Entry | Target | main | fresh | other | new 15 | all | t | z | works |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    names = {"zone": "limit at the H1 zone", "shift": "M15 shift, then its OB/FVG", "m15ob": "M15 block inside zone"}
    for e in ENTRIES:
        for tg in TARGETS:
            g = d[(d["entry_type"] == e) & (d["target_type"] == tg)]
            if not len(g):
                L.append(f"| {names[e]} | {tg} | 0 | | | | | | | |")
                continue
            ok, sv, _, _ = verdict(g)
            L.append(f"| {names[e]} | {'H4 leg high' if tg == 'leg' else 'fixed 3R'} | " +
                     " | ".join(_cell(sv[s]) for s in ("main", "fresh", "other", "new")) +
                     f" | {_cell(g['R'])} | {_t(g['R']):+.2f} | {_z(g):+.1f} | {'yes' if ok else 'no'} |")
    L += ["", "## Direction as context (all six versions pooled per row)", "",
          "| Context | Trades · avg R · total · win | target hit vs chance |", "|---|---|---|"]
    ctx = {"all trades": d, "D1 agrees": d[d["d1"] == 1], "D1 agrees + weekly not against": d[(d["d1"] == 1) & (d["wk"] >= 0)],
           "D1 and weekly both agree": d[(d["d1"] == 1) & (d["wk"] == 1)], "D1 against": d[d["d1"] == -1]}
    for name, g in ctx.items():
        L.append(f"| {name} | {_cell(g['R'])} | {g['hit'].mean() * 100:.1f}% vs {g['chance'].mean() * 100:.1f}% |")
    L += ["", "Per version, D1 + weekly not against:", "",
          "| Entry | Target | main | fresh | other | new 15 | all |", "|---|---|---|---|---|---|---|"]
    for e in ENTRIES:
        for tg in TARGETS:
            g = d[(d["entry_type"] == e) & (d["target_type"] == tg) & (d["d1"] == 1) & (d["wk"] >= 0)]
            sv = {s: g[g["set"] == s]["R"] for s in ("main", "fresh", "other", "new")}
            L.append(f"| {names[e]} | {'H4 leg high' if tg == 'leg' else 'fixed 3R'} | " +
                     " | ".join(_cell(sv[s]) for s in ("main", "fresh", "other", "new")) + f" | {_cell(g['R'])} |")
    L += ["", "## By year and zone type (limit at the H1 zone, H4 leg target)", "",
          "| Year | Trades · avg R · total · win |", "|---|---|"]
    g0 = d[(d["entry_type"] == "zone") & (d["target_type"] == "leg")]
    for y, gy in g0.groupby("year"):
        L.append(f"| {y} | {_cell(gy['R'])} |")
    L += ["", "| Zone | Trades · avg R · total · win |", "|---|---|"]
    for zk, gz in g0.groupby("zone_kind"):
        L.append(f"| {zk} | {_cell(gz['R'])} |")
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "audit":
        r = audit()
        print((r["problems"] != "").sum(), "of", len(r), "trades with problems")
        print(r[r["problems"] != ""].to_string())
        rc = audit(corrupt=16)
        print("corrupted rows flagged:", (rc["problems"] != "").sum(), "of 100 checked (16 corrupted)")
        print(rc[rc["problems"] != ""]["problems"].value_counts().to_string())
    elif len(sys.argv) > 2 and sys.argv[2] == "b":
        run_pair_b(sys.argv[1])
    elif len(sys.argv) > 1 and sys.argv[1] == "b":
        report_b()
    elif len(sys.argv) > 1:
        run_pair(sys.argv[1])
    else:
        report()
