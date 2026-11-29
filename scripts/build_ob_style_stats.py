"""Card history for the strategies whose order block changed in engine v2.4 (Ore, 29 Nov 2026): the order-block
strategy (Smart Risk + FVG/sweep checks) and Lingard (Smart Risk).

    python scripts/build_ob_style_stats.py [REPLAY.csv ...]   -> engine/data/smc_v22_stats.json (smc_ob, lingard)

GBP/USD and gold: spec v38's runs with the live block (backtest/out/ob38_{srq,sr}_PAIR_v22.csv, the live rows),
fresh = EUR/USD + silver pooled. Other live pairs: live-scanner replays run with the v2.4 engine (Jun 2022 to
Nov 2026), like scripts/build_live_pair_history.py.
"""
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.smc_v22 import STATS  # noqa: E402

OUT = ROOT / "backtest" / "out"
LIVE = {"smc_ob": ("srq", lambda v: (v["model"] == "smc_ob") & (v["tf"] == "H1") & (v["target"] == "3R") & v["d1h4"]),
        "lingard": ("sr", lambda v: (v["model"] == "lingard") & (v["tf"] == "H4") & (v["target"] == "5R") & v["d1"]
                    & v["session"])}


def row(g, t):
    return {"n": int(len(g)), "avg_R": round(float(g["R"].mean()), 3), "win_rate": round(float((g["R"] > 0).mean()), 3),
            "first": pd.Timestamp(g[t].min()).isoformat(), "last": pd.Timestamp(g[t].max()).isoformat(),
            "enough": bool(len(g) >= 30), "score": round(float(g["R"].mean()), 3)}


def main() -> int:
    st = json.loads(STATS.read_text())
    for key, (style, q) in LIVE.items():
        v = pd.concat([pd.read_csv(OUT / f"ob38_{style}_{p}_v22.csv") for p in ("GBPUSD", "XAUUSD", "EURUSD", "XAGUSD")],
                      ignore_index=True)
        v = v[q(v)].copy()
        v["when"] = pd.to_datetime(v["t_dec"], unit="ns", utc=True)
        fresh = v[v["pair"].isin(["EURUSD", "XAGUSD"])]
        for pair in ("GBPUSD", "XAUUSD"):
            g = v[v["pair"] == pair]
            r = row(g, "when")
            r.update(fresh_avg_R=round(float(fresh["R"].mean()), 3), fresh_n=int(len(fresh)),
                     source=f"spec v38 backtest, {'Smart Risk + checks' if style == 'srq' else 'Smart Risk'} block")
            st.setdefault(key, {})[pair] = r
            print(f"{key:8s} {pair}: {r['n']} trades, avg {r['avg_R']:+.3f}R")
    if len(sys.argv) > 1:
        d = pd.concat([pd.read_csv(f) for f in sys.argv[1:]], ignore_index=True)
        for key in LIVE:                              # replayed pairs with no trade: drop the old-block numbers
            for pair in set(d["pair"]) - {"GBPUSD", "XAUUSD"}:
                st.get(key, {}).pop(pair, None)
        d = d[(d["status"] == "filled") & d["R"].notna()]
        for (key, pair), g in d[d["strategy"].isin(list(LIVE))].groupby(["strategy", "pair"]):
            if pair in ("GBPUSD", "XAUUSD"):
                continue
            r = row(g, "first_seen")
            r["source"] = "live-scanner replay (engine v2.4), Jun 2022 to Nov 2026"
            st.setdefault(key, {})[pair] = r
            print(f"{key:8s} {pair}: {r['n']} trades, avg {r['avg_R']:+.3f}R")
    STATS.write_text(json.dumps(st, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
