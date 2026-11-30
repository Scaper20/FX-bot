"""Spec v65 (docs/spec-v65-crt-option-history.md): CRT option history rebuilt with the current CRT rules, and a test of
whether ranking with it picks better options on the spec v61 replay.

    python -m backtest.crt_history_v65 build   -> backtest/out/pattern_stats_v65.json (candidate)
    python -m backtest.crt_history_v65 PAIR    -> backtest/out/v65_PAIR.csv (old vs new pick on the placed CRT trades)
    python -m backtest.crt_history_v65         -> backtest/reports/crt_history_v65.md
"""
from __future__ import annotations

import json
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
from engine import htf_bias  # noqa: E402
from engine import live as LV  # noqa: E402
from engine.setups import Market  # noqa: E402

OUT = ROOT / "backtest" / "out"
CAND = OUT / "pattern_stats_v65.json"
OLD = LV.STATS_FILE
REPORT = ROOT / "backtest" / "reports" / "crt_history_v65.md"
SETS = {"main": ("GBPUSD", "XAUUSD"), "fresh": ("EURUSD",), "other": ("USDCHF", "GBPAUD", "AUDJPY", "EURNZD", "EURCAD")}


def _htf_ok(t: pd.DataFrame) -> pd.Series:
    """Weekly structure and monthly CRT not against the trade, with the live function at each decision time."""
    ok = pd.Series(True, index=t.index)
    for pair, g in t.groupby("pair"):
        D = load(pair, pd.Timestamp("2021-11-01", tz="UTC"), False)["d1"]
        times = pd.to_datetime(g["decision_time"], utc=True, format="mixed")
        cache = {}
        for i, (ti, dr) in enumerate(zip(times, g["direction"])):
            k = ti.value
            if k not in cache:
                s = htf_bias.sentiment(D, k)
                cache[k] = (s.get("W", {}).get("structure", 0), s.get("M", {}).get("crt", 0))
            w, m = cache[k]
            d = 1 if dr == "long" else -1
            ok.iloc[ok.index.get_loc(g.index[i])] = (w != -d) and (m != -d)
        print(pair, len(g), "options,", f"{(~ok[g.index]).mean() * 100:.0f}% against weekly/monthly", flush=True)
    return ok


def build() -> int:
    parts = []
    for per in ("design", "check"):
        for x in ("", "_extra", "_extra2"):
            f = OUT / f"trades_{per}{x}.csv"
            if f.exists():
                d = pd.read_csv(f, low_memory=False)
                parts.append(d[(d["status"] == "filled") & d["R"].notna()])
    t = pd.concat(parts, ignore_index=True)
    ob = []
    for pair in t["pair"].unique():
        f = OUT / f"crt_srq_{pair}.csv"
        if f.exists():
            d = pd.read_csv(f, low_memory=False)
            ob.append(d[(d["status"] == "filled") & d["R"].notna()].drop(columns=["period"], errors="ignore"))
            t = t[~((t["pair"] == pair) & t["entry_type"].isin(["E4", "E5"]))]
    t = pd.concat([t, *ob], ignore_index=True)
    n0 = len(t)
    t = t[PS.ore_rules(t)]
    n1 = len(t)
    share = 1 / t["risk_spreads"]
    cap = np.where(t["stop_type"] == "S2", LV.S2_MAX_COST_SHARE, LV.CRT_MAX_COST_SHARE)
    t = t[t["has_fvg"].astype(bool) & (share <= cap + 1e-9) & (t["pair"] != "GBPAUD")]
    n2 = len(t)
    t = t[_htf_ok(t)]
    n3 = len(t)
    t = (t.sort_values("k").drop_duplicates(["pair", "direction", "range_tf", "entry_tf", "entry_type", "stop_type",
                                             "mgmt", "decision_time", "entry", "stop"]))
    n4 = len(t)
    t["decision_time"] = pd.to_datetime(t["decision_time"], utc=True, format="mixed")
    risk = (t["stop"] - t["entry"]).abs()
    tgt = np.where(t["mgmt"].str.endswith("T3"), t["T3_px"], t["T2_px"])
    t["p_chance"] = risk / (risk + (t["entry"] - tgt).abs())
    out = {}
    for k, g in t.groupby(PS.KEYS):
        out["|".join(map(str, k))] = {
            "n": int(len(g)), "avg_R": round(float(g["R"].mean()), 3),
            "win_rate": round(float((g["R"] > 0).mean()), 3),
            "target_rate": round(float((g["exit_reason"] == "target").mean()), 3),
            "chance_rate": round(float(g["p_chance"].mean()), 3),
            "first": g["decision_time"].min().strftime("%Y-%m-%d"), "last": g["decision_time"].max().strftime("%Y-%m-%d")}
    main = [(v["n"], v["avg_R"]) for k, v in out.items() if k.split("|")[0] in ("GBPUSD", "XAUUSD")]
    prior = round(sum(n * r for n, r in main) / sum(n for n, _ in main), 6)
    meta = {"_meta": {"period": "2021-11-01 to 2024-12-31",
                      "rules": "current CRT rules (engine v2.13): session, no Friday late, D1 trend or HTF-backed, FVG in "
                               "the entry move, spread <= 30% of the risk (tight stop 15%), weekly structure and monthly "
                               "CRT not against, not GBP/AUD, each order once (spec v65)",
                      "trades": int(len(t)), "setups": int(t.groupby(["pair", "decision_time"]).ngroups),
                      "prior": prior, "note": "Rebuilt 30 Nov 2026 (spec v65)"}}
    CAND.write_text(json.dumps({**meta, **out}, indent=0))
    print(f"filled options {n0} -> v1.3 rules {n1} -> FVG + spread + pair {n2} -> weekly/monthly {n3} -> once {n4}")
    print(f"{len(out)} option patterns, prior {prior:+.3f} -> {CAND.relative_to(ROOT)}")
    return 0


