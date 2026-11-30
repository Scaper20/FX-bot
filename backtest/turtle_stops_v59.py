"""Spec v59 (docs/spec-v59-turtle-soup-wider-stops.md): turtle soup with wider stops.

    python -m backtest.turtle_stops_v59 PAIR    (one market -> backtest/out/v59_PAIR.csv)
    python -m backtest.turtle_stops_v59         (report -> backtest/reports/turtle_stops_v59.md)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.advanced import START, Outcome  # noqa: E402
from backtest.irl_fvg_v49 import SETS, closes, market  # noqa: E402
from backtest.ob_v21 import ohlc  # noqa: E402
from backtest.patterns import atr  # noqa: E402
from backtest.turtle_v58 import HOLD, ts_events, worst_run, zscore  # noqa: E402
from engine.candles import clean, load_m1_csv, resample  # noqa: E402

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "turtle_stops_v59.md"
STOPS = {"base": ("buf", 0.0), "atr0.25": ("buf", 0.25), "atr0.5": ("buf", 0.5), "atr1.0": ("buf", 1.0),
         "min10": ("min", 10), "min20": ("min", 20)}
CAPS = {"cap10%": 0.10, "cap15%": 0.15}
PRIMARY = ("H4", "atr0.5", 2)


def run_pair(pair: str) -> pd.DataFrame:
    mk = market(pair)
    sp = mk["spread"]
    m1, _ = clean(load_m1_csv(ROOT / mk["file"]))
    m1 = m1[m1.index >= START - pd.Timedelta("400D")]
    mt = m1.index.as_unit("ns").asi8
    mh, ml = m1["high"].to_numpy(float), m1["low"].to_numpy(float)
    oc = Outcome(m1, sp, "H1")
    rows = []
    for tf in ("D1", "H4", "H1"):
        F = resample(m1, tf, "utc0")
        Fo, Fh, Fl, Fc = ohlc(F)
        A = atr(Fh, Fl, Fc)
        fo, fc = F.index.as_unit("ns").asi8, closes(F)
        oc.hold = pd.Timedelta(HOLD[tf]).value
        for k, d, L in ts_events(Fh, Fl):
            if fc[k] < START.value or not np.isfinite(A[k - 1]):
                continue
            s = -d
            ext, back = (mh, ml) if d == -1 else (ml, mh)
            a = int(np.searchsorted(mt, fo[k], side="left"))
            b = int(np.searchsorted(mt, fc[k], side="left"))
            run = np.flatnonzero(s * (ext[a:b] - L) > 0)
            if not len(run):
                continue
            sw = a + int(run[0])
            rc = np.flatnonzero(s * (back[sw + 1:b] - L) < 0)
            if not len(rc):
                continue
            j = sw + 1 + int(rc[0])
            xt = s * np.max(s * ext[sw:j + 1])
            base_stop = xt + s * 2 * sp
            side = "long" if d == 1 else "short"
            row = {"pair": pair, "tf": tf, "dir": d, "t_dec": int(mt[j]), "spread_share": sp / abs(L - base_stop)}
            for name, (kind, v) in STOPS.items():
                stop = base_stop + s * v * A[k - 1] if kind == "buf" else (
                    base_stop if abs(base_stop - L) >= v * sp else L + s * v * sp)
                risk = abs(L - stop)
                for m in (2, 3):
                    res = oc(side, L, stop, None, L + d * m * risk, int(mt[j]), None)
                    ok = res and res["R"] is not None
                    row[f"{name}_R{m}"] = res["R"] if ok else np.nan
                    row[f"{name}_hit{m}"] = res["hit_T2"] if ok else np.nan
                    row[f"{name}_p{m}"] = res["p_T2"] if ok else np.nan
                    if ok:
                        row["time"] = int(res["time"])
            rows.append(row)
    out = pd.DataFrame(rows)
    print(pair, len(out), flush=True)
    return out


def report() -> int:
    d = pd.concat([pd.read_csv(OUT / f"v59_{p}.csv") for ps in SETS.values() for p in ps
                   if (OUT / f"v59_{p}.csv").exists()], ignore_index=True)
    d["set"] = d["pair"].map({p: s for s, ps in SETS.items() for p in ps})
    d["year"] = pd.to_datetime(d["t_dec"], unit="ns", utc=True).dt.year
    f = lambda g, c: f"{len(g)} · {g[c].mean():+.2f} · {g[c].sum():+.1f}R" if len(g) else "0"
    L = ["# Spec v59 result: turtle soup with wider stops", "",
         "Spec: `docs/spec-v59-turtle-soup-wider-stops.md` (written before the run; idea chosen after spec v58). "
         "Entry 'TS' (stop entry back at the 20-candle level), after spread, time stop 5 candles.", "",
         "Cells: trades · avg R · total R. Halves pooled (before 2024 / from 2024); z = target hits vs chance, pooled.",
         "", "| TF | Stop | Target | Main | Fresh | Other | Win | Worst run | Halves | z | Passes |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    passes = []
    for tf in ("D1", "H4", "H1"):
        for name in list(STOPS) + list(CAPS):
            for m in (2, 3):
                col = f"{'base' if name in CAPS else name}_R{m}"
                stem = col.rsplit("_", 1)[0]
                g = d[(d["tf"] == tf) & d[col].notna()]
                if name in CAPS:
                    g = g[g["spread_share"] <= CAPS[name]]
                s = {k: g[g["set"] == k] for k in SETS}
                h1, h2 = g[g["year"] < 2024][col].mean(), g[g["year"] >= 2024][col].mean()
                z = zscore(g[f"{stem}_hit{m}"], g[f"{stem}_p{m}"])
                ok = (all(len(s[k]) and s[k][col].mean() > 0 for k in SETS) and len(s["main"]) >= 30
                      and h1 > 0 and h2 > 0 and z >= 2)
                prim = " (primary)" if (tf, name, m) == PRIMARY else ""
                if ok:
                    passes.append((tf, name, m, g[col].mean(), len(g)))
                L.append(f"| {tf} | {name}{prim} | {m}R | {f(s['main'], col)} | {f(s['fresh'], col)} | "
                         f"{f(s['other'], col)} | {(g[col] > 0).mean() * 100:.0f}% | "
                         f"{worst_run(g.sort_values('time')[col])} | {h1:+.2f} / {h2:+.2f} | {z:+.1f} | "
                         f"{'**YES**' if ok else 'no'} |")
    L += ["", "## Versions that pass", ""]
    if passes:
        L += ["| TF | Stop | Target | Pooled avg R | Trades |", "|---|---|---|---|---|"]
        L += [f"| {a} | {b} | {c}R | {v:+.3f} | {n} |" for a, b, c, v, n in sorted(passes, key=lambda x: -x[3])]
        best = max(passes, key=lambda x: x[3])
        col = f"{'base' if best[1] in CAPS else best[1]}_R{best[2]}"
        g = d[(d["tf"] == best[0]) & d[col].notna()]
        if best[1] in CAPS:
            g = g[g["spread_share"] <= CAPS[best[1]]]
        L += ["", f"### Best by pooled average: {best[0]} {best[1]} {best[2]}R", "",
              "| Pair | Trades · avg R · total |", "|---|---|"]
        L += [f"| {p} | {f(gp, col)} |" for p, gp in g.groupby("pair")]
        L += ["", "| Year | Trades · avg R · total |", "|---|---|"]
        L += [f"| {y} | {f(gy, col)} |" for y, gy in g.groupby("year")]
    else:
        L.append("None.")
    prim = [p for p in passes if (p[0], p[1], p[2]) == PRIMARY]
    L += ["", f"**Primary (H4, ATR buffer 0.5, 2R): {'PASSES' if prim else 'does not pass'}.**"]
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        run_pair(sys.argv[1]).to_csv(OUT / f"v59_{sys.argv[1]}.csv", index=False)
    else:
        sys.exit(report())
