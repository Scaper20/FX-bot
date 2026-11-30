"""Spec v57 (docs/spec-v57-pr7-crt.md): PR7's CRT strategy with variations for every open point.

    python -m backtest.pr7_v57 PAIR      (one market -> backtest/out/v57_PAIR.csv)
    python -m backtest.pr7_v57           (report -> backtest/reports/pr7_v57.md)

Every trade candidate is written once with its family/trigger/entry number and the filter columns (D1/H4 trend,
D1 ranging, decision time); the report applies the filters, so each variation switches one rule.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.advanced import START, Outcome  # noqa: E402
from backtest.irl_fvg_v49 import closes, h1_fvgs, market  # noqa: E402
from backtest.ob_v21 import ohlc, trend_lookup  # noqa: E402
from engine.candles import clean, load_m1_csv, resample  # noqa: E402
from engine.htf_bias import weekly  # noqa: E402
from engine.smc_ranging import ranging_at  # noqa: E402
from engine.smc_structure import external_structure  # noqa: E402

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "pr7_v57.md"
SETS = {"main": ("GBPUSD", "XAUUSD"), "fresh": ("EURUSD", "XAGUSD"),
        "other": ("USDCHF", "GBPAUD", "AUDJPY", "EURNZD", "EURCAD")}
OTE = 0.705
MIN_RR = 3.0
HOLD = {"H4": "5D", "D1": "5D", "W1": "10D"}


def run_pair(pair: str) -> pd.DataFrame:
    mk = market(pair)
    sp = mk["spread"]
    m1, _ = clean(load_m1_csv(ROOT / mk["file"]))
    m1 = m1[m1.index >= START - pd.Timedelta("400D")]
    D, H4, H1, M5 = (resample(m1, tf, "utc0") for tf in ("D1", "H4", "H1", "M5"))
    W = weekly(D).iloc[1:]
    td1, th4 = trend_lookup(D), trend_lookup(H4)
    # D1 ranging (Ore's rule, spec v46) known after each daily close
    dcl = closes(D)
    d_rng = np.array([bool(ranging_at(D, k, "ore", 20)) for k in range(len(D))])

    def ranging(t):
        k = int(np.searchsorted(dcl, t, side="right")) - 1
        return bool(d_rng[k]) if k >= 0 else False

    oc = Outcome(m1, sp, "H1")
    o, h, l, c = ohlc(M5)
    mo, mcl = M5.index.as_unit("ns").asi8, closes(M5)
    ev = external_structure(o, h, l, c, "close")
    mss = [e for e in ev if e["kind"] == "MSS"]
    mj = np.array([e["j"] for e in mss], dtype=np.int64)
    fvg = h1_fvgs(H1)
    rows = []

    def seg(t0, t1):
        """M5 candles that open at/after t0 and close at/before t1."""
        return int(np.searchsorted(mo, t0, side="left")), int(np.searchsorted(mcl, t1, side="right"))

    def first(mask, a):
        i = np.flatnonzero(mask)
        return a + int(i[0]) if len(i) else None

    def mss_in(d, a, b):
        k = int(np.searchsorted(mj, a, side="left"))
        out = []
        while k < len(mss) and mss[k]["j"] < b:
            if mss[k]["dir"] == d:
                out.append(mss[k])
            k += 1
        return out

    def score(base, d, e, stop, tgt, t_dec, win=None, **extra):
        s = -d                                            # +1 for sells: 'beyond' = above
        risk, reward = s * (stop - e), s * (e - tgt)
        if risk <= 0 or reward <= 0:
            return
        if base["fam"] != "C" and reward / risk < MIN_RR:
            return
        oc.hold = pd.Timedelta(HOLD[base["tf"]]).value
        side = "long" if d == 1 else "short"
        res = oc(side, e, stop, None, tgt, None, win) if win else oc(side, e, stop, None, tgt, t_dec, None)
        if not res or res["R"] is None:
            return
        rows.append({**base, "pair": pair, "dir": d, "t_dec": t_dec, "time": int(res["time"]), "entry": e,
                     "stop": stop, "tgt": tgt, "rr": reward / risk, "R": res["R"], "hit": res["hit_T2"],
                     "chance": res["p_T2"], "d1": td1(t_dec), "h4": th4(t_dec), "d1_ranging": ranging(t_dec),
                     **extra})

    for tf, F in (("H4", H4), ("D1", D), ("W1", W)):
        Fo, Fh, Fl, Fc = ohlc(F)
        Fcl = closes(F)
        for k in range(len(F) - 2):
            if Fcl[k] < START.value:
                continue
            hi1, lo1, mid = Fh[k], Fl[k], (Fh[k] + Fl[k]) / 2
            c2_end, c3_end = int(Fcl[k + 1]), int(Fcl[k + 2])
            a2, b2 = seg(int(Fcl[k]), c2_end)
            a3, b3 = seg(c2_end, c3_end)
            if b2 - a2 < 2:
                continue
            body_in = min(Fo[k], Fc[k]) < Fc[k + 1] < max(Fo[k], Fc[k])
            range_in = lo1 < Fc[k + 1] < hi1
            sw_hi, sw_lo = Fh[k + 1] > hi1, Fl[k + 1] < lo1
            for d in (-1, 1):
                s = -d
                L, T = (hi1, lo1) if d == -1 else (lo1, hi1)
                ext, back = (h, l) if d == -1 else (l, h)
                base = {"tf": tf, "c1": int(F.index[k].value)}
                # first M5 candle of C2 beyond the swept side
                sw = first(s * (ext[a2:b2] - L) > 0, a2)
                if sw is not None:
                    # the idea dies at the first touch of C1's 50% after the sweep
                    dead = first(s * (back[sw:b3] - mid) <= 0, sw)
                    dead = b3 if dead is None else dead
                    # ---- A: intraday, during C2 ----
                    endA = min(b2, dead)
                    n_e = 0
                    above = True
                    for j in range(sw, endA):
                        if s * (c[j] - L) > 0:
                            above = True
                            continue
                        if above:                          # closed back inside after being beyond
                            xt = s * np.max(s * ext[sw:j + 1])
                            score({**base, "fam": "A", "trig": "close", "n": n_e}, d, float(c[j]),
                                  xt + s * 2 * sp, T, int(mcl[j]))
                            n_e += 1
                            above = False
                    for n_e, m in enumerate(x for x in mss_in(d, sw, endA) if s * (c[x["j"]] - L) < 0):
                        j = m["j"]
                        top = sw + int(np.argmax(s * ext[sw:j + 1]))
                        xt = ext[top] if n_e == 0 else ext[m["protected"]]
                        stop = xt + s * 2 * sp
                        score({**base, "fam": "A", "trig": "mss", "n": n_e}, d, float(c[j]), stop, T, int(mcl[j]))
                        leg_lo = s * np.min(s * back[top:j + 1])
                        lim = leg_lo + OTE * (xt - leg_lo)
                        if j + 1 < endA:
                            score({**base, "fam": "A", "trig": "ote", "n": n_e}, d, float(lim), stop, T,
                                  int(mcl[j]), (int(mo[j + 1]), int(mcl[endA - 1])))
                    # ---- B: classic CRT, C2 closed back inside after sweeping only this side ----
                    if (body_in or range_in) and (sw_hi != sw_lo) and ((d == -1) == sw_hi) and dead >= b2:
                        bb = {"body": body_in}
                        c2x = Fh[k + 1] if d == -1 else Fl[k + 1]
                        score({**base, "fam": "B", "trig": "market", "n": 0, **bb}, d, float(Fc[k + 1]),
                              c2x + s * 2 * sp, T, c2_end)
                        endB = min(b3, dead)
                        for n_e, m in enumerate(mss_in(d, a3, endB)):
                            j = m["j"]
                            xt0 = s * max(s * c2x, np.max(s * ext[a3:j + 1]))
                            xt = xt0 if n_e == 0 else ext[m["protected"]]
                            stop = xt + s * 2 * sp
                            score({**base, "fam": "B", "trig": "mss", "n": n_e, **bb}, d, float(c[j]), stop, T,
                                  int(mcl[j]))
                            top = a3 + int(np.argmax(s * ext[a3:j + 1]))
                            leg_lo = s * np.min(s * back[top:j + 1])
                            lim = leg_lo + OTE * (xt - leg_lo)
                            if j + 1 < endB:
                                score({**base, "fam": "B", "trig": "ote", "n": n_e, **bb}, d, float(lim), stop, T,
                                      int(mcl[j]), (int(mo[j + 1]), int(mcl[endB - 1])))
                # ---- C: range break: C2 closed beyond C1's side opposite to d's swept side ----
                # break direction = d: sells break C1's low (close below, no sweep of the high)
                brk = Fc[k + 1] < lo1 and not sw_hi if d == -1 else Fc[k + 1] > hi1 and not sw_lo
                if brk and b3 > a3:
                    Lb = lo1 if d == -1 else hi1                 # broken level, now retested from the other side
                    pull = h if d == -1 else l                   # the pullback goes against d
                    rt = first((pull[a3:b3] >= Lb) if d == -1 else (pull[a3:b3] <= Lb), a3)
                    if rt is not None:
                        ms = mss_in(d, rt, b3)
                        for n_e, m in enumerate(ms):
                            j = m["j"]
                            xt = -d * np.max(-d * pull[rt:j + 1]) if n_e == 0 else pull[m["protected"]]
                            stop = xt - d * 2 * sp
                            e = float(c[j])
                            score({**base, "fam": "C", "trig": "retest", "n": n_e}, d, e, stop,
                                  e + d * 3 * abs(e - stop), int(mcl[j]))
                    g = fvg[(fvg["dir"] == d) & (fvg["created"] > int(Fcl[k])) & (fvg["created"] <= c2_end)]
                    if len(g):
                        z = g.iloc[-1]
                        e = float(z.hi if d == 1 else z.lo)
                        stop = float(z.lo if d == 1 else z.hi) - d * 2 * sp
                        score({**base, "fam": "C", "trig": "fvg", "n": 0}, d, e, stop, e + d * 3 * abs(e - stop),
                              c2_end, (c2_end, int(mcl[b3 - 1])))
    out = pd.DataFrame(rows)
    print(pair, len(out), flush=True)
    return out


# ------------------------------------------------------------------ report
YEARS = range(2022, 2027)


def worst_run(r):
    run = best = 0
    for x in r:
        run = run + 1 if x < 0 else 0
        best = max(best, run)
    return best


def summ(g):
    n = len(g)
    if not n:
        return {"n": 0, "avg": np.nan, "tot": 0.0, "win": np.nan, "run": 0}
    return {"n": n, "avg": g["R"].mean(), "tot": g["R"].sum(), "win": (g["R"] > 0).mean() * 100,
            "run": worst_run(g.sort_values("time")["R"])}


def zhit(g):
    p = g["chance"].to_numpy(float)
    v = (p * (1 - p)).sum()
    return (g["hit"].sum() - p.sum()) / np.sqrt(v) if v > 0 else np.nan


def load() -> pd.DataFrame:
    d = pd.concat([pd.read_csv(OUT / f"v57_{p}.csv") for ps in SETS.values() for p in ps
                   if (OUT / f"v57_{p}.csv").exists()], ignore_index=True)
    d["set"] = d["pair"].map({p: s for s, ps in SETS.items() for p in ps})
    t = pd.to_datetime(d["t_dec"], unit="ns", utc=True)
    d["year"] = t.dt.year
    ld, ny = t.dt.tz_convert("Europe/London"), t.dt.tz_convert("America/New_York")
    d["ldny"] = ld.dt.hour.between(7, 15) | ny.dt.hour.between(8, 16)
    d["cut_lagos"] = t.dt.hour < 18                       # Lagos 19:00 = 18:00 UTC
    d["cut_ny"] = ny.dt.hour < 19
    d["body"] = d.get("body", pd.Series(np.nan, index=d.index))
    return d


def select(d, fam="A", trig="mss", tfs=("H4", "D1"), entries="first", trend="d1h4", ranging=True, sess=True,
           cut="lagos", body=True):
    g = d[(d["fam"] == fam) & (d["trig"] == trig) & d["tf"].isin(tfs)]
    if entries == "first":
        g = g[g["n"] == 0]
    if fam == "B":
        g = g[g["body"].astype(bool)] if body else g
    if trend == "d1h4":
        g = g[(g["d1"] == g["dir"]) & (g["h4"] == g["dir"])]
    elif trend == "d1":
        g = g[g["d1"] == g["dir"]]
    if ranging:
        g = g[~g["d1_ranging"].astype(bool)]
    if sess:
        g = g[g["ldny"]]
    if cut == "lagos":
        g = g[g["cut_lagos"]]
    elif cut == "ny":
        g = g[g["cut_ny"]]
    return g


def verdict(g):
    s = {k: summ(g[g["set"] == k]) for k in SETS}
    h1, h2 = g[g["year"] < 2024], g[g["year"] >= 2024]
    z = zhit(g)
    ok = (all(s[k]["n"] and s[k]["avg"] > 0 for k in SETS) and s["main"]["n"] >= 30
          and len(h1) and h1["R"].mean() > 0 and len(h2) and h2["R"].mean() > 0 and z >= 2)
    return s, z, (h1["R"].mean() if len(h1) else np.nan, h2["R"].mean() if len(h2) else np.nan), ok


def report() -> int:
    d = load()
    P = dict(fam="A", trig="mss", tfs=("H4", "D1"), entries="first", trend="d1h4", ranging=True, sess=True,
             cut="lagos", body=True)
    rows = [("**Primary**: A-mss, first entry, H4 + D1, all PR7 filters", {})]
    for fam, trig, lab in (("A", "close", "A-close (first M5 close back inside)"),
                           ("A", "ote", "A-ote (70.5% limit after the M5 MSS)"),
                           ("B", "market", "B-market (market at C2's close)"), ("B", "mss", "B-mss (M5 MSS in C3)"),
                           ("B", "ote", "B-ote (OTE limit in C3)"), ("C", "retest", "C-retest (range break, retest + MSS)"),
                           ("C", "fvg", "C-fvg (range break, H1 FVG limit)")):
        rows.append((lab, {"fam": fam, "trig": trig}))
    for tfs, lab in ((("H4",), "range H4 only"), (("D1",), "range D1 only"), (("W1",), "range W1 only"),
                     (("H4", "D1", "W1"), "range H4 + D1 + W1")):
        rows.append((f"Primary, {lab}", {"tfs": tfs}))
    rows += [("Primary, all entries per idea", {"entries": "all"}),
             ("Primary, trend D1 only", {"trend": "d1"}), ("Primary, no trend filter", {"trend": "none"}),
             ("Primary, ranging days kept", {"ranging": False}), ("Primary, any session", {"sess": False}),
             ("Primary, 19:00 New York cut-off", {"cut": "ny"}), ("Primary, no cut-off", {"cut": "none"}),
             ("Primary, no filters at all", {"trend": "none", "ranging": False, "sess": False, "cut": "none"}),
             ("B-market, C2 inside range (not body)", {"fam": "B", "trig": "market", "body": False}),
             ("B-mss, C2 inside range (not body)", {"fam": "B", "trig": "mss", "body": False})]
    for fam, trig in (("A", "close"), ("A", "mss"), ("A", "ote"), ("B", "market"), ("B", "mss"), ("B", "ote"),
                      ("C", "retest"), ("C", "fvg")):
        rows.append((f"{fam}-{trig}, no filters, all ranges, all entries",
                     {"fam": fam, "trig": trig, "tfs": ("H4", "D1", "W1"), "entries": "all", "trend": "none",
                      "ranging": False, "sess": False, "cut": "none", "body": False}))
    f = lambda x: f"{x['n']} · {x['avg']:+.2f} · {x['tot']:+.1f} · {x['win']:.0f}% · {x['run']}" if x["n"] else "0"
    L = ["# Spec v57 result: PR7's CRT strategy and its variations", "",
         "Spec: `docs/spec-v57-pr7-crt.md` (written before the run). After spread; target C1's opposite side "
         "(families A/B, min 1:3) or 3R (family C); time stop 5 days (W1 10).",
         "Main = GBP/USD + gold, fresh = EUR/USD + silver (Dukascopy M1, Nov 2021 - Nov 2026); other = USD/CHF, "
         "GBP/AUD, AUD/JPY, EUR/NZD, EUR/CAD (Twelve Data M5, mid-2022 - Nov 2026).", "",
         "Cells: trades · avg R · total R · win rate · worst losing run. Halves = all sets pooled, before 2024 / "
         "from 2024. z = target hits vs chance, pooled.", "",
         "| Version | Main | Fresh | Other | Halves | z | Works |", "|---|---|---|---|---|---|---|"]
    works = []
    for lab, kw in rows:
        g = select(d, **{**P, **kw})
        s, z, hv, ok = verdict(g)
        if ok:
            works.append((lab, g))
        L.append(f"| {lab} | {f(s['main'])} | {f(s['fresh'])} | {f(s['other'])} | {hv[0]:+.2f} / {hv[1]:+.2f} | "
                 f"{z:+.1f} | {'**YES**' if ok else 'no'} |")
    # by pair for the primary
    g = select(d, **P)
    L += ["", "## Primary by pair", "", "| Pair | Trades · avg R · total · win · worst run |", "|---|---|"]
    for p, gp in g.groupby("pair"):
        L.append(f"| {p} | {f(summ(gp))} |")
    L += ["", "## By year (primary, all sets)", "", "| Year | Trades · avg R · total · win · worst run |", "|---|---|"]
    for y, gy in g.groupby("year"):
        L.append(f"| {y} | {f(summ(gy))} |")
    L += ["", "**Versions that meet the decision rule: " + (", ".join(w[0] for w in works) if works else "none") + ".**"]
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        run_pair(sys.argv[1]).to_csv(OUT / f"v57_{sys.argv[1]}.csv", index=False)
    else:
        sys.exit(report())
