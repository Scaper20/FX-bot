"""Spec v62 audit fix: re-pick the CRT order in the spec v61 replay files with the corrected rule.

The v61 replay placed, when a card's best option could no longer be placed at first sight, the first option that could
still be placed, without checking that option matched the rules (1 trade in 2025-26: USD/CHF 20 May 2026, spread
38% of the risk). backtest/replay_live.py is fixed; this script applies the same rule to the files already written
(the order placed must be an option that matches the rules) and re-tracks any changed pick on the full data.

    python -m backtest.fix_v61_pick backtest/out/v61_replay_2025_26.csv [...]
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backtest.replay_live import LIVE_N, MKT, load  # noqa: E402
from engine.live import scan_pair, track_card_options  # noqa: E402
from engine.setups import Market  # noqa: E402
from web.service import actionable  # noqa: E402


def fix(path: Path) -> None:
    d = pd.read_csv(path)
    if "pick_fixed" in d:
        print(path.name, "already fixed")
        return
    d["pick_fixed"] = ""
    for pair, g in d[(d["strategy"] == "crt") & d["matches_rules"].astype(bool)].groupby("pair"):
        sp = MKT[pair]["spread"]
        data = load(pair, pd.Timestamp("2022-06-01", tz="UTC"), False)
        raw, d1 = data["frames"], data["d1"]
        idx = {tf: df.index.as_unit("ns").asi8 for tf, df in raw.items()}
        final = Market.from_frames(raw, raw["M5"].index[-1] + pd.Timedelta("5min"))
        for i, r in g.iterrows():
            t = pd.Timestamp(r["first_seen"])
            fr = {tf: df.iloc[max(0, int(np.searchsorted(idx[tf], t.value)) - LIVE_N[tf]):int(np.searchsorted(idx[tf], t.value))]
                  for tf, df in raw.items()}
            mkt = Market.from_frames({**fr, "D1_hist": d1}, t)
            c = next((c for c in scan_pair(mkt, pair, sp) if c["id"] == r["id"]), None)
            if c is None:
                d.at[i, "pick_fixed"] = "card not reproduced"
                continue
            st = track_card_options(mkt, c, sp)
            acts = [op["id"] for op in c["options"] if actionable(op, st.get(op["id"], {}), t)]
            rec = [op["id"] for op in c["options"] if op["id"] in acts and op["recommended"]]
            pick = c["best"] if c["best"] in rec else (rec[0] if rec else None)
            if pick == r["option"]:
                continue
            if pick is None:
                d.at[i, "order_placed"] = False
                d.at[i, "pick_fixed"] = f"no rule-matching option open (was {r['option']})"
                continue
            o = track_card_options(final, c, sp)[pick]
            op = next(x for x in c["options"] if x["id"] == pick)
            d.loc[i, ["option", "entry", "stop", "target", "rr", "status", "state", "R", "fill_time", "exit_time"]] = [
                pick, op["entry"], op["stop"], op["target"], op["rr"], o["status"], o["state"], o["R"], o["fill_time"],
                o["exit_time"]]
            d.at[i, "order_placed"] = True
            d.at[i, "pick_fixed"] = f"re-picked (was {r['option']})"
    ch = d[d["pick_fixed"] != ""]
    print(path.name, len(ch), "rows changed")
    if len(ch):
        print(ch[["pair", "id", "pick_fixed", "R"]].to_string())
    d.to_csv(path, index=False)


if __name__ == "__main__":
    for a in sys.argv[1:]:
        fix(Path(a))
