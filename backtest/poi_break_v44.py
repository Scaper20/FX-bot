"""Spec v44 (docs/spec-v44-poi-break.md): Ore's model when price closes through the H4 POI.

    python -m backtest.poi_break_v44 MODE PAIR   (MODE = live | m15 | h4 | m15c | h4c) -> backtest/out/pb44_MODE_PAIR.csv
    python -m backtest.poi_break_v44             -> summary + verdict
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

MODES = {"live": ("off", ""), "m15": ("m15", ""), "h4": ("h4", ""), "m15c": ("m15", "m15"), "h4c": ("h4", "h4")}
if __name__ == "__main__" and len(sys.argv) > 2:
    os.environ["ORE_POI_BREAK"], os.environ["ORE_POI_CANCEL"] = MODES[sys.argv[1]]   # before any engine import

import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.patterns import MAIN, MARKETS  # noqa: E402

OUT = ROOT / "backtest" / "out"


def run(mode: str, pair: str) -> None:
    from backtest import ore_v26
    from engine import smc_models
    assert smc_models.POI_BREAK == ("" if MODES[mode][0] == "off" else MODES[mode][0]) and ore_v26.CANCEL == MODES[mode][1]
    pd.DataFrame(ore_v26.run_pair(pair)).to_csv(OUT / f"pb44_{mode}_{pair}.csv", index=False)
    print(mode, pair, "done", flush=True)


def summary() -> int:
    rows, keys = [], {}
    for m in MODES:
        d = pd.concat([pd.read_csv(OUT / f"pb44_{m}_{p}.csv") for p in MARKETS], ignore_index=True)
        d["set"] = d["pair"].isin(list(MAIN)).map({True: "main", False: "fresh"})
        f = d[d["filled"].astype(bool)]
        keys[m] = set(zip(f["pair"], f["t_dec"], f["R"].round(4)))
        for s in ("main", "fresh"):
            g, a = f[f["set"] == s], d[d["set"] == s]
            rows.append({"rule": m, "set": s, "setups": len(a), "trades": len(g), "avg_R": round(g["R"].mean(), 3),
                         "total_R": round(g["R"].sum(), 1), "win": round((g["R"] > 0).mean(), 3)})
    t = pd.DataFrame(rows)
    print(t.to_string(index=False))
    t.to_csv(OUT / "pb44_summary.csv", index=False)
    base = t[t["rule"] == "live"].set_index("set")
    print()
    for m in [k for k in MODES if k != "live"]:
        x = t[t["rule"] == m].set_index("set")
        same = keys[m] == keys["live"]
        ok = (x.loc["main", "avg_R"] > base.loc["main", "avg_R"] and x.loc["fresh", "avg_R"] > base.loc["fresh", "avg_R"]
              and x.loc["main", "total_R"] >= base.loc["main", "total_R"])
        print(f"{m}: {'identical to live' if same else ('passes the backtest rule' if ok else 'fails')}"
              f" ({len(keys['live'] - keys[m])} live trades removed, {len(keys[m] - keys['live'])} added)")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 2:
        run(sys.argv[1], sys.argv[2])
    else:
        raise SystemExit(summary())
