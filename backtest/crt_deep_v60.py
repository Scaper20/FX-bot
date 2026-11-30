"""Spec v60 Phase 2/3 for CRT: rule changes applied to the live-scanner replay (live option choice, Jun 2022 - Nov 2026,
8 pairs), judged by the v60 rule. Cost cap and 1-candle-only were added after seeing the replay breakdown (post-hoc).

    python -m backtest.crt_deep_v60      -> backtest/reports/crt_deep_v60.md
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.irl_fvg_v49 import market  # noqa: E402

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "crt_deep_v60.md"
SETS = {"main": ("GBPUSD", "XAUUSD"), "fresh": ("EURUSD",), "other": ("USDCHF", "GBPAUD", "AUDJPY", "EURNZD", "EURCAD")}


def load():
    R = pd.read_csv(OUT / "v47_trades_replay.csv")
    F = R[R.order_placed.astype(bool) & (R.status == "filled") & R.R.notna() & R.exit_time.notna()
          & (R.strategy == "crt")].copy()
    F["sp"] = F.pair.map(lambda p: market(p)["spread"])
    F["ss"] = F.sp / (F.entry - F.stop).abs()
    F["year"] = pd.to_datetime(F.first_seen, utc=True).dt.year
    F["set"] = F.pair.map({p: s for s, ps in SETS.items() for p in ps})
    F["k"] = F.id.str.split("-").str[3]
    o = F.option.str.split("-", expand=True)
    F["etf"], F["trig"], F["etype"], F["stype"], F["mgmt"] = o[0], o[1], o[2], o[3], o[4]
    F["dup"] = F.duplicated(["pair", "direction", "fill_time", "entry"], keep="first")
    return F


def st(g):
    return {"n": len(g), "avg": g.R.mean() if len(g) else np.nan, "tot": g.R.sum()}


def judge(base, new):
    ok = True
    cells = []
    for k in SETS:
        a, b = st(base[base.set == k]), st(new[new.set == k])
        ok &= b["n"] >= 20 and b["avg"] >= a["avg"]
        cells.append(b)
    for m in (lambda x: x.year < 2024, lambda x: x.year >= 2024):
        a, b = st(base[m(base)]), st(new[m(new)])
        ok &= b["n"] > 0 and b["avg"] >= a["avg"]
        cells.append(b)
    A, B = st(base), st(new)
    ok &= B["avg"] - A["avg"] >= 0.05 and B["tot"] >= A["tot"] and B["n"] >= A["n"] / 2
    xa, xb = base.R, new.R
    t = (xb.mean() - xa.mean()) / np.sqrt(xa.var() / len(xa) + xb.var() / len(xb))
    return cells + [B], t, ok


def main():
    F = load()
    f = lambda x: f"{x['n']} · {x['avg']:+.2f} · {x['tot']:+.1f}" if x["n"] else "0"
    base = F
    changes = {
        "show each order once (drop duplicate k1/k2 orders)": ~F.dup,
        "skip options with spread > 30% of the risk (post-hoc)": F.ss <= 0.30,
        "skip options with spread > 20% of the risk (post-hoc)": F.ss <= 0.20,
        "1-candle ranges only (k1) (post-hoc)": F.k == "k1",
        "M1 management only (no half-off + breakeven)": F.mgmt.str.startswith("M1"),
        "M5 entries only": F.etf == "M5",
        "M15 entries only": F.etf == "M15",
        "S2 stop only": F.stype == "S2",
        "no S1a stop": F.stype != "S1a",
        "no E1 (market) entry": F.etype != "E1",
    }
    L = ["# Spec v60: CRT rule changes on the live-scanner replay", "",
         "Live option choice (ranked by the card history), Jun 2022 - Nov 2026, 8 pairs, after spread. Sets: main "
         "GBP/USD + gold, fresh EUR/USD, other five pairs. Changes act as filters on the trades the live rules took (the "
         "next-best option is not substituted). Cells: trades · avg R · total R.", "",
         "| Change | Main | Fresh | Other | Before 2024 | From 2024 | All | t | Pass |", "|---|---|---|---|---|---|---|---|---|"]
    a = [st(base[base.set == k]) for k in SETS] + [st(base[base.year < 2024]), st(base[base.year >= 2024]), st(base)]
    L.append("| **live** | " + " | ".join(f(x) for x in a) + " | | |")
    passes = []
    for name, m in changes.items():
        cells, t, ok = judge(base, F[m])
        if ok:
            passes.append(name)
        L.append(f"| {name} | " + " | ".join(f(x) for x in cells) + f" | {t:+.1f} | {'**YES**' if ok else 'no'} |")
    L += ["", "By spread share of the risk (all trades):", "", "| Spread / risk | Trades · avg R · total |", "|---|---|"]
    for b, g in F.groupby(pd.cut(F.ss, [0, .05, .1, .15, .2, .3, 10]), observed=True):
        L.append(f"| {b} | {f(st(g))} |")
    L += ["", "**Passes:** " + (", ".join(passes) if passes else "none")]
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
