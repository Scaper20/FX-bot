"""Spec v79 (docs/spec-v79-recent-only.md): every strategy on recent data only (1 Jan 2024 - Nov 2026).

    python -m backtest.recent_v79        -> backtest/reports/recent_v79.md (Part A live strategies + Part B every idea)
"""
from __future__ import annotations

import glob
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


# ---------------------------------------------------------------- Part B: every tested idea, from saved trade files
MAIN, FRESH = {"GBPUSD", "XAUUSD"}, {"EURUSD", "XAGUSD"}
OTHER5 = {"USDCHF", "GBPAUD", "AUDJPY", "EURNZD", "EURCAD"}
SETS = (("main", MAIN), ("fresh", FRESH), ("other 5", OTHER5), ("new 15", None))
TCOLS = ("t_dec", "decision_time", "t_order", "t_entry", "t_arm", "t", "time")


def _load(pat):
    fs = sorted(glob.glob(str(OUT / pat)))
    return pd.concat([pd.read_csv(f, low_memory=False) for f in fs if Path(f).stat().st_size > 1], ignore_index=True)


def _times(x):
    if pd.api.types.is_numeric_dtype(x):
        return pd.to_datetime(x, unit="ns", utc=True)
    return pd.to_datetime(x, utc=True, format="mixed")


def _std(d, R="R", tcol=None):
    tcol = tcol or next(c for c in TCOLS if c in d)
    g = pd.DataFrame({"pair": d["pair"].to_numpy(), "R": d[R].to_numpy(float), "t": _times(d[tcol]).to_numpy()})
    g["t"] = pd.to_datetime(g["t"], utc=True)
    return g[g["R"].notna()]


def _b(d, col):
    return d[col].astype(str).str.lower().isin(["true", "1", "1.0"])


def _v57():
    from backtest.pr7_v57 import load, select
    return _std(select(load()))


def _v76():
    from backtest.dol_v76 import variant
    return _std(variant(_load("v76_[A-Z]*.csv"), "primary"))


def _v78():
    from backtest.techriz_v78 import load_all, select
    return _std(select(load_all(), "primary"))


def _two(a, b):
    return pd.concat([a, b], ignore_index=True)


