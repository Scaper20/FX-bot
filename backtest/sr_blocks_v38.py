"""Spec v38 (docs/spec-v38-sr-blocks-in-strategies.md): every strategy run with Ore's order block (live), the Smart
Risk block, and the Smart Risk block with Q1/Q2.

    python -m backtest.sr_blocks_v38 STYLE PAIR   (STYLE = ore | sr | srq) -> backtest/out/ob38_STYLE_PAIR_*.csv
    python -m backtest.sr_blocks_v38              -> summary + verdict per strategy
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

if __name__ == "__main__" and len(sys.argv) > 2:
    os.environ["OB_STYLE"] = sys.argv[1]           # before any engine import

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.patterns import MAIN, MARKETS  # noqa: E402

OUT = ROOT / "backtest" / "out"
STYLES = ("ore", "sr", "srq")


def run(style: str, pair: str) -> None:
    from backtest import irl_erl_v23, ore_v26, run as crt, smc_v22
    from engine import smc_structure
    assert smc_structure.OB_STYLE == style, smc_structure.OB_STYLE
    smc_v22.run_pair(pair).to_csv(OUT / f"ob38_{style}_{pair}_v22.csv", index=False)
    irl_erl_v23.run_pair(pair).to_csv(OUT / f"ob38_{style}_{pair}_v23.csv", index=False)
    pd.DataFrame(ore_v26.run_pair(pair)).to_csv(OUT / f"ob38_{style}_{pair}_v26.csv", index=False)
    parts = []
    for period in ("design", "check", "final"):
        df, _ = crt.run_pair(pair, period, verbose=False)
        parts.append(df.assign(period=period))
    c = pd.concat(parts, ignore_index=True)
    c = c[c["entry_type"].isin(["E4", "E5"]) & c["stop_type"].isin(["S1p", "S1a", "S2"])]
    c.to_csv(OUT / f"ob38_{style}_{pair}_crt.csv", index=False)
    print(style, pair, "done", flush=True)


def _load(style, kind, prefix="ob38"):
    fs = [OUT / f"{prefix}_{style}_{p}_{kind}.csv" for p in MARKETS]
    d = pd.concat([pd.read_csv(f, low_memory=False) for f in fs if f.exists() and f.stat().st_size > 1],
                  ignore_index=True)
    d["set"] = np.where(d["pair"].isin(list(MAIN)), "main", "fresh")
    return d


def live_rows(style, prefix="ob38", crt=True):
    """The live row of each strategy, for one style: DataFrame(strategy, set, R)."""
    out = []
    v22 = _load(style, "v22", prefix)
    s = v22[(v22["model"] == "smc_ob") & (v22["tf"] == "H1") & (v22["target"] == "3R") & v22["d1h4"]]
    out.append(s.assign(strategy="Order block"))
    s = v22[(v22["model"] == "toni") & (v22["tf"] == "H1") & (v22["target"] == "liq") & v22["d1"]]
    out.append(s.assign(strategy="Toni"))
    s = v22[(v22["model"] == "lingard") & (v22["tf"] == "H4") & (v22["target"] == "5R") & v22["d1"] & v22["session"]]
    out.append(s.assign(strategy="Lingard"))
    v23 = _load(style, "v23", prefix)
    out.append(v23[(v23["entry"] == "OB") & v23["ie_h4_d1trend"]].assign(strategy="IRL/ERL"))
    v26 = _load(style, "v26", prefix)
    out.append(v26[v26["filled"].astype(bool)].assign(strategy="Ore's model"))
    if not crt:
        return pd.concat([x[["strategy", "set", "R"]] for x in out], ignore_index=True).assign(style=style)
    crt = _load(style, "crt")
    crt = crt[crt["R"].notna()]
    rec = (crt["session"].isin(["london", "newyork", "overlap"]) & ~crt["friday_late"].astype(bool)
           & ((crt["trend_struct"] == "with") | crt["htf_fvg"].astype(bool) | crt["htf_ob"].astype(bool)))
    out.append(crt[rec].assign(strategy="CRT (order-block entries)"))
    d = pd.concat([x[["strategy", "set", "R"]] for x in out], ignore_index=True)
    return d.assign(style=style)


def summary() -> int:
    d = pd.concat([live_rows(s) for s in STYLES], ignore_index=True)
    t = d.groupby(["strategy", "style", "set"])["R"].agg(trades="count", avg="mean", total="sum").round(3)
    print(t.unstack("set").to_string())
    print()
    for strat, g in d.groupby("strategy"):
        a = g.groupby(["style", "set"])["R"].agg(["mean", "sum"])
        base = a.loc["ore"]
        ok = []
        for st in ("sr", "srq"):
            if st not in a.index.get_level_values(0):
                continue
            x = a.loc[st]
            if (x.loc["main", "mean"] > base.loc["main", "mean"] and x.loc["fresh", "mean"] > base.loc["fresh", "mean"]
                    and x.loc["main", "sum"] >= base.loc["main", "sum"]):
                ok.append((x.loc["main", "mean"], st))
        print(f"{strat}: {'switch to ' + max(ok)[1] if ok else 'keep Ore'}")
    t.to_csv(OUT / "ob38_summary.csv")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 2:
        run(sys.argv[1], sys.argv[2])
    else:
        raise SystemExit(summary())
