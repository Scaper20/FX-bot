"""Spec v63 Part B for CRT: market entry at the trigger close (E1) with several stops, on every CRT card the live
scanner replay showed (spec v61), against the live option choice. Re-scored with the v62 independent simulator on the
tracker's 5-minute candles (it matched the live tracker on all 295 audited trades).

    python -m backtest.crt_market_v63 PAIR   -> backtest/out/v63crt_PAIR.csv
    python -m backtest.crt_market_v63        -> backtest/reports/crt_market_v63.md
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.anatomy_v62 import hold_fn, sim  # noqa: E402
from backtest.perf_v61 import load_replay  # noqa: E402
from backtest.replay_live import LIVE_N, MKT, load  # noqa: E402
from engine import config as K  # noqa: E402
from engine.live import CRT_MAX_COST_SHARE, S2_MAX_COST_SHARE, scan_pair  # noqa: E402
from engine.setups import Market  # noqa: E402

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "crt_market_v63.md"
SETS = {"main": ("GBPUSD", "XAUUSD"), "fresh": ("EURUSD",), "other": ("USDCHF", "GBPAUD", "AUDJPY", "EURNZD", "EURCAD")}
STOPS = {"S1": "sweep extreme, no buffer", "S1p": "sweep + 2 spreads (live)", "S1a": "sweep + 0.1 ATR (live)",
         "SW": "sweep + 0.5 ATR (wider)", "S2": "tight: FVG / block edge (live)"}


def run_pair(pair: str) -> pd.DataFrame:
    R = load_replay()
    R = R[(R["pair"] == pair) & (R["strategy"] == "crt")]
    sp = MKT[pair]["spread"]
    data = load(pair, pd.Timestamp("2022-06-01", tz="UTC"), False)
    raw, d1 = data["frames"], data["d1"]
    idx = {tf: df.index.as_unit("ns").asi8 for tf, df in raw.items()}
    M5 = raw["M5"]
    t5, h5, l5, c5 = M5.index.as_unit("ns").asi8, *(M5[k].to_numpy(float) for k in ("high", "low", "close"))
    hidx = raw["H1"].index
    rc = {"H4": np.unique((hidx.floor("4h") + pd.Timedelta("4h")).as_unit("ns").asi8),
          "D1": np.unique((hidx.floor("1D") + pd.Timedelta("1D")).as_unit("ns").asi8)}
    rows = []
    for r in R.itertuples():
        t = pd.Timestamp(r.first_seen)
        fr = {tf: df.iloc[max(0, int(np.searchsorted(idx[tf], t.value)) - LIVE_N[tf]):int(np.searchsorted(idx[tf], t.value))]
              for tf, df in raw.items()}
        c = next((c for c in scan_pair(Market.from_frames({**fr, "D1_hist": d1}, t), pair, sp) if c["id"] == r.id), None)
        row = {"pair": pair, "id": r.id, "first_seen": r.first_seen, "direction": r.direction,
               "live_placed": bool(r.order_placed), "live_status": r.status, "live_R": r.R, "live_option": r.option}
        if c is None or not c["options"]:
            rows.append(row)
            continue
        d = 1 if c["direction"] == "long" else -1
        mk = [o for o in c["options"] if o["entry_type"] == "E1"]     # options are in the live ranking order
        if not mk:
            rows.append(row)
            continue
        base = mk[0]                    # the market option the live ranking puts first: its entry TF and target
        etf, mg = base["entry_tf"], base["mgmt"]
        e1 = {o["stop_type"]: o for o in mk if o["entry_tf"] == etf and o["mgmt"] == mg}
        stop_of = {o["stop_type"]: o["stop"] for o in mk if o["entry_tf"] == etf}
        e, tg, sx = base["entry"], base["target"], c["sweep_extreme"]
        m2 = mg.startswith("M2")
        row["market_option"] = base["id"]
        rules = {k: base["rules"][k] for k in ("session_ok", "direction_ok", "fvg_ok", "weekly_ok", "monthly_crt_ok",
                                               "pair_ok")}
        row["rules_ok"] = all(rules.values())
        row["rules_failed"] = ",".join(k for k, v in rules.items() if not v)
        stops = {k: o["stop"] for k, o in e1.items()}
        stops["S1"] = sx
        for k in ("S1p", "S1a"):
            stops.setdefault(k, stop_of.get(k, sx - d * 2 * sp if k == "S1p" else None))
        if stop_of.get("S1a") is not None:
            atr = abs(stop_of["S1a"] - sx) / 0.1
            stops["SW"] = sx - d * 0.5 * atr
        stops = {k: v for k, v in stops.items() if v is not None}
        hold = hold_fn(c, base, rc)
        for nm, st in stops.items():
            risk = abs(e - st)
            if risk <= 0 or (d == 1 and st >= e) or (d == -1 and st <= e):
                continue
            cost = sp / risk
            rr = (abs(tg - e) - sp) / (risk + sp)
            ok = row["rules_ok"] and cost <= (S2_MAX_COST_SHARE if nm == "S2" else CRT_MAX_COST_SHARE) and \
                rr >= K.MIN_RR - 1e-9
            if m2 and not ((d == 1 and st < e < base["t1"] < tg) or (d == -1 and st > e > base["t1"] > tg)):
                continue
            res = sim(t5, h5, l5, c5, d=d, entry=e, stop=st, target=tg, t1=base["t1"] if m2 else None, market=True,
                      t_dec=int(base["order"]["t_dec"]), t_end=int(base["order"]["t_dec"]),
                      hold_end=lambda i: hold(i, t5), spread=sp, m2=m2)
            row[f"ok_{nm}"], row[f"R_{nm}"], row[f"cost_{nm}"] = ok, res.get("R"), cost
        rows.append(row)
    out = pd.DataFrame(rows)
    out.to_csv(OUT / f"v63crt_{pair}.csv", index=False)
    print(pair, len(out), flush=True)
    return out


def st(x):
    x = x.dropna()
    return {"n": len(x), "avg": x.mean() if len(x) else np.nan, "tot": x.sum()}


def report() -> int:
    d = pd.concat([pd.read_csv(OUT / f"v63crt_{p}.csv") for ps in SETS.values() for p in ps
                   if (OUT / f"v63crt_{p}.csv").exists()], ignore_index=True)
    d["set"] = d["pair"].map({p: s for s, ps in SETS.items() for p in ps})
    d["year"] = pd.to_datetime(d["first_seen"], utc=True, format="mixed").dt.year
    live = d[d["live_placed"].astype(bool) & (d["live_status"] == "filled")]
    span = f"{d['year'].min()}-{d['year'].max()}"
    f = lambda x: f"{x['n']} · {x['avg']:+.2f} · {x['tot']:+.1f}" if x["n"] else "0"
    parts = [("main", lambda g: g[g["set"] == "main"]), ("fresh", lambda g: g[g["set"] == "fresh"]),
             ("other", lambda g: g[g["set"] == "other"]), ("before 2024", lambda g: g[g["year"] < 2024]),
             ("from 2024", lambda g: g[g["year"] >= 2024])]
    L = ["# Spec v63: CRT market entry on the trigger close, with stop positions", "",
         f"Every CRT card of the live-scanner replay (spec v61, {span}, 8 pairs). Market = enter at the close of the "
         "trigger candle (E1), all out at the target (the live T3 target), live rules (session, direction, FVG, spread "
         "cap with that stop, weekly, monthly, pair, 1:3). Live = the option the live rules placed. After spread. "
         "Cells: trades · avg R · total R. Pass = the v60 rule.", "",
         "| Entry and stop | Main | Fresh | Other | Before 2024 | From 2024 | All | Pass |", "|---|---|---|---|---|---|---|---|"]
    A = {k: st(fn(live)["live_R"]) for k, fn in parts}
    L.append("| **live (limit or market, ranked)** | " + " | ".join(f(A[k]) for k, _ in parts) +
             f" | {f(st(live['live_R']))} | |")
    passes = []
    for nm, words in STOPS.items():
        if f"R_{nm}" not in d:
            continue
        g = d[d[f"ok_{nm}"].fillna(False).astype(bool)]
        B = {k: st(fn(g)[f"R_{nm}"]) for k, fn in parts}
        a, b = st(live["live_R"]), st(g[f"R_{nm}"])
        ok = all(B[k]["n"] >= (20 if k in SETS else 1) and B[k]["avg"] >= A[k]["avg"] for k, _ in parts) and \
            b["avg"] - a["avg"] >= 0.05 and b["tot"] >= a["tot"]
        if ok:
            passes.append(nm)
        L.append(f"| market, {nm} ({words}) | " + " | ".join(f(B[k]) for k, _ in parts) +
                 f" | {f(b)} | {'**YES**' if ok else 'no'} |")
    L += ["", "## Same cards: market entry vs the live choice, on the trades the live rules filled", "",
          "| Stop | Trades | Live avg R | Market avg R | Live total | Market total |", "|---|---|---|---|---|---|"]
    for nm in STOPS:
        if f"R_{nm}" not in d:
            continue
        g = live[live[f"R_{nm}"].notna()]
        L.append(f"| {nm} | {len(g)} | {g['live_R'].mean():+.2f} | {g[f'R_{nm}'].mean():+.2f} | "
                 f"{g['live_R'].sum():+.1f} | {g[f'R_{nm}'].sum():+.1f} |")
    L += ["", f"Passes: {', '.join(passes) if passes else 'none'}."]
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        run_pair(sys.argv[1])
    else:
        sys.exit(report())
