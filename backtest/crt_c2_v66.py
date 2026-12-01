"""Spec v66 (docs/spec-v66-crt-c2-entries.md): CRT entries and the second (sweep) candle's range.

    python -m backtest.crt_c2_v66 PAIR   -> backtest/out/v66_PAIR.csv (replay trades + C2 entries) and v66bt_PAIR.csv
    python -m backtest.crt_c2_v66        -> backtest/reports/crt_c2_v66.md
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest import pattern_stats as PS  # noqa: E402
from backtest.anatomy_v62 import hold_fn, sim  # noqa: E402
from backtest.perf_v61 import load_replay  # noqa: E402
from backtest.replay_live import LIVE_N, MKT, load  # noqa: E402
from engine import config as K  # noqa: E402
from engine import live as LV  # noqa: E402
from engine.setups import Market  # noqa: E402

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "crt_c2_v66.md"
SETS = {"main": ("GBPUSD", "XAUUSD"), "fresh": ("EURUSD",), "other": ("USDCHF", "GBPAUD", "AUDJPY", "EURNZD", "EURCAD")}
ENTRY = {"E1": "market (CISD/MSS close)", "E2": "FVG edge", "E3": "FVG middle", "E4": "order block near edge",
         "E5": "order block middle"}


def zone(d, entry, c2, c1_side):
    """Position from C2's sweep extreme (0) to its other end (1), and the zone name."""
    hi, lo, op, cl = c2
    ext, far = (hi, lo) if d == -1 else (lo, hi)
    pos = (ext - entry) / (ext - far) if d == -1 else (entry - ext) / (far - ext)
    if not 0 <= pos <= 1:
        z = "outside C2"
    elif (d == -1 and entry > c1_side) or (d == 1 and entry < c1_side):
        z = "C2 sweep wick beyond C1"
    elif min(op, cl) <= entry <= max(op, cl):
        z = "C2 body"
    else:
        z = "C2 range, other"
    return pos, z


