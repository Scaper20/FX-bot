"""Spec v46 (docs/spec-v46-ranging-calibrated.md): fit a ranging rule to Ore's labels, score Ore's own rule
(no break of structure + intact equal highs/lows), and compare volume.

    python -m backtest.range_fit_v46   (needs backtest/out/rl46_labelled.csv, rl46_windows_k.csv, rd45_PAIR.csv)
"""
from __future__ import annotations

import itertools
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.range_def_v45 import BASE_N  # noqa: E402
from backtest.range_label_v46 import _frame  # noqa: E402
from engine import structure as S  # noqa: E402
from engine.smc_structure import external_structure  # noqa: E402

OUT = ROOT / "backtest" / "out"
FEATS = ["alternations", "drift", "half_shift", "net_move", "hs_spread", "ls_spread", "hs_slope", "ls_slope", "box_atr"]
VOL_PAIRS = {"GBPUSD", "XAUUSD", "EURUSD", "XAGUSD"}            # Dukascopy files carry tick volume


def bal_acc(y, p) -> float:
    y, p = np.asarray(y, bool), np.asarray(p, bool)
    tpr = (p & y).sum() / max(y.sum(), 1)
    tnr = (~p & ~y).sum() / max((~y).sum(), 1)
    return float((tpr + tnr) / 2)


def equal_levels(h, l, c, atr, tol):
    """Intact equal highs / lows in a window: two 5-candle swing highs within tol*ATR of each other and no close
    above the higher of them after the second formed (lows mirrored). Returns (eq_high, eq_low)."""
    sh, sl = S.swing_flags(h, l)

    def intact(idx, px, up):
        for a, b in itertools.combinations(idx, 2):
            if abs(px[a] - px[b]) <= tol * atr:
                lvl = max(px[a], px[b]) if up else min(px[a], px[b])
                after = c[b + 1:]
                if not len(after) or not ((after > lvl).any() if up else (after < lvl).any()):
                    return True
        return False
    return intact(np.flatnonzero(sh), h, True), intact(np.flatnonzero(sl), l, False)


def ore_features(w: pd.DataFrame) -> pd.DataFrame:
    rows = []
    cache = {}
    for r in w.itertuples():
        key = (r.pair, r.tf)
        if key not in cache:
            x = _frame(r.pair, r.tf)
            o, h, l, c = (x[k].to_numpy(float) for k in ("o", "h", "l", "c"))
            ev = np.array(sorted(e["j"] for e in external_structure(o, h, l, c, "close")))
            cache[key] = (x, ev)
        x, ev = cache[key]
        n, k = BASE_N[r.tf], int(r.k)
        a = k - n + 1
        h, l, c = (x[col].to_numpy(float)[a:k + 1] for col in ("h", "l", "c"))
        atr = float(x["atr"][k])
        n_bos = int(((ev >= a) & (ev <= k)).sum())
        e1h, e1l = equal_levels(h, l, c, atr, 0.10)
        e2h, e2l = equal_levels(h, l, c, atr, 0.25)
        rows.append({"id": r.id, "n_bos": n_bos, "eq_hi_010": e1h, "eq_lo_010": e1l, "eq_hi_025": e2h, "eq_lo_025": e2l})
    return pd.DataFrame(rows)


def volume(w: pd.DataFrame) -> pd.DataFrame:
    from backtest.replay_live import MKT
    from engine.candles import clean, load_m1_csv, resample
    rows, frames = [], {}
    for r in w[w["pair"].isin(VOL_PAIRS)].itertuples():
        key = (r.pair, r.tf)
        if key not in frames:
            m1, _ = clean(load_m1_csv(ROOT / MKT[r.pair]["file"]))
            frames[key] = resample(m1, r.tf, "utc0")
        F = frames[key]
        end = pd.Timestamp(r.end)
        k = int(F.index.get_indexer([end])[0])
        n = BASE_N[r.tf]
        v = F["volume"].to_numpy(float)
        before = v[max(0, k - n - 100):k - n + 1]
        rows.append({"id": r.id, "rel_volume": v[k - n + 1:k + 1].mean() / before.mean() if len(before) else np.nan})
    return pd.DataFrame(rows)


