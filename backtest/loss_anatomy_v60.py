"""Spec v60 Phase 2: where the smart-money strategies' losses come from (backtest, live rules, 9 markets), plus the
CRT spread-cap finding tried on them (post-hoc, judged by the v60 rule).

    python -m backtest.loss_anatomy_v60      -> backtest/reports/loss_anatomy_v60.md
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.deep_v60 import NAMES, judge, live_mask, stats  # noqa: E402
from backtest.irl_fvg_v49 import SETS  # noqa: E402

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "loss_anatomy_v60.md"


def main():
    d = pd.concat([pd.read_csv(OUT / f"v60_{p}.csv") for ps in SETS.values() for p in ps], ignore_index=True)
    d["tag"] = d["tag"].fillna("")
    d = d[(d["struct"] == "live") & (d["tag"] == "") & d["R"].notna()]
    d["set"] = d["pair"].map({p: s for s, ps in SETS.items() for p in ps})
    t = pd.to_datetime(d["t_dec"], unit="ns", utc=True)
    d["year"], d["hour"], d["dow"] = t.dt.year, t.dt.hour, t.dt.dayofweek
    d["risk_atr"] = d["risk"] / d["atr"]
    f = lambda x: f"{x['n']} · {x['avg']:+.2f}" if x["n"] else "—"
    L = ["# Spec v60 Phase 2: loss anatomy, smart-money strategies", "",
         "Backtest, live rules, 9 markets, Nov 2021 - Nov 2026, after spread. Cells: trades · avg R.", ""]
    rows_cap = []
    for key in NAMES:
        g = d[d["strategy"] == key]
        g = g[live_mask(g, key)]
        lost = g[g["R"] < 0]
        L += [f"## {NAMES[key]} ({len(g)} trades, {g['R'].mean():+.2f}R, {len(lost)} losers)", ""]
        mf = lost["mfe"]
        L += [f"Losers: went +1R or more our way first {(mf >= 1).mean() * 100:.0f}%, +0.5-1R {((mf >= .5) & (mf < 1)).mean() * 100:.0f}%, "
              f"under +0.5R {(mf < .5).mean() * 100:.0f}% (median +{mf.median():.2f}R).", ""]
        for col, bins, lab in (("spread_share", [0, .1, .2, .3, 10], "Spread / risk"),
                               ("risk_atr", [0, .5, 1, 1.5, 2.5, 99], "Stop / ATR of the entry timeframe"),
                               ("hour", [-1, 6, 11, 16, 20, 23], "Decision hour (UTC)")):
            L += [f"| {lab} | " + " | ".join(str(b) for b in pd.cut(g[col], bins).cat.categories) + " |",
                  "|---|" + "---|" * (len(bins) - 1)]
            L.append("| trades · avg R | " + " | ".join(f(stats(x)) for _, x in g.groupby(pd.cut(g[col], bins), observed=False)) + " |")
            L.append("")
        L += ["| Day | Mon | Tue | Wed | Thu | Fri |", "|---|---|---|---|---|---|",
              "| trades · avg R | " + " | ".join(f(stats(g[g["dow"] == k])) for k in range(5)) + " |", ""]
        j = judge(g, g[g["spread_share"] <= 0.30], filt=True)
        rows_cap.append((NAMES[key], j))
    L += ["## The CRT spread cap (skip trades where the spread is > 30% of the risk) on these strategies (post-hoc)", "",
          "| Strategy | Main | Fresh | Other | Before 2024 | From 2024 | All | Pass |", "|---|---|---|---|---|---|---|---|"]
    for name, j in rows_cap:
        S = j["sets"]
        L.append(f"| {name} | " + " | ".join(f"{S[k][0]['avg']:+.2f} → {S[k][1]['avg']:+.2f} ({S[k][1]['n']})" for k in SETS)
                 + " | " + " | ".join(f"{j['halves'][h][0]['avg']:+.2f} → {j['halves'][h][1]['avg']:+.2f}" for h in j["halves"])
                 + f" | {j['A']['avg']:+.2f} → {j['B']['avg']:+.2f} ({j['A']['n']} → {j['B']['n']}) | "
                 + ("**YES**" if j["pass"] else "no") + " |")
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
