"""Spec v56 (docs/spec-v56-crt-htf-bias.md): weekly / monthly CRT as a direction bias for the third candle.

    python -m backtest.crt_bias_v56      -> backtest/reports/crt_bias_v56.md
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.irl_fvg_v49 import market  # noqa: E402
from engine.candles import clean, load_m1_csv, resample  # noqa: E402
from engine.htf_bias import monthly, weekly  # noqa: E402

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "crt_bias_v56.md"
NAMES = {"crt": "CRT", "smc_ob": "Order block", "irl_erl": "IRL/ERL", "toni": "Toni", "lingard": "Lingard",
         "ore_poi": "Ore's model"}
REPLAY_SETS = {"main": ("GBPUSD", "XAUUSD"), "fresh": ("EURUSD",),
               "other": ("USDCHF", "GBPAUD", "AUDJPY", "EURNZD", "EURCAD")}
BT_SETS = {"main": ("GBPUSD", "XAUUSD"), "fresh": ("EURUSD", "XAGUSD"),
           "other": ("USDCHF", "GBPAUD", "AUDJPY", "EURNZD", "EURCAD")}


def crt_bias(F: pd.DataFrame) -> pd.DataFrame:
    """Per C3 period: start (C2's close), end (C3's close), CRT direction (+1 up / -1 down)."""
    o, h, l, c = (F[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    cl = pd.DatetimeIndex(F["close_time_utc"]).as_unit("ns").asi8
    rows = []
    for k in range(1, len(F) - 1):
        b_lo, b_hi = sorted((o[k - 1], c[k - 1]))
        if not (b_lo < c[k] < b_hi):
            continue
        up, dn = l[k] < l[k - 1], h[k] > h[k - 1]
        if up == dn:                                     # both sides or neither: no bias
            continue
        rows.append((int(cl[k]), int(cl[k + 1]), 1 if up else -1))
    return pd.DataFrame(rows, columns=["start", "end", "dir"])


def lookup(B: pd.DataFrame, t: np.ndarray) -> np.ndarray:
    out = np.zeros(len(t), dtype=int)
    for s, e, d in B.itertuples(index=False):
        out[(t >= s) & (t < e)] = d
    return out


_bias = {}


def biases(pair):
    if pair not in _bias:
        m1, _ = clean(load_m1_csv(ROOT / market(pair)["file"]))
        D = resample(m1, "D1", "utc0")
        _bias[pair] = (crt_bias(weekly(D).iloc[1:]), crt_bias(monthly(D).iloc[1:]))
    return _bias[pair]


def attach(d: pd.DataFrame, tcol: str) -> pd.DataFrame:
    parts = []
    for pair, g in d.groupby("pair"):
        W, M = biases(pair)
        t = g[tcol].to_numpy(np.int64)
        parts.append(g.assign(wcrt=lookup(W, t), mcrt=lookup(M, t)))
    return pd.concat(parts, ignore_index=True)


def st(g):
    return {"n": len(g), "win": (g["R"] > 0).mean() * 100 if len(g) else np.nan,
            "avg": g["R"].mean() if len(g) else np.nan, "tot": g["R"].sum() if len(g) else 0.0}


def section(d: pd.DataFrame, sets: dict, title: str, strategies) -> tuple[list, list]:
    d = d.assign(set=d["pair"].map({p: s for s, ps in sets.items() for p in ps}))
    f = lambda x: f"{x['n']} · {x['win']:.0f}% · {x['avg']:+.2f} · {x['tot']:+.1f}R" if x["n"] else "0"
    L = [f"## {title}", "", "Cells: trades · win rate · avg R · total R (all sets together).", "",
         "| Strategy | Filter | All | Kept | Skipped | Passes |", "|---|---|---|---|---|---|"]
    passes = []
    for s in strategies:
        g0 = d[d["strategy"] == s]
        if not len(g0):
            continue
        base = {k: st(g0[g0["set"] == k]) for k in sets}
        w, m = g0["wcrt"] * g0["dir"], g0["mcrt"] * g0["dir"]
        filters = {"weekly CRT, not against": w >= 0, "weekly CRT, with only": w > 0,
                   "monthly CRT, not against": m >= 0, "monthly CRT, with only": m > 0,
                   "weekly + monthly CRT agree, with only": (w > 0) & (m > 0)}
        for name, keep in filters.items():
            g = g0[keep]
            new = {k: st(g[g["set"] == k]) for k in sets}
            counted = [k for k in sets if base[k]["n"] and new[k]["n"]]
            ok = len(counted) >= 2 and all(new[k]["avg"] >= base[k]["avg"] for k in counted)
            if "not against" in name:
                ok = ok and new["main"]["n"] >= base["main"]["n"] / 2
            if ok:
                passes.append((NAMES[s], name, {k: (base[k]["avg"], new[k]["avg"], base[k]["n"], new[k]["n"]) for k in sets}))
            L.append(f"| {NAMES[s]} | {name} | {f(st(g0))} | {f(st(g))} | {f(st(g0[~keep]))} | "
                     f"{'**YES**' if ok else 'no'} |")
    return L + [""], passes


def report() -> int:
    r = pd.read_csv(OUT / "v47_trades_replay.csv")
    r = r[r["order_placed"].astype(bool) & (r["status"] == "filled") & r["R"].notna() & r["exit_time"].notna()].copy()
    r["t"] = pd.to_datetime(r["first_seen"], utc=True).astype("datetime64[ns, UTC]").astype("int64")
    r["dir"] = np.where(r["direction"] == "long", 1, -1)
    r = attach(r, "t")
    b = pd.concat([pd.read_csv(OUT / f"v51_{p}.csv") for ps in BT_SETS.values() for p in ps], ignore_index=True)
    b = b[~b["ranging"].astype(bool) & b["old"].astype(bool)]
    b = attach(b, "t_dec")
    act = (r["wcrt"] != 0).mean() * 100, (r["mcrt"] != 0).mean() * 100
    L = ["# Spec v56 result: weekly / monthly CRT as a direction bias for the third candle", "",
         "Spec: `docs/spec-v56-crt-htf-bias.md` (written before the run). After spread.", "",
         f"A weekly CRT bias was active for {act[0]:.0f}% of replay trades, a monthly one for {act[1]:.0f}%.", ""]
    s1, p1 = section(r, REPLAY_SETS, "Live-scanner replay (Jun 2022 - Nov 2026, 8 pairs; sets main GBP/USD + gold, "
                     "fresh EUR/USD, other five pairs)", NAMES)
    s2, p2 = section(b, BT_SETS, "Backtest trades, smart-money strategies (main GBP/USD + gold, fresh EUR/USD + "
                     "silver, other five pairs)", [k for k in NAMES if k != "crt"])
    L += s1 + s2 + ["## Filters that pass", ""]
    allp = [("replay", *x) for x in p1] + [("backtest", *x) for x in p2]
    if allp:
        L += ["| Trades | Strategy | Filter | Main avg R (n) | Fresh | Other |", "|---|---|---|---|---|---|"]
        for src, s, name, v in allp:
            c = lambda k: f"{v[k][0]:+.2f} → {v[k][1]:+.2f} ({v[k][2]}→{v[k][3]})" if v[k][3] else "0"
            L.append(f"| {src} | {s} | {name} | {c('main')} | {c('fresh')} | {c('other')} |")
    else:
        L.append("None.")
    prim = [x for x in p1 if x[1] == "weekly CRT, not against"]
    L += ["", "**Primary (weekly CRT, not against, replay): passes for "
          + (", ".join(x[0] for x in prim) if prim else "no strategy") + ".**"]
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(report())
