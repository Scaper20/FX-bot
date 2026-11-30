"""Spec v60 Phase 3, CRT definitions: does a stricter CRT shape pick better setups? CRT backtest options (all of them,
not only the live pick), Ore's rules (London/NY, not Friday late, with the D1 trend or backed by an HTF zone), M1
management, spread <= 30% of the risk. Each setup counts once (average of its options). v60 judging rule.

    python -m backtest.crt_features_v60      -> backtest/reports/crt_features_v60.md
"""
import glob
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

REPORT = ROOT / "backtest" / "reports" / "crt_features_v60.md"
SETS = {"main": ("GBPUSD", "XAUUSD"), "fresh": ("EURUSD",), "other": ("USDCHF", "GBPAUD", "AUDJPY", "EURNZD", "EURCAD")}


def load():
    fs = [f for f in sorted(glob.glob(str(ROOT / "backtest/out/trades_*.csv"))) if "prop" not in f and "x2" not in f]
    d = pd.concat([pd.read_csv(f) for f in fs], ignore_index=True)
    d = d[d.R.notna() & d.mgmt.str.startswith("M1")]
    ok = (d.session.isin(["london", "newyork", "overlap"]) & ~d.friday_late.astype(bool)
          & ((d.trend_struct == "with") | d.htf_fvg.astype(bool) | d.htf_ob.astype(bool)))
    d = d[ok & (1 / d.risk_spreads <= 0.30)]
    key = ["pair", "range_tf", "range_open", "k", "direction"]
    feats = ["close_pos", "range_small", "sweep_depth_atr", "sweep_ratio", "trend_struct", "killzone", "mtf_mss",
             "has_fvg", "has_ob", "htf_fvg", "htf_ob", "htf_mss", "msnr", "decision_time"]
    s = d.groupby(key).agg(R=("R", "mean"), **{f: (f, "first") for f in feats}).reset_index()
    s["year"] = pd.to_datetime(s.decision_time, utc=True, format="mixed").dt.year
    s["set"] = s.pair.map({p: k for k, ps in SETS.items() for p in ps})
    return s


def st(g):
    return {"n": len(g), "avg": g.R.mean() if len(g) else np.nan, "tot": g.R.sum()}


def main():
    s = load()
    q = lambda c, p: s[c].quantile(p)
    changes = {
        "1-candle ranges only (k = 1)": s.k == 1,
        "skip the deepest third of sweeps": s.sweep_depth_atr <= q("sweep_depth_atr", 2 / 3),
        "skip the shallowest third of sweeps": s.sweep_depth_atr >= q("sweep_depth_atr", 1 / 3),
        "C2 closes deep back inside (top two thirds of close position)": s.close_pos >= q("close_pos", 1 / 3),
        "C2 closes shallow (bottom two thirds of close position)": s.close_pos <= q("close_pos", 2 / 3),
        "skip small ranges": ~s.range_small.astype(bool),
        "sweep ratio: skip the top third": s.sweep_ratio <= q("sweep_ratio", 2 / 3),
        "sweep ratio: skip the bottom third": s.sweep_ratio >= q("sweep_ratio", 1 / 3),
        "killzone only": s.killzone.notna(),
        "with the D1 trend only (not backed-only)": s.trend_struct == "with",
        "HTF zone backing (FVG or OB) only": s.htf_fvg.astype(bool) | s.htf_ob.astype(bool),
        "M15 MSS too (mtf_mss)": s.mtf_mss.astype(bool),
        "an LTF FVG in the move (has_fvg)": s.has_fvg.astype(bool),
        "an LTF order block in the move (has_ob)": s.has_ob.astype(bool),
        "HTF MSS": s.htf_mss.astype(bool),
        "MSnR level at the sweep": s.msnr.astype(bool),
    }
    f = lambda x: f"{x['n']} · {x['avg']:+.2f}" if x["n"] else "0"
    L = ["# Spec v60: CRT shape and confluence filters", "",
         "CRT backtest options 2021-26 (GBP/USD, gold); 2021-24 (EUR/USD and the five other pairs). Ore's rules, M1 "
         "management, spread <= 30% of risk; each setup counted once. Cells: setups · avg R. v60 rule.", "",
         "| Filter | Main | Fresh | Other | Before 2024 | From 2024 | All | Pass |", "|---|---|---|---|---|---|---|---|"]
    base = s
    cells = [st(base[base.set == k]) for k in SETS] + [st(base[base.year < 2024]), st(base[base.year >= 2024]), st(base)]
    L.append("| **all setups** | " + " | ".join(f(x) for x in cells) + " | |")
    passes = []
    for name, m in changes.items():
        new = s[m]
        c = [st(new[new.set == k]) for k in SETS] + [st(new[new.year < 2024]), st(new[new.year >= 2024]), st(new)]
        ok = all(c[i]["n"] >= 20 and c[i]["avg"] >= cells[i]["avg"] for i in range(3))
        ok &= all(c[i]["avg"] >= cells[i]["avg"] for i in (3, 4))
        ok &= c[5]["avg"] - cells[5]["avg"] >= 0.05 and c[5]["n"] >= cells[5]["n"] / 2
        if ok:
            passes.append(name)
        L.append(f"| {name} | " + " | ".join(f(x) for x in c) + f" | {'**YES**' if ok else 'no'} |")
    L += ["", "**Passes:** " + (", ".join(passes) if passes else "none")]
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
