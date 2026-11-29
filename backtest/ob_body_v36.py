"""Spec v36 (docs/spec-v36-ob-body-entry.md): order-block entry at the first candle's wick edge (live) vs its body
(Ore's drawing), on H4, H1 and M15, using spec v21's machinery.

    python -m backtest.ob_body_v36 PAIR   -> backtest/out/ob36_PAIR.csv
    python -m backtest.ob_body_v36        -> summary + verdict
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest import ob_v21  # noqa: E402
from backtest.patterns import MAIN, MARKETS  # noqa: E402

OUT = ROOT / "backtest" / "out"


def summary() -> int:
    d = pd.concat([pd.read_csv(OUT / f"ob36_{p}.csv") for p in MARKETS], ignore_index=True)
    d = d[d["test"] == "B"].copy()
    d["set"] = d["pair"].map(lambda p: "main" if p in MAIN else "fresh")
    d["year"] = pd.to_datetime(d["t_dec"], unit="ns", utc=True).dt.year
    rows = []
    for (tf, entry, s), g in d.groupby(["tf", "entry", "set"]):
        for name, x in (("none", g), ("D1", g[g["d1"]]), ("D1+H4", g[g["bias"]])):
            yr = x.groupby("year")["R"].mean()
            rows.append({"tf": tf, "entry": entry, "set": s, "filter": name, "trades": len(x),
                         "avg_R": round(x["R"].mean(), 3) if len(x) else None, "total_R": round(x["R"].sum(), 1),
                         "hit": round(x["hit"].mean(), 3) if len(x) else None,
                         "years_pos": f"{int((yr > 0).sum())}/{len(yr)}"})
    r = pd.DataFrame(rows)
    print(r.to_string(index=False))
    def avg(q):
        return q["R"].mean() if len(q) else float("nan")
    ok = True
    for s in ("main", "fresh"):
        h1 = d[(d["tf"] == "H1") & d["bias"] & (d["set"] == s)]
        pool = d[d["d1"] & (d["set"] == s)]
        a, b = avg(h1[h1["entry"] == "edge"]), avg(h1[h1["entry"] == "body"])
        c, e = avg(pool[pool["entry"] == "edge"]), avg(pool[pool["entry"] == "body"])
        print(f"{s}: H1 D1+H4 edge {a:+.3f} body {b:+.3f} | all TFs D1 edge {c:+.3f} body {e:+.3f}")
        ok = ok and b > a and e > c
    print("VERDICT:", "body replaces edge" if ok else "rule not met: Ore decides")
    return 0


if __name__ == "__main__":
    ob_v21.TFS = ("H4", "H1", "M15")
    if len(sys.argv) > 1:
        pair = sys.argv[1]
        df = ob_v21.run_pair(pair)
        # D1-only filter: recompute from the trade's direction and the D1 trend at the decision
        from engine.candles import clean, load_m1_csv, resample
        mk = MARKETS[pair]
        m1, _ = clean(load_m1_csv(ROOT / mk["file"]))
        d1 = ob_v21.trend_lookup(resample(m1[m1.index >= ob_v21.START - pd.Timedelta("400D")], "D1", "utc0"))
        df["d1"] = [d1(int(t)) == (1 if s == "long" else -1) for t, s in zip(df["t_dec"], df["side"])]
        df.to_csv(OUT / f"ob36_{pair}.csv", index=False)
        print(pair, len(df), "rows")
    else:
        raise SystemExit(summary())
