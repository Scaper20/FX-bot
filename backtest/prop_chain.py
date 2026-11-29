"""Back-to-back prop challenges (Ore, 29 Nov 2026): buy one Equity Edge 5K 1-Step account, and the moment it is
passed or lost, buy the next. Played on the live scanner's replayed trades (Ore's model + IRL/ERL), one account at a
time, from START to END. Each passed account then runs as a funded account to END (payouts every 14 days, 80%).

    python -m backtest.prop_chain --candles DIR REPLAY.csv [...]  -> backtest/out/prop_chain.csv + printed tables
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.prop_sim import Plan, Rules, load, run  # noqa: E402

START, END = pd.Timestamp("2025-01-01", tz="UTC"), pd.Timestamp("2026-01-01", tz="UTC")
FEE = 19.0
PLAN = ("ore_poi", "irl_erl")
LIVE8 = ("GBPUSD", "XAUUSD", "EURUSD", "USDCHF", "GBPAUD", "AUDJPY", "EURNZD", "EURCAD")
SETUPS = {
    "8 live pairs, 1.5% risk (site default)": (LIVE8, 0.015),
    "8 live pairs, 1.0% risk": (LIVE8, 0.010),
    "GBP/USD + gold only, 1.5% risk": (("GBPUSD", "XAUUSD"), 0.015),
}


def chain(trades: pd.DataFrame, plan: Plan, start=START, end=END) -> list[dict]:
    rules, funded = Rules(), Rules(payout_days=14)
    out, t0, n = [], start, 0
    while t0 < end:
        n += 1
        r = run(trades, rules, plan, t0, horizon_days=max(1, (end - t0).days))
        row = {"account": n, "bought": t0, "result": r["result"], "why": r["why"], "trades": r["trades"]}
        if r["result"] == "open":                      # still running on 31 Dec
            row.update(ended=None, days=(end - t0).days)
            out.append(row)
            break
        row.update(ended=r["at"], days=round((r["at"] - t0).total_seconds() / 86400, 1))
        if r["result"] == "pass":                      # the funded account, run to the end of the year
            f = run(trades, funded, plan, r["at"], horizon_days=max(1, (end - r["at"]).days))
            row.update(funded_paid=f.get("paid", 0.0), funded_payouts=f.get("payouts", 0),
                       funded_status="lost" if f["result"] == "fail" else "alive on 31 Dec",
                       funded_lost_on=f.get("at"))
        out.append(row)
        t0 = r["at"] + pd.Timedelta(seconds=1)         # buy the next account at once
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--candles")
    a = ap.parse_args()
    trades = load(a.files, a.candles)
    trades = trades[trades["strategy"].isin(PLAN)].reset_index(drop=True)
    rows = []
    for name, (pairs, risk) in SETUPS.items():
        t = trades[trades["pair"].isin(pairs)].reset_index(drop=True)
        res = chain(t, Plan(risk, PLAN))
        d = pd.DataFrame(res).assign(setup=name)
        rows.append(d)
        done = d[d.result != "open"]
        passed = d[d.result == "pass"]
        print(f"\n=== {name}: {len(d)} accounts bought (${FEE * len(d):.0f} in fees), {len(passed)} passed, "
              f"{(d.result == 'fail').sum()} lost, {(d.result == 'open').sum()} still running on 31 Dec")
        for r in d.itertuples():
            end = r.ended.strftime("%d %b") if isinstance(r.ended, pd.Timestamp) else "still running"
            extra = ""
            if r.result == "pass":
                extra = (f" -> funded: ${r.funded_paid:,.0f} paid in {int(r.funded_payouts)} payout(s), "
                         f"{r.funded_status}"
                         + (f" ({r.funded_lost_on:%d %b})" if isinstance(r.funded_lost_on, pd.Timestamp) else ""))
            print(f"  #{r.account:<2} bought {r.bought:%d %b %H:%M} -> {r.result:4s} {r.why:8s} {end:>13s} "
                  f"after {r.days:5.1f} days, {r.trades} trades{extra}")
        if len(passed):
            print(f"  passed in {passed.days.min():.0f}-{passed.days.max():.0f} days (median {passed.days.median():.0f}); "
                  f"lost accounts lasted {done[done.result == 'fail'].days.median():.0f} days (median)")
    pd.concat(rows).to_csv(ROOT / "backtest" / "out" / "prop_chain.csv", index=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
