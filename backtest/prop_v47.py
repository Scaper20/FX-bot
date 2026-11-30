"""Spec v47 (docs/spec-v47-prop-rerun.md): prop simulations for every strategy with the current settings.

    python -m backtest.prop_v47 build REPLAY_2022_24.csv [...]   -> backtest/out/v47_trades_replay.csv
    python -m backtest.prop_v47 run                               -> backtest/out/v47_prop.csv + v47_chain.csv
"""
from __future__ import annotations

import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.prop_sim import Plan, funded_value, load  # noqa: E402
from backtest.risk_v35 import ACCOUNTS, END, HALF, HORIZON, PAIRS, challenge  # noqa: E402

OUT = ROOT / "backtest" / "out"
SCR = Path("/tmp/claude-0/-home-user/691045ae-5088-5ba2-a252-fe1f781791fa/scratchpad")
SETS = {"CRT": ("crt",), "Order block": ("smc_ob",), "IRL/ERL": ("irl_erl",), "Toni": ("toni",),
        "Lingard": ("lingard",), "Ore's model": ("ore_poi",), "Current plan (Ore's model + IRL/ERL)": ("ore_poi", "irl_erl"),
        "All six": ("crt", "smc_ob", "irl_erl", "toni", "lingard", "ore_poi"),
        "Smart-money five": ("smc_ob", "irl_erl", "toni", "lingard", "ore_poi"),
        "Ore's model + IRL/ERL + Lingard": ("ore_poi", "irl_erl", "lingard")}
VARIANTS = {"base": {}, "open1": {"max_open": 1}, "halve+taper": {"dd_halve": 0.025, "taper": True}}
FILTER = {"smc_ob": ("H4", "ore_30"), "lingard": ("D1", "ore_20"), "ore_poi": ("D1", "fit_20")}   # engine v2.7
_T: dict = {}


def _ranging(d: pd.DataFrame) -> pd.Series:
    """Spec v46 flags at each setup's first sighting, for the strategies with a live ranging filter."""
    out = pd.Series(False, index=d.index)
    t = pd.to_datetime(d["first_seen"], utc=True)
    for pair in d["pair"].unique():
        f = pd.read_csv(OUT / f"rt46_{pair}.csv")
        f["known"] = pd.to_datetime(f["known"], utc=True)
        for st, (tf, col) in FILTER.items():
            m = (d["pair"] == pair) & (d["strategy"] == st)
            if not m.any():
                continue
            x = f[f["tf"] == tf].sort_values("known").reset_index(drop=True)
            i = x["known"].searchsorted(t[m], side="right") - 1
            out[m] = np.where(i >= 0, x[col].to_numpy()[np.clip(i, 0, None)], False).astype(bool)
    return out


def build(paths) -> None:
    new = pd.concat([pd.read_csv(p) for p in paths], ignore_index=True)          # 2022-24, engine v2.7
    a = pd.concat([pd.read_csv(p) for p in sorted((SCR / "rt41b").glob("replay_*.csv"))], ignore_index=True)
    a = a[a["strategy"].isin(["crt", "toni", "irl_erl", "ore_poi"])]
    b = pd.concat([pd.read_csv(p) for p in sorted((SCR / "v43").glob("replay_ore_*.csv"))], ignore_index=True)
    old = pd.concat([a, b], ignore_index=True)                                    # 2025-26
    old = old[pd.to_datetime(old["first_seen"], utc=True) >= pd.Timestamp("2025-01-01", tz="UTC")]
    rg = _ranging(old)
    print(f"2025-26 setups {len(old)}, removed as ranging {int(rg.sum())} "
          f"({old[rg].groupby('strategy').size().to_dict()})")
    new = new[pd.to_datetime(new["first_seen"], utc=True) < pd.Timestamp("2025-01-01", tz="UTC")]
    d = pd.concat([new, old[~rg]], ignore_index=True)
    d.to_csv(OUT / "v47_trades_replay.csv", index=False)
    print(len(d), "setups ->", OUT / "v47_trades_replay.csv")


def _one(args):
    name, aname, risk, vname = args
    t = _T["t"]
    acct = ACCOUNTS[aname]
    plan = Plan(risk, SETS[name], **VARIANTS[vname])
    first = t["fill"].min().floor("D")
    starts = pd.date_range(first - pd.Timedelta(days=first.dayofweek), END - pd.Timedelta(days=HORIZON), freq="7D")
    d = pd.DataFrame([(s, *challenge(t, acct, plan, s)) for s in starts], columns=["start", "result", "days"])
    f = funded_value(t, acct["funded"], plan)
    p = (d.result == "pass").mean()
    h1, h2 = d[d.start < HALF], d[d.start >= HALF]
    tt = t[t["strategy"].isin(SETS[name])]
    return {"set": name, "account": aname, "risk": risk, "variant": vname, "trades": len(tt),
            "avg_R": round(float(tt["R"].mean()), 3), "starts": len(d), "pass": round(p, 3),
            "fail": round((d.result == "fail").mean(), 3),
            "median_days": round(float(d.loc[d.result == "pass", "days"].median()), 0) if p else np.nan,
            "pass_h1": round((h1.result == "pass").mean(), 3), "pass_h2": round((h2.result == "pass").mean(), 3),
            "funded_avg_paid": f["funded_avg_paid"], "value_per_account": round(p * f["funded_avg_paid"] - acct["fee"], 1)}


def run_all() -> None:
    t = load([OUT / "v47_trades_replay.csv"], str(SCR / "year"))
    t = t[t["pair"].isin(PAIRS)].reset_index(drop=True)
    print(f"{len(t)} trades, {t['fill'].min().date()} -> {t['fill'].max().date()}")
    print(t.groupby("strategy")["R"].agg(["count", "mean", "sum"]).round(3).to_string())
    jobs = [(s, a, r, v) for s in SETS for a in ACCOUNTS for r in (0.01, 0.015) for v in VARIANTS]
    with Pool(4, initializer=_T.update, initargs=({"t": t},)) as pool:
        d = pd.DataFrame(pool.map(_one, jobs))
    d.to_csv(OUT / "v47_prop.csv", index=False)
    with pd.option_context("display.width", 240, "display.max_rows", 300):
        print(d.to_string(index=False))


if __name__ == "__main__":
    if sys.argv[1] == "build":
        build(sys.argv[2:])
    else:
        run_all()
