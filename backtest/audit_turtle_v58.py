"""Spec v58 audit (independent of backtest/turtle_v58.py): 400 sampled Part A trades of one market re-checked from
the candles: the level is the previous 20-candle extreme made >= 4 candles earlier, price ran past it before the
entry, entry inside candle k (TS) / k+1 (TS+1) / k..k+1 (TS-mss), stop beyond the run's extreme, entry back inside.

    python -m backtest.audit_turtle_v58 PAIR
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.advanced import START  # noqa: E402
from backtest.irl_fvg_v49 import market  # noqa: E402
from engine.candles import clean, load_m1_csv, resample  # noqa: E402

pair = sys.argv[1]
d = pd.read_csv(ROOT / "backtest" / "out" / f"v58_{pair}_a.csv")
mk = market(pair)
sp = mk["spread"]
m1, _ = clean(load_m1_csv(ROOT / mk["file"]))
m1 = m1[m1.index >= START - pd.Timedelta("400D")]
F = {tf: resample(m1, tf, "utc0") for tf in ("D1", "H4", "H1")}
bad = []
for i, r in d.sample(min(400, len(d)), random_state=2).iterrows():
    X = F[r.tf]
    t = pd.Timestamp(int(r.t_dec), tz="UTC")
    # candle containing the entry
    ct = pd.DatetimeIndex(X["close_time_utc"]).as_unit("ns").asi8
    # TS/TS+1 enter inside a candle; a TS-mss decision is an M5 close and may fall exactly on the candle's close
    q = int(np.searchsorted(ct, int(r.t_dec), side="left" if r.entry == "TS-mss" else "right"))
    ks = [q] if r.entry == "TS" else ([q - 1] if r.entry == "TS+1" else [q, q - 1])
    found = False
    for k in ks:
        hw, lw = X["high"].iloc[k - 20:k], X["low"].iloc[k - 20:k]
        if r.dir == -1:
            p = int(np.argmax(hw.to_numpy())); L = hw.iloc[p]; old = 20 - p >= 4
            ran = m1[(m1.index >= X.index[k]) & (m1.index < t)]["high"].max() > L
        else:
            p = int(np.argmin(lw.to_numpy())); L = lw.iloc[p]; old = 20 - p >= 4
            ran = m1[(m1.index >= X.index[k]) & (m1.index < t)]["low"].min() < L
        if old and ran and (r.entry == "TS-mss" or np.isclose(r.price, L)):
            found = True
            if r.entry != "TS-mss" and r.entry == "TS+1":
                if not ((X["close"].iloc[k] > L) if r.dir == -1 else (X["close"].iloc[k] < L)):
                    bad.append((i, "TS+1 candle did not close beyond"))
            if r.entry == "TS-mss" and not ((r.price < L) if r.dir == -1 else (r.price > L)):
                bad.append((i, "MSS close not back inside"))
            seg = m1[(m1.index >= X.index[k]) & (m1.index <= t)]
            xt = seg["high"].max() if r.dir == -1 else seg["low"].min()
            if (r.dir == -1 and r.stop < xt) or (r.dir == 1 and r.stop > xt):
                bad.append((i, "stop inside the run", r.stop, xt))
            break
    if not found:
        bad.append((i, "no qualifying level/run", r.tf, r.entry))
print(pair, "checked", min(400, len(d)), "problems", len(bad))
print(bad[:10])
