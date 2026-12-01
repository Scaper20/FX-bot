"""Spec v67 report (docs/spec-v67-four-packs.md): TTrades CISD (A), TTrades A+ checklist (B), Smart Risk A+ (C),
Craig Percoco (D).

    python -m backtest.packs_v67   -> backtest/reports/packs_v67.md
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "packs_v67.md"
SETS = {"main": ("GBPUSD", "XAUUSD"), "fresh": ("EURUSD", "XAGUSD"),
        "other": ("USDCHF", "GBPAUD", "AUDJPY", "EURNZD", "EURCAD")}
SETMAP = {p: s for s, ps in SETS.items() for p in ps}


def load(prefix: str, time_col: str = "t_dec") -> pd.DataFrame:
    fs = [f for f in sorted(OUT.glob(f"{prefix}_*.csv")) if f.stat().st_size > 5]
    if not fs:
        return pd.DataFrame()
    d = pd.concat([pd.read_csv(f, low_memory=False) for f in fs], ignore_index=True)
    t = pd.to_datetime(d[time_col], unit="ns", utc=True) if pd.api.types.is_numeric_dtype(d[time_col]) else \
        pd.to_datetime(d[time_col], utc=True, format="mixed")
    d["year"] = t.dt.year
    d["set"] = d["pair"].map(SETMAP)
    return d


def run_len(r):
    run = best = 0
    for x in r:
        run = run + 1 if x < 0 else 0
        best = max(best, run)
    return best


def cell(g, col="R"):
    x = g[col].dropna()
    return f"{len(x)} · {x.mean():+.2f} · {x.sum():+.1f} · {(x > 0).mean() * 100:.0f}%" if len(x) else "0"


def zhit(g, hit="hit", p="chance"):
    g = g.dropna(subset=[hit, p])
    pp = g[p].to_numpy(float)
    v = (pp * (1 - pp)).sum()
    return (g[hit].astype(float).sum() - pp.sum()) / np.sqrt(v) if v > 0 else np.nan


def works(g, col="R", sets=("main", "fresh", "other"), hit="hit", p="chance"):
    g = g.dropna(subset=[col])
    s = {k: g[g["set"] == k][col] for k in sets}
    h1, h2 = g[g["year"] < 2024][col], g[g["year"] >= 2024][col]
    z = zhit(g, hit, p)
    ok = (all(len(s[k]) and s[k].mean() > 0 for k in sets) and len(s["main"]) >= 30 and len(h1) and h1.mean() > 0
          and len(h2) and h2.mean() > 0 and z >= 2)
    return ok, z, (h1.mean() if len(h1) else np.nan, h2.mean() if len(h2) else np.nan)


def table(L, rows, col_of=lambda kw: "R", sets=("main", "fresh", "other"), hit="hit", p="chance"):
    L += ["| Version | " + " | ".join(s.capitalize() for s in sets) + " | Halves | z | Worst run | Works |",
          "|---" * (len(sets) + 5) + "|"]
    found = []
    for lab, g, col in rows:
        g = g.dropna(subset=[col])
        ok, z, hv = works(g, col, sets, hit, p)
        if ok:
            found.append(lab)
        wr = run_len(g.sort_values(g.columns[g.columns.isin(["time", "t_dec"])][0])[col]) if len(g) else 0
        L.append(f"| {lab} | " + " | ".join(cell(g[g["set"] == s], col) for s in sets) +
                 f" | {hv[0]:+.2f} / {hv[1]:+.2f} | {z:+.1f} | {wr} | {'**YES**' if ok else 'no'} |")
    return found


def v60(base, new, col_b="R", col_n="R"):
    ok = True
    for k in ("main", "fresh", "other"):
        a, b = base[base["set"] == k][col_b].dropna(), new[new["set"] == k][col_n].dropna()
        ok &= len(b) >= 20 and b.mean() >= a.mean()
    for h in (True, False):
        a = base[(base["year"] < 2024) == h][col_b].dropna()
        b = new[(new["year"] < 2024) == h][col_n].dropna()
        ok &= len(b) > 0 and b.mean() >= a.mean()
    a, b = base[col_b].dropna(), new[col_n].dropna()
    return bool(ok and b.mean() - a.mean() >= 0.05 and b.sum() >= a.sum())


def main() -> int:
    L = ["# Spec v67: four new packs", "",
         "Spec: `docs/spec-v67-four-packs.md` (written before the run). After spread. Cells: trades · avg R · total R · "
         "win rate. Main = GBP/USD + gold, fresh = EUR/USD + silver, other = USD/CHF, GBP/AUD, AUD/JPY, EUR/NZD, "
         "EUR/CAD. Halves = all sets pooled, before 2024 / from 2024. z = target reached vs chance, pooled. Works = "
         "positive on every set, 30+ main trades, both halves positive, z >= 2 (spec v57 rule).", ""]
    found = []
    # ---------------------------------------------------------------- A1 / A2: CRT
    a = load("v67a", "first_seen")
    if len(a):
        a["R"] = a["live_R"]
        L += ["## Part A: TTrades CISD", "",
              "**A0.** The live CRT trigger is TTrades' CISD (a close through the open of the first candle of the run "
              "that made the extreme). Differences: the live rule lets the extreme candle itself be the CISD candle, and "
              "looks back up to 10 candles for the run when a down candle made the high.", "",
              f"Re-score check: the simulator reproduces the live result on "
              f"{int(((a['live_R'] - a['R_live_sim']).abs() < 1e-6).sum())} of {len(a)} CRT trades.", "",
              "| CRT version | Main | Fresh | Other | Before 2024 | From 2024 | All | v60 rule |", "|---|---|---|---|---|---|---|---|"]
        cis = a[a["cisd_on_top"].notna()]
        variants = [("live (all 408 placed trades)", a, "R"),
                    ("A1 strict CISD: skip trades whose CISD candle is the high itself", a[a["cisd_on_top"] != True], "R"),
                    ("A2 target at the -2 projection", a, "R_sd2"), ("A2 target at the -2.5 projection", a, "R_sd25")]
        for lab, g, col in variants:
            ok = v60(a, g, "R", col) if lab != variants[0][0] else None
            if ok:
                found.append(lab)
            L.append(f"| {lab} | " + " | ".join(cell(g[g["set"] == s], col) for s in ("main", "fresh", "other")) +
                     f" | {cell(g[g['year'] < 2024], col)} | {cell(g[g['year'] >= 2024], col)} | {cell(g, col)} | "
                     f"{'' if ok is None else ('**PASS**' if ok else 'no')} |")
        L += ["", f"CISD trades whose CISD candle was the high itself: {int(cis['cisd_on_top'].astype(bool).sum())} of "
              f"{len(cis)} ({cell(cis[cis['cisd_on_top'].astype(bool)])}).", ""]
    # ---------------------------------------------------------------- A3 / B
    t = load("v67t")
    if len(t):
        c = t[t["model"] == "cisd"]
        P = (c["tf"] == "M15") & c["d1"] & (c["entry_type"] == "E2") & (c["target"] == "-2") & (c["rr"] >= 2)
        rows = [("**A3 primary**: M15, D1 trend, limit at the CISD level, -2 target", c[P], "R")]
        for lab, m in (("A3 context: HTF zone tapped (no trend)", (c["tf"] == "M15") & c["zone"] & (c["entry_type"] == "E2") & (c["target"] == "-2") & (c["rr"] >= 2)),
                       ("A3 context: D1 trend + HTF zone", P & c["zone"]),
                       ("A3 no context", (c["tf"] == "M15") & (c["entry_type"] == "E2") & (c["target"] == "-2") & (c["rr"] >= 2)),
                       ("A3 market at the CISD close (E1)", (c["tf"] == "M15") & c["d1"] & (c["entry_type"] == "E1") & (c["target"] == "-2") & (c["rr"] >= 2)),
                       ("A3 M5", (c["tf"] == "M5") & c["d1"] & (c["entry_type"] == "E2") & (c["target"] == "-2") & (c["rr"] >= 2)),
                       ("A3 H1", (c["tf"] == "H1") & c["d1"] & (c["entry_type"] == "E2") & (c["target"] == "-2") & (c["rr"] >= 2)),
                       ("A3 -2.5 target", (c["tf"] == "M15") & c["d1"] & (c["entry_type"] == "E2") & (c["target"] == "-2.5") & (c["rr"] >= 2)),
                       ("A3 primary with 1:3 minimum", P & (c["rr"] >= 3))):
            rows.append((lab, c[m], "R"))
        L += ["## Part A3: TTrades CISD entry model (standalone)", ""]
        found += table(L, rows)
        b = t[t["model"] == "aplus"]
        PB = (b["tf"] == "M15") & b["d1"] & (b["entry_type"] == "FVG") & (b["rr"] >= 3)
        rows = [("**B primary**: M15, D1 bias, FVG in the OTE", b[PB], "R")]
        for lab, m, col in (("B any PD array (FVG, else OB, else OTE 0.705)", (b["tf"] == "M15") & b["d1"] & (b["rr"] >= 3), "R"),
                            ("B 2+ arrays overlapping", (b["tf"] == "M15") & b["d1"] & (b["arrays"] >= 2) & (b["rr"] >= 3), "R"),
                            ("B M5", (b["tf"] == "M5") & b["d1"] & (b["entry_type"] == "FVG") & (b["rr"] >= 3), "R"),
                            ("B H1", (b["tf"] == "H1") & b["d1"] & (b["entry_type"] == "FVG") & (b["rr"] >= 3), "R"),
                            ("B no daily bias", (b["tf"] == "M15") & (b["entry_type"] == "FVG") & (b["rr"] >= 3), "R"),
                            ("B partial at the first internal low (M2)", PB, "R_m2")):
            rows.append((lab, b[m], col))
        L += ["", "## Part B: TTrades A+ checklist", ""]
        found += table(L, rows)
    # ---------------------------------------------------------------- C: Smart Risk A+
    cc, cb = load("v67c"), load("v67cb")
    if len(cb):
        for g in (cc, cb):
            for k in ("q1", "q2", "q4", "c1", "pd_ok", "d1"):
                g[k] = g[k].astype(bool)
            g["aplus"] = g["q1"] & g["q2"] & g["q4"] & g["c1"] & g["pd_ok"]
            g["v37"] = g["q1"] & g["q2"] & g["q4"] & g["c1"]
            g["chance"] = g["p"]
        rows = [("**C primary**: A+, H1 zones, conservative (zone tap -> M5 MSS -> M5 OB)", cb[cb["aplus"] & (cb["zone_tf"] == "H1")], "R"),
                ("C A+, M30 zones, conservative", cb[cb["aplus"] & (cb["zone_tf"] == "M30")], "R"),
                ("C without premium/discount (v37 checks), H1 conservative", cb[cb["v37"] & (cb["zone_tf"] == "H1")], "R"),
                ("C premium/discount alone, H1 conservative", cb[cb["pd_ok"] & (cb["zone_tf"] == "H1")], "R"),
                ("C all H1 zones, conservative (no checks)", cb[cb["zone_tf"] == "H1"], "R")]
        for tf in ("M15", "H1", "H4"):
            rows.append((f"C A+, aggressive limit at the {tf} zone edge", cc[cc["aplus"] & (cc["tf"] == tf)], "R"))
        L += ["", "## Part C: Smart Risk A+", ""]
        found += table(L, rows)
    # ---------------------------------------------------------------- D: Craig
    d = load("v67d")
    if len(d):
        one = d[d["version"] == "15m-1m"]
        rows = [("**D primary**: 15m context + 1m entry, break-even at the 1m BOS", one, "R"),
                ("D 1m, no break-even", one, "R_noBE"), ("D 1m, fixed 4R", one, "R_4R")]
        L += ["", "## Part D: Craig Percoco (1m entry: main + fresh only, M1 data)", ""]
        found += table(L, rows, sets=("main", "fresh"))
        five = d[d["version"] == "H1-M5"]
        rows = [("D live-feasible: H1 context + M5 entry, break-even", five, "R"),
                ("D H1 + M5, no break-even", five, "R_noBE"), ("D H1 + M5, fixed 4R", five, "R_4R")]
        L += [""]
        found += table(L, rows)
    L += ["", f"**Versions that work / pass: {', '.join(found) if found else 'none'}.**"]
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main())