def fit(d: pd.DataFrame, seed: int = 46):
    """Spec v46 fitting: best 1-2 feature threshold rule on 2/3 (seed 46), scored once on the held-out 1/3."""
    rng = np.random.default_rng(seed)
    order = rng.permutation(len(d))
    cut = int(round(len(d) * 2 / 3))
    tr, te = d.iloc[order[:cut]], d.iloc[order[cut:]]
    y = tr["is_range"].to_numpy()
    singles = []
    for f in FEATS:
        vals = tr[f].dropna()
        for q in range(10, 100, 10):
            t = float(np.percentile(vals, q))
            for op in ("<=", ">="):
                singles.append((f, op, t))

    def pred(df, rule):
        m = np.ones(len(df), bool)
        for f, op, t in rule:
            v = df[f].to_numpy(float)
            m &= np.nan_to_num((v <= t) if op == "<=" else (v >= t), nan=False).astype(bool)
        return m
    best = None
    cands = [(s,) for s in singles] + [(a, b) for a, b in itertools.combinations(singles, 2) if a[0] != b[0]]
    for rule in cands:
        score = bal_acc(y, pred(tr, rule))
        loose = sum(t if op == "<=" else -t for _, op, t in rule)
        keyv = (score, -len(rule), loose)
        if best is None or keyv > best[0]:
            best = (keyv, rule)
    rule = best[1]
    return rule, best[0][0], bal_acc(te["is_range"], pred(te, rule)), pred(d, rule), te.index


def main() -> int:
    lab = pd.read_csv(OUT / "rl46_labelled.csv")
    wk = pd.read_csv(OUT / "rl46_windows_k.csv")[["id", "k"]]
    d = lab.merge(wk, on="id").merge(ore_features(lab.merge(wk, on="id")), on="id")
    d = d.merge(volume(d), on="id", how="left")
    d["is_range"] = d["label"] == "range"
    d.to_csv(OUT / "rl46_scored.csv", index=False)
    chat = d["id"].isin(["w37", "w38", "w39", "w40"])
    print("labels:", d["label"].value_counts().to_dict(), "\n")

    rule, fit_ba, test_ba, p, test_idx = fit(d)
    print("PRE-REGISTERED FIT:", " and ".join(f"{f} {op} {t:.3f}" for f, op, t in rule))
    print(f"  balanced accuracy fit {fit_ba:.2f}, held-out {test_ba:.2f} ({len(test_idx)} windows), "
          f"chat windows right {int((p[chat] == d['is_range'][chat]).sum())}/4, all-40 {bal_acc(d['is_range'], p):.2f}")
    print("  accepted:", test_ba >= 0.75 and int((p[chat] == d['is_range'][chat]).sum()) >= 3, "\n")

    print("ORE'S RULE (not fitted, scored on all 40):")
    for tol in ("010", "025"):
        eq = d[f"eq_hi_{tol}"] | d[f"eq_lo_{tol}"]
        for name, m in ((f"no BOS + equal H/L intact ({tol[0]}.{tol[1:]} ATR)", (d["n_bos"] == 0) & eq),
                        (f"equal H/L intact alone ({tol[0]}.{tol[1:]} ATR)", eq)):
            ct = pd.crosstab(d["label"], m.map({True: "says range", False: "says not"}))
            print(f"  {name}: balanced accuracy {bal_acc(d['is_range'], m):.2f}, chat right "
                  f"{int((m[chat] == d['is_range'][chat]).sum())}/4\n{ct.to_string()}\n")
    m = d["n_bos"] == 0
    print(f"  no BOS alone: balanced accuracy {bal_acc(d['is_range'], m):.2f}")
    print(d.groupby("label")["n_bos"].describe()[["count", "mean", "50%", "max"]].round(2).to_string(), "\n")

    v = d.dropna(subset=["rel_volume"])
    print("VOLUME (4 Dukascopy markets, window volume / previous 100 candles):")
    print(v.groupby("label")["rel_volume"].describe()[["count", "mean", "50%"]].round(2).to_string())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
