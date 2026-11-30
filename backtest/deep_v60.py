"""Spec v60 Phase 3 (docs/spec-v60-deep-review.md): one-at-a-time definition changes for the five smart-money
strategies, scored with the same engine functions and Outcome as every earlier test.

    python -m backtest.deep_v60 PAIR        (one market -> backtest/out/v60_PAIR.csv)
    python -m backtest.deep_v60             (report -> backtest/reports/deep_v60.md)

Each row = one setup under one structure/definition variant (`struct`, `tag`); columns R_<scoring variant> hold its
result under each scoring change (target, order life, time stop, stop buffer, entry at the zone middle).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.advanced import START, Outcome  # noqa: E402
from backtest.irl_fvg_v49 import SETS, closes, market  # noqa: E402
from backtest.ob_v21 import ohlc  # noqa: E402
from backtest.patterns import atr as atr_fn  # noqa: E402
from engine import smc_models as SM  # noqa: E402
from engine import smc_structure as SS  # noqa: E402
from engine.candles import clean, load_m1_csv, resample  # noqa: E402
from engine.sessions import session_flags  # noqa: E402
from engine.smc_poi import first_touch, htf_zones  # noqa: E402
from engine.smc_ranging import LIVE_FILTER, WINDOW, ranging_at  # noqa: E402

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "deep_v60.md"
LIVE = {"smc_ob": ("H1", "close", "3R", 5), "irl_erl": ("H1", "close", "3R", 5), "toni": ("H1", "close", "liq", 5),
        "lingard": ("H4", "wick", "5R", 10), "ore_poi": ("M15", "wick", "3R", 5)}
STRUCTS = {"live": (2, False), "confirm1": (1, False), "confirm3": (3, False), "modeflip": (2, True)}
NAMES = {"ore_poi": "Ore's model", "irl_erl": "IRL/ERL", "toni": "Toni", "lingard": "Lingard", "smc_ob": "Order block"}


def lookups(F):
    cl = closes(F)
    o, h, l, c = ohlc(F)
    ev = SS.external_structure(o, h, l, c, "close")
    ts = np.array([cl[e["j"]] for e in ev], dtype=np.int64)
    dirs = np.array([e["dir"] for e in ev])
    ie, _ = SS.irl_erl_bias(o, h, l, c)

    def trend(t):
        i = int(np.searchsorted(ts, t, side="right")) - 1
        return int(dirs[i]) if i >= 0 else 0

    def iebias(t):
        i = int(np.searchsorted(cl, t, side="right")) - 1
        return int(ie[i]) if i >= 0 else 0
    return trend, iebias


def run_pair(pair: str) -> pd.DataFrame:
    mk = market(pair)
    sp = mk["spread"]
    m1, _ = clean(load_m1_csv(ROOT / mk["file"]))
    m1 = m1[m1.index >= START - pd.Timedelta("400D")]
    fr = {tf: resample(m1, tf, "utc0") for tf in ("D1", "H4", "H1", "M15")}
    mt = m1.index.as_unit("ns").asi8
    mh, ml = m1["high"].to_numpy(float), m1["low"].to_numpy(float)
    OC = {}

    def oc(hold):
        if hold not in OC:
            OC[hold] = Outcome(m1, sp, "H1")
            OC[hold].hold = pd.Timedelta(f"{hold}D").value
        return OC[hold]

    rows = []
    for sname, (confirm, flip) in STRUCTS.items():
        SS.CONFIRM = confirm
        d1, _ = lookups(fr["D1"])
        h4, ie4 = lookups(fr["H4"])
        h4o, h4h, h4l, h4c = ohlc(fr["H4"])
        rng_hi, rng_lo = SS.dealing_range(h4o, h4h, h4l, h4c)
        h4cl = closes(fr["H4"])
        rcache = {}
        fcls = {tf: closes(F) for tf, F in fr.items()}

        def ranging(key, t):
            if key not in LIVE_FILTER:
                return False
            tf, kind = LIVE_FILTER[key]
            F = fr[tf]
            k = int(np.searchsorted(fcls[tf], t, side="right")) - 1
            if (tf, kind, k) not in rcache:
                rcache[(tf, kind, k)] = bool(ranging_at(F, k, kind, WINDOW[tf])) if k >= 0 else False
            return rcache[(tf, kind, k)]

        def mode(key):
            m = LIVE[key][1]
            return ({"close": "wick", "wick": "close"}[m]) if flip else m

        jobs = []          # (key, tag, tf, setups)
        F = fr["H1"]
        o, h, l, c = ohlc(F)
        ev_c = SS.external_structure(o, h, l, c, mode("smc_ob"))
        obs = SM.orderblock_setups(o, h, l, c, ev_c, key="smc_ob")
        jobs += [("smc_ob", "", "H1", obs), ("irl_erl", "", "H1", obs)]
        ev_t = ev_c if mode("toni") == mode("smc_ob") else SS.external_structure(o, h, l, c, mode("toni"))
        jobs.append(("toni", "", "H1", SM.toni_setups(o, h, l, c, ev_t)))
        if sname == "live":
            for look in (15, 45):
                SM.LOOK = look
                jobs.append(("toni", f"look{look}", "H1", SM.toni_setups(o, h, l, c, ev_t)))
            SM.LOOK = 30
        F4 = fr["H4"]
        o4, h4_, l4, c4 = ohlc(F4)
        ev4 = SS.external_structure(o4, h4_, l4, c4, mode("lingard"))
        a4 = atr_fn(h4_, l4, c4)
        jobs.append(("lingard", "", "H4", SM.lingard_setups(o4, h4_, l4, c4, ev4, a4)))
        if sname == "live":
            for k_ in (1.0, 2.0):
                jobs.append(("lingard", f"atr{k_}", "H4", SM.lingard_setups(o4, h4_, l4, c4, ev4, a4, atr_k=k_)))
        F15 = fr["M15"]
        o15, h15, l15, c15 = ohlc(F15)
        ev15 = SS.external_structure(o15, h15, l15, c15, mode("ore_poi"))
        Z = htf_zones(fr["H4"], "H4")
        Z["touch"] = first_touch(Z, fr["H1"])
        t15 = F15.index.as_unit("ns").asi8
        jobs.append(("ore_poi", "", "M15", SM.ore_poi_setups(o15, h15, l15, c15, ev15, Z, t15, 900)))
        if sname == "live":
            for tag, kw in (("gap15", {"gap_max": 15}), ("gap45", {"gap_max": 45}), ("tap10", {"tap_window": 10}),
                            ("tap40", {"tap_window": 40}), ("poiOB", {"types": ("OB",)}),
                            ("poiFVG", {"types": ("FVG",)})):
                jobs.append(("ore_poi", tag, "M15",
                             SM.ore_poi_setups(o15, h15, l15, c15, ev15, Z, t15, 900, **kw)))

        for key, tag, tf, setups in jobs:
            Ft = fr[tf]
            fo, fcl = Ft.index.as_unit("ns").asi8, closes(Ft)
            fo_, fh, fl, fc = ohlc(Ft)
            A = atr_fn(fh, fl, fc)
            _, _, tgt0, hold0 = LIVE[key]
            for s in setups:
                j, d = s["decision"], s["dir"]
                t = int(fcl[j])
                if t < START.value or j + 1 >= len(fc):
                    continue
                e, far = float(s["entry"]), float(s["far"])
                stop = far + 2 * sp * (-1 if d == 1 else 1)
                risk = abs(e - stop)
                if risk <= 0:
                    continue
                side = "long" if d == 1 else "short"
                valid = int(s["valid"])
                win = lambda v: (int(fo[j + 1]), int(fcl[min(j + v, len(fc) - 1)]))

                def score(e_, stop_, tgt, v=valid, hold=hold0):
                    if (d == 1 and not (stop_ < e_ < tgt)) or (d == -1 and not (stop_ > e_ > tgt)):
                        return None
                    return oc(hold)(side, e_, stop_, None, tgt, None, win(v))

                def mult(m, e_=e, stop_=stop):
                    return e_ + d * m * abs(e_ - stop_)
                base_t = float(s["liq"]) if tgt0 == "liq" and s.get("liq") is not None else (
                    None if tgt0 == "liq" else mult(int(tgt0[0])))
                if base_t is None:
                    continue
                res = score(e, stop, base_t)
                row = {"pair": pair, "struct": sname, "tag": tag, "strategy": key, "variant": s["variant"],
                       "dir": d, "t_dec": t, "risk": risk, "atr": A[j], "spread_share": sp / risk,
                       "d1": d1(t), "h4": h4(t), "ie4": ie4(t), "ranging": ranging(key, t),
                       "session": bool(session_flags(pd.Timestamp(t, tz="UTC")))}
                if res is None or res["R"] is None:
                    row.update({"R": np.nan})
                    rows.append(row)
                    continue
                row.update({"R": res["R"], "hit": res["hit_T2"], "p": res["p_T2"], "fill": int(res["time"])})
                # MFE before the stop / time stop, in R (real prices, no spread)
                ia = int(np.searchsorted(mt, res["time"], side="left"))
                ib = int(np.searchsorted(mt, res["time"] + pd.Timedelta(f"{hold0}D").value, side="left"))
                adv, fav = (mh[ia:ib], ml[ia:ib]) if d == -1 else (-ml[ia:ib], -mh[ia:ib])
                st_, e_m = (stop, e) if d == -1 else (-stop, -e)
                hit = np.flatnonzero(adv >= st_)
                end = hit[0] + 1 if len(hit) else len(adv)
                row["mfe"] = float((e_m - fav[:end].min()) / risk) if end else 0.0
                if key == "irl_erl":
                    k4 = int(np.searchsorted(h4cl, t, side="right")) - 1
                    erl = rng_hi[k4] if d == 1 else rng_lo[k4]
                    a, b = np.searchsorted(mt, t, side="left"), ia + 1
                    seg = mh[a:b] if d == 1 else ml[a:b]
                    row["erl_before_fill"] = bool(len(seg) and ((seg.max() > erl) if d == 1 else (seg.min() < erl)))
                if tag == "" and sname == "live":
                    for m in (2, 3, 4, 5):
                        r2 = score(e, stop, mult(m))
                        row[f"R_t{m}"] = r2["R"] if r2 else np.nan
                    for name, v in (("vhalf", max(1, valid // 2)), ("vdouble", valid * 2)):
                        r2 = score(e, stop, base_t if tgt0 == "liq" else mult(int(tgt0[0])), v=v)
                        row[f"R_{name}"] = r2["R"] if r2 else np.nan
                    for hd in (3, 5, 10):
                        r2 = score(e, stop, base_t, hold=hd)
                        row[f"R_h{hd}"] = r2["R"] if r2 else np.nan
                    if np.isfinite(A[j]):
                        s2 = stop + (-1 if d == 1 else 1) * 0.25 * A[j]
                        r2 = score(e, s2, s["liq"] if tgt0 == "liq" else mult(int(tgt0[0]), e, s2))
                        row["R_satr"] = r2["R"] if r2 else np.nan
                    lo, hi = s["zone"][2], s["zone"][3]
                    mid = (lo + hi) / 2
                    if (d == 1 and far < mid < e) or (d == -1 and far > mid > e):
                        s2 = stop
                        r2 = score(mid, s2, s["liq"] if tgt0 == "liq" else mult(int(tgt0[0]), mid, s2))
                        row["R_mid"] = r2["R"] if r2 else np.nan
                rows.append(row)
        print(pair, sname, len(rows), flush=True)
    SS.CONFIRM = 2
    out = pd.DataFrame(rows)
    return out


# ------------------------------------------------------------------ report
def live_mask(g, key, bias="live", session="live"):
    d = g["dir"]
    if bias == "live":
        b = {"smc_ob": (g["d1"] == d) & (g["h4"] == d), "irl_erl": (g["ie4"] == d) & (g["d1"] == d)}.get(key, g["d1"] == d)
    elif bias == "d1":
        b = g["d1"] == d
    else:
        b = (g["d1"] == d) & (g["h4"] == d)
    m = b & ~g["ranging"].astype(bool)
    if session == "live":
        m &= g["session"].astype(bool) if key == "lingard" else True
    elif session == "ldny":
        m &= g["session"].astype(bool)
    else:
        m &= True
    return m


def stats(g, col="R"):
    g = g[g[col].notna()]
    return {"n": len(g), "avg": g[col].mean() if len(g) else np.nan, "tot": g[col].sum(),
            "win": (g[col] > 0).mean() * 100 if len(g) else np.nan}


def judge(base, new, col_b="R", col_n="R", filt=False):
    out = {"sets": {}, "halves": {}}
    ok = True
    for k in SETS:
        a, b = stats(base[base["set"] == k], col_b), stats(new[new["set"] == k], col_n)
        out["sets"][k] = (a, b)
        ok &= b["n"] >= 20 and a["n"] > 0 and b["avg"] >= a["avg"]
    for hname, m in (("before 2024", lambda x: x["year"] < 2024), ("from 2024", lambda x: x["year"] >= 2024)):
        a, b = stats(base[m(base)], col_b), stats(new[m(new)], col_n)
        out["halves"][hname] = (a, b)
        ok &= b["n"] > 0 and b["avg"] >= a["avg"]
    A, B = stats(base, col_b), stats(new, col_n)
    ok &= B["avg"] - A["avg"] >= 0.05 and B["tot"] >= A["tot"]
    if filt:
        ok &= B["n"] >= A["n"] / 2
    xa, xb = base[col_b].dropna(), new[col_n].dropna()
    t = (xb.mean() - xa.mean()) / np.sqrt(xa.var() / len(xa) + xb.var() / len(xb)) if len(xa) > 1 and len(xb) > 1 else np.nan
    out.update({"A": A, "B": B, "t": t, "pass": bool(ok)})
    return out


def report() -> int:
    d = pd.concat([pd.read_csv(OUT / f"v60_{p}.csv") for ps in SETS.values() for p in ps
                   if (OUT / f"v60_{p}.csv").exists()], ignore_index=True)
    d["tag"] = d["tag"].fillna("")
    d["set"] = d["pair"].map({p: s for s, ps in SETS.items() for p in ps})
    d["year"] = pd.to_datetime(d["t_dec"], unit="ns", utc=True).dt.year
    f = lambda x: f"{x['n']} · {x['avg']:+.2f} · {x['tot']:+.1f}" if x["n"] else "0"
    L = ["# Spec v60 Phase 3: definition changes, smart-money strategies", "",
         "Spec: `docs/spec-v60-deep-review.md` (written before the run). After spread, 9 markets, Nov 2021 - Nov 2026. "
         "Cells: trades · avg R · total R. Pass = the v60 rule (all 3 sets and both halves at least as good, pooled "
         "+0.05R or more, total R not lower, >= 20 trades a set).", ""]
    summary = []
    for key in LIVE:
        g0 = d[(d["strategy"] == key)]
        live = g0[(g0["struct"] == "live") & (g0["tag"] == "")]
        base = live[live_mask(live, key)]
        L += [f"## {NAMES[key]}", "", "| Change | Main | Fresh | Other | Before 2024 | From 2024 | Pooled | t | Pass |",
              "|---|---|---|---|---|---|---|---|---|"]
        cands = []
        for s_ in ("confirm1", "confirm3", "modeflip"):
            g = g0[(g0["struct"] == s_) & (g0["tag"] == "")]
            cands.append((f"structure: {s_}", g[live_mask(g, key)], "R", False))
        for tag in sorted(g0["tag"].dropna().unique()):
            if tag:
                g = g0[(g0["struct"] == "live") & (g0["tag"] == tag)]
                cands.append((f"definition: {tag}", g[live_mask(g, key)], "R", False))
        for col in [c for c in d.columns if c.startswith("R_")]:
            if base[col].notna().any():
                cands.append((f"scoring: {col[2:]}", base, col, False))
        cands.append(("bias: D1 only", live[live_mask(live, key, bias="d1")], "R", False))
        cands.append(("bias: D1 + H4 trend", live[live_mask(live, key, bias="d1h4")], "R", True))
        if key != "lingard":
            cands.append(("session: London/NY only", live[live_mask(live, key, session="ldny")], "R", True))
        else:
            cands.append(("session: any", live[live_mask(live, key, session="any")], "R", False))
        if key == "toni":
            cands.append(("toni: MSS only", base[base["variant"].str.startswith("MSS")], "R", True))
            cands.append(("toni: multiple BOS only", base[base["variant"].str.startswith("multiple")], "R", True))
        if key == "ore_poi":
            cands.append(("ore: breaker entries only", base[base["variant"] == "BB"], "R", True))
            cands.append(("ore: order-block entries only", base[base["variant"] == "OB"], "R", True))
        if key == "irl_erl":
            cands.append(("irl: cancel if ERL taken before the fill",
                          base[~base["erl_before_fill"].fillna(False).astype(bool)], "R", True))
        A = {k: stats(base[base["set"] == k]) for k in SETS}
        L.append(f"| **live** | {f(A['main'])} | {f(A['fresh'])} | {f(A['other'])} | "
                 f"{f(stats(base[base['year'] < 2024]))} | {f(stats(base[base['year'] >= 2024]))} | "
                 f"{f(stats(base))} | | |")
        for name, g, col, filt in cands:
            j = judge(base, g, "R", col, filt)
            if j["pass"]:
                summary.append((NAMES[key], name, j["A"]["avg"], j["B"]["avg"], j["A"]["n"], j["B"]["n"], j["t"]))
            S = j["sets"]
            L.append(f"| {name} | {f(S['main'][1])} | {f(S['fresh'][1])} | {f(S['other'][1])} | "
                     f"{f(j['halves']['before 2024'][1])} | {f(j['halves']['from 2024'][1])} | {f(j['B'])} | "
                     f"{j['t']:+.1f} | {'**YES**' if j['pass'] else 'no'} |")
        L.append("")
    L += ["## Changes that pass", ""]
    if summary:
        L += ["| Strategy | Change | Live avg R | New avg R | Live trades | New trades | t |", "|---|---|---|---|---|---|---|"]
        L += [f"| {a} | {b} | {c:+.3f} | {e:+.3f} | {n0} | {n1} | {t:+.1f} |" for a, b, c, e, n0, n1, t in summary]
    else:
        L.append("None.")
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        run_pair(sys.argv[1]).to_csv(OUT / f"v60_{sys.argv[1]}.csv", index=False)
    else:
        sys.exit(report())
