"""Spec v64 (docs/spec-v64-prop-rerun-v213.md): prop simulations on the engine v2.13 live-scanner replay (spec v61).

    python -m backtest.prop_v64      -> backtest/out/v64_prop.csv, v64_chain.csv, report backtest/reports/prop_v64.md
"""
from __future__ import annotations

import sys
from multiprocessing import Pool
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest import prop_v47 as P  # noqa: E402
from backtest.perf_v61 import load_replay  # noqa: E402
from backtest.prop_chain import ONE_STEP, TWO_STEP, chain  # noqa: E402
from backtest.prop_sim import Plan, load  # noqa: E402
from backtest.risk_v35 import PAIRS  # noqa: E402

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "prop_v64.md"
CUR = "Current plan (Ore's model + IRL/ERL)"
SETS = {CUR: ("ore_poi", "irl_erl"), "CRT": ("crt",), "Ore's model": ("ore_poi",), "IRL/ERL": ("irl_erl",),
        "Lingard": ("lingard",), "Current plan + Lingard": ("ore_poi", "irl_erl", "lingard"),
        "Current plan + CRT": ("ore_poi", "irl_erl", "crt"), "All four active": ("ore_poi", "irl_erl", "lingard", "crt")}
PRESETS = {"1s_fast": ("1-Step", 0.015, "base"), "1s_protect": ("1-Step", 0.015, "halve+taper"),
           "1s_safe": ("1-Step", 0.01, "halve+taper"), "2s_one": ("2-Step", 0.015, "open1")}


def main() -> int:
    src = OUT / "v64_trades_replay.csv"
    load_replay().to_csv(src, index=False)
    t = load([src], str(P.SCR / "year"))
    t = t[t["pair"].isin(PAIRS)].reset_index(drop=True)
    print(f"{len(t)} filled trades, {t['fill'].min().date()} -> {t['fill'].max().date()}")
    print(t.groupby("strategy")["R"].agg(["count", "mean", "sum"]).round(3).to_string())
    P.SETS = SETS
    jobs = [(s, a, r, v) for s in SETS for a in P.ACCOUNTS for r in (0.01, 0.015) for v in P.VARIANTS]
    with Pool(4, initializer=P._T.update, initargs=({"t": t},)) as pool:
        d = pd.DataFrame(pool.map(P._one, jobs))
    d.to_csv(OUT / "v64_prop.csv", index=False)

    # the pre-registered rule: better pass rate in both halves and better value, on >= 3 of the 4 presets
    key = lambda s, a, r, v: d[(d.set == s) & (d.account == a) & (d.risk == r) & (d.variant == v)].iloc[0]
    wins = {}
    for s in SETS:
        if s == CUR:
            continue
        n = 0
        for a, r, v in PRESETS.values():
            x, c = key(s, a, r, v), key(CUR, a, r, v)
            n += bool(x.pass_h1 > c.pass_h1 and x.pass_h2 > c.pass_h2 and x.value_per_account > c.value_per_account)
        wins[s] = n
    passed = [s for s, n in wins.items() if n >= 3]

    rows = []
    for s in [CUR] + passed:
        for kname, kind in {"1-Step": ONE_STEP, "2-Step": TWO_STEP}.items():
            for risk in (0.01, 0.015):
                for yr in (2025, 2026):
                    s0, e0 = pd.Timestamp(f"{yr}-01-01", tz="UTC"), pd.Timestamp(f"{yr + 1}-01-01", tz="UTC")
                    c = pd.DataFrame(chain(t, Plan(risk, SETS[s]), s0, min(e0, t["fill"].max()), kind))
                    paid = c.loc[c.result == "pass", "funded_paid"].sum() if len(c) else 0.0
                    rows.append({"set": s, "account": kname, "risk": risk, "year": yr, "accounts": len(c),
                                 "fees": kind["fee"] * len(c), "funded": int((c.result == "pass").sum()),
                                 "lost": int((c.result == "fail").sum()), "paid": round(float(paid), 0)})
    ch = pd.DataFrame(rows)
    ch.to_csv(OUT / "v64_chain.csv", index=False)

    tt = t.groupby("strategy")["R"].agg(["count", "mean"])
    L = ["# Spec v64: prop simulations with the current live rules (engine v2.13)", "",
         f"Trades: live-scanner replay (spec v61), 8 live pairs, {t['fill'].min():%d %b %Y} - {t['fill'].max():%d %b %Y}, "
         f"{len(t)} filled trades. Monday starts, 365-day limit per account. Value = pass rate x funded average payout - fee.",
         "", "Average R per trade: " + ", ".join(f"{k} {v['mean']:+.2f} ({int(v['count'])})" for k, v in tt.iterrows()), "",
         "## Prop-page presets", "",
         "| Set | Preset | Pass | Median days | Pass before / from 2024 | Funded avg paid | Value per account |",
         "|---|---|---|---|---|---|---|"]
    for s in SETS:
        for pk, (a, r, v) in PRESETS.items():
            x = key(s, a, r, v)
            L.append(f"| {'**' + s + '**' if s == CUR else s} | {pk} | {x['pass'] * 100:.1f}% | {x.median_days:.0f} | "
                     f"{x.pass_h1 * 100:.0f}% / {x.pass_h2 * 100:.0f}% | ${x.funded_avg_paid:.0f} | "
                     f"{x.value_per_account:+.0f} |")
    L += ["", "## Rule: beats the current plan on >= 3 of 4 presets (pass both halves + value)", ""]
    L += [f"- {s}: {n} of 4" for s, n in wins.items()]
    L += ["", f"Passes: {', '.join(passed) if passed else 'none'}.", "", "## Back-to-back accounts", "",
          "| Set | Account | Risk | Year | Accounts | Fees | Funded | Lost | Funded paid |", "|---|---|---|---|---|---|---|---|---|"]
    for r in ch.itertuples():
        L.append(f"| {r.set} | {r.account} | {r.risk * 100:.1f}% | {r.year} | {r.accounts} | ${r.fees:.0f} | {r.funded} | "
                 f"{r.lost} | ${r.paid:,.0f} |")
    L += ["", "Best-case figures: every strategy was chosen on this same history. The live record is the real test."]
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(main())
