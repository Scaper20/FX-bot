"""CRT order-block entries (E4/E5) with the live CRT block (engine v2.4: Smart Risk + FVG/sweep checks), design + check
periods, for engine/data/pattern_stats.json (backtest/pattern_stats.py swaps these rows in for the pair's E4/E5).

    python -m backtest.crt_ob_v24 PAIR   -> backtest/out/crt_srq_PAIR.csv
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main(pair: str) -> int:
    from backtest import run as crt
    from engine import smc_structure as SS
    assert SS.style_for("crt") == "srq", "run without OB_STYLE so CRT uses its live block"
    parts = []
    for period in ("design", "check"):
        df, _ = crt.run_pair(pair, period, verbose=False)
        parts.append(df.assign(period=period))
    c = pd.concat(parts, ignore_index=True)
    c = c[c["entry_type"].isin(["E4", "E5"])]
    c.to_csv(ROOT / "backtest" / "out" / f"crt_srq_{pair}.csv", index=False)
    print(pair, "crt done", len(c), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1]))