def run_pair(pair: str) -> None:
    sp = MKT[pair]["spread"]
    data = load(pair, pd.Timestamp("2021-06-01", tz="UTC"), False)
    raw, d1 = data["frames"], data["d1"]
    h4 = raw["H1"].resample("4h").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    rng = {"H4": h4, "D1": d1}
    # ---------------------------------------------------------------- replay trades + Part C
    R = load_replay()
    R = R[(R["pair"] == pair) & (R["strategy"] == "crt") & R["order_placed"].astype(bool) & (R["status"] == "filled")]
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
        mkt = Market.from_frames({**fr, "D1_hist": d1}, t)
        c = next((c for c in LV.scan_pair(mkt, pair, sp) if c["id"] == r.id), None)
        row = {"pair": pair, "id": r.id, "first_seen": r.first_seen, "live_option": r.option, "live_R": r.R}
        if c is None:
            rows.append(row)
            continue
        d = 1 if c["direction"] == "long" else -1
        so = pd.Timestamp(c["sweep_open"])
        F = rng[c["range_tf"]]
        if so not in F.index:
            rows.append(row)
            continue
        b = F.loc[so]
        c2 = (b["high"], b["low"], b["open"], b["close"])
        c1_side = c["range_high"] if d == -1 else c["range_low"]
        op = next((o for o in c["options"] if o["id"] == r.option), None)
        if op is None:
            rows.append(row)
            continue
        pos, z = zone(d, op["entry"], c2, c1_side)
        row.update(entry_type=op["entry_type"], trigger=op["trigger"], range_tf=c["range_tf"], pos=pos, zone=z)
        # every option on the card (description)
        row["all_zones"] = "|".join(f"{o['entry_type']}:{zone(d, o['entry'], c2, c1_side)[1]}" for o in c["options"])
        # Part C: limits at C2 levels with the pick's stop rule, target, management, expiry, cancel at 50%
        stop_by = {o["stop_type"]: o["stop"] for o in c["options"] if o["stop_type"] in ("S1p", "S1a")}
        stop = op["stop"] if op["stop_type"] in ("S1p", "S1a") else stop_by.get("S1p", c["sweep_extreme"] - d * 2 * sp)
        tg, t1, m2 = op["target"], op.get("t1"), op["mgmt"].startswith("M2")
        o = op["order"]
        a = int(np.searchsorted(t5, int(o["t_dec"]), side="left"))
        px = c5[a - 1]
        hi, lo, opn, cl = c2
        levels = {"X1": (hi + lo) / 2, "X2": cl, "X3": c1_side}
        for nm, e in levels.items():
            risk = abs(e - stop)
            valid = ((d == -1 and px <= e < stop and e > tg) or (d == 1 and px >= e > stop and e < tg)) and risk > 0
            if valid:
                rr = (abs(tg - e) - sp) / (risk + sp)
                valid = rr >= K.MIN_RR - 1e-9 and sp / risk <= LV.CRT_MAX_COST_SHARE + 1e-9
            if valid and m2 and not ((d == 1 and stop < e < t1 < tg) or (d == -1 and stop > e > t1 > tg)):
                valid = False
            row[f"ok_{nm}"] = bool(valid)
            if not valid:
                continue
            res = sim(t5, h5, l5, c5, d=d, entry=e, stop=stop, target=tg, t1=t1, market=False, t_dec=int(o["t_dec"]),
                      t_end=int(o["t_end"]["2"]), hold_end=lambda i: hold_fn(c, op, rc)(i, t5), spread=sp, m2=m2)
            row[f"st_{nm}"] = res["status"]
            row[f"R_{nm}"] = res.get("R")
        rows.append(row)
    pd.DataFrame(rows).to_csv(OUT / f"v66_{pair}.csv", index=False)
    # ---------------------------------------------------------------- backtest options 2021-24
    parts = []
    for per in ("design", "check"):
        for x in ("", "_extra", "_extra2"):
            f = OUT / f"trades_{per}{x}.csv"
            if f.exists():
                q = pd.read_csv(f, low_memory=False)
                parts.append(q[(q["pair"] == pair) & (q["status"] == "filled") & q["R"].notna()])
    t = pd.concat(parts, ignore_index=True)
    f = OUT / f"crt_srq_{pair}.csv"
    if f.exists():
        q = pd.read_csv(f, low_memory=False)
        t = pd.concat([t[~t["entry_type"].isin(["E4", "E5"])],
                       q[(q["status"] == "filled") & q["R"].notna()].drop(columns=["period"], errors="ignore")], ignore_index=True)
    t = t[PS.ore_rules(t)]
    share = 1 / t["risk_spreads"]
    cap = np.where(t["stop_type"] == "S2", LV.S2_MAX_COST_SHARE, LV.CRT_MAX_COST_SHARE)
    t = t[t["has_fvg"].astype(bool) & (share <= cap + 1e-9)].copy()
    out = []
    for r in t.itertuples():
        F = rng[r.range_tf]
        ro = pd.Timestamp(r.range_open)
        i = F.index.searchsorted(ro)                 # the k-th candle after the range candle (skips weekends)
        if i >= len(F) or F.index[i] != ro or i + int(r.k) >= len(F):
            continue
        so = F.index[i + int(r.k)]
        b, c1 = F.loc[so], F.loc[ro]
        d = 1 if r.direction == "long" else -1
        c1_side = c1["high"] if d == -1 else c1["low"]
        pos, z = zone(d, r.entry, (b["high"], b["low"], b["open"], b["close"]), c1_side)
        out.append({"pair": pair, "range_tf": r.range_tf, "range_open": r.range_open, "k": r.k, "direction": r.direction,
                    "decision_time": r.decision_time, "entry_type": r.entry_type, "trigger": r.trigger,
                    "stop_type": r.stop_type, "mgmt": r.mgmt, "R": r.R, "pos": pos, "zone": z})
    pd.DataFrame(out).to_csv(OUT / f"v66bt_{pair}.csv", index=False)
    print(pair, len(rows), "replay trades,", len(out), "backtest options", flush=True)


