"""Card history for the strategies with a ranging filter (engine v2.7, spec v46): order block (skip H4 ranging, Ore's
rule), Lingard (skip D1 ranging, Ore's rule), Ore's model (skip D1 ranging, fitted rule).

    python scripts/build_range_filter_stats.py   -> engine/data/smc_v22_stats.json (smc_ob, lingard, ore_poi)

GBP/USD and gold: the Nov 2021 - Nov 2026 backtests (Ore's block); other live pairs: the live-scanner replay,
1 Jan 2025 - 18 Nov 2026. Trades taken while the filter says ranging are left out (flags: backtest/out/rt46_*.csv).
"""
import json
import sys
from pathlib import Path



ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.range_test_v46 import tagged  # noqa: E402
from backtest.smc_v22 import STATS  # noqa: E402

FILTERS = {"smc_ob": ("Order block", "H4_ore_30"), "lingard": ("Lingard", "D1_ore_20"),
           "ore_poi": ("Ore's model", "D1_fit_20")}


def main() -> int:
    t = tagged()
    st = json.loads(STATS.read_text())
    for key, (name, col) in FILTERS.items():
        g = t[(t["strategy"] == name) & ~t[col].fillna(False).astype(bool)]
        for pair in sorted(t["pair"].unique()):
            src = "1 main" if pair in ("GBPUSD", "XAUUSD") else "3 live replay"
            x = g[(g["pair"] == pair) & (g["set"] == src)]
            if src == "3 live replay" and pair not in ("EURUSD", "USDCHF", "GBPAUD", "AUDJPY", "EURCAD", "EURNZD"):
                continue
            if x.empty:
                st.get(key, {}).pop(pair, None)
                continue
            st.setdefault(key, {})[pair] = {
                "n": int(len(x)), "avg_R": round(float(x["R"].mean()), 3), "win_rate": round(float((x["R"] > 0).mean()), 3),
                "first": x["when"].min().isoformat(), "last": x["when"].max().isoformat(), "enough": bool(len(x) >= 30),
                "score": round(float(x["R"].mean()), 3),
                "source": ("backtest Nov 2021 - Nov 2026" if src == "1 main" else "live-scanner replay 2025 - Nov 2026")
                + ", ranging-market trades left out (engine v2.7)"}
            print(f"{key:8s} {pair}: {len(x)} trades, avg {x['R'].mean():+.3f}R")
    STATS.write_text(json.dumps(st, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
