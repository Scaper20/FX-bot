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


ONE_STEP = {"fee": 19.0, "phases": [Rules()], "funded": Rules(payout_days=14)}
# 2-Step Swift (Equity Edge rules page, read 29 Nov 2026): phase 1 8%, phase 2 5%, daily 4%, max loss 8% static,
# 2 days a phase, 1:30 FX / 1:10 metals; funded the same limits, 80% every 14 days. Fee $22 (propfirmsfinder, Jul 2026).
_TWO = dict(daily=0.04, trailing=0.08, static_max=True)
TWO_STEP = {"fee": 22.0, "phases": [Rules(target=0.08, **_TWO), Rules(target=0.05, **_TWO)],
            "funded": Rules(payout_days=14, **_TWO)}


def chain(trades: pd.DataFrame, plan: Plan, start=START, end=END, kind: dict = ONE_STEP) -> list[dict]:
    """Accounts one after another: the next is bought when one is lost, or the moment one is funded."""
    out, t0, n = [], start, 0
    while t0 < end:
        n += 1
        row, t, ok = {"account": n, "bought": t0, "phase_days": []}, t0, True
        for k, rules in enumerate(kind["phases"]):
            r = run(trades, rules, plan, t, horizon_days=max(1, (end - t).days))
            row["trades"] = row.get("trades", 0) + r["trades"]
            if r["result"] != "pass":
                row.update(result="open" if r["result"] == "open" else "fail", why=r["why"],
                           failed_in=f"phase {k + 1}" if len(kind["phases"]) > 1 else "",
                           ended=r.get("at"), days=round(((r.get("at") or end) - t0).total_seconds() / 86400, 1))
                ok = False
                break
            row["phase_days"].append(round((r["at"] - t).total_seconds() / 86400, 1))
            t = r["at"] + pd.Timedelta(seconds=1)
        if ok:                                         # funded: run it to the end of the period
            row.update(result="pass", why="", failed_in="", ended=t, days=round((t - t0).total_seconds() / 86400, 1))
            f = run(trades, kind["funded"], plan, t, horizon_days=max(1, (end - t).days))
            row.update(funded_paid=f.get("paid", 0.0), funded_payouts=f.get("payouts", 0),
                       funded_status="lost" if f["result"] == "fail" else "alive at the end",
                       funded_lost_on=f.get("at"))
        out.append(row)
        if row["result"] == "open":
            break
        t0 = row["ended"] + pd.Timedelta(seconds=1)    # buy the next account at once
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--candles")
    ap.add_argument("--start", default=str(START.date()))
    ap.add_argument("--end", default=str(END.date()))
    ap.add_argument("--kind", choices=["1step", "2step", "both"], default="1step")
    a = ap.parse_args()
    s0, e0 = pd.Timestamp(a.start, tz="UTC"), pd.Timestamp(a.end, tz="UTC")
    trades = load(a.files, a.candles)
    trades = trades[trades["strategy"].isin(PLAN)].reset_index(drop=True)
    kinds = {"1-Step Swift": ONE_STEP, "2-Step Swift": TWO_STEP}
    if a.kind != "both":
        kinds = {k: v for k, v in kinds.items() if k.startswith(a.kind[0])}
    rows = []
    for kname, kind in kinds.items():
        for name, (pairs, risk) in SETUPS.items():
            t = trades[trades["pair"].isin(pairs)].reset_index(drop=True)
            d = pd.DataFrame(chain(t, Plan(risk, PLAN), s0, e0, kind)).assign(setup=name, kind=kname)
            rows.append(d)
            passed, fee = d[d.result == "pass"], kind["fee"]
            paid = passed["funded_paid"].sum() if len(passed) else 0.0
            print(f"\n=== {kname} | {name}: {len(d)} accounts (${fee * len(d):.0f} fees), {len(passed)} funded, "
                  f"{(d.result == 'fail').sum()} lost, {(d.result == 'open').sum()} running at the end; "
                  f"funded paid ${paid:,.0f}")
            for r in d.itertuples():
                end = r.ended.strftime("%d %b") if isinstance(r.ended, pd.Timestamp) else "running"
                ph = " + ".join(f"{x:g}" for x in r.phase_days)
                extra = ""
                if r.result == "pass":
                    lost = f" ({r.funded_lost_on:%d %b})" if isinstance(r.funded_lost_on, pd.Timestamp) else ""
                    extra = (f" -> funded: ${r.funded_paid:,.0f} in {int(r.funded_payouts)} payout(s), "
                             f"{r.funded_status}{lost}")
                print(f"  #{r.account:<2} bought {r.bought:%d %b %H:%M} -> {r.result:4s} {r.why:8s} {r.failed_in:7s} "
                      f"{end:>8s} after {r.days:5.1f} days (phases {ph or '-'}), {r.trades} trades{extra}")
    pd.concat(rows).to_csv(ROOT / "backtest" / "out" / "prop_chain.csv", index=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