# -------------------------------------------------------------------- report
def _sets(g):
    return g["pair"].map({p: s for s, ps in SETS.items() for p in ps})


def v60(base, new):
    """At least as good on 3 sets and both halves (20+ a set), pooled +0.05R, total not lower."""
    ok = True
    for k in ("main", "fresh", "other"):
        a, b = base[base["set"] == k]["R"], new[new["set"] == k]["R"]
        ok &= len(b) >= 20 and b.mean() >= a.mean()
    for h in (True, False):
        a, b = base[(base["year"] < 2024) == h]["R"], new[(new["year"] < 2024) == h]["R"]
        ok &= len(b) > 0 and b.mean() >= a.mean()
    return bool(ok and new["R"].mean() - base["R"].mean() >= 0.05 and new["R"].sum() >= base["R"].sum())


def cell(g):
    return f"{len(g)} · {g['R'].mean():+.2f} · {g['R'].sum():+.1f}" if len(g) else "0"


def report() -> int:
    ps = [p for s in SETS.values() for p in s]
    ok = lambda f: f.exists() and f.stat().st_size > 5
    rp = pd.concat([pd.read_csv(OUT / f"v66_{p}.csv") for p in ps if ok(OUT / f"v66_{p}.csv")], ignore_index=True)
    bt = pd.concat([pd.read_csv(OUT / f"v66bt_{p}.csv") for p in ps if (OUT / f"v66bt_{p}.csv").exists()], ignore_index=True)
    rp = rp[rp["zone"].notna()].copy()
    bt = bt[bt["pair"] != "GBPAUD"].copy()                    # CRT is off on GBP/AUD (engine v2.13)
    rp["R"] = rp["live_R"]
    for g, col in ((rp, "first_seen"), (bt, "decision_time")):
        g["year"] = pd.to_datetime(g[col], utc=True, format="mixed").dt.year
        g["set"] = _sets(g)
    zones = ["C2 sweep wick beyond C1", "C2 body", "C2 range, other", "outside C2"]
    L = ["# Spec v66: CRT entries and the second candle (C2) range", "",
         "C2 = the sweep candle. Position 0 = at C2's sweep extreme, 1 = at C2's other end. Replay = the CRT trades the live "
         "rules placed (spec v61, 8 pairs, Jun 2022 - Nov 2026). Backtest = 2021-24 options with the current CRT option "
         "rules (session, D1 trend or HTF-backed, FVG, spread cap). After spread.", "",
         "## Part A: where the entries sit", "", "| Entry | Replay trades | " + " | ".join(zones) + " | Backtest options | "
         + " | ".join(zones) + " |", "|---" * (3 + 2 * len(zones)) + "|"]
    for et in ["E1", "E2", "E3", "E4", "E5", None]:
        a = rp if et is None else rp[rp["entry_type"] == et]
        b = bt if et is None else bt[bt["entry_type"] == et]
        sh = lambda g: [f"{(g['zone'] == z).mean() * 100:.0f}%" if len(g) else "-" for z in zones]
        L.append(f"| {'all' if et is None else et + ' ' + ENTRY[et]} | {len(a)} | " + " | ".join(sh(a)) + f" | {len(b)} | "
                 + " | ".join(sh(b)) + " |")
    L += ["", "By trigger and range timeframe (share of entries inside C2's range: replay / backtest):", ""]
    for col in ("trigger", "range_tf"):
        for v in sorted(set(rp[col].dropna()) | set(bt[col].dropna())):
            a, b = rp[rp[col] == v], bt[bt[col] == v]
            L.append(f"- {col} {v}: {(a['zone'] != 'outside C2').mean() * 100:.0f}% of {len(a)} / "
                     f"{(b['zone'] != 'outside C2').mean() * 100:.0f}% of {len(b)}")
    L += ["", "## Part B: result by zone", "", "Cells: trades · avg R · total R. Backtest = each setup once (average of its "
          "options in that zone).", "", "| Zone | Replay | Backtest |", "|---|---|---|"]
    key = ["pair", "range_tf", "range_open", "k", "direction"]
    bs = lambda g: g.groupby(key).agg(R=("R", "mean"), set=("set", "first"), year=("year", "first")).reset_index()
    B0 = bs(bt)
    for z in zones:
        L.append(f"| {z} | {cell(rp[rp['zone'] == z])} | {cell(bs(bt[bt['zone'] == z]))} |")
    L += ["", "Position inside C2 (thirds from the sweep extreme), replay / backtest options:", ""]
    for lo, hi, nm in ((-9, 0, "beyond the sweep extreme"), (0, 1 / 3, "first third (near the extreme)"),
                       (1 / 3, 2 / 3, "middle third"), (2 / 3, 1.0001, "last third"), (1.0001, 99, "past C2's other end")):
        a, b = rp[(rp["pos"] >= lo) & (rp["pos"] < hi)], bt[(bt["pos"] >= lo) & (bt["pos"] < hi)]
        L.append(f"- {nm}: replay {cell(a)}; backtest {cell(b)}")
    filters = {"F1 inside C2's range only": lambda g: g["zone"] != "outside C2",
               "F2 inside C2's body only": lambda g: g["zone"] == "C2 body",
               "F3 in C2's sweep wick beyond C1 only": lambda g: g["zone"] == "C2 sweep wick beyond C1",
               "F4 skip entries in the sweep wick": lambda g: g["zone"] != "C2 sweep wick beyond C1"}
    L += ["", "| Filter | Replay kept | Replay pass | Backtest setups kept | Backtest pass | Verdict |", "|---|---|---|---|---|---|"]
    passes = []
    for nm, fn in filters.items():
        a = rp[fn(rp)]
        b = bs(bt[fn(bt)])
        ok_a = v60(rp, a) and len(a) >= len(rp) / 2
        ok_b = v60(B0, b) and len(b) >= len(B0) / 2
        if ok_a and ok_b:
            passes.append(nm)
        L.append(f"| {nm} | {cell(a)} (all {cell(rp)}) | {'yes' if ok_a else 'no'} | {cell(b)} (all {cell(B0)}) | "
                 f"{'yes' if ok_b else 'no'} | {'**PASS**' if ok_a and ok_b else 'no'} |")
    L += ["", "## Part C: limit at a C2 level instead of the live choice (same cards)", "",
          "| Entry | Valid on | Filled | Main | Fresh | Other | Before 2024 | From 2024 | All filled | Live on the same cards | Pass |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for nm, words in (("X1", "C2's 50%"), ("X2", "C2's close"), ("X3", "C1's swept side")):
        if f"R_{nm}" not in rp:
            continue
        v = rp[rp[f"ok_{nm}"].fillna(False).astype(bool)]
        f_ = v[v[f"st_{nm}"] == "filled"].copy()
        f_["R"] = f_[f"R_{nm}"]
        parts = [f_[f_["set"] == "main"], f_[f_["set"] == "fresh"], f_[f_["set"] == "other"], f_[f_["year"] < 2024],
                 f_[f_["year"] >= 2024]]
        ok = v60(rp, f_)
        if ok:
            passes.append(nm)
        L.append(f"| {nm} {words} | {len(v)} | {len(f_)} | " + " | ".join(cell(x) for x in parts) +
                 f" | {cell(f_)} | {cell(v)} | {'**PASS**' if ok else 'no'} |")
    L += ["", f"Passes: {', '.join(passes) if passes else 'none'}."]
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        run_pair(sys.argv[1])
    else:
        sys.exit(report())
