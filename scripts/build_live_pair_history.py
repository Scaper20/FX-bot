"""Card history for the smart-money strategies on the live pairs added 28 Nov 2026 (EUR/USD, USD/CHF, GBP/AUD,
AUD/JPY), from live-scanner replays (backtest.replay_live, all strategies, Jun 2022 to Nov 2026).

    python scripts/build_live_pair_history.py REPLAY.csv [...]   -> engine/data/smc_v22_stats.json (new pairs only)

GBP/USD and gold keep their original backtest stats; only pairs missing from the file are written. Toni's two
variants (MSS / multiple BOS) get the same combined Toni numbers, since the replay does not record the variant.
"""
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.smc_v22 import STATS  # noqa: E402

KEYS = {"smc_ob": ["smc_ob"], "irl_erl": ["irl_erl"], "ore_poi": ["ore_poi"], "lingard": ["lingard"],
        "toni": ["toni_mss", "toni_dbos"]}
KEEP = {"GBPUSD", "XAUUSD"}


def main() -> int:
    d = pd.concat([pd.read_csv(f) for f in sys.argv[1:]], ignore_index=True)
    d = d[(d["status"] == "filled") & d["R"].notna()]
    st = json.loads(STATS.read_text())
    for strat, keys in KEYS.items():
        for pair, g in d[d["strategy"] == strat].groupby("pair"):
            if pair in KEEP:
                continue
            row = {"n": int(len(g)), "avg_R": round(float(g["R"].mean()), 3),
                   "win_rate": round(float((g["R"] > 0).mean()), 3),
                   "first": pd.Timestamp(g["first_seen"].min()).isoformat(),
                   "last": pd.Timestamp(g["first_seen"].max()).isoformat(),
                   "enough": bool(len(g) >= 30), "score": round(float(g["R"].mean()), 3),
                   "source": "live-scanner replay, Jun 2022 to Nov 2026"}
            for k in keys:
                st.setdefault(k, {})[pair] = row
            print(f"{strat:8s} {pair}: {row['n']} trades, avg {row['avg_R']:+.3f}R, win {row['win_rate']:.0%}")
    STATS.write_text(json.dumps(st, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