def registry():
    """(spec, headline rule, loader). Each rule is the spec's headline (primary, or the best/lead row its report
    named), selected from the saved trade file exactly as the report did; time = decision/order time."""
    adv = lambda: _std((lambda d: d[d["model"] != "control C2 close"])(pd.read_csv(OUT / "advanced_trades.csv")))
    brk = lambda: _std((lambda d: d[d["variant"].str.startswith("B standalone")])(pd.read_csv(OUT / "breaker_trades.csv")))

    def v9():
        out = []
        for f in ("breaker_filters_trades.csv", "fresh_markets_trades.csv"):
            d = pd.read_csv(OUT / f)
            out.append(d[_b(d, "F1L") & _b(d, "F2L") & _b(d, "F3L") & _b(d, "msnr") & (d["tf"] == "H4")
                         & (d["entry"] == "edge")])
        return _std(pd.concat(out))

    def v14():
        d = pd.read_csv(OUT / "liquidity_ie_trades.csv", low_memory=False)
        return _std(d[(d["family"] == "pure") & (d["model"] == "sniper") & (d["tf"] == "H4") & (d["entry_kind"] == "edge")
                      & (d["mgmt"] == "B") & ~_b(d, "ny") & ~_b(d, "bias")])

    def v15():
        d = _load("sr_*.csv")
        return _std(d[(d["level"] == "daily swing") & (d["trade"] == "breakout") & (d["target"] == "1R")],
                    R="R after spread")

    def v16():
        d = _two(_load("smc_[A-Z]*_H1.csv"), _load("smcfresh_*_H1.csv"))
        return _std(d[(d["entry"] == "E4") & _b(d, "bias_both")])

    def v19(tf, pat, tgt):
        d = _load("pat_*.csv")
        return _std(d[(d["tf"] == tf) & (d["pattern"] == pat) & (d["entry"] == "E1") & (d["target"] == tgt)])

    def v20(model):
        d = _load("tl_*.csv")
        if model == "toni":
            return _std(d[d["model"] == "toni"])
        return _std(d[(d["model"] == "lingard") & (d["tf"] == "H4") & (d["struct"] == "B") & (d["target"] == "5R")])

    def v21():
        d = _load("ob21_*.csv")
        return _std(d[(d["test"] == "B") & (d["tf"] == "H1") & ~_b(d, "bias") & (d["entry"] == "edge")])

    def v22():
        d = _load("v22_*.csv")
        return _std(d[(d["model"] == "toni") & (d["tf"] == "H1") & (d["struct"] == "dbos") & (d["target"] == "liq")
                      & _b(d, "d1")])

    def v23():
        d = _load("v23_*.csv")
        return _std(d[(d["entry"] == "OB") & _b(d, "ie_h4_d1trend")])

    def v24():
        d = _load("v24_*.csv")
        return _std(d[(d["model"] == "ore_rev") & (d["variant"] == "BB") & (d["tf"] == "M15") & (d["target"] == "5R")
                      & _b(d, "d1")])

    v26 = lambda: _std(pd.read_csv(OUT / "v26_trades.csv"))
    v37 = lambda: _std((lambda d: d[d["grade"] == "A+"])(_load("ob37b_*.csv")))

    def v49():
        d = _load("v49_[A-Z]*.csv")
        return _std(d[(d["row"] == "E1") & (d["tf"] == "M15") & _b(d, "bias_B")])

    v54 = lambda: _std((lambda d: d[d["tf"] == "W"])(_load("v54_*.csv")), R="T50_1")
    v58 = lambda: _std((lambda d: d[(d["tf"] == "D1") & (d["entry"] == "TS")])(_load("v58_[A-Z]*_a.csv")), R="R2")
    v59 = lambda: _std((lambda d: d[d["tf"] == "H4"])(_load("v59_*.csv")), R="atr0.5_R2")
    var = lambda pat, v: (lambda: _std((lambda d: d[d["variant"] == v])(_load(pat))))
    v67d = lambda: _std(_load("v67d_*.csv"))

    def v70(m):
        return lambda: _std((lambda d: d[d["model"] == m])(_load("v70_*.csv")), tcol="t_entry")

    def v73():
        d = _load("v73_[A-Z]*.csv")
        return _std(d[(d["version"] == "A") & (d["tf"] == "H1") & (d["pd"] == "discount")])

    def v74(pat, et="zone", tt="leg", v=None):
        def f():
            d = _load(pat)
            d = d[(d["entry_type"] == et) & (d["target_type"] == tt)]
            return _std(d[d["variant"] == v] if v else d)
        return f

    def v75(pat, against, version="A"):
        def f():
            d = _load(pat)
            d = d[(d["version"] == version) & (d["react"] == "none") & (d["target_type"] == "range")]
            return _std(d[d["d1"] == -1] if against else d)
        return f

    return [
        ("v4", "Advanced CRT models pooled (RTM1, OTE, Kiss of Death, fake-MSS fade, rejection block, MSnR, mix)", adv),
        ("v6", "Breaker blocks standalone, M15 + H1, all entries/stops pooled", brk),
        ("v9/v10", "Romeo loose 3 filters + MSnR, H4, breaker edge (body-close retest files)", v9),
        ("v14", "Inter Equity sniper H4 edge, management B (the one consistent row)", v14),
        ("v15", "Daily-swing breakout, 1R target", v15),
        ("v16", "Top-down SMC H1 order-block open, D1+H4 bias (old tiny-swing structure)", v16),
        ("v19", "H4 flag, breakout entry, measured-move target", lambda: v19("H4", "flag", "MM")),
        ("v19", "D1 head-and-shoulders, breakout entry, 2R (lead)", lambda: v19("D1", "hs", "2R")),
        ("v20", "Toni (first build), every row pooled", lambda: v20("toni")),
        ("v20", "Lingard H4 pattern B, 5R (near miss)", lambda: v20("lingard")),
        ("v21", "Order block rebuild, Ore's block, H1, no bias, edge entry (only consistent row)", v21),
        ("v22", "Toni H1 multiple BOS, D1 bias, liquidity target", v22),
        ("v23", "IRL/ERL H4 + D1 trend, order-block entry (became the live IRL/ERL)", v23),
        ("v24", "Ore's reversal, M15 breaker, D1 trend, 5R", v24),
        ("v26", "Ore's model (live rules, backtest)", v26),
        ("v37", "Smart Risk order block, A+ grade", v37),
        ("v49", "IRL/ERL H1 FVG pullback, bias B, M15 market entry (best new row)", v49),
        ("v54", "Weekly CRT, 50% target (primary)", v54),
        ("v57", "PR7's CRT, A-mss, H4+D1 trend, all filters (primary)", _v57),
        ("v58", "Turtle soup D1, 2R (primary)", v58),
        ("v59", "Turtle soup H4, stop 0.5 ATR, 2R (primary)", v59),
        ("v67", "Craig Percoco H1 -> M5", v67d),
        ("v69", "TTrades A+ checklist on H1 (frozen v67 rule)", var("v69_*.csv", "base")),
        ("v70", "Intraday momentum", v70("MOM")),
        ("v70", "Asia-range sweep", v70("ASIA-SWEEP")),
        ("v70", "London opening-range breakout", v70("LONDON-ORB")),
        ("v71", "H4 leg-origin sweep, M15 block middle (primary)", var("v71_[A-Z]*.csv", "base")),
        ("v72", "Return to the leg's origin block (primary)", var("v72_[A-Z]*.csv", "base")),
        ("v72c", "Leg-origin with FVG entry", var("v72c_[A-Z]*.csv", "fvg near edge (v72c)")),
        ("v73", "Every leg, discount pullback, H1 (primary)", v73),
        ("v74", "Inducement -> H1 zone, zone entry, leg target", v74("v74_[A-Z]*.csv")),
        ("v74b", "Inducement -> H1 order-block zones only", v74("v74b_[A-Z]*.csv", v="OB zones only")),
        ("v75", "Ore's reversal model H4/H1/M15, range target (primary)", v75("v75_[A-Z]*.csv", False)),
        ("v75", "Same, against the D1 trend (the lead; live as watch only)", v75("v75_[A-Z]*.csv", True)),
        ("v75c", "D1/H4/H1 reversal against D1 trend, 28-day hold", v75("v75c_[A-Z]*.csv", True, "C")),
        ("v76", "Draw on liquidity model (primary)", _v76),
        ("v78", "Techriz key level -> session sweep -> CISD (primary)", _v78),
    ]


