"""Spec v40 (docs/spec-v40-breaker-body-close.md): Ore's model with the M15 breaker valid only after a candle body
closes through the whole block, against the live rule (spec v38's "ore" v26 files).

    python -m backtest.bb_close_v40 MODE PAIR   (MODE = mss | decision) -> backtest/out/bb40_MODE_PAIR.csv
    python -m backtest.bb_close_v40             -> summary + verdict
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

if __name__ == "__main__" and len(sys.argv) > 2:
    os.environ["ORE_BB_CLOSE"] = sys.argv[1]       # before any engine import

import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.patterns import MAIN, MARKETS  # noqa: E402

OUT = ROOT / "backtest" / "out"


def run(mode: str, pair: str) -> None:
    from backtest import ore_v26
    from engine import smc_models
    assert smc_models.BB_CLOSE == mode, smc_models.BB_CLOSE
    pd.DataFrame(ore_v26.run_pair(pair)).to_csv(OUT / f"bb40_{mode}_{pair}.csv", index=False)
    print(mode, pair, "done", flush=True)


def load(prefix: str) -> pd.DataFrame:
    d = pd.concat([pd.read_csv(OUT / prefix.format(p=p)) for p in MARKETS], ignore_index=True)
    d["set"] = d["pair"].isin(list(MAIN)).map({True: "main", False: "fresh"})
    return d[d["filled"].astype(bool)]


def summary() -> int:
    runs = {"live (wick)": load("ob38_ore_{p}_v26.csv"), "mss": load("bb40_mss_{p}.csv"),   # "live (wick)" = before v2.5
            "decision": load("bb40_decision_{p}.csv")}
    rows = []
    for name, d in runs.items():
        for s in ("main", "fresh"):
            g = d[d["set"] == s]
            b = g[g["variant"] == "BB"]
            rows.append({"rule": name, "set": s, "trades": len(g), "avg_R": round(g["R"].mean(), 3),
                         "total_R": round(g["R"].sum(), 1), "BB trades": len(b),
                         "BB avg_R": round(b["R"].mean(), 3) if len(b) else None})
    t = pd.DataFrame(rows)
    print(t.to_string(index=False))
    t.to_csv(OUT / "bb40_summary.csv", index=False)
    base = t[t["rule"] == "live (wick)"].set_index("set")
    ok = []
    for m in ("mss", "decision"):
        x = t[t["rule"] == m].set_index("set")
        if (x.loc["main", "avg_R"] > base.loc["main", "avg_R"] and x.loc["fresh", "avg_R"] > base.loc["fresh", "avg_R"]
                and x.loc["main", "total_R"] >= base.loc["main", "total_R"]):
            ok.append((x.loc["main", "avg_R"], m))
    print(f"\nVerdict: {'switch to ' + max(ok)[1] if ok else 'keep the live breaker rule'}")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 2:
        run(sys.argv[1], sys.argv[2])
    else:
        raise SystemExit(summary())
