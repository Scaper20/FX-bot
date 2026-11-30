"""Spec v63 (docs/spec-v63-open-zones-market-entry.md), smart-money strategies:
Part A - Ore's model may use any tap of an H4 zone that is not broken (not only the first tap); the other strategies
keep their block until it is broken. Part B - market entry at the decision candle's close, with several stops.

    python -m backtest.open_zones_v63 PAIR    -> backtest/out/v63_PAIR.csv
    python -m backtest.open_zones_v63         -> backtest/reports/open_zones_v63.md

Same scoring (Outcome, 1-minute data, after spread), bias / ranging / session rules and judging rule as spec v60.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.advanced import START, Outcome  # noqa: E402
from backtest.deep_v60 import LIVE, NAMES, judge, live_mask, lookups, stats  # noqa: E402
from backtest.irl_fvg_v49 import SETS, closes, market  # noqa: E402
from backtest.ob_v21 import ohlc  # noqa: E402
from backtest.patterns import atr as atr_fn  # noqa: E402
from engine import smc_models as SM  # noqa: E402
from engine import smc_poi as SP  # noqa: E402
from engine import smc_structure as SS  # noqa: E402
from engine.candles import clean, load_m1_csv, resample  # noqa: E402
from engine.sessions import session_flags  # noqa: E402
from engine.smc_poi import first_touch, htf_zones  # noqa: E402
from engine.smc_ranging import LIVE_FILTER, WINDOW, ranging_at  # noqa: E402

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "open_zones_v63.md"
TF_NS = {"M15": 900 * 10**9, "H1": 3600 * 10**9, "H4": 4 * 3600 * 10**9}
CAP_DAYS = 5
ORE_VARIANTS = {"A1": ("any", "close"), "A2": ("max2", "close"), "A3": ("any", "wick"), "A0r": ("first", "close")}
_real_tapped = SP.tapped_zone


def zone_taps(Z: pd.DataFrame, H4: pd.DataFrame, H1: pd.DataFrame) -> pd.DataFrame:
    """Adds broken_close (first H4 close beyond the far side), broken_wick (first H1 wick beyond it) and taps (open
    times of the H1 candles that start each separate run of candles reaching the zone)."""
    c4 = H4["close"].to_numpy(float)
    t4 = closes(H4)
    ho = H1.index.as_unit("ns").asi8
    hh, hl = H1["high"].to_numpy(float), H1["low"].to_numpy(float)
    big = np.iinfo(np.int64).max
    bc, bw, taps = [], [], []
    for cr, lo, hi, d in zip(Z["created"].to_numpy(), Z["lo"].to_numpy(), Z["hi"].to_numpy(), Z["dir"].to_numpy()):
        a4 = int(np.searchsorted(t4, cr, side="right"))
        m4 = (c4[a4:] > hi) if d == -1 else (c4[a4:] < lo)
        k = np.flatnonzero(m4)
        bc.append(int(t4[a4 + k[0]]) if len(k) else big)
        a = int(np.searchsorted(ho, cr, side="left"))
        mw = (hh[a:] > hi) if d == -1 else (hl[a:] < lo)
        k = np.flatnonzero(mw)
        bw.append(int(ho[a + k[0]]) if len(k) else big)
        end = int(np.searchsorted(ho, bc[-1], side="right"))
        touch = (hh[a:end] >= lo) if d == -1 else (hl[a:end] <= hi)
        start = touch & ~np.r_[False, touch[:-1]]
        taps.append(ho[a:end][start])
    Z = Z.copy()
    Z["broken_close"], Z["broken_wick"] = bc, bw
    Z["taps"] = taps
    return Z


def make_tapped(which: str, broken: str):
    """A replacement for engine.smc_poi.tapped_zone: the latest-created unbroken zone (direction d, given types) with
    the top inside it, during a tap that began at most window_ns before the top; `which` limits the tap number."""
    col = "broken_" + broken

    def tapped(Z, d, t_top, px, window_ns, types=("OB", "FVG")):
        if Z is None or not len(Z):
            return None
        m = ((Z["dir"] == d) & Z["type"].isin(types) & (Z["created"] <= t_top) & (Z["lo"] <= px) & (px <= Z["hi"])
             & (Z[col] > t_top))
        best = None
        for _, z in Z[m].iterrows():
            tp = z["taps"]
            n = int(np.searchsorted(tp, t_top, side="right"))
            if n == 0 or tp[n - 1] < t_top - window_ns:
                continue
            if (which == "first" and n != 1) or (which == "max2" and n > 2):
                continue
            best = z.copy()
            best["touch"] = int(tp[n - 1])
            best["tap_n"] = n
        return best
    return tapped


def run_pair(pair: str) -> pd.DataFrame:
    mk = market(pair)
    sp = mk["spread"]
    m1, _ = clean(load_m1_csv(ROOT / mk["file"]))
    m1 = m1[m1.index >= START - pd.Timedelta("400D")]
    fr = {tf: resample(m1, tf, "utc0") for tf in ("D1", "H4", "H1", "M15")}
    OC = {}

    def oc(hold):
        if hold not in OC:
            OC[hold] = Outcome(m1, sp, "H1")
            OC[hold].hold = pd.Timedelta(f"{hold}D").value
        return OC[hold]

    d1, _ = lookups(fr["D1"])
    h4, ie4 = lookups(fr["H4"])
    fcls = {tf: closes(F) for tf, F in fr.items()}
    rcache = {}

    def ranging(key, t):
        if key not in LIVE_FILTER:
            return False
        tf, kind = LIVE_FILTER[key]
        k = int(np.searchsorted(fcls[tf], t, side="right")) - 1
        if (tf, kind, k) not in rcache:
            rcache[(tf, kind, k)] = bool(ranging_at(fr[tf], k, kind, WINDOW[tf])) if k >= 0 else False
        return rcache[(tf, kind, k)]

    jobs = []
    F = fr["H1"]
    o, h, l, c = ohlc(F)
    ev = SS.external_structure(o, h, l, c, "close")
    obs = SM.orderblock_setups(o, h, l, c, ev, key="smc_ob")
    jobs += [("smc_ob", "", "H1", obs), ("irl_erl", "", "H1", obs), ("toni", "", "H1", SM.toni_setups(o, h, l, c, ev))]
    o4, h4_, l4, c4 = ohlc(fr["H4"])
    ev4 = SS.external_structure(o4, h4_, l4, c4, "wick")
    jobs.append(("lingard", "", "H4", SM.lingard_setups(o4, h4_, l4, c4, ev4, atr_fn(h4_, l4, c4))))
    o15, h15, l15, c15 = ohlc(fr["M15"])
    ev15 = SS.external_structure(o15, h15, l15, c15, "wick")
    Z = htf_zones(fr["H4"], "H4")
    Z["touch"] = first_touch(Z, fr["H1"])
    Z = zone_taps(Z, fr["H4"], fr["H1"])
    t15 = fr["M15"].index.as_unit("ns").asi8
    jobs.append(("ore_poi", "", "M15", SM.ore_poi_setups(o15, h15, l15, c15, ev15, Z, t15, 900)))
    try:
        for tag, (which, broken) in ORE_VARIANTS.items():
            SP.tapped_zone = make_tapped(which, broken)
            jobs.append(("ore_poi", tag, "M15", SM.ore_poi_setups(o15, h15, l15, c15, ev15, Z, t15, 900)))
    finally:
        SP.tapped_zone = _real_tapped
    print(pair, "setups built", flush=True)

    rows = []
    for key, tag, tf, setups in jobs:
        Ft = fr[tf]
        fo, fcl = Ft.index.as_unit("ns").asi8, closes(Ft)
        _, fh, fl, fc = ohlc(Ft)
        A = atr_fn(fh, fl, fc)
        _, _, tgt0, hold0 = LIVE[key]
        cap = int(CAP_DAYS * 24 * 3600 * 10**9 // TF_NS[tf])
        n = len(fc)
        for s in setups:
            j, d = s["decision"], s["dir"]
            t = int(fcl[j])
            if t < START.value or j + 1 >= n:
                continue
            e, far = float(s["entry"]), float(s["far"])
            buf = 2 * sp * (-1 if d == 1 else 1)
            stop = far + buf
            if abs(e - stop) <= 0:
                continue
            side = "long" if d == 1 else "short"
            valid = int(s["valid"])
            liq = s.get("liq")

            def target(e_, stop_):
                if tgt0 == "liq":
                    if liq is None or (d == 1 and liq <= e_) or (d == -1 and liq >= e_):
                        return None
                    return float(liq)
                return e_ + d * int(tgt0[0]) * abs(e_ - stop_)

            def score(e_, stop_, *, market=False, v=valid, end_idx=None):
                tg = target(e_, stop_)
                if tg is None or (d == 1 and not (stop_ < e_ < tg)) or (d == -1 and not (stop_ > e_ > tg)):
                    return None
                if market:
                    r = oc(hold0)(side, e_, stop_, None, tg, t)
                else:
                    end = end_idx if end_idx is not None else min(j + v, n - 1)
                    r = oc(hold0)(side, e_, stop_, None, tg, None, (int(fo[j + 1]), int(fcl[end])))
                return None if r is None else r.get("R")

            r0 = score(e, stop)
            row = {"pair": pair, "tag": tag, "strategy": key, "variant": s["variant"], "dir": d, "t_dec": t,
                   "d1": d1(t), "h4": h4(t), "ie4": ie4(t), "ranging": ranging(key, t),
                   "session": bool(session_flags(pd.Timestamp(t, tz="UTC"))), "R": r0,
                   "htf_type": (s.get("htf_poi") or {}).get("type")}
            if tag == "" or tag == "A1":
                # swing extreme from the zone's first candle to the decision
                z0 = int(s["zone"][0])
                ext = float(fh[z0:j + 1].max()) if d == -1 else float(fl[z0:j + 1].min())
                sx = (max(ext, far) if d == -1 else min(ext, far)) + buf
                a = float(A[j]) if np.isfinite(A[j]) else np.nan
                sc = (float(fh[j]) if d == -1 else float(fl[j])) + buf
                px = float(fc[j])
                stops = {"SZ": stop, "SX": sx, "SC": sc}
                if np.isfinite(a):
                    stops.update({"SA1": e - d * a, "SA15": e - d * 1.5 * a})
                for nm, st_ in stops.items():
                    if nm in ("SX", "SA1", "SA15"):
                        row[f"R_lim_{nm}"] = score(e, st_)
                    m_st = st_ if nm not in ("SA1", "SA15") else px - d * (a if nm == "SA1" else 1.5 * a)
                    row[f"R_mkt_{nm}"] = score(px, m_st, market=True)
                # keep the block until it is broken (close beyond the far side), max 5 days; twice the live life
                brk = (fc[j + 1:] > far) if d == -1 else (fc[j + 1:] < far)
                k = np.flatnonzero(brk[:cap])
                row["R_V1"] = score(e, stop, end_idx=min(j + 1 + (int(k[0]) if len(k) else cap), n - 1))
                row["R_V2"] = score(e, stop, v=2 * valid)
            rows.append(row)
    out = pd.DataFrame(rows)
    print(pair, len(out), flush=True)
    return out


def report() -> int:
    d = pd.concat([pd.read_csv(OUT / f"v63_{p}.csv") for ps in SETS.values() for p in ps
                   if (OUT / f"v63_{p}.csv").exists()], ignore_index=True)
    d["tag"] = d["tag"].fillna("")
    d["set"] = d["pair"].map({p: s for s, ps in SETS.items() for p in ps})
    d["year"] = pd.to_datetime(d["t_dec"], unit="ns", utc=True).dt.year
    f = lambda x: f"{x['n']} · {x['avg']:+.2f} · {x['tot']:+.1f}" if x["n"] else "0"
    L = ["# Spec v63: keep every open zone, and market entry on the candle close (smart-money strategies)", "",
         "Spec: `docs/spec-v63-open-zones-market-entry.md` (written before the run). Backtest, 9 markets, Nov 2021 - "
         "Nov 2026, 1-minute data, after spread, live bias / ranging / session rules. Cells: trades · avg R · total R. "
         "Pass = the v60 rule (all 3 sets and both halves at least as good, pooled +0.05R or more, total R not lower, "
         ">= 20 trades a set).", ""]
    summary = []
    for key in LIVE:
        g0 = d[d["strategy"] == key]
        live = g0[g0["tag"] == ""]
        base = live[live_mask(live, key)]
        L += [f"## {NAMES[key]}", "", "| Change | Main | Fresh | Other | Before 2024 | From 2024 | Pooled | t | Pass |",
              "|---|---|---|---|---|---|---|---|---|"]
        cands = []
        if key == "ore_poi":
            for tag, words in (("A0r", "check: first tap, re-implemented (should equal live)"),
                               ("A1", "A1 any tap of an unbroken zone"), ("A2", "A2 first or second tap"),
                               ("A3", "A3 any tap, dropped once a wick goes through")):
                g = g0[g0["tag"] == tag]
                cands.append((words, g[live_mask(g, key)], "R"))
            g = g0[g0["tag"] == "A1"]
            g = g[live_mask(g, key)]
            cands.append(("A4 = A1, FVG zones only", g[g["htf_type"] == "FVG"], "R"))
            cands.append(("A5 = A1, order-block zones only", g[g["htf_type"] == "OB"], "R"))
        cands.append(("V1 keep the block until broken (max 5 days)", base, "R_V1"))
        cands.append(("V2 twice the live order life", base, "R_V2"))
        for nm, words in (("SX", "swing extreme"), ("SA1", "1 ATR"), ("SA15", "1.5 ATR")):
            cands.append((f"limit, stop {nm} ({words})", base, f"R_lim_{nm}"))
        for nm, words in (("SZ", "beyond the zone, live stop"), ("SX", "swing extreme"), ("SA1", "1 ATR"),
                          ("SA15", "1.5 ATR"), ("SC", "decision candle")):
            cands.append((f"**market on close**, stop {nm} ({words})", base, f"R_mkt_{nm}"))
        A = {k: stats(base[base["set"] == k]) for k in SETS}
        L.append(f"| **live** | {f(A['main'])} | {f(A['fresh'])} | {f(A['other'])} | "
                 f"{f(stats(base[base['year'] < 2024]))} | {f(stats(base[base['year'] >= 2024]))} | "
                 f"{f(stats(base))} | | |")
        for name, g, col in cands:
            if col not in g or not g[col].notna().any():
                continue
            j = judge(base, g, "R", col)
            if j["pass"] and not name.startswith("check"):
                summary.append((NAMES[key], name, j["A"]["avg"], j["B"]["avg"], j["A"]["n"], j["B"]["n"],
                                j["A"]["tot"], j["B"]["tot"], j["t"]))
            S = j["sets"]
            L.append(f"| {name} | {f(S['main'][1])} | {f(S['fresh'][1])} | {f(S['other'][1])} | "
                     f"{f(j['halves']['before 2024'][1])} | {f(j['halves']['from 2024'][1])} | {f(j['B'])} | "
                     f"{j['t']:+.1f} | {'**YES**' if j['pass'] else 'no'} |")
        L.append("")
    L += ["## Changes that pass", ""]
    if summary:
        L += ["| Strategy | Change | Live avg R | New avg R | Live trades | New trades | Live total | New total | t |",
              "|---|---|---|---|---|---|---|---|---|"]
        L += [f"| {a} | {b} | {c:+.3f} | {e:+.3f} | {n0} | {n1} | {t0:+.1f} | {t1:+.1f} | {t:+.1f} |"
              for a, b, c, e, n0, n1, t0, t1, t in summary]
    else:
        L.append("None.")
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        run_pair(sys.argv[1]).to_csv(OUT / f"v63_{sys.argv[1]}.csv", index=False)
    else:
        sys.exit(report())
