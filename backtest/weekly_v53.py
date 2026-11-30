"""Spec v53 (docs/spec-v53-weekly-monthly-bias.md): weekly / monthly direction - prediction and strategy filter.

    python -m backtest.weekly_v53 PAIR     (one market -> backtest/out/v53_PAIR_{periods,trades}.csv)
    python -m backtest.weekly_v53          (report -> backtest/reports/weekly_v53.md)
Part B uses the spec v51 trade files (backtest/out/v51_PAIR.csv).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.irl_fvg_v49 import SETS, market  # noqa: E402
from engine.candles import clean, load_m1_csv, resample  # noqa: E402
from engine.htf_bias import monthly, signals, weekly  # noqa: E402

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "weekly_v53.md"
SIGS = ("candle", "break", "structure", "swings")
NAMES = {"candle": "last candle up/down", "break": "closed beyond the previous candle's range", "structure":
         "structure trend", "swings": "HH/HL swings (no sideways)"}
STRATS = ("smc_ob", "irl_erl", "toni", "lingard", "ore_poi")
SNAME = {"smc_ob": "Order block", "irl_erl": "IRL/ERL", "toni": "Toni", "lingard": "Lingard", "ore_poi": "Ore's model"}
PRIMARY = ("W", "structure")


def run_pair(pair: str):
    m1, _ = clean(load_m1_csv(ROOT / market(pair)["file"]))
    D = resample(m1, "D1", "utc0")
    rows, look = [], {}
    for tf, F, wu in (("W", weekly(D), 20), ("M", monthly(D), 6)):
        F = F.iloc[1:-1]                                   # first and last periods can be partial
        s = signals(F, warmup=wu)
        look[tf] = s
        c, h, l = F["close"].to_numpy(float), F["high"].to_numpy(float), F["low"].to_numpy(float)
        rng = pd.Series(h - l).rolling(10, min_periods=3).mean().to_numpy()
        for k in range(len(F) - 1):
            mv = c[k + 1] - c[k]
            for name in SIGS:
                d = int(s[name].iloc[k])
                if d:
                    rows.append({"pair": pair, "tf": tf, "signal": name, "t": F.index[k + 1], "dir": d,
                                 "hit": np.sign(mv) == d, "move": d * mv / rng[k] if rng[k] > 0 else np.nan})
    pd.DataFrame(rows).to_csv(OUT / f"v53_{pair}_periods.csv", index=False)
    tr = pd.read_csv(OUT / f"v51_{pair}.csv")
    for tf, s in look.items():
        ct = pd.DatetimeIndex(s["close_time_utc"]).as_unit("ns").asi8
        i = np.searchsorted(ct, tr["t_dec"].to_numpy(np.int64), side="right") - 1
        for name in SIGS:
            v = s[name].to_numpy()
            tr[f"{tf}_{name}"] = np.where(i >= 0, v[np.clip(i, 0, None)], 0)
    tr.to_csv(OUT / f"v53_{pair}_trades.csv", index=False)
    print(pair, len(rows), len(tr), flush=True)


def report() -> int:
    pairs = [p for ps in SETS.values() for p in ps]
    P = pd.concat([pd.read_csv(OUT / f"v53_{p}_periods.csv") for p in pairs], ignore_index=True)
    P["half"] = np.where(pd.to_datetime(P["t"], utc=True) < pd.Timestamp("2024-01-01", tz="UTC"), "before", "from")
    L = ["# Spec v53 result: weekly and monthly direction", "",
         "Spec: `docs/spec-v53-weekly-monthly-bias.md` (written before the run). Nine markets, Nov 2021 / mid-2022 - Nov "
         "2026.", "", "## Part A: does the direction predict the next week / month's close?", "",
         "| Timeframe | Signal | Periods with a direction | Next close the same way | z | Before 2024 | From 2024 | "
         "Avg move (x avg range) | Predicts |", "|---|---|---|---|---|---|---|---|---|"]
    for tf in ("W", "M"):
        for s in SIGS:
            g = P[(P["tf"] == tf) & (P["signal"] == s)]
            n, hit = len(g), g["hit"].mean()
            z = (hit - 0.5) / np.sqrt(0.25 / n) if n else np.nan
            h1, h2 = g[g["half"] == "before"]["hit"].mean(), g[g["half"] == "from"]["hit"].mean()
            ok = n and hit > 0.5 and z >= 2 and h1 > 0.5 and h2 > 0.5
            L.append(f"| {'Weekly' if tf == 'W' else 'Monthly'} | {NAMES[s]} | {n} | {hit * 100:.1f}% | {z:+.1f} | "
                     f"{h1 * 100:.0f}% | {h2 * 100:.0f}% | {g['move'].mean():+.2f} | {'**YES**' if ok else 'no'} |")
    T = pd.concat([pd.read_csv(OUT / f"v53_{p}_trades.csv") for p in pairs], ignore_index=True)
    T["set"] = T["pair"].map({p: s for s, ps in SETS.items() for p in ps})
    cur = T[~T["ranging"].astype(bool) & T["old"].astype(bool)].copy()
    st = lambda g: (len(g), g["R"].mean() if len(g) else np.nan, g["R"].sum() if len(g) else 0.0)
    f = lambda x: f"{x[0]} · {x[1]:+.2f}" if x[0] else "0"
    L += ["", "## Part B: as a filter on the five smart-money strategies", "",
          "Cells: trades · avg R after spread (main / fresh / other). Pass = avg R at least the current rule's on every "
          "counted set and at least half the main trades kept.", "",
          "| Strategy | Current | Weekly structure, not against | Weekly structure, with only |", "|---|---|---|---|"]
    count, passes = {}, []
    for sname in STRATS:
        g0 = cur[cur["strategy"] == sname]
        base = {k: st(g0[g0["set"] == k]) for k in SETS}
        cells = [" / ".join(f(base[k]) for k in SETS)]
        prim = []
        for tf in ("W", "M"):
            for s in SIGS:
                col = g0[f"{tf}_{s}"] * g0["dir"]
                for mode, keep in (("not against", col >= 0), ("with only", col > 0)):
                    g = g0[keep]
                    new = {k: st(g[g["set"] == k]) for k in SETS}
                    counted = [k for k in SETS if base[k][0] and new[k][0]]
                    ok = len(counted) >= 2 and all(new[k][1] >= base[k][1] for k in counted) \
                        and new["main"][0] >= base["main"][0] / 2
                    count[(tf, s, mode)] = count.get((tf, s, mode), 0) + ok
                    if ok:
                        passes.append((sname, tf, s, mode, {k: new[k] for k in SETS}, base))
                    if (tf, s) == PRIMARY:
                        prim.append(" / ".join(f(new[k]) for k in SETS) + (" **✓**" if ok else ""))
        L.append(f"| {SNAME[sname]} | " + " | ".join(cells + prim) + " |")
    L += ["", "| Filter | Strategies it passes for (of 5) |", "|---|---|"]
    L += [f"| {'Weekly' if tf == 'W' else 'Monthly'} {NAMES[s]}, {mode} | {v} |" for (tf, s, mode), v in count.items()]
    L += ["", "## Filters that pass", ""]
    if passes:
        L += ["| Strategy | Filter | Main | Fresh | Other | Primary? |", "|---|---|---|---|---|---|"]
        for sname, tf, s, mode, new, base in passes:
            cell = lambda k: f"{base[k][1]:+.2f} → {new[k][1]:+.2f} ({base[k][0]}→{new[k][0]})" if new[k][0] else "0"
            L.append(f"| {SNAME[sname]} | {'Weekly' if tf == 'W' else 'Monthly'} {NAMES[s]}, {mode} | {cell('main')} | "
                     f"{cell('fresh')} | {cell('other')} | {'**yes**' if (tf, s) == PRIMARY else 'lead'} |")
    else:
        L.append("None.")
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        run_pair(sys.argv[1])
    else:
        sys.exit(report())
