"""Spec v41 part A (docs/spec-v41-retest-all.md): every strategy with the live settings (engine v2.5), Nov 2021 -
Nov 2026, on GBP/USD + gold (main) and EUR/USD + silver (fresh).

    python -m backtest.retest_v41 PAIR   -> backtest/out/rt41_PAIR_{v22,v23,v26,crt}.csv
    python -m backtest.retest_v41        -> summary table (backtest/out/rt41_summary.csv)
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.patterns import MAIN, MARKETS  # noqa: E402
from backtest.pattern_stats import ore_rules  # noqa: E402

OUT = ROOT / "backtest" / "out"


def run(pair: str) -> None:
    assert not os.environ.get("OB_STYLE") and os.environ.get("ORE_BB_CLOSE", "decision") == "decision"
    from backtest import irl_erl_v23, ore_v26, run as crt, smc_v22
    smc_v22.run_pair(pair).to_csv(OUT / f"rt41_{pair}_v22.csv", index=False)
    irl_erl_v23.run_pair(pair).to_csv(OUT / f"rt41_{pair}_v23.csv", index=False)
    pd.DataFrame(ore_v26.run_pair(pair)).to_csv(OUT / f"rt41_{pair}_v26.csv", index=False)
    parts = []
    for period in ("design", "check", "final"):
        df, _ = crt.run_pair(pair, period, verbose=False)
        parts.append(df.assign(period=period))
    c = pd.concat(parts, ignore_index=True)
    c = c[(c["status"] == "filled") & c["R"].notna()]
    c[ore_rules(c)].to_csv(OUT / f"rt41_{pair}_crt.csv", index=False)
    print(pair, "done", flush=True)


def _load(kind):
    d = pd.concat([pd.read_csv(OUT / f"rt41_{p}_{kind}.csv", low_memory=False) for p in MARKETS], ignore_index=True)
    d["set"] = np.where(d["pair"].isin(list(MAIN)), "main", "fresh")
    return d


def rows() -> pd.DataFrame:
    out = []
    v22 = _load("v22")
    v22["when"] = pd.to_datetime(v22["t_dec"], unit="ns", utc=True)
    for name, q in (("Order block", (v22["model"] == "smc_ob") & (v22["tf"] == "H1") & (v22["target"] == "3R") & v22["d1h4"]),
                    ("Toni", (v22["model"] == "toni") & (v22["tf"] == "H1") & (v22["target"] == "liq") & v22["d1"]),
                    ("Lingard", (v22["model"] == "lingard") & (v22["tf"] == "H4") & (v22["target"] == "5R") & v22["d1"]
                     & v22["session"])):
        out.append(v22[q].assign(strategy=name))
    v23 = _load("v23")
    v23["when"] = pd.to_datetime(v23["t_dec"], unit="ns", utc=True) if "t_dec" in v23 else pd.to_datetime(v23["time"], utc=True)
    out.append(v23[(v23["entry"] == "OB") & v23["ie_h4_d1trend"]].assign(strategy="IRL/ERL"))
    v26 = _load("v26")
    v26["when"] = pd.to_datetime(v26["t_dec"], unit="ns", utc=True)
    out.append(v26[v26["filled"].astype(bool)].assign(strategy="Ore's model"))
    crt = _load("crt")
    crt["when"] = pd.to_datetime(crt["decision_time"], utc=True)
    out.append(crt.assign(strategy="CRT (all options, your rules)"))
    out.append(crt[crt["entry_type"].isin(["E4", "E5"])].assign(strategy="CRT (order-block entries)"))
    return pd.concat([x[["strategy", "set", "pair", "when", "R"]] for x in out], ignore_index=True)


def summary() -> int:
    d = rows()
    d["year"] = d["when"].dt.year
    res = []
    for (st, s), g in d.groupby(["strategy", "set"], sort=False):
        g = g.sort_values("when")
        eq = g["R"].cumsum()
        yr = g.groupby("year")["R"].mean()
        res.append({"strategy": st, "set": s, "trades": len(g), "win": round(float((g["R"] > 0).mean()), 3),
                    "avg_R": round(float(g["R"].mean()), 3), "total_R": round(float(g["R"].sum()), 1),
                    "years_pos": f"{int((yr > 0).sum())}/{len(yr)}", "max_dd_R": round(float((eq.cummax() - eq).max()), 1),
                    **{str(y): round(float(v), 2) for y, v in yr.items()}})
    t = pd.DataFrame(res)
    print(t.to_string(index=False))
    t.to_csv(OUT / "rt41_summary.csv", index=False)
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        run(sys.argv[1])
    else:
        raise SystemExit(summary())
