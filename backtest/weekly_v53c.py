"""Spec v53 Part C: weekly / monthly filters on the live-scanner replay (all six strategies incl. CRT), with the
skipped trades reported on their own.   python -m backtest.weekly_v53c   -> backtest/reports/weekly_v53c.md"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.irl_fvg_v49 import market  # noqa: E402
from backtest.weekly_v53 import NAMES, SIGS  # noqa: E402
from engine.candles import clean, load_m1_csv, resample  # noqa: E402
from engine.htf_bias import monthly, signals, weekly  # noqa: E402

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "weekly_v53c.md"
SETS = {"main": ("GBPUSD", "XAUUSD"), "fresh": ("EURUSD",),
        "other": ("USDCHF", "GBPAUD", "AUDJPY", "EURNZD", "EURCAD")}
STRATS = ("crt", "smc_ob", "irl_erl", "toni", "lingard", "ore_poi")
SNAME = {"crt": "CRT", "smc_ob": "Order block", "irl_erl": "IRL/ERL", "toni": "Toni", "lingard": "Lingard",
         "ore_poi": "Ore's model"}


def trades() -> pd.DataFrame:
    d = pd.read_csv(OUT / "v47_trades_replay.csv")
    d = d[d["order_placed"].astype(bool) & (d["status"] == "filled") & d["R"].notna() & d["exit_time"].notna()].copy()
    d["t"] = pd.to_datetime(d["first_seen"], utc=True).astype("datetime64[ns, UTC]").astype("int64")
    d["dir"] = np.where(d["direction"] == "long", 1, -1)
    parts = []
    for pair, g in d.groupby("pair"):
        m1, _ = clean(load_m1_csv(ROOT / market(pair)["file"]))
        D = resample(m1, "D1", "utc0")
        g = g.copy()
        for tf, F, wu in (("W", weekly(D), 20), ("M", monthly(D), 6)):
            s = signals(F.iloc[1:-1], warmup=wu)
            ct = pd.DatetimeIndex(s["close_time_utc"]).as_unit("ns").asi8
            i = np.searchsorted(ct, g["t"].to_numpy(np.int64), side="right") - 1
            for name in SIGS:
                v = s[name].to_numpy()
                g[f"{tf}_{name}"] = np.where(i >= 0, v[np.clip(i, 0, None)], 0)
        parts.append(g)
        print(pair, len(g), flush=True)
    out = pd.concat(parts, ignore_index=True)
    out["set"] = out["pair"].map({p: s for s, ps in SETS.items() for p in ps})
    return out


def st(g):
    return {"n": len(g), "avg": g["R"].mean() if len(g) else np.nan, "tot": g["R"].sum() if len(g) else 0.0,
            "win": (g["R"] > 0).mean() * 100 if len(g) else np.nan}


def report(d: pd.DataFrame) -> int:
    g4 = lambda x: f"{x['n']} · {x['win']:.0f}% · {x['avg']:+.2f} · {x['tot']:+.1f}R" if x["n"] else "0"
    L = ["# Spec v53 Part C: weekly / monthly direction on the live-scanner replay, incl. CRT", "",
         "Trades: live-scanner replay (spec v47), orders placed and filled, Jun 2022 - Nov 2026. Sets: main GBP/USD + "
         "gold, fresh EUR/USD, other = USD/CHF, GBP/AUD, AUD/JPY, EUR/NZD, EUR/CAD. After spread.", "",
         "## The primary (weekly structure) and monthly structure, 'not against': what is kept and what is skipped", "",
         "Cells: trades · win rate · avg R · total R (all sets together).", "",
         "| Strategy | Filter | All trades | Kept | **Skipped** | Passes (per-set rule) |", "|---|---|---|---|---|---|"]
    passes = []
    for s in STRATS:
        g0 = d[d["strategy"] == s]
        base = {k: st(g0[g0["set"] == k]) for k in SETS}
        for tf in ("W", "M"):
            for sig in SIGS:
                col = g0[f"{tf}_{sig}"] * g0["dir"]
                for mode, keep in (("not against", col >= 0), ("with only", col > 0)):
                    g = g0[keep]
                    new = {k: st(g[g["set"] == k]) for k in SETS}
                    counted = [k for k in SETS if base[k]["n"] and new[k]["n"]]
                    ok = len(counted) >= 2 and all(new[k]["avg"] >= base[k]["avg"] for k in counted) \
                        and new["main"]["n"] >= base["main"]["n"] / 2
                    if ok:
                        passes.append((s, tf, sig, mode, base, new, st(g0[~keep])))
                    if sig == "structure" and mode == "not against":
                        L.append(f"| {SNAME[s]} | {'Weekly' if tf == 'W' else 'Monthly'} structure | {g4(st(g0))} | "
                                 f"{g4(st(g))} | **{g4(st(g0[~keep]))}** | {'**YES**' if ok else 'no'} |")
    L += ["", "## Every filter that passes the per-set rule", ""]
    if passes:
        L += ["| Strategy | Filter | Main avg R | Fresh | Other | Skipped trades (n · win · avg · total) |",
              "|---|---|---|---|---|---|"]
        for s, tf, sig, mode, base, new, sk in passes:
            c = lambda k: f"{base[k]['avg']:+.2f} → {new[k]['avg']:+.2f} ({base[k]['n']}→{new[k]['n']})" if new[k]["n"] else "0"
            L.append(f"| {SNAME[s]} | {'Weekly' if tf == 'W' else 'Monthly'} {NAMES[sig]}, {mode} | {c('main')} | "
                     f"{c('fresh')} | {c('other')} | {g4(sk)} |")
    else:
        L.append("None.")
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    t = trades()
    t.to_csv(OUT / "v53c_trades.csv", index=False)
    sys.exit(report(t))
