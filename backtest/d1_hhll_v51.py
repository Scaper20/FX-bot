"""Spec v51 (docs/spec-v51-d1-hh-hl-trend.md): D1 bias from higher highs / higher lows vs the live external trend.

    python -m backtest.d1_hhll_v51 PAIR     (one market -> backtest/out/v51_PAIR.csv)
    python -m backtest.d1_hhll_v51          (report -> backtest/reports/d1_hhll_v51.md)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.advanced import START, Outcome  # noqa: E402
from backtest.irl_erl_v23 import bias_lookup  # noqa: E402
from backtest.irl_fvg_v49 import SETS, closes, market  # noqa: E402
from backtest.ob_v21 import ohlc, trend_lookup  # noqa: E402
from backtest.patterns import atr  # noqa: E402
from engine.candles import clean, load_m1_csv, resample  # noqa: E402
from engine.hhll import hhll_hold, hhll_trend, swing_break_trend  # noqa: E402
from engine.sessions import session_flags  # noqa: E402
from engine.smc_models import lingard_setups, orderblock_setups, ore_poi_setups, toni_setups  # noqa: E402
from engine.smc_poi import first_touch, htf_zones  # noqa: E402
from engine.smc_ranging import WINDOW, ranging_at  # noqa: E402
from engine.smc_structure import external_structure  # noqa: E402

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "d1_hhll_v51.md"
DEFS = {"SC5": lambda h, l, c: hhll_trend(h, l, c, 2, True), "SC7": lambda h, l, c: hhll_trend(h, l, c, 3, True),
        "S5": lambda h, l, c: hhll_trend(h, l, c, 2, False), "S7": lambda h, l, c: hhll_trend(h, l, c, 3, False)}
PRIMARY = "SC5"
# spec v52 (Ore: "without sideways guardrails"): every day gets a direction
DEFS52 = {"HOLD5": lambda h, l, c: hhll_hold(h, l, c, 2, True), "HOLD7": lambda h, l, c: hhll_hold(h, l, c, 3, True),
          "BRK5": lambda h, l, c: swing_break_trend(h, l, c, 2), "BRK7": lambda h, l, c: swing_break_trend(h, l, c, 3)}
PRIMARY52 = "HOLD5"
STRATS = ("smc_ob", "irl_erl", "toni", "lingard", "ore_poi")
NAMES = {"smc_ob": "Order block", "irl_erl": "IRL/ERL", "toni": "Toni", "lingard": "Lingard", "ore_poi": "Ore's model"}
RANGE = {"smc_ob": ("H4", "ore"), "lingard": ("D1", "ore"), "ore_poi": ("D1", "fit")}   # live filters (v2.7)


def lookup(F, arr):
    cl = closes(F)

    def at(t):
        i = int(np.searchsorted(cl, t, side="right")) - 1
        return int(arr[i]) if i >= 0 else 0
    return at


def run_pair(pair: str, defs: dict = DEFS) -> pd.DataFrame:
    mk = market(pair)
    sp = mk["spread"]
    m1, _ = clean(load_m1_csv(ROOT / mk["file"]))
    m1 = m1[m1.index >= START - pd.Timedelta("400D")]
    D, H4, H1, M15 = (resample(m1, x, "utc0") for x in ("D1", "H4", "H1", "M15"))
    d1_old, h4_old, ie4 = trend_lookup(D), trend_lookup(H4), bias_lookup(H4)
    dh, dl, dc = D["high"].to_numpy(float), D["low"].to_numpy(float), D["close"].to_numpy(float)
    new = {k: lookup(D, fn(dh, dl, dc)) for k, fn in defs.items()}
    frames = {"D1": D, "H4": H4}
    fcl = {tf: closes(F) for tf, F in frames.items()}

    def ranging(key, t):
        if key not in RANGE:
            return False
        tf, kind = RANGE[key]
        k = int(np.searchsorted(fcl[tf], t, side="right")) - 1
        return bool(ranging_at(frames[tf], k, kind, WINDOW[tf])) if k >= 0 else False

    rows = []

    def add(key, F, tf, s, tgt_mult=None, liq=False, hold="5D"):
        o_, c_ = F.index.as_unit("ns").asi8, closes(F)
        j, d = s["decision"], s["dir"]
        t = int(c_[j])
        if t < START.value or j + 1 >= len(c_):
            return
        e = s["entry"]
        stop = s["far"] + 2 * sp * (-1 if d == 1 else 1)
        risk = abs(e - stop)
        if liq:
            if s.get("liq") is None:
                return
            tgt = s["liq"]
        else:
            tgt = e + d * tgt_mult * risk
        if (d == 1 and not (stop < e < tgt)) or (d == -1 and not (stop > e > tgt)):
            return
        oc = OC[hold]
        res = oc("long" if d == 1 else "short", e, stop, None, tgt, None,
                 (int(o_[j + 1]), int(c_[min(j + s["valid"], len(c_) - 1)])))
        if not res or res["R"] is None:
            return
        other = {"smc_ob": h4_old(t) == d, "irl_erl": ie4(t) == d}.get(key, True)
        if key == "lingard" and not session_flags(pd.Timestamp(t, tz="UTC")):
            return
        rows.append({"pair": pair, "strategy": key, "dir": d, "t_dec": t, "time": res["time"], "R": res["R"],
                     "d1": d1_old(t), "old": d1_old(t) == d and other, "other": other, "ranging": ranging(key, t),
                     **{k: f(t) for k, f in new.items()}})

    OC = {}
    for hold in ("5D", "10D"):
        OC[hold] = Outcome(m1, sp, "H1")
        OC[hold].hold = pd.Timedelta(hold).value
    o, h, l, c = ohlc(H1)
    ev = external_structure(o, h, l, c, "close")
    for key in ("smc_ob", "irl_erl"):
        for s in orderblock_setups(o, h, l, c, ev, key=key):
            add(key, H1, "H1", s, tgt_mult=3)
    for s in toni_setups(o, h, l, c, ev):
        add("toni", H1, "H1", s, liq=True)
    o, h, l, c = ohlc(H4)
    for s in lingard_setups(o, h, l, c, external_structure(o, h, l, c, "wick"), atr(h, l, c)):
        add("lingard", H4, "H4", s, tgt_mult=5, hold="10D")
    Z = htf_zones(H4, "H4")
    Z["touch"] = first_touch(Z, H1)
    o, h, l, c = ohlc(M15)
    for s in ore_poi_setups(o, h, l, c, external_structure(o, h, l, c, "wick"), Z, M15.index.as_unit("ns").asi8, 900):
        add("ore_poi", M15, "M15", s, tgt_mult=3)
    out = pd.DataFrame(rows)
    print(pair, len(out), out.groupby("strategy").size().to_dict() if len(out) else {}, flush=True)
    return out


def st(g):
    return (len(g), g["R"].mean() if len(g) else np.nan, g["R"].sum() if len(g) else 0.0)


def report(tag: str = "v51", defs: dict = DEFS, primary: str = PRIMARY, path: Path = REPORT, title: str = "Spec v51 result: daily bias from higher highs / higher lows", spec: str = "docs/spec-v51-d1-hh-hl-trend.md") -> int:
    d = pd.concat([pd.read_csv(OUT / f"{tag}_{p}.csv") for ps in SETS.values() for p in ps
                   if (OUT / f"{tag}_{p}.csv").exists()], ignore_index=True)
    d["set"] = d["pair"].map({p: s for s, ps in SETS.items() for p in ps})
    keep = ~d["ranging"].astype(bool)
    cur = d[keep & d["old"].astype(bool)]
    f = lambda x: f"{x[0]} · {x[1]:+.2f} · {x[2]:+.1f}R" if x[0] else "0"
    L = [f"# {title}", "",
         f"Spec: `{spec}` (written before the run). After spread; live entries, targets and "
         "ranging filters; only the D1 part of each bias changes. Cells: trades · avg R · total R.", ""]
    verdict = {}
    totals = {"current": cur["R"].sum()}
    for k in defs:
        newk = d[keep & d["other"].astype(bool) & (d[k] == d["dir"])]
        totals[k] = newk["R"].sum()
        L += [f"## {k}{' (primary)' if k == primary else ''}", "",
              "| Strategy | Rule | Main | Fresh | Other | Passes |", "|---|---|---|---|---|---|"]
        verdict[k] = 0
        for s in STRATS:
            a = {x: st(cur[(cur["strategy"] == s) & (cur["set"] == x)]) for x in SETS}
            b = {x: st(newk[(newk["strategy"] == s) & (newk["set"] == x)]) for x in SETS}
            counted = [x for x in SETS if a[x][0] and b[x][0]]
            ok = len(counted) >= 2 and all(b[x][1] >= a[x][1] for x in counted)
            verdict[k] += ok
            L.append(f"| {NAMES[s]} | current | {f(a['main'])} | {f(a['fresh'])} | {f(a['other'])} | |")
            L.append(f"| | {k} | {f(b['main'])} | {f(b['fresh'])} | {f(b['other'])} | {'**YES**' if ok else 'no'} |")
        L.append("")
    L += ["## Summary", "", "| Definition | Strategies passing | Total R, all strategies and sets | Agrees with current D1 | Sideways |",
          "|---|---|---|---|---|"]
    L.append(f"| current (external structure) | — | {totals['current']:+.1f} | — | — |")
    for k in defs:
        L.append(f"| {k} | {verdict[k]} of 5 | {totals[k]:+.1f} | {(d[k] == d['d1']).mean() * 100:.0f}% | "
                 f"{(d[k] == 0).mean() * 100:.0f}% |")
    prim = verdict[primary] >= 3 and totals[primary] >= totals["current"]
    others = [k for k in defs if k != primary and verdict[k] >= 3 and totals[k] >= totals["current"]]
    L += ["", f"**Verdict: primary {primary} {'PASSES' if prim else 'does not pass'} "
          f"({verdict[primary]} of 5 strategies, total {totals[primary]:+.1f}R vs current {totals['current']:+.1f}R)."
          + (f" Other definitions meeting the rule (candidates, picked after the fact): {', '.join(others)}." if others else "")
          + "**"]
    path.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


V52 = {"tag": "v52", "defs": DEFS52, "primary": PRIMARY52, "path": ROOT / "backtest" / "reports" / "d1_trend_v52.md",
       "title": "Spec v52 result: daily bias from swings, no sideways", "spec": "docs/spec-v52-d1-trend-no-sideways.md"}

if __name__ == "__main__":
    args = sys.argv[1:]
    v52 = bool(args) and args[0] == "v52"
    args = args[1:] if v52 else args
    if args:
        tag, defs = ("v52", DEFS52) if v52 else ("v51", DEFS)
        run_pair(args[0], defs).to_csv(OUT / f"{tag}_{args[0]}.csv", index=False)
    else:
        sys.exit(report(**V52) if v52 else report())
