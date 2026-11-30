"""Spec v58 (docs/spec-v58-turtle-soup.md): turtle soup alone and inside every strategy.

    python -m backtest.turtle_v58 PAIR     (one market -> backtest/out/v58_PAIR_{a,sig,ore}.csv)
    python -m backtest.turtle_v58          (report -> backtest/reports/turtle_v58.md)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.advanced import START, Outcome  # noqa: E402
from backtest.irl_fvg_v49 import SETS, closes, market  # noqa: E402
from backtest.ob_v21 import ohlc, trend_lookup  # noqa: E402
from backtest.patterns import atr  # noqa: E402
from engine.candles import clean, load_m1_csv, resample  # noqa: E402
from engine.smc_models import ore_poi_setups  # noqa: E402
from engine.smc_poi import first_touch, htf_zones  # noqa: E402
from engine.smc_ranging import WINDOW, ranging_at  # noqa: E402
from engine.smc_structure import external_structure  # noqa: E402

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "turtle_v58.md"
N, GAP = 20, 4
RECENT = {"D1": 5, "H4": 6}
HOLD = {"D1": "5D", "H4": "20h", "H1": "5h"}
NAMES = {"crt": "CRT", "smc_ob": "Order block", "irl_erl": "IRL/ERL", "toni": "Toni", "lingard": "Lingard",
         "ore_poi": "Ore's model"}


def ts_events(h, l, n=N, gap=GAP):
    """Turtle-soup runs: candle k trades beyond the previous n-candle high (low) made at least `gap` candles earlier.
    d = trade direction (-1 after a run above a high, +1 after a run below a low)."""
    out = []
    for k in range(n, len(h)):
        p = k - n + int(np.argmax(h[k - n:k]))
        if k - p >= gap and h[k] > h[p]:
            out.append((k, -1, float(h[p])))
        p = k - n + int(np.argmin(l[k - n:k]))
        if k - p >= gap and l[k] < l[p]:
            out.append((k, 1, float(l[p])))
    return out


def recent_signals(F, tf):
    """Intervals [start, end) in which a recent turtle soup points direction d (Part B)."""
    o, h, l, c = ohlc(F)
    cl = closes(F)
    rows = []
    K = RECENT[tf]
    for k, d, L in ts_events(h, l):
        last = min(k + K - 1, len(c) - 1)
        for m in range(k, last + 1):
            if (c[m] < L) if d == -1 else (c[m] > L):        # closed back inside the level
                run = h[k:m + 1].max() if d == -1 else l[k:m + 1].min()
                end = int(cl[last])
                for q in range(m + 1, last + 1):              # lost: a close beyond the run's extreme
                    if (c[q] > run) if d == -1 else (c[q] < run):
                        end = int(cl[q])
                        break
                rows.append((tf, d, int(cl[m]), end))
                break
    return rows


def run_pair(pair: str):
    mk = market(pair)
    sp = mk["spread"]
    m1, _ = clean(load_m1_csv(ROOT / mk["file"]))
    m1 = m1[m1.index >= START - pd.Timedelta("400D")]
    fr = {tf: resample(m1, tf, "utc0") for tf in ("D1", "H4", "H1", "M15", "M5")}
    mt = m1.index.as_unit("ns").asi8
    mh, ml = m1["high"].to_numpy(float), m1["low"].to_numpy(float)
    oc = Outcome(m1, sp, "H1")

    # ---- Part B signals
    sig = pd.DataFrame(recent_signals(fr["D1"], "D1") + recent_signals(fr["H4"], "H4"),
                       columns=["tf", "dir", "start", "end"])
    sig.to_csv(OUT / f"v58_{pair}_sig.csv", index=False)

    # ---- Part A: turtle soup on its own
    M5 = fr["M5"]
    o5, h5, l5, c5 = ohlc(M5)
    t5o, t5c = M5.index.as_unit("ns").asi8, closes(M5)
    mss = [e for e in external_structure(o5, h5, l5, c5, "close") if e["kind"] == "MSS"]
    mj = np.array([e["j"] for e in mss], dtype=np.int64)
    rows = []

    def score(tf, kind, d, e, stop, t_ns, t_dec):
        risk = abs(e - stop)
        if risk <= 0 or (d == -1 and stop <= e) or (d == 1 and stop >= e):
            return
        oc.hold = pd.Timedelta(HOLD[tf]).value
        side = "long" if d == 1 else "short"
        r = {}
        for m in (2, 3):
            res = oc(side, e, stop, None, e + d * m * risk, t_ns, None)
            if not res or res["R"] is None:
                return
            r.update({f"R{m}": res["R"], f"hit{m}": res["hit_T2"], f"p{m}": res["p_T2"]})
        rows.append({"pair": pair, "tf": tf, "entry": kind, "dir": d, "t_dec": t_dec, "time": int(res["time"]),
                     "price": e, "stop": stop, "risk": risk, **r})

    def mins(t0, t1):
        return int(np.searchsorted(mt, t0, side="left")), int(np.searchsorted(mt, t1, side="left"))

    for tf in ("D1", "H4", "H1"):
        F = fr[tf]
        Fo, Fh, Fl, Fc = ohlc(F)
        fo, fc = F.index.as_unit("ns").asi8, closes(F)
        for k, d, L in ts_events(Fh, Fl):
            if fc[k] < START.value or k + 1 >= len(Fc):
                continue
            s = -d
            ext, back = (mh, ml) if d == -1 else (ml, mh)
            a, b = mins(fo[k], fc[k])
            b1 = mins(fo[k + 1], fc[k + 1])[1]
            run = np.flatnonzero(s * (ext[a:b] - L) > 0)
            if not len(run):
                continue
            sw = a + int(run[0])
            # TS: back through the level later in the same candle -> stop order at the level
            rc = np.flatnonzero(s * (back[sw + 1:b] - L) < 0)
            if len(rc):
                j = sw + 1 + int(rc[0])
                xt = s * np.max(s * ext[sw:j + 1])
                score(tf, "TS", d, L, xt + s * 2 * sp, int(mt[j]), int(mt[j]))
            # TS+1: candle k closed beyond the level, back through it during k+1
            if s * (Fc[k] - L) > 0:
                rc = np.flatnonzero(s * (back[b:b1] - L) < 0)
                if len(rc):
                    j = b + int(rc[0])
                    xt = s * np.max(s * ext[a:j + 1])
                    score(tf, "TS+1", d, L, xt + s * 2 * sp, int(mt[j]), int(mt[j]))
            # TS-mss: first M5 MSS back the other way inside candles k..k+1, closing back inside the level
            q0 = int(np.searchsorted(t5o, mt[sw], side="right")) - 1
            q1 = int(np.searchsorted(t5c, fc[k + 1], side="right"))
            i = int(np.searchsorted(mj, max(q0, 0), side="left"))
            while i < len(mss) and mss[i]["j"] < q1:
                e5 = mss[i]
                if e5["dir"] == d and s * (c5[e5["j"]] - L) < 0:
                    j = e5["j"]
                    a2 = mins(mt[sw], t5c[j])
                    xt = s * np.max(s * ext[a2[0]:a2[1]])
                    score(tf, "TS-mss", d, float(c5[j]), xt + s * 2 * sp, int(t5c[j]), int(t5c[j]))
                    break
                i += 1
    pd.DataFrame(rows).to_csv(OUT / f"v58_{pair}_a.csv", index=False)

    # ---- Part C: Ore's model with a turtle-soup run as the POI
    D, H4, H1, M15 = fr["D1"], fr["H4"], fr["H1"], fr["M15"]
    td1 = trend_lookup(D)
    dcl = closes(D)
    oc5 = Outcome(m1, sp, "H1")
    oc5.hold = pd.Timedelta("5D").value

    def ts_zones(F, tf):
        o, h, l, c = ohlc(F)
        A = atr(h, l, c)
        fo = F.index.as_unit("ns").asi8
        z = []
        for k, d, L in ts_events(h, l):
            w = A[k - 1] if np.isfinite(A[k - 1]) else 0.0
            if w <= 0:
                continue
            lo, hi = (L, L + w) if d == -1 else (L - w, L)
            z.append((int(fo[k]), lo, hi, d, "TS"))
        Z = pd.DataFrame(z, columns=["created", "lo", "hi", "dir", "type"])
        Z["htf"] = tf
        return Z

    Zp = htf_zones(H4, "H4")
    zsets = {"current": (Zp, ("OB", "FVG")), "TS-H4": (ts_zones(H4, "H4"), ("TS",)),
             "TS-D1": (ts_zones(D, "D1"), ("TS",))}
    zsets["POI or TS-H4"] = (pd.concat([Zp, zsets["TS-H4"][0]], ignore_index=True), ("OB", "FVG", "TS"))
    o, h, l, c = ohlc(M15)
    ev = external_structure(o, h, l, c, "wick")
    m15o, m15c = M15.index.as_unit("ns").asi8, closes(M15)
    crows = []
    for name, (Z, types) in zsets.items():
        Z = Z.copy()
        Z["touch"] = first_touch(Z, H1)
        for s in ore_poi_setups(o, h, l, c, ev, Z, m15o, 900, types=types):
            j, d = s["decision"], s["dir"]
            t = int(m15c[j])
            if t < START.value or j + 1 >= len(c) or td1(t) != d:
                continue
            kd = int(np.searchsorted(dcl, t, side="right")) - 1
            if kd >= 0 and ranging_at(D, kd, "fit", WINDOW["D1"]):
                continue
            e = s["entry"]
            stop = s["far"] + 2 * sp * (-1 if d == 1 else 1)
            tgt = e + d * 3 * abs(e - stop)
            res = oc5("long" if d == 1 else "short", e, stop, None, tgt, None,
                      (int(m15o[j + 1]), int(m15c[min(j + s["valid"], len(c) - 1)])))
            if not res or res["R"] is None:
                continue
            crows.append({"pair": pair, "rule": name, "dir": d, "t_dec": t, "time": int(res["time"]), "R": res["R"]})
    pd.DataFrame(crows).to_csv(OUT / f"v58_{pair}_ore.csv", index=False)
    print(pair, len(rows), len(sig), pd.DataFrame(crows).groupby("rule").size().to_dict() if crows else {}, flush=True)


# ------------------------------------------------------------------ report
def worst_run(r):
    run = best = 0
    for x in r:
        run = run + 1 if x < 0 else 0
        best = max(best, run)
    return best


def zscore(hit, p):
    v = (p * (1 - p)).sum()
    return (hit.sum() - p.sum()) / np.sqrt(v) if v > 0 else np.nan


def setmap(d, sets=SETS):
    return d.assign(set=d["pair"].map({p: s for s, ps in sets.items() for p in ps}))


def st(g, col="R"):
    return (len(g), g[col].mean() if len(g) else np.nan, g[col].sum() if len(g) else 0.0)


fmt = lambda x: f"{x[0]} · {x[1]:+.2f} · {x[2]:+.1f}R" if x[0] else "0"


def flags(d, tcol, pair_sig):
    """Columns ts_D1 / ts_H4: +1 / -1 if a recent turtle soup points that way at t (both ways -> 0)."""
    parts = []
    for pair, g in d.groupby("pair"):
        S = pair_sig.get(pair)
        t = g[tcol].to_numpy(np.int64)
        cols = {}
        for tf in ("D1", "H4"):
            up = np.zeros(len(t), bool)
            dn = np.zeros(len(t), bool)
            if S is not None:
                for _, dd, a, b in S[S["tf"] == tf].itertuples(index=False):
                    m = (t >= a) & (t < b)
                    (up if dd == 1 else dn)[m] = True
            cols[f"ts_{tf}"] = np.where(up & ~dn, 1, np.where(dn & ~up, -1, 0))
        parts.append(g.assign(**cols))
    return pd.concat(parts, ignore_index=True)


def compare(base, new, sets, keep_half=False, total=False):
    a = {k: st(base[base["set"] == k]) for k in sets}
    b = {k: st(new[new["set"] == k]) for k in sets}
    counted = [k for k in sets if a[k][0] and b[k][0]]
    ok = len(counted) >= 2 and all(b[k][1] >= a[k][1] for k in counted)
    if keep_half:
        ok = ok and b["main"][0] >= a["main"][0] / 2
    if total:
        ok = ok and new["R"].sum() >= base["R"].sum()
    return a, b, ok


def report() -> int:
    pairs = [p for ps in SETS.values() for p in ps if (OUT / f"v58_{p}_a.csv").exists()]
    sig = {p: pd.read_csv(OUT / f"v58_{p}_sig.csv") for p in pairs}
    L = ["# Spec v58 result: turtle soup alone and inside every strategy", "",
         "Spec: `docs/spec-v58-turtle-soup.md` (written before the run). After spread. Main = GBP/USD + gold, fresh = "
         "EUR/USD + silver (Dukascopy M1, Nov 2021 - Nov 2026); other = USD/CHF, GBP/AUD, AUD/JPY, EUR/NZD, EUR/CAD "
         "(Twelve Data M5, mid-2022 - Nov 2026).", ""]
    passes = []

    # Part A
    A = setmap(pd.concat([pd.read_csv(OUT / f"v58_{p}_a.csv") for p in pairs], ignore_index=True))
    A["year"] = pd.to_datetime(A["t_dec"], unit="ns", utc=True).dt.year
    L += ["## Part A: turtle soup on its own", "",
          "Cells: trades · avg R · total R. Halves pooled (before 2024 / from 2024); z = target hits vs chance, pooled.",
          "", "| TF | Entry | Target | Main | Fresh | Other | Win | Worst run | Halves | z | Passes |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for tf in ("D1", "H4", "H1"):
        for en in ("TS", "TS+1", "TS-mss"):
            for m in (2, 3):
                g = A[(A["tf"] == tf) & (A["entry"] == en)]
                col = f"R{m}"
                s = {k: st(g[g["set"] == k], col) for k in SETS}
                h1, h2 = g[g["year"] < 2024][col].mean(), g[g["year"] >= 2024][col].mean()
                z = zscore(g[f"hit{m}"], g[f"p{m}"])
                ok = (all(s[k][0] and s[k][1] > 0 for k in SETS) and s["main"][0] >= 30 and h1 > 0 and h2 > 0
                      and z >= 2)
                prim = " (primary)" if (tf, en, m) == ("D1", "TS", 2) else ""
                if ok:
                    passes.append(f"Part A {tf} {en} {m}R")
                L.append(f"| {tf} | {en}{prim} | {m}R | {fmt(s['main'])} | {fmt(s['fresh'])} | {fmt(s['other'])} | "
                         f"{(g[col] > 0).mean() * 100:.0f}% | {worst_run(g.sort_values('time')[col])} | "
                         f"{h1:+.2f} / {h2:+.2f} | {z:+.1f} | {'**YES**' if ok else 'no'} |")

    # Part B
    R = pd.read_csv(OUT / "v47_trades_replay.csv")
    R = R[R["order_placed"].astype(bool) & (R["status"] == "filled") & R["R"].notna() & R["exit_time"].notna()].copy()
    R["t"] = pd.to_datetime(R["first_seen"], utc=True).astype("datetime64[ns, UTC]").astype("int64")
    R["dir"] = np.where(R["direction"] == "long", 1, -1)
    rsets = {"main": ("GBPUSD", "XAUUSD"), "fresh": ("EURUSD",), "other": SETS["other"]}
    R = setmap(flags(R, "t", sig), rsets)
    B = pd.concat([pd.read_csv(OUT / f"v51_{p}.csv") for p in pairs if (OUT / f"v51_{p}.csv").exists()],
                  ignore_index=True)
    B = setmap(flags(B, "t_dec", sig))
    cur = B[~B["ranging"].astype(bool) & B["old"].astype(bool)]
    L += ["", "## Part B: a recent turtle soup as a filter", "",
          "Cells: trades · avg R · total R. 'not against' skips trades with a recent turtle soup the other way; "
          "'with only' keeps trades with one their way.", ""]
    for src, data, sets, strats in (("Live-scanner replay (8 pairs, Jun 2022 - Nov 2026)", R, rsets, NAMES),
                                    ("Backtest, current rules (9 markets)", cur, SETS,
                                     [k for k in NAMES if k != "crt"])):
        L += [f"### {src}", "", "| Strategy | Filter | Main | Fresh | Other | Passes |", "|---|---|---|---|---|---|"]
        for s in strats:
            g0 = data[data["strategy"] == s]
            if not len(g0):
                continue
            L.append(f"| {NAMES[s]} | current | {fmt(st(g0[g0['set'] == 'main']))} | "
                     f"{fmt(st(g0[g0['set'] == 'fresh']))} | {fmt(st(g0[g0['set'] == 'other']))} | |")
            for tf in ("D1", "H4"):
                v = g0[f"ts_{tf}"] * g0["dir"]
                for name, keep, half in (("not against", v >= 0, True), ("with only", v > 0, False)):
                    a, b, ok = compare(g0, g0[keep], sets, keep_half=half)
                    if ok:
                        passes.append(f"Part B {src.split(' (')[0].split(',')[0]}: {NAMES[s]} {tf} {name}")
                    L.append(f"| | {tf} {name} | {fmt(b['main'])} | {fmt(b['fresh'])} | {fmt(b['other'])} | "
                             f"{'**YES**' if ok else 'no'} |")
        L.append("")

    # Part C
    L += ["## Part C: turtle soup replacing a concept", "", "| Strategy | Rule | Main | Fresh | Other | Passes |",
          "|---|---|---|---|---|---|"]
    O = setmap(pd.concat([pd.read_csv(OUT / f"v58_{p}_ore.csv") for p in pairs], ignore_index=True))
    base = O[O["rule"] == "current"]
    L.append(f"| Ore's model | current (H4 OB/FVG POI) | {fmt(st(base[base['set'] == 'main']))} | "
             f"{fmt(st(base[base['set'] == 'fresh']))} | {fmt(st(base[base['set'] == 'other']))} | |")
    for rule in ("TS-H4", "TS-D1", "POI or TS-H4"):
        a, b, ok = compare(base, O[O["rule"] == rule], SETS, total=True)
        if ok:
            passes.append(f"Part C Ore's model {rule}")
        L.append(f"| | POI replaced: {rule} | {fmt(b['main'])} | {fmt(b['fresh'])} | {fmt(b['other'])} | "
                 f"{'**YES**' if ok else 'no'} |")
    allb = B[~B["ranging"].astype(bool)]
    for s, lab, newmask in (
            ("irl_erl", "H4 IRL/ERL draw -> recent H4 turtle soup", lambda g: (g["d1"] == g["dir"]) & (g["ts_H4"] == g["dir"])),
            ("smc_ob", "H4 trend -> recent H4 turtle soup", lambda g: (g["d1"] == g["dir"]) & (g["ts_H4"] == g["dir"])),
            ("toni", "D1 trend -> recent D1 turtle soup", lambda g: g["ts_D1"] == g["dir"]),
            ("lingard", "D1 trend -> recent D1 turtle soup", lambda g: g["ts_D1"] == g["dir"])):
        g = allb[allb["strategy"] == s]
        b0 = g[g["old"].astype(bool)]
        a, b, ok = compare(b0, g[newmask(g)], SETS, total=True)
        if ok:
            passes.append(f"Part C {NAMES[s]} {lab}")
        L.append(f"| {NAMES[s]} | current | {fmt(a['main'])} | {fmt(a['fresh'])} | {fmt(a['other'])} | |")
        L.append(f"| | {lab} | {fmt(b['main'])} | {fmt(b['fresh'])} | {fmt(b['other'])} | {'**YES**' if ok else 'no'} |")
    L += ["", "CRT's replacement (one-candle range -> 20-candle turtle-soup level, M5 MSS entry) = Part A TS-mss on H4/D1.",
          "", "## Passes", ""] + ([f"- {p}" for p in passes] or ["None."])
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        run_pair(sys.argv[1])
    else:
        sys.exit(report())
