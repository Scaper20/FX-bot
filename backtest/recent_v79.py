"""Spec v79 (docs/spec-v79-recent-only.md): every strategy on recent data only (1 Jan 2024 - Nov 2026).

    python -m backtest.recent_v79 A      -> backtest/reports/recent_v79.md (Part A: live strategies)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.perf_v61 import PAIRS, load_replay, summ, trades  # noqa: E402

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "recent_v79.md"
CUT = pd.Timestamp("2024-01-01", tz="UTC")
NAMES = {"crt": "CRT", "irl_erl": "IRL/ERL", "lingard": "Lingard", "ore_poi": "Ore's model",
         "reversal": "Reversal (watch only)", "toni": "Toni (paused)", "smc_ob": "Order block (paused)"}
ACTIVE = ("crt", "irl_erl", "lingard", "ore_poi")


def reversal_trades() -> pd.DataFrame:
    """Spec v75 live version (A, no reaction filter, range target, against the D1 trend) on the 8 live pairs."""
    d = pd.concat([pd.read_csv(OUT / f"v75_{p}.csv") for p in PAIRS], ignore_index=True)
    d = d[(d["version"] == "A") & (d["react"] == "none") & (d["target_type"] == "range") & (d["d1"] == -1)]
    d = d[d["R"].notna()].copy()
    d["time"] = pd.to_datetime(d["time"], unit="ns", utc=True)
    d["year"] = d["time"].dt.year
    d["strategy"] = "reversal"
    return d[["pair", "strategy", "time", "year", "R", "chance"]]


def all_trades() -> pd.DataFrame:
    t = trades(load_replay())
    risk = (t["entry"] - t["stop"]).abs()
    t["chance"] = risk / (risk + (t["target"] - t["entry"]).abs())
    t = t[["pair", "strategy", "time", "year", "R", "chance"]]
    t = pd.concat([t, reversal_trades()], ignore_index=True)
    return t[t["time"] >= pd.Timestamp("2022-06-01", tz="UTC")].sort_values("time").reset_index(drop=True)


def z(g):
    p = g["chance"].to_numpy(float)
    v = (p * (1 - p)).sum()
    return ((g["R"] > 0).sum() - p.sum()) / np.sqrt(v) if v > 0 else np.nan


def cell(g):
    s = summ(g)
    return f"{s['n']} · {s['avg']:+.2f} · {s['tot']:+.1f}" if s["n"] else "—"


def part_a() -> list[str]:
    t = all_trades()
    new, old = t[t["time"] >= CUT], t[t["time"] < CUT]
    span = f"{new['time'].min():%d %b %Y} - {new['time'].max():%d %b %Y}"
    L = ["# Spec v79: every strategy on recent data only (2024 - Nov 2026)", "",
         "Spec: `docs/spec-v79-recent-only.md`. A re-cut of existing tests, not a new test: every strategy was chosen "
         "on the full history. After spreads. Cells: trades · avg R · total R.", "",
         "## Part A: live strategies", "",
         f"Live-scanner replay (engine v2.13 rules), 8 live pairs, fills {span}; Reversal = spec v75 backtest of the "
         "live version on the same 8 pairs. 2022-23 = Jun 2022 - Dec 2023, for comparison.", "",
         "| Strategy | Trades | Win (chance) | Avg R | Total R | Worst drawdown | Worst losing run | z vs chance | "
         "Without top 5 | 2022-23 |", "|---|---|---|---|---|---|---|---|---|---|"]
    groups = [(NAMES[s], new[new["strategy"] == s], old[old["strategy"] == s]) for s in NAMES]
    groups.insert(4, ("**All four active**", new[new["strategy"].isin(ACTIVE)], old[old["strategy"].isin(ACTIVE)]))
    groups.insert(5, ("Prop plan (Ore's model + IRL/ERL)", new[new["strategy"].isin(["ore_poi", "irl_erl"])],
                      old[old["strategy"].isin(["ore_poi", "irl_erl"])]))
    for name, g, o in groups:
        s = summ(g)
        if not s["n"]:
            L.append(f"| {name} | 0 | | | | | | | | {cell(o)} |")
            continue
        top = g["R"].sort_values().iloc[:-5]
        L.append(f"| {name} | {s['n']} | {s['win']:.0f}% ({g['chance'].mean() * 100:.0f}%) | {s['avg']:+.2f} | "
                 f"{s['tot']:+.1f} | {s['dd']:.1f} | {s['run']} | {z(g):+.1f} | "
                 f"{top.mean() if len(top) else np.nan:+.2f} | {cell(o)} |")
    L += ["", "### By year", "", "| Strategy | 2024 | 2025 | 2026 |", "|---|---|---|---|"]
    for s in NAMES:
        g = new[new["strategy"] == s]
        L.append(f"| {NAMES[s]} | " + " | ".join(cell(g[g["year"] == y]) for y in (2024, 2025, 2026)) + " |")
    act = new[new["strategy"].isin(ACTIVE)]
    L.append("| **All four active** | " + " | ".join(cell(act[act["year"] == y]) for y in (2024, 2025, 2026)) + " |")
    L += ["", "### By pair (2024+)", "", "| Pair | " + " | ".join(NAMES[s] for s in ACTIVE) + " | All four |",
          "|---|" + "---|" * (len(ACTIVE) + 1)]
    for p in PAIRS:
        g = new[new["pair"] == p]
        L.append(f"| {p} | " + " | ".join(cell(g[g["strategy"] == s]) for s in ACTIVE) +
                 f" | {cell(g[g['strategy'].isin(ACTIVE)])} |")
    pr = pd.read_csv(OUT / "v64_prop.csv")
    presets = {"1-Step 1.5% every trade": ("1-Step", 0.015, "base"),
               "1-Step 1.5% halve + taper": ("1-Step", 0.015, "halve+taper"),
               "1-Step 1.0% halve + taper": ("1-Step", 0.01, "halve+taper"),
               "2-Step 1.5% one trade at a time": ("2-Step", 0.015, "open1")}
    L += ["", "### Prop pass rate, accounts started from 2024 (spec v64 simulator; before 2024 in brackets)", "",
          "| Strategies | " + " | ".join(presets) + " |", "|---|" + "---|" * len(presets)]
    for s in pr["set"].unique():
        cells = []
        for a, r, v in presets.values():
            x = pr[(pr["set"] == s) & (pr["account"] == a) & (pr["risk"] == r) & (pr["variant"] == v)].iloc[0]
            cells.append(f"{x['pass_h2'] * 100:.0f}% ({x['pass_h1'] * 100:.0f}%)")
        L.append(f"| {s} | " + " | ".join(cells) + " |")
    return L


if __name__ == "__main__":
    lines = part_a()
    REPORT.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
