"""Spec v39 (docs/spec-v39-body-entry-all-strategies.md): Ore's order block with the entry at the first candle's
body (his H4 drawing) inside every strategy, against the live wick-edge entry (spec v38's "ore" files).

    python -m backtest.body_v39 PAIR   -> backtest/out/ob39_body_PAIR_{v22,v23,v26}.csv
    python -m backtest.body_v39        -> summary + verdict per strategy
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

if __name__ == "__main__" and len(sys.argv) > 1:
    os.environ["OB_STYLE"] = "body"                # before any engine import

import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest import sr_blocks_v38 as V38  # noqa: E402

OUT = ROOT / "backtest" / "out"


def run(pair: str) -> None:
    from backtest import irl_erl_v23, ore_v26, smc_v22
    from engine import smc_structure
    assert smc_structure.OB_STYLE == "body", smc_structure.OB_STYLE
    smc_v22.run_pair(pair).to_csv(OUT / f"ob39_body_{pair}_v22.csv", index=False)
    irl_erl_v23.run_pair(pair).to_csv(OUT / f"ob39_body_{pair}_v23.csv", index=False)
    pd.DataFrame(ore_v26.run_pair(pair)).to_csv(OUT / f"ob39_body_{pair}_v26.csv", index=False)
    print("body", pair, "done", flush=True)


def summary() -> int:
    d = pd.concat([V38.live_rows("ore", crt=False), V38.live_rows("body", prefix="ob39", crt=False)],
                  ignore_index=True)
    t = d.groupby(["strategy", "style", "set"])["R"].agg(trades="count", avg="mean", total="sum").round(3)
    print(t.unstack("set").to_string())
    print()
    for strat, g in d.groupby("strategy"):
        a = g.groupby(["style", "set"])["R"].agg(["mean", "sum"])
        b, x = a.loc["ore"], a.loc["body"]
        ok = (x.loc["main", "mean"] > b.loc["main", "mean"] and x.loc["fresh", "mean"] > b.loc["fresh", "mean"]
              and x.loc["main", "sum"] >= b.loc["main", "sum"])
        print(f"{strat}: {'switch to body' if ok else 'keep wick edge'}")
    t.to_csv(OUT / "ob39_summary.csv")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        run(sys.argv[1])
    else:
        raise SystemExit(summary())
