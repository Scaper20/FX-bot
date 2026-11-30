"""Spec v46 strategy test (docs/spec-v46-ranging-calibrated.md): the fitted ranging rule and Ore's rule through the
spec v45 part 2 test (three sets, other window lengths, random-removal luck test).

    python -m backtest.range_test_v46 PAIR   -> backtest/out/rt46_PAIR.csv (flags per D1/H4 candle, N variants)
    python -m backtest.range_test_v46        -> backtest/out/rt46_part2.csv + verdicts
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.range_def_v45 import NS, part2, trades  # noqa: E402
from backtest.range_fit_v46 import equal_levels  # noqa: E402
from backtest.range_label_v46 import _frame, window_features  # noqa: E402
from engine.smc_structure import external_structure  # noqa: E402

OUT = ROOT / "backtest" / "out"
DRIFT_MAX, HS_SPREAD_MAX = 0.504, 0.297            # the accepted v46 fit (all 70 labels)


def flags(pair: str) -> None:
    parts = []
    for tf in ("D1", "H4"):
        x = _frame(pair, tf)
        o, h, l, c = (x[k].to_numpy(float) for k in ("o", "h", "l", "c"))
        atr = x["atr"].to_numpy(float)
        ev = np.array(sorted(e["j"] for e in external_structure(o, h, l, c, "close")))
        d = pd.DataFrame({"known": pd.to_datetime(x["known"], utc=True), "tf": tf})
        for n in NS[tf]:
            fit, ore = np.zeros(len(c), bool), np.zeros(len(c), bool)
            for k in range(n + 40, len(c)):
                a = k - n + 1
                if not np.isfinite(atr[k]):
                    continue
                f = window_features(h[a:k + 1], l[a:k + 1], c[a:k + 1], atr[k])
                fit[k] = bool(f["drift"] <= DRIFT_MAX and np.isfinite(f["hs_spread"]) and f["hs_spread"] <= HS_SPREAD_MAX)
                if not ((ev >= a) & (ev <= k)).any():
                    eh, el = equal_levels(h[a:k + 1], l[a:k + 1], c[a:k + 1], atr[k], 0.25)
                    ore[k] = eh or el
            d[f"fit_{n}"], d[f"ore_{n}"] = fit, ore
        parts.append(d)
    pd.concat(parts, ignore_index=True).to_csv(OUT / f"rt46_{pair}.csv", index=False)
    print(pair, "flags done", flush=True)


def tagged() -> pd.DataFrame:
    t = trades()
    out = []
    for pair, g in t.groupby("pair"):
        f = pd.read_csv(OUT / f"rt46_{pair}.csv")
        f["known"] = pd.to_datetime(f["known"], utc=True).astype("datetime64[ns, UTC]")
        g = g.sort_values("when")
        for tf in ("D1", "H4"):
            x = f[f["tf"] == tf].drop(columns="tf").sort_values("known")
            x = x.rename(columns={col: f"{tf}_{col}" for col in x.columns if col != "known"})
            g = pd.merge_asof(g, x, left_on="when", right_on="known", direction="backward").drop(columns="known")
        out.append(g)
    return pd.concat(out, ignore_index=True)


def main() -> int:
    t = tagged()
    share = {c: round(float(t[c].mean()), 3) for c in t.columns if c.endswith(("fit_20", "fit_30", "ore_20", "ore_30"))}
    print("share of trades taken while ranging:", share, "\n")
    p = part2(t, kinds=("fit", "ore"))
    p.to_csv(OUT / "rt46_part2.csv", index=False)
    cols = [c for c in p.columns if not c.startswith("passes")]
    with pd.option_context("display.width", 260, "display.max_columns", 40, "display.max_rows", 200):
        print(p[cols].to_string(index=False), "\n")
        print(p[["strategy", "filter", "mode"] + [c for c in p.columns if c.startswith("passes")]].to_string(index=False))
    print("\nHELPS:", p[p["verdict"] == "HELPS"][["strategy", "filter", "mode"]].to_dict("records") or "nothing")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        flags(sys.argv[1])
    else:
        raise SystemExit(main())
