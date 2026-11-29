"""Spec v35 (docs/spec-v35-risk-management.md): risk management for the prop plan, 1-Step and 2-Step Swift 5K.

    python -m backtest.risk_v35 --candles DIR REPLAY.csv [...]  -> backtest/out/v35_risk.csv + verdict
"""
from __future__ import annotations

import argparse
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.prop_sim import Plan, Rules, funded_value, load, run  # noqa: E402

PLAN = ("ore_poi", "irl_erl")
PAIRS = ("GBPUSD", "XAUUSD", "EURUSD", "USDCHF", "GBPAUD", "AUDJPY", "EURNZD", "EURCAD")
START, END = pd.Timestamp("2022-06-01", tz="UTC"), pd.Timestamp("2026-11-18", tz="UTC")
HALF = pd.Timestamp("2024-01-01", tz="UTC")
HORIZON = 365
_TWO = dict(daily=0.04, trailing=0.08, static_max=True)
ACCOUNTS = {
    "1-Step": {"fee": 19.0, "phases": [Rules()], "funded": Rules()},
    "2-Step": {"fee": 22.0, "phases": [Rules(target=0.08, **_TWO), Rules(target=0.05, **_TWO)],
               "funded": Rules(**_TWO)},
}
VARIANTS = {
    "base": {}, "open1": {"max_open": 1}, "open2": {"max_open": 2}, "daystop": {"daily_stop": 1e-9},
    "halve": {"dd_halve": 0.025}, "taper": {"taper": True}, "halve+taper": {"dd_halve": 0.025, "taper": True},
    "open2+halve": {"max_open": 2, "dd_halve": 0.025},
}
_T: dict = {}


def challenge(trades, acct, plan, s0):
    """One account from s0: every phase in turn within HORIZON days. Returns (result, days to funded or None)."""
    t, end = s0, s0 + pd.Timedelta(days=HORIZON)
    for rules in acct["phases"]:
        left = (end - t).days
        if left < 1:
            return "open", None
        r = run(trades, rules, plan, t, horizon_days=left)
        if r["result"] != "pass":
            return r["result"], None
        t = r["at"] + pd.Timedelta(seconds=1)
    return "pass", (t - s0).total_seconds() / 86400


def _one(args):
    aname, risk, vname = args
    t, acct = _T["t"], ACCOUNTS[aname]
    plan = Plan(risk, PLAN, **VARIANTS[vname])
    first = t["fill"].min().floor("D")
    starts = pd.date_range(first - pd.Timedelta(days=first.dayofweek), END - pd.Timedelta(days=HORIZON), freq="7D")
    res = [(s, *challenge(t, acct, plan, s)) for s in starts]
    d = pd.DataFrame(res, columns=["start", "result", "days"])
    f = funded_value(t, acct["funded"], plan)
    p = (d.result == "pass").mean()
    h1, h2 = d[d.start < HALF], d[d.start >= HALF]
    return {"account": aname, "risk": risk, "variant": vname, "starts": len(d), "pass": round(p, 3),
            "fail": round((d.result == "fail").mean(), 3), "open": round((d.result == "open").mean(), 3),
            "median_days": round(float(d.loc[d.result == "pass", "days"].median()), 0) if p else np.nan,
            "pass_h1": round((h1.result == "pass").mean(), 3), "pass_h2": round((h2.result == "pass").mean(), 3),
            "funded_avg_paid": f["funded_avg_paid"], "funded_breached": f["funded_breached"],
            "value_per_account": round(p * f["funded_avg_paid"] - acct["fee"], 1)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--candles")
    a = ap.parse_args()
    t = load(a.files, a.candles)
    t = t[t["strategy"].isin(PLAN) & t["pair"].isin(PAIRS) & (t["fill"] >= START) & (t["fill"] < END)]
    t = t.reset_index(drop=True)
    print(f"{len(t)} trades, {t['fill'].min().date()} -> {t['fill'].max().date()}")
    jobs = [(acc, r, v) for acc in ACCOUNTS for r in (0.01, 0.015) for v in VARIANTS]
    with Pool(4, initializer=_T.update, initargs=({"t": t},)) as pool:
        d = pd.DataFrame(pool.map(_one, jobs))
    d.to_csv(ROOT / "backtest" / "out" / "v35_risk.csv", index=False)
    print(d.to_string(index=False), "\n")
    chosen = {}
    for (acc, risk), g in d.groupby(["account", "risk"]):
        b = g[g.variant == "base"].iloc[0]
        ok = g[(g.variant != "base") & (g["pass"] >= b["pass"] + 0.05) & (g.pass_h1 >= b.pass_h1)
               & (g.pass_h2 >= b.pass_h2) & (g.funded_avg_paid >= 0.9 * b.funded_avg_paid)]
        pick = ok.sort_values("pass", ascending=False).iloc[0] if len(ok) else b
        chosen[(acc, risk)] = pick
        print(f"{acc} {risk:.1%}: qualifying {list(ok.variant) or 'none'} -> {pick.variant} "
              f"(pass {pick['pass']:.1%}, halves {pick.pass_h1:.1%}/{pick.pass_h2:.1%}, funded ${pick.funded_avg_paid})")
    for acc in ACCOUNTS:
        lo, hi = chosen[(acc, 0.01)], chosen[(acc, 0.015)]
        better = (lo["pass"] >= hi["pass"] + 0.05) and lo.pass_h1 >= hi.pass_h1 and lo.pass_h2 >= hi.pass_h2
        print(f"{acc}: risk {'1.0% beats 1.5% -> change the default' if better else '1.5% stays'} "
              f"(1.0% {lo['pass']:.1%} vs 1.5% {hi['pass']:.1%})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
