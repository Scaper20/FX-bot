"""Spec v67 Part A1 / A2 (docs/spec-v67-four-packs.md): CRT with TTrades' strict CISD, and with standard-deviation
targets, on the CRT trades the live rules placed in the spec v61 replay.

    python -m backtest.crt_cisd_v67 PAIR   -> backtest/out/v67a_PAIR.csv
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.anatomy_v62 import hold_fn, sim  # noqa: E402
from backtest.perf_v61 import load_replay  # noqa: E402
from backtest.replay_live import LIVE_N, MKT, load  # noqa: E402
from engine import live as LV  # noqa: E402
from engine import structure as S  # noqa: E402
from engine.setups import Market, _idx_closed_by  # noqa: E402

OUT = ROOT / "backtest" / "out"


def run_pair(pair: str) -> None:
    sp = MKT[pair]["spread"]
    data = load(pair, pd.Timestamp("2022-06-01", tz="UTC"), False)
    raw, d1 = data["frames"], data["d1"]
    idx = {tf: df.index.as_unit("ns").asi8 for tf, df in raw.items()}
    M5 = raw["M5"]
    t5, h5, l5, c5 = M5.index.as_unit("ns").asi8, *(M5[k].to_numpy(float) for k in ("high", "low", "close"))
    hidx = raw["H1"].index
    rc = {"H4": np.unique((hidx.floor("4h") + pd.Timedelta("4h")).as_unit("ns").asi8),
          "D1": np.unique((hidx.floor("1D") + pd.Timedelta("1D")).as_unit("ns").asi8)}
    R = load_replay()
    R = R[(R["pair"] == pair) & (R["strategy"] == "crt") & R["order_placed"].astype(bool) & (R["status"] == "filled")]
    rows = []
    for r in R.itertuples():
        t = pd.Timestamp(r.first_seen)
        fr = {tf: df.iloc[max(0, int(np.searchsorted(idx[tf], t.value)) - LIVE_N[tf]):int(np.searchsorted(idx[tf], t.value))]
              for tf, df in raw.items()}
        mkt = Market.from_frames({**fr, "D1_hist": d1}, t)
        c = next((c for c in LV.scan_pair(mkt, pair, sp) if c["id"] == r.id), None)
        row = {"pair": pair, "id": r.id, "first_seen": r.first_seen, "option": r.option, "live_R": r.R}
        op = next((o for o in c["options"] if o["id"] == r.option), None) if c else None
        if op is None:
            rows.append(row)
            continue
        mir = c["direction"] == "long"
        E = mkt.view[(op["entry_tf"], mir)]
        e0 = int(np.searchsorted(E.t_open, pd.Timestamp(c["sweep_open"]).value, side="left"))
        el = _idx_closed_by(E, pd.Timestamp(c["sweep_close"]).value)
        top = e0 + int(np.argmax(E.h[e0:el + 1]))
        if op["trigger"] == "CISD":
            trig = S.first_cisd(E.o, E.c, top, len(E.c))
            row["cisd_on_top"] = bool(trig == top)
        else:
            trig = S.first_mss(E.l, E.c, top, len(E.c), 2)
        if trig < 0:
            rows.append(row)
            continue
        d = 1 if mir else -1
        sg = -1.0 if mir else 1.0                            # engine space -> real price
        hi, lo = E.h[top], E.l[top:trig + 1].min()
        leg = hi - lo
        o = op["order"]
        m2 = op["mgmt"].startswith("M2")
        for name, mult in (("sd2", 2.0), ("sd25", 2.5)):
            tg = sg * (lo - mult * leg)
            ok = (d == -1 and tg < op["entry"]) or (d == 1 and tg > op["entry"])
            if not ok or (m2 and not ((d == 1 and op["entry"] < op["t1"] < tg) or (d == -1 and op["entry"] > op["t1"] > tg))):
                continue
            res = sim(t5, h5, l5, c5, d=d, entry=op["entry"], stop=op["stop"], target=tg, t1=op.get("t1"),
                      market=bool(op["market"]), t_dec=int(o["t_dec"]), t_end=int(o["t_end"]["2"]),
                      hold_end=lambda i: hold_fn(c, op, rc)(i, t5), spread=sp, m2=m2)
            row[f"R_{name}"] = res.get("R") if res["status"] == "filled" else None
            row[f"st_{name}"] = res["status"]
        # the live target re-scored the same way (check that the simulator reproduces the live result)
        res = sim(t5, h5, l5, c5, d=d, entry=op["entry"], stop=op["stop"], target=op["target"], t1=op.get("t1"),
                  market=bool(op["market"]), t_dec=int(o["t_dec"]), t_end=int(o["t_end"]["2"]),
                  hold_end=lambda i: hold_fn(c, op, rc)(i, t5), spread=sp, m2=m2)
        row["R_live_sim"] = res.get("R")
        rows.append(row)
    pd.DataFrame(rows).to_csv(OUT / f"v67a_{pair}.csv", index=False)
    print(pair, len(rows), flush=True)


if __name__ == "__main__":
    run_pair(sys.argv[1])