NOT_REPEATED = [
    ("v1-v3, v7, v11-v13, v12b", "Old CRT rule sets and CRT order rules", "replaced by the live CRT (Part A)"),
    ("v2 search, v3 edge hunt, v5 trend", "Combination searches / long-history trend signals", "no single rule; v5 used other data"),
    ("v8, v17, v18, v27, v28, v30-v32, v36, v38-v40, v42-v48, v51-v53, v55, v56, v60, v63, v65, v66, v68, v77",
     "Filters, entry/zone/exit changes and checks applied to existing strategies", "not a strategy on its own"),
    ("v25, v41, v47, v61, v62, v64", "Earlier versions/replays of the live strategies", "covered by Part A"),
    ("v29, v33-v35, v46, v50", "Prop sizing, pair choice, labelling, grid with no headline row", "not a trading rule"),
]


def _avg(g):
    return f"{len(g)} · {g['R'].mean():+.2f}" if len(g) else "—"


def part_b() -> list[str]:
    L = ["", "## Part B: every idea tested (v1 - v78), headline rule cut to 2024+", "",
         "From the saved trade files in `backtest/out/`, cut by decision/order time. Same trades and R as each spec's "
         "report (after spread); only the dates are cut. Cells: trades · avg R. Sets: main = GBP/USD + gold, fresh = "
         "EUR/USD + silver, other 5 = the other live pairs, new 15 = pairs added in v69+ tests (only where a spec used "
         "them).", "",
         "| Spec | Headline rule | All years | Before 2024 | **2024+** | 2024+ win % | 2024+ total R | "
         "2024+ by set (main / fresh / other 5 / new 15) |", "|---|---|---|---|---|---|---|---|"]
    rows = []
    for spec, rule, f in registry():
        try:
            d = f()
        except Exception as e:  # a file that no longer loads is reported, not hidden
            L.append(f"| {spec} | {rule} | could not load ({type(e).__name__}) | | | | | |")
            continue
        new, old = d[d["t"] >= CUT], d[d["t"] < CUT]
        sets = []
        for _, ps in SETS:
            g = new[~new["pair"].isin(MAIN | FRESH | OTHER5)] if ps is None else new[new["pair"].isin(ps)]
            sets.append(_avg(g) if len(g) else "—")
        win = f"{(new['R'] > 0).mean() * 100:.0f}%" if len(new) else ""
        L.append(f"| {spec} | {rule} | {_avg(d)} | {_avg(old)} | **{_avg(new)}** | {win} | "
                 f"{new['R'].sum():+.1f} | {' / '.join(sets)} |")
        rows.append((spec, rule, len(new), new["R"].mean() if len(new) else np.nan,
                     all((new[new['pair'].isin(ps)] if ps else new[~new['pair'].isin(MAIN | FRESH | OTHER5)])['R'].mean() > 0
                         for _, ps in SETS
                         if len(new[new['pair'].isin(ps)] if ps else new[~new['pair'].isin(MAIN | FRESH | OTHER5)])),
                     new["R"].mean() / new["R"].std() * np.sqrt(len(new)) if len(new) > 2 else np.nan))
    pos = [r for r in rows if r[3] > 0]
    allset = [r for r in pos if r[4] and r[2] >= 30]
    L += ["", f"**{len(pos)} of {len(rows)} headline rules are positive from 2024; "
          f"{len(allset)} are positive on every set they used with 30+ trades:** "
          + (", ".join(f"{r[0]} {r[1].split(' (')[0]} ({r[2]} trades, {r[3]:+.2f}R, t {r[5]:+.1f})" for r in allset)
             or "none") + ". (t = average / its standard error; the v71-v78 rule asks t >= 2.5.)",
          "", "### Not repeated here", "", "| Specs | What they were | Why |", "|---|---|---|"]
    L += [f"| {a} | {b} | {c} |" for a, b, c in NOT_REPEATED]
    return L


if __name__ == "__main__":
    lines = part_a() + part_b()
    REPORT.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
