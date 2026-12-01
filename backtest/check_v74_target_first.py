"""How often did price reach the target after the order was placed but before the fill (v74 zone/leg, v74b lead 1)?"""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
from backtest.inducement_v74 import ORIGINAL, NEW, load
allp = list(sum(ORIGINAL.values(), ())) + list(NEW)
a = pd.concat([pd.read_csv(f"backtest/out/v74_{p}.csv") for p in allp])
b = pd.concat([pd.read_csv(f"backtest/out/v74b_{p}.csv") for p in allp])
sets = {"v74 zone + leg": a[(a.entry_type == "zone") & (a.target_type == "leg")],
        "v74b lead 1": b[(b.variant == "OB zones only") & (b.entry_type == "zone") & (b.target_type == "leg")]}
flags = {k: [] for k in sets}
for p in allp:
    _, m1, _ = load(p)
    t = m1.index.as_unit("ns").asi8; H = m1.high.to_numpy(float); L = m1.low.to_numpy(float)
    for k, g in sets.items():
        for _, r in g[g.pair == p].iterrows():
            i0, i1 = np.searchsorted(t, r.t_order), np.searchsorted(t, r.time)
            seen = (H[i0:i1].max(initial=-np.inf) >= r.tgt) if r.dir == 1 else (L[i0:i1].min(initial=np.inf) <= r.tgt)
            flags[k].append((r.R, bool(seen)))
for k, v in flags.items():
    d = pd.DataFrame(v, columns=["R", "seen"])
    for s, g in d.groupby("seen"):
        print(k, "target seen before fill" if s else "not seen", len(g), f"{g.R.mean():+.3f}")
