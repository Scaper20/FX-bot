"""Check engine/reversal_live against the v75 backtest: replay the LIVE scanner (live-sized candle history from the
replay feed) at each backtest decision time (version A, range target, against the D1 trend) and compare the card.

    python scripts/check_reversal_live.py [PAIR ...]   -> prints match counts
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine import config as K  # noqa: E402
from engine.candles import clean, load_m1_csv  # noqa: E402
from engine.feeds.replay import ReplayFeed  # noqa: E402
from engine.reversal_live import scan_reversal_pair  # noqa: E402
from engine.setups import Market  # noqa: E402


def main(pairs):
    for pair in pairs:
        bt = pd.read_csv(ROOT / "backtest" / "out" / f"v75_{pair}.csv")
        bt = bt[(bt.version == "A") & (bt.react == "none") & (bt.target_type == "range") & (bt.d1 == -1)]
        m1 = clean(load_m1_csv(ROOT / K.PAIRS[pair]["file"]))[0]
        feed, sp = ReplayFeed({pair: m1}), K.PAIRS[pair]["spread"]
        same = miss = diff = 0
        for _, r in bt.iterrows():
            now = pd.Timestamp(int(r.t_order), tz="UTC")
            mkt = Market.from_frames(feed.frames(pair, now), now)
            cards = [c for c in scan_reversal_pair(mkt, pair, sp) if pd.Timestamp(c["decision_time"]) == now
                     and c["direction"] == ("long" if r.dir == 1 else "short")]
            if not cards:
                miss += 1
                print("  missing", pair, now, r.dir)
                continue
            op = cards[0]["options"][0]
            if all(abs(op[k] - r[c]) < 1e-9 for k, c in (("entry", "entry"), ("stop", "stop"), ("target", "tgt"))):
                same += 1
            else:
                diff += 1
                print("  different", pair, now, op["entry"], r.entry, op["target"], r.tgt)
        print(f"{pair}: {len(bt)} backtest trades against the D1 trend; live replay same {same}, different {diff}, "
              f"missing {miss}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:] or list(K.PAIRS))
