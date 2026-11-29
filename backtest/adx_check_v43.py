"""Spec v43 check 2 (docs/spec-v43-final-decisions.md): is "skip when D1 ADX(14) < 20" real?

Thresholds 18/20/25, a random-removal luck test (2,000 draws per set) and the result by year, for the order-block
strategy, Lingard and Ore's model, on three sets: backtest main (GBP/USD + gold), fresh (EUR/USD + silver) and the
2025-26 live-scanner replay on the 8 live pairs.

    python -m backtest.adx_check_v43 [current|ore] [REPLAY.csv ...]
      current: the live blocks (spec v41 trades); ore: Ore's block for order block / Lingard
      (spec v38 "ore" backtest files + the given v43 replays)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.patterns import MAIN  # noqa: E402
from backtest.range_v42 import STRATS, _wilder  # noqa: E402

OUT = ROOT / "backtest" / "out"
WANT = ["Order block", "Lingard", "Ore's model"]


def d1_adx(pair: str) -> pd.DataFrame:
    from backtest.replay_live import MKT
    from engine.candles import clean, load_m1_csv, resample
    f = OUT / f"adx43_{pair}.csv"
    if f.exists():
        d = pd.read_csv(f)
        d["known"] = pd.to_datetime(d["known"], utc=True).astype("datetime64[ns, UTC]")
        return d
    m1, _ = clean(load_m1_csv(ROOT / MKT[pair]["file"]))
    D = resample(m1, "D1", "utc0")
    h, l, c = (D[k].to_numpy(float) for k in ("high", "low", "close"))
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    up, dn = h - np.r_[h[0], h[:-1]], np.r_[l[0], l[:-1]] - l
    atr = _wilder(tr, 14)
    pdi = 100 * _wilder(np.where((up > dn) & (up > 0), up, 0.0), 14) / atr
    ndi = 100 * _wilder(np.where((dn > up) & (dn > 0), dn, 0.0), 14) / atr
    dx = 100 * np.abs(pdi - ndi) / (pdi + ndi)
    adx = np.full(len(c), np.nan)
    ok = np.where(~np.isnan(dx))[0]
    adx[ok] = _wilder(dx[ok], 14)
    d = pd.DataFrame({"known": pd.DatetimeIndex(D["close_time_utc"]).tz_convert("UTC").astype("datetime64[ns, UTC]"),
                      "adx": adx}).dropna()
    d.to_csv(f, index=False)
    return d


def trades(block: str, replays: list[str]) -> pd.DataFrame:
    from backtest import range_v42, sr_blocks_v38
    t = range_v42.trades()
    t = t[t["strategy"].isin(WANT)]
    if block == "ore":
        v22 = sr_blocks_v38._load("ore", "v22")              # spec v38 Ore's-block backtest rows
        parts = []
        for name, q in (("Order block", (v22["model"] == "smc_ob") & (v22["tf"] == "H1") & (v22["target"] == "3R")
                         & v22["d1h4"]),
                        ("Lingard", (v22["model"] == "lingard") & (v22["tf"] == "H4") & (v22["target"] == "5R")
                         & v22["d1"] & v22["session"])):
            x = v22[q]
            parts.append(pd.DataFrame({"strategy": name, "pair": x["pair"], "R": x["R"],
                                       "when": pd.to_datetime(x["t_dec"], unit="ns", utc=True),
                                       "set": np.where(x["pair"].isin(list(MAIN)), "1 main", "2 fresh")}))
        b = pd.concat([pd.read_csv(f) for f in replays], ignore_index=True)
        b = b[(b["status"] == "filled") & b["R"].notna()]
        b = pd.DataFrame({"strategy": b["strategy"].map(STRATS), "pair": b["pair"], "R": b["R"],
                          "when": pd.to_datetime(b["first_seen"], utc=True), "set": "3 live replay"})
        keep = t[t["strategy"] == "Ore's model"]
        t = pd.concat([keep, *parts, b], ignore_index=True)
    t["when"] = pd.to_datetime(t["when"], utc=True).astype("datetime64[ns, UTC]")
    out = []
    for pair, g in t.groupby("pair"):
        g = pd.merge_asof(g.sort_values("when"), d1_adx(pair).sort_values("known"), left_on="when",
                          right_on="known", direction="backward")
        out.append(g)
    return pd.concat(out, ignore_index=True).dropna(subset=["adx"])


def check(t: pd.DataFrame, seed: int = 43) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for st, gs in t.groupby("strategy"):
        res = {"strategy": st}
        for thr in (18, 20, 25):
            good = True
            for s, g in gs.groupby("set"):
                kept = g[g["adx"] >= thr]
                res[f"{s} all"] = round(g["R"].mean(), 3)
                res[f"{s} kept@{thr}"] = round(kept["R"].mean(), 3)
                res[f"{s} n@{thr}"] = f"{len(kept)}/{len(g)}"
                good &= bool(len(kept) >= 0.5 * len(g) and kept["R"].mean() > g["R"].mean())
            res[f"beats all @{thr}"] = good and gs["set"].nunique() == 3
        hits = np.ones(2000, dtype=bool)                     # luck: random removals of the same size, all 3 sets
        for s, g in gs.groupby("set"):
            r = g["R"].to_numpy()
            k = int((g["adx"] >= 20).sum())
            target = r[g["adx"].to_numpy() >= 20].mean()
            sims = np.array([rng.choice(r, k, replace=False).mean() for _ in range(2000)])
            hits &= sims >= target
        res["luck p (all 3 sets)"] = round(float(hits.mean()), 4)
        yr = gs.assign(y=gs["when"].dt.year, kept=gs["adx"] >= 20)
        by = yr.groupby(["y", "kept"])["R"].mean().unstack()
        res["years kept > removed"] = f"{int((by.get(True) > by.get(False)).sum())}/{len(by)}"
        rows.append(res)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    block = sys.argv[1] if len(sys.argv) > 1 else "current"
    t = trades(block, sys.argv[2:])
    r = check(t)
    r.to_csv(OUT / f"adx43_check_{block}.csv", index=False)
    with pd.option_context("display.width", 250, "display.max_columns", 60):
        print(r.T.to_string())