def _use(path: Path) -> None:
    LV.STATS_FILE = path
    LV.load_stats.cache_clear()
    LV._prior_cached.cache_clear()


def run_pair(pair: str) -> pd.DataFrame:
    from backtest.replay_live import track_card_options
    from web.service import actionable
    R = load_replay()
    R = R[(R["pair"] == pair) & (R["strategy"] == "crt") & R["order_placed"].astype(bool) & (R["status"] == "filled")]
    sp = MKT[pair]["spread"]
    data = load(pair, pd.Timestamp("2022-06-01", tz="UTC"), False)
    raw, d1 = data["frames"], data["d1"]
    idx = {tf: df.index.as_unit("ns").asi8 for tf, df in raw.items()}
    M5 = raw["M5"]
    t5, h5, l5, c5 = M5.index.as_unit("ns").asi8, *(M5[k].to_numpy(float) for k in ("high", "low", "close"))
    hidx = raw["H1"].index
    rc = {"H4": np.unique((hidx.floor("4h") + pd.Timedelta("4h")).as_unit("ns").asi8),
          "D1": np.unique((hidx.floor("1D") + pd.Timedelta("1D")).as_unit("ns").asi8)}

    def pick(path, t, cid):
        _use(path)
        fr = {tf: df.iloc[max(0, int(np.searchsorted(idx[tf], t.value)) - LIVE_N[tf]):int(np.searchsorted(idx[tf], t.value))]
              for tf, df in raw.items()}
        mkt = Market.from_frames({**fr, "D1_hist": d1}, t)
        c = next((c for c in LV.scan_pair(mkt, pair, sp) if c["id"] == cid), None)
        if c is None:
            return None, None
        st = track_card_options(mkt, c, sp)
        acts = [op["id"] for op in c["options"] if actionable(op, st.get(op["id"], {}), t)]
        rec = [i for i in acts if next(x for x in c["options"] if x["id"] == i)["recommended"]]
        p = c["best"] if c["best"] in rec else (rec[0] if rec else None)
        return c, p

    rows = []
    for r in R.itertuples():
        t = pd.Timestamp(r.first_seen)
        row = {"pair": pair, "id": r.id, "first_seen": r.first_seen, "live_option": r.option, "live_R": r.R}
        _, p_old = pick(OLD, t, r.id)
        c, p_new = pick(CAND, t, r.id)
        row.update(old_pick=p_old, new_pick=p_new)
        if c is None or p_new is None:
            row["new_R"] = np.nan
            row["note"] = "dropped" if c is None else "no open option"
        elif p_new == r.option:
            row["new_R"] = r.R
        else:
            op = next(o for o in c["options"] if o["id"] == p_new)
            o, d = op["order"], (1 if c["direction"] == "long" else -1)
            m2 = op["mgmt"].startswith("M2")
            res = sim(t5, h5, l5, c5, d=d, entry=op["entry"], stop=op["stop"], target=op["target"],
                      t1=op.get("t1") if m2 else None, market=bool(op["market"]), t_dec=int(o["t_dec"]),
                      t_end=int(o["t_end"]["2"]), hold_end=lambda i: hold_fn(c, op, rc)(i, t5), spread=sp, m2=m2)
            row["new_R"] = res.get("R") if res["status"] == "filled" else 0.0
            row["note"] = "changed, " + res["status"]
        rows.append(row)
    out = pd.DataFrame(rows, columns=["pair", "id", "first_seen", "live_option", "live_R", "old_pick", "new_pick", "new_R",
                                      "note"])
    out.to_csv(OUT / f"v65_{pair}.csv", index=False)
    print(pair, len(out), "trades,", int((out["new_pick"] != out["live_option"]).sum()), "picks change,",
          int((out["old_pick"] == out["live_option"]).sum()), "old picks reproduced", flush=True)
    return out


