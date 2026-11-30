"""Spec v57 audit (independent of backtest/pr7_v57.py): 400 sampled family A/B trades of one market are re-checked
from the candles: C1 target, sweep before entry, C1's 50% untouched before entry, stop beyond the sweep extreme,
min 1:3, decision inside C2 (A) or C3 (B).

    python -m backtest.audit_pr7_v57 PAIR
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
from engine.htf_bias import weekly  # noqa: E402

pair = sys.argv[1]
d = pd.read_csv(ROOT / "backtest" / "out" / f"v57_{pair}.csv")
mk = market(pair); sp = mk["spread"]
m1, _ = clean(load_m1_csv(ROOT / mk["file"]))
m1 = m1[m1.index >= START - pd.Timedelta('400D')]
D = resample(m1, 'D1', 'utc0'); F = {'H4': resample(m1, 'H4', 'utc0'), 'D1': D, 'W1': weekly(D).iloc[1:]}
M5 = resample(m1, 'M5', 'utc0')
bad = []
for _, r in d[d.fam.isin(['A', 'B'])].sample(400, random_state=1).iterrows():
    X = F[r.tf]; k = X.index.get_loc(pd.Timestamp(r.c1, tz='UTC'))
    hi, lo = X.high.iloc[k], X.low.iloc[k]; mid = (hi + lo) / 2
    c1c = X.close_time_utc.iloc[k]; t = pd.Timestamp(r.t_dec, tz='UTC')
    w = M5[(M5.index >= c1c) & (M5.close_time_utc <= t)]
    s = 1 if r.dir == -1 else -1
    L, T = (hi, lo) if r.dir == -1 else (lo, hi)
    if not np.isclose(r.tgt, T): bad.append((r.name, 'target'))
    ext = w.high if r.dir == -1 else w.low
    swept = (s * (ext - L) > 0)
    if not swept.any(): bad.append((r.name, 'no sweep')); continue
    after = w[swept.values.cumsum() > 0]
    back = after.low if r.dir == -1 else after.high
    if (s * (back - mid) <= 0).any(): bad.append((r.name, '50% before entry'))
    xt = (after.high.max() if r.dir == -1 else after.low.min())
    if r.n == 0 and r.trig != 'market' and not np.isclose(r.stop, xt + s * 2 * sp): bad.append((r.name, 'stop', r.stop, xt))
    if r.trig == 'market' and not np.isclose(r.stop, X.high.iloc[k+1] + 2*sp if r.dir == -1 else X.low.iloc[k+1] - 2*sp): bad.append((r.name,'mstop'))
    if r.rr < 3 - 1e-9: bad.append((r.name, 'rr'))
    if r.fam == 'A' and t > X.close_time_utc.iloc[k + 1]: bad.append((r.name, 'A after C2'))
    if r.fam == 'B' and not (X.close_time_utc.iloc[k + 1] <= t <= X.close_time_utc.iloc[k + 2]): bad.append((r.name, 'B window'))
print(pair, 'checked 400, problems', len(bad)); print(bad[:10])
