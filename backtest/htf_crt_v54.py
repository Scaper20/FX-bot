"""Spec v54 (docs/spec-v54-weekly-monthly-crt.md): CRT on weekly and monthly candles, with C3 expectations.

    python -m backtest.htf_crt_v54 PAIR     (one market -> backtest/out/v54_PAIR.csv)
    python -m backtest.htf_crt_v54          (report -> backtest/reports/htf_crt_v54.md)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.advanced import Outcome  # noqa: E402
from backtest.irl_fvg_v49 import market  # noqa: E402
from engine.candles import clean, load_m1_csv, resample  # noqa: E402
from engine.htf_bias import monthly, weekly  # noqa: E402
from engine.smc_poi import htf_zones  # noqa: E402

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "htf_crt_v54.md"
PAIRS = ("GBPUSD", "XAUUSD", "EURUSD", "XAGUSD", "USDCHF", "GBPAUD", "AUDJPY", "EURNZD", "EURCAD")


def zone_tap(Z: pd.DataFrame, d: int, px: float, before_ns: int) -> bool:
    """A zone pointing the trade's way (sell: dir -1) made before C2 opened, with C2's extreme inside it."""
    if Z is None or not len(Z):
        return False
    m = (Z["dir"] == d) & (Z["created"] <= before_ns) & (Z["lo"] <= px) & (px <= Z["hi"])
    return bool(m.any())


def run_pair(pair: str) -> pd.DataFrame:
    mk = market(pair)
    sp = mk["spread"]
    m1, _ = clean(load_m1_csv(ROOT / mk["file"]))
    D = resample(m1, "D1", "utc0")
    oc = Outcome(m1, sp, "D1")
    rows = []
    for tf, F, lower in (("W", weekly(D), D), ("M", monthly(D), None)):
        F = F.iloc[1:-1]                                  # first and last periods can be partial
        if tf == "M":
            lower = weekly(D).iloc[1:-1]
        Zown, Zlow = htf_zones(F, tf), htf_zones(lower, "lower")
        o, h, l, c = (F[k].to_numpy(float) for k in ("open", "high", "low", "close"))
        cl = pd.DatetimeIndex(F["close_time_utc"]).as_unit("ns").asi8
        op = F.index.as_unit("ns").asi8
        for k in range(1, len(F) - 1):                    # C1 = k-1, C2 = k, C3 = k+1
            b_lo, b_hi = sorted((o[k - 1], c[k - 1]))
            if not (b_lo < c[k] < b_hi):
                continue
            for d, swept, ext in ((-1, h[k] > h[k - 1], h[k]), (1, l[k] < l[k - 1], l[k])):
                if not swept:
                    continue
                e = c[k]
                stop = ext + 2 * sp * (-d)
                mid = (h[k - 1] + l[k - 1]) / 2
                opp = l[k - 1] if d == -1 else h[k - 1]
                side = "long" if d == 1 else "short"
                row = {"pair": pair, "tf": tf, "t": F.index[k + 1], "dir": d,
                       "c3_close_ok": bool((c[k + 1] - c[k]) * d > 0),
                       "z_own": zone_tap(Zown, d, ext, int(op[k])), "z_low": zone_tap(Zlow, d, ext, int(op[k]))}
                for hold_n in (1, 2):
                    end = int(cl[min(k + hold_n, len(F) - 1)])
                    oc.hold = end - int(cl[k])
                    for name, tgt in (("T50", mid), ("OPP", opp)):
                        if (d == 1 and not (stop < e < tgt)) or (d == -1 and not (stop > e > tgt)):
                            row[f"{name}_{hold_n}"] = np.nan
                            continue
                        res = oc(side, e, stop, None, tgt, int(cl[k]), None)
                        row[f"{name}_{hold_n}"] = res["R"] if res and res["R"] is not None else np.nan
                        if hold_n == 1:
                            row[f"{name}_hit"] = res["hit_T2"] if res else np.nan
                            row[f"{name}_p"] = res["p_T2"] if res else np.nan
                rows.append(row)
    out = pd.DataFrame(rows)
    print(pair, len(out), out.groupby("tf").size().to_dict() if len(out) else {}, flush=True)
    return out


def report() -> int:
    d = pd.concat([pd.read_csv(OUT / f"v54_{p}.csv") for p in PAIRS if (OUT / f"v54_{p}.csv").exists()],
                  ignore_index=True)
    d["half"] = np.where(pd.to_datetime(d["t"], utc=True) < pd.Timestamp("2024-01-01", tz="UTC"), "a", "b")
    L = ["# Spec v54 result: CRT on weekly and monthly candles", "",
         "Spec: `docs/spec-v54-weekly-monthly-crt.md` (written before the run). Nine markets, Nov 2021 / mid-2022 - Nov "
         "2026. Entry at C3's open, stop beyond C2's extreme + 2 spreads, after spread.", ""]
    groups = {"all": lambda g: g, "tapped a zone (own TF)": lambda g: g[g["z_own"]],
              "tapped a zone (lower TF)": lambda g: g[g["z_low"]],
              "tapped either": lambda g: g[g["z_own"] | g["z_low"]],
              "tapped neither": lambda g: g[~(g["z_own"] | g["z_low"])]}
    works = []
    for tf in ("W", "M"):
        L += [f"## {'Weekly' if tf == 'W' else 'Monthly'} CRT", "",
              "| Setups | n | C3 closes the expected way | T50 hit vs chance (z) | T50 avg R, 1 / 2 candles | "
              "Opposite hit vs chance (z) | Opposite avg R, 1 / 2 candles | T50 R by half | Works |",
              "|---|---|---|---|---|---|---|---|---|"]
        x0 = d[d["tf"] == tf]
        for name, fn in groups.items():
            g = fn(x0)
            n = len(g)
            if not n:
                L.append(f"| {name} | 0 | | | | | | | |")
                continue
            cells = []
            for t in ("T50", "OPP"):
                gg = g[g[f"{t}_hit"].notna()]
                hit, p = gg[f"{t}_hit"].mean(), gg[f"{t}_p"].mean()
                z = (hit - p) / np.sqrt((gg[f"{t}_p"] * (1 - gg[f"{t}_p"])).sum()) * len(gg) if len(gg) else np.nan
                cells.append((hit, p, z, g[f"{t}_1"].mean(), g[f"{t}_2"].mean()))
            ha, hb = g[g["half"] == "a"]["T50_1"].mean(), g[g["half"] == "b"]["T50_1"].mean()
            ok = cells[0][2] >= 2 and cells[0][3] > 0 and ha > 0 and hb > 0
            ok_opp = cells[1][2] >= 2 and cells[1][3] > 0 and g[g["half"] == "a"]["OPP_1"].mean() > 0 \
                and g[g["half"] == "b"]["OPP_1"].mean() > 0
            if ok or ok_opp:
                works.append(f"{'Weekly' if tf == 'W' else 'Monthly'} CRT, {name}, "
                             + " and ".join(x for x, y in (("T50", ok), ("opposite side", ok_opp)) if y))
            f = lambda v: "—" if v != v else f"{v:+.2f}"
            L.append(f"| {name} | {n} | {g['c3_close_ok'].mean() * 100:.0f}% | "
                     f"{cells[0][0] * 100:.0f}% vs {cells[0][1] * 100:.0f}% ({cells[0][2]:+.1f}) | {f(cells[0][3])} / {f(cells[0][4])} | "
                     f"{cells[1][0] * 100:.0f}% vs {cells[1][1] * 100:.0f}% ({cells[1][2]:+.1f}) | {f(cells[1][3])} / {f(cells[1][4])} | "
                     f"{f(ha)} / {f(hb)} | {'**YES**' if (ok or ok_opp) else 'no'} |")
        L.append("")
    prim = any(w.startswith("Weekly CRT, all,") and "T50" in w for w in works)
    L += [f"**Primary (weekly CRT, all setups, T50, one week): {'WORKS' if prim else 'does not work'}.**", ""]
    L += ["Versions that meet the rule: " + ("; ".join(works) if works else "none") + "."]
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        run_pair(sys.argv[1]).to_csv(OUT / f"v54_{sys.argv[1]}.csv", index=False)
    else:
        sys.exit(report())