def report() -> int:
    fs = [OUT / f"v65_{p}.csv" for ps in SETS.values() for p in ps]
    d = pd.concat([pd.read_csv(f) for f in fs if f.exists() and f.stat().st_size > 5], ignore_index=True)
    d["set"] = d["pair"].map({p: s for s, ps in SETS.items() for p in ps})
    d["year"] = pd.to_datetime(d["first_seen"], utc=True, format="mixed").dt.year
    d["new_R"] = d["new_R"].fillna(0.0)          # a dropped card or one with no open option = no trade
    parts = {"main": d["set"] == "main", "fresh": d["set"] == "fresh", "other": d["set"] == "other",
             "before 2024": d["year"] < 2024, "from 2024": d["year"] >= 2024, "2025-26": d["year"] >= 2025, "all": d["year"] > 0}
    L = ["# Spec v65: CRT option history with the current rules", "",
         "The CRT trades the live rules placed on the spec v61 replay (8 pairs, Jun 2022 - Nov 2026). Old = ranked with "
         "the current history (2021-24, spec v1.3 rules); new = ranked with the history rebuilt with the current CRT "
         "rules. Changed picks re-scored with the v62 simulator; a dropped card or an order that never filled counts as "
         "0R. Cells: avg R · total R.", "",
         f"Old picks reproduced by the rebuild: {int((d['old_pick'] == d['live_option']).sum())} of {len(d)}. "
         f"Picks changed by the new history: {int((d['new_pick'] != d['live_option']).sum())}; cards dropped: "
         f"{int((d.get('note') == 'dropped').sum())}.", "",
         "| Part | Trades | Old | New |", "|---|---|---|---|"]
    res = {}
    for k, m in parts.items():
        g = d[m]
        res[k] = (g["live_R"].mean(), g["new_R"].mean(), g["live_R"].sum(), g["new_R"].sum())
        L.append(f"| {k} | {len(g)} | {res[k][0]:+.2f} · {res[k][2]:+.1f} | {res[k][1]:+.2f} · {res[k][3]:+.1f} |")
    ok = (all(res[k][1] >= res[k][0] - 1e-9 for k in ("main", "fresh", "other", "before 2024", "from 2024"))
          and res["all"][3] >= res["all"][2] and res["2025-26"][1] > res["2025-26"][0])
    ch = d[d["new_pick"] != d["live_option"]]
    L += ["", f"On the {len(ch)} changed trades: old {ch['live_R'].mean():+.2f}R ({ch['live_R'].sum():+.1f}), new "
          f"{ch['new_R'].mean():+.2f}R ({ch['new_R'].sum():+.1f}).", "",
          f"**Verdict: {'use the new history' if ok else 'keep the current history'}** (pre-registered rule).", ""]
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    sys.exit(build() if a == ["build"] else run_pair(a[0]) is None if a else report())
