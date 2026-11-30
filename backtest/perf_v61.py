"""Performance of every strategy under the current live rules (engine v2.13), from a replay of the live scanner on the
8 live pairs, compared with the same replay under the rules before spec v60 (spec v47 replay, engine v2.7-v2.11).

    python -m backtest.perf_v61      -> backtest/reports/perf_v61.md

Trades = orders the live rules recommended that filled (paused strategies: the orders they would have placed, shown
for information). R after the spreads.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "perf_v61.md"
NAMES = {"ore_poi": "Ore's model", "irl_erl": "IRL/ERL", "lingard": "Lingard", "crt": "CRT", "toni": "Toni (paused)",
         "smc_ob": "Order block (paused)"}
ACTIVE = ("ore_poi", "irl_erl", "lingard", "crt")
PAIRS = ("GBPUSD", "XAUUSD", "EURUSD", "USDCHF", "GBPAUD", "AUDJPY", "EURNZD", "EURCAD")


def load_replay() -> pd.DataFrame:
    """All spec v61 replay parts (run in date chunks); a card seen in two chunks counts once, at its first sight."""
    d = pd.concat([pd.read_csv(p) for p in sorted(OUT.glob("v61_replay_*.csv"))], ignore_index=True)
    d["_t"] = pd.to_datetime(d["first_seen"], utc=True, format="mixed")
    return d.sort_values("_t").drop_duplicates(["pair", "id"]).drop(columns="_t").reset_index(drop=True)


def trades(path_or_df, paused_as_info=True):
    d = path_or_df if isinstance(path_or_df, pd.DataFrame) else pd.read_csv(path_or_df)
    placed = d["order_placed"].astype(bool)
    if paused_as_info and "actionable" in d:
        placed |= d["strategy"].isin(["toni", "smc_ob"]) & d["actionable"].astype(bool)
    t = d[placed & (d["status"] == "filled") & d["R"].notna() & d["exit_time"].notna()].copy()
    t["time"] = pd.to_datetime(t["fill_time"], utc=True, format="mixed")
    t["year"] = t["time"].dt.year
    return t.sort_values("time")


def summ(g):
    if not len(g):
        return {"n": 0}
    r = g.sort_values("time")["R"].to_numpy()
    eq = np.cumsum(r)
    dd = float(np.max(np.maximum.accumulate(np.r_[0, eq]) - np.r_[0, eq]))
    run = best = 0
    for x in r:
        run = run + 1 if x < 0 else 0
        best = max(best, run)
    return {"n": len(r), "win": (r > 0).mean() * 100, "avg": r.mean(), "tot": r.sum(), "dd": dd, "run": best}


def row(name, s):
    if not s["n"]:
        return f"| {name} | 0 | | | | | |"
    return (f"| {name} | {s['n']} | {s['win']:.0f}% | {s['avg']:+.2f} | {s['tot']:+.1f} | {s['dd']:.1f} | "
            f"{s['run']} |")


def main():
    new = trades(load_replay())
    old = trades(OUT / "v47_trades_replay.csv")
    lo = new["time"].min().normalize()
    old = old[old["time"] >= lo]
    span = f"{new['time'].min():%d %b %Y} - {new['time'].max():%d %b %Y}"
    H = ["| Strategy | Trades | Win | Avg R | Total R | Worst drawdown (R) | Worst losing run |", "|---|---|---|---|---|---|---|"]
    L = ["# Performance of every strategy under the current live rules (engine v2.13)", "",
         f"Replay of the live scanner, every 15 minutes, 8 live pairs, {span}; same tracker as live, after spreads. "
         "Old rules = the spec v47 replay (before spec v60) over the same dates.", "",
         "## Now (engine v2.13)", ""] + H
    for s in NAMES:
        L.append(row(NAMES[s], summ(new[new["strategy"] == s])))
    act = new[new["strategy"].isin(ACTIVE)]
    L.append(row("**All active strategies**", summ(act)))
    L.append(row("Prop plan (Ore's model + IRL/ERL)", summ(new[new["strategy"].isin(["ore_poi", "irl_erl"])])))
    L += ["", "## Before spec v60 (old rules, same dates)", ""] + H
    for s in NAMES:
        L.append(row(NAMES[s].replace(" (paused)", ""), summ(old[old["strategy"] == s])))
    L.append(row("**All six strategies (as live before)**", summ(old)))
    L += ["", "## Active strategies by year", "", "| Year | " + " | ".join(NAMES[s] for s in ACTIVE) + " | All active |",
          "|---|" + "---|" * (len(ACTIVE) + 1)]
    f = lambda s: f"{s['n']} · {s['avg']:+.2f} · {s['tot']:+.1f}" if s["n"] else "—"
    for y in sorted(new["year"].unique()):
        g = new[new["year"] == y]
        L.append(f"| {y} | " + " | ".join(f(summ(g[g["strategy"] == s])) for s in ACTIVE) + f" | "
                 f"{f(summ(g[g['strategy'].isin(ACTIVE)]))} |")
    L += ["", "## Active strategies by pair", "", "| Pair | " + " | ".join(NAMES[s] for s in ACTIVE) + " | All active |",
          "|---|" + "---|" * (len(ACTIVE) + 1)]
    for p in PAIRS:
        g = new[new["pair"] == p]
        L.append(f"| {p} | " + " | ".join(f(summ(g[g["strategy"] == s])) for s in ACTIVE) + f" | "
                 f"{f(summ(g[g['strategy'].isin(ACTIVE)]))} |")
    big = act.sort_values("R", ascending=False)
    L += ["", f"Biggest 5 winners of the active strategies: {', '.join(f'{r:+.1f}R' for r in big['R'].head(5))}; "
          f"without them: {summ(big.iloc[5:])['avg']:+.2f}R a trade, {big['R'].iloc[5:].sum():+.1f}R total."]
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
