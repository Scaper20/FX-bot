"""Spec v72 (docs/spec-v72-leg-origin-ob.md): the return to the M15 order block that swept liquidity and started the
leg. Sell limit at the block's low, stop above its top, target the leg low (buy = mirror).

    python -m backtest.obreturn_v72 PAIR    -> backtest/out/v72_PAIR.csv
    python -m backtest.obreturn_v72 audit   -> backtest/out/v72_audit.csv (+ corrupted-row check)
    python -m backtest.obreturn_v72         -> backtest/reports/obreturn_v72.md
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.legsweep_v71 import NEW, ORIGINAL, _arrays, _cell, _t, _z, atr14  # noqa: E402
from engine import structure as S  # noqa: E402

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "obreturn_v72.md"
BASE = {"tf": "M15", "w": 2, "sweep": True, "entry": "near", "tgt": "L", "leg": 1.0, "valid": "5D", "fvg": False,
        "trend": None}
VARIANTS = {"base": {}, "no sweep required": {"sweep": False}, "M30": {"tf": "M30"}, "entry zone middle": {"entry": "mid"},
            "target 3R": {"tgt": "3R"}, "leg >= 2 ATR": {"leg": 2.0}, "valid 2 days": {"valid": "2D"},
            "FVG in the leg": {"fvg": True}, "3-candle swings": {"w": 1}, "D1 trend agrees": {"trend": "D1"},
            "H4 trend agrees": {"trend": "H4"}, "target beyond L": {"tgt": "L-0.1"}}
SWEEP_BACK, BREAK_WITHIN, RUN_BACK, MIN_RR, HOLD = 40, 20, 10, 3.0, "3D"


def swing_highs(h, w):
    n = len(h)
    sh = np.zeros(n, bool)
    for i in range(w, n - w):
        sh[i] = h[i] > h[i - w:i].max() and h[i] > h[i + 1:i + w + 1].max()
    return sh


def setups(F: pd.DataFrame, H4: pd.DataFrame, sp: float, p: dict, d: int):
    """Spec v72 trades in direction d (-1 sell / +1 buy), up to and including the fill decision. Real prices out.
    Uses only candles closed by each decision (swings confirmed by later closed candles; target from candles closed
    before the fill candle)."""
    sg = 1.0 if d == -1 else -1.0
    o, h, l, c, mo, mc = _arrays(F, d)
    n, w = len(h), p["w"]
    atr4 = atr14(*(H4[k].to_numpy(float) for k in ("high", "low", "close")))
    t4c = pd.DatetimeIndex(H4["close_time_utc"]).as_unit("ns").asi8
    sh, sl = swing_highs(h, w), swing_highs(-l, w)
    shi, sli = np.flatnonzero(sh), np.flatnonzero(sl)
    valid_ns = pd.Timedelta(p["valid"]).value
    seen = set()
    for top in shi:
        if top + w >= n:
            continue
        if p["sweep"]:
            prev = shi[(shi < top) & (shi >= top - SWEEP_BACK)]
            if not any(h[s] < h[top] and (s + 1 >= top or h[s + 1:top].max() <= h[s]) for s in prev):
                continue
        got = S.cisd_level(o, c, int(top), RUN_BACK)
        if got is None:
            continue
        last_up = got[1]
        first = last_up
        while first - 1 >= 0 and c[first - 1] > o[first - 1]:
            first -= 1
        zlo, zhi = float(l[first:max(last_up, top) + 1].min()), float(h[top])
        lows = sli[sli + w <= top]                             # swing lows confirmed by the top's close
        if not len(lows):
            continue
        lvl = l[lows[-1]]
        j = next((x for x in range(top + 1, min(top + BREAK_WITHIN + 1, n)) if c[x] < lvl), None)
        if j is None:
            continue
        jo = max(j, top + w)                                   # the top must also be a confirmed swing high
        if jo >= n or h[top + 1:jo + 1].max() >= zhi:
            continue
        if p["fvg"] and not any(h[x + 2] < l[x] for x in range(top, j - 1)):
            continue
        gap = (np.nan, np.nan, -1)
        if p["entry"].startswith("fvg"):                       # v72c: untouched bearish gaps formed top..order candle
            gaps = [(float(h[x + 2]), float(l[x]), x) for x in range(top, jo - 1)
                    if h[x + 2] < l[x] and (x + 3 > jo or h[x + 3:jo + 1].max() < h[x + 2])]
            if not gaps:
                continue
            gap = gaps[-1] if p["entry"] == "fvg_last" else gaps[0]
            e = (gap[0] + gap[1]) / 2 if p["entry"] == "fvg_mid" else gap[0]
        else:
            e = zlo if p["entry"] == "near" else (zlo + zhi) / 2
        if c[jo] >= e:
            continue
        stop = zhi + 2 * sp
        risk = stop - e
        # first return to the block within the validity window
        end = int(np.searchsorted(mo, mc[jo] + valid_ns, side="left"))
        i = S.first_true(h[jo + 1:end] >= e)
        if i < 0:
            continue
        f = jo + 1 + i
        lx = top + int(np.argmin(l[top:f]))
        L = float(l[lx])
        i4 = int(np.searchsorted(t4c, mo[top], side="right")) - 1   # last H4 candle closed by the top's open
        if i4 < 0 or not np.isfinite(atr4[i4]) or zhi - L < p["leg"] * atr4[i4]:
            continue
        tgt = {"L": L, "L-0.1": L - 0.1 * atr4[i4], "3R": e - MIN_RR * risk}[p["tgt"]]
        rr = (e - tgt) / risk
        if rr < MIN_RR - 1e-12:
            continue
        key = (round(e, 10), round(stop, 10), int(f))
        if key in seen:
            continue
        seen.add(key)
        yield {"dir": d, "t_top": int(mo[top]), "t_zone": int(mo[first]), "t_break": int(mo[j]),
               "t_order": int(mc[jo]), "t_fill": int(mo[f]), "t_fill_end": int(mc[f]), "t_low": int(mo[lx]),
               "zone_lo": sg * zlo, "zone_hi": sg * zhi, "swing_low": sg * lvl, "entry": sg * e, "stop": sg * stop,
               "L": sg * L, "tgt": sg * tgt, "rr": rr, "atr4": float(atr4[i4]),
               **({"gap_lo": sg * gap[0], "gap_hi": sg * gap[1], "t_gap": int(mo[gap[2]])} if gap[2] >= 0 else {})}


def load_pair(pair):
    from backtest.legsweep_v71 import load_pair as lp
    from engine.candles import resample
    sp, m1, F = lp(pair)
    F["M30"] = resample(m1, "M30", "utc0")
    return sp, m1, F


VARIANTS_C = {"fvg near edge (v72c)": {"entry": "fvg"}, "fvg middle": {"entry": "fvg_mid"},
              "last fvg near edge": {"entry": "fvg_last"}, "fvg + D1 trend": {"entry": "fvg", "trend": "D1"}}


def run_pair(pair: str, variants: dict | None = None, tag: str = "v72") -> pd.DataFrame:
    from backtest.advanced import Outcome
    from backtest.ob_v21 import trend_lookup
    sp, m1, F = load_pair(pair)
    trend = {"D1": trend_lookup(F["D1"]), "H4": trend_lookup(F["H4"])}
    oc = Outcome(m1, sp, "H1")
    oc.hold = pd.Timedelta(HOLD).value
    t22 = pd.Timestamp("2022-01-01", tz="UTC").value
    rows = []
    for vname, ch in (variants or VARIANTS).items():
        p = {**BASE, **ch}
        for d in (-1, 1):
            for x in setups(F[p["tf"]], F["H4"], sp, p, d):
                if x["t_fill"] < t22 or (p["trend"] and trend[p["trend"]](x["t_order"]) != d):
                    continue
                res = oc("long" if d == 1 else "short", x["entry"], x["stop"], None, x["tgt"], None,
                         (x["t_fill"], x["t_fill_end"]))
                if not res or res["R"] is None:
                    continue
                rows.append({"pair": pair, "variant": vname, **x, "time": int(res["time"]), "R": res["R"],
                             "hit": res["hit_T2"], "chance": res["p_T2"], "spread": sp})
    out = pd.DataFrame(rows)
    OUT.mkdir(exist_ok=True)
    out.to_csv(OUT / f"{tag}_{pair}.csv", index=False)
    print(pair, len(out), int((out["variant"] == "base").sum()) if len(out) else 0, flush=True)
    return out


# -------------------------------------------------------------------- audit
def _check(r, F, H4, m1, sp, p=None):
    """Re-derive one base trade from the raw M15 candles with separate code. Returns a list of problems."""
    pr = []
    d = int(r["dir"])
    g = (lambda x: x) if d == -1 else (lambda x: -x)
    hi = g(F["high"] if d == -1 else F["low"]).to_numpy(float)
    lo = g(F["low"] if d == -1 else F["high"]).to_numpy(float)
    op, cl = g(F["open"]).to_numpy(float), g(F["close"]).to_numpy(float)
    t = F.index.as_unit("ns").asi8
    ix = lambda v: int(np.searchsorted(t, v))  # noqa: E731
    top, z0, j, fx, lx = ix(r["t_top"]), ix(r["t_zone"]), ix(r["t_break"]), ix(r["t_fill"]), ix(r["t_low"])
    jo = ix(r["t_order"] - pd.Timedelta("15min").value)
    sw = lambda a, x: a[x] > max(a[x - 2], a[x - 1]) and a[x] > max(a[x + 1], a[x + 2])  # noqa: E731
    if not sw(hi, top) or abs(g(r["zone_hi"]) - hi[top]) > 1e-9:
        pr.append("top")
    if not any(sw(hi, s) and hi[s] < hi[top] and hi[s + 1:top].max(initial=-np.inf) <= hi[s]
               for s in range(max(2, top - 40), top)):
        pr.append("no swept swing high")
    k = top
    while not cl[k] > op[k]:
        k -= 1
    z = k
    while cl[z - 1] > op[z - 1]:
        z -= 1
    if z != z0 or abs(lo[z:max(k, top) + 1].min() - g(r["zone_lo"])) > 1e-9 or top - k > 10:
        pr.append("zone")
    s_low = max(s for s in range(2, top - 1) if s + 2 <= top and sw(-lo, s))
    if abs(lo[s_low] - g(r["swing_low"])) > 1e-9:
        pr.append("swing low")
    if not (cl[j] < lo[s_low] and all(cl[top + 1:j] >= lo[s_low]) and j - top <= 20):
        pr.append("break")
    if jo != max(j, top + 2) or hi[top + 1:jo + 1].max() >= hi[top]:
        pr.append("order time")
    e = g(r["entry"])
    p = p or BASE
    if p["entry"] == "fvg":                                   # v72c: first untouched bearish gap, top .. order candle
        first_gap = None
        for x in range(top, jo - 1):
            if lo[x] > hi[x + 2] and (x + 3 > jo or max(hi[x + 3:jo + 1]) < hi[x + 2]):
                first_gap = x
                break
        if first_gap is None or t[first_gap] != r["t_gap"] or abs(hi[first_gap + 2] - g(r["gap_lo"])) > 1e-9 \
                or abs(lo[first_gap] - g(r["gap_hi"])) > 1e-9 or abs(e - hi[first_gap + 2]) > 1e-9:
            pr.append("gap / entry")
        if abs(g(r["stop"]) - (hi[top] + 2 * sp)) > 1e-9:
            pr.append("stop")
    elif abs(e - g(r["zone_lo"])) > 1e-9 or abs(g(r["stop"]) - (hi[top] + 2 * sp)) > 1e-9:
        pr.append("entry/stop")
    if not (hi[fx] >= e and hi[jo + 1:fx].max(initial=-np.inf) < e and t[fx] - (t[jo] + pd.Timedelta("15min").value)
            < pd.Timedelta("5D").value):
        pr.append("first return")
    if abs(lo[top:fx].min() - g(r["L"])) > 1e-9 or lx != top + int(np.argmin(lo[top:fx])):
        pr.append("leg low")
    h4, l4, c4 = (H4[x].to_numpy(float) for x in ("high", "low", "close"))
    t4c = pd.DatetimeIndex(H4["close_time_utc"]).as_unit("ns").asi8
    i4 = int(np.searchsorted(t4c, t[top], side="right")) - 1
    trs = [max(h4[i] - l4[i], abs(h4[i] - c4[i - 1]), abs(l4[i] - c4[i - 1])) for i in range(i4 - 13, i4 + 1)]
    if not (hi[top] - g(r["L"]) >= np.mean(trs) - 1e-9 and t4c[i4] <= t[top]):
        pr.append("leg size")
    if not (e - g(r["L"]) >= 3 * (g(r["stop"]) - e) - 1e-9 and abs(g(r["tgt"]) - g(r["L"])) < 1e-9):
        pr.append("target / rr")
    # look-ahead: drop every candle that closes after the fill candle -> the same trade must be found
    cut = pd.Timestamp(r["t_fill_end"], tz="UTC")
    Fx = F[pd.DatetimeIndex(F["close_time_utc"]) <= cut]
    H4x = H4[pd.DatetimeIndex(H4["close_time_utc"]) <= cut]
    if not any(y["t_fill"] == r["t_fill"] and abs(y["entry"] - r["entry"]) < 1e-9 and abs(y["stop"] - r["stop"]) < 1e-9
               and abs(y["tgt"] - r["tgt"]) < 1e-9 for y in setups(Fx, H4x, sp, p, d)):
        pr.append("look-ahead")
    return pr


def audit(n_trades: int = 100, seed: int = 5, corrupt: int = 0, tag: str = "v72", variant: str = "base",
          p=None) -> pd.DataFrame:
    allp = list(sum(ORIGINAL.values(), ())) + list(NEW)
    dd = pd.concat([pd.read_csv(OUT / f"{tag}_{x}.csv") for x in allp if (OUT / f"{tag}_{x}.csv").exists()],
                   ignore_index=True)
    pick = dd[dd["variant"] == variant].sample(n_trades, random_state=seed).copy()
    if corrupt:
        rng = np.random.default_rng(seed)
        for i, ix in enumerate(rng.choice(pick.index, corrupt, replace=False)):
            col = ("entry", "stop", "L", "t_top")[i % 4]
            pick.loc[ix, col] = pick.loc[ix, col] + (pd.Timedelta("15min").value if col == "t_top"
                                                     else 3 * pick.loc[ix, "spread"])
    out = []
    for pair, gp in pick.groupby("pair"):
        sp, m1, F = load_pair(pair)
        for _, r in gp.iterrows():
            try:
                pr = ", ".join(_check(r, F["M15"], F["H4"], m1, sp, p))
            except (ValueError, IndexError) as e:
                pr = f"check failed ({type(e).__name__})"
            out.append({"pair": pair, "t_fill": r["t_fill"], "dir": r["dir"], "problems": pr})
    res = pd.DataFrame(out)
    res.to_csv(OUT / (f"{tag}_audit_corrupt.csv" if corrupt else f"{tag}_audit.csv"), index=False)
    return res


# -------------------------------------------------------------------- report
def verdict(g):
    sets = {s: g[g["set"] == s]["R"] for s in ("main", "fresh", "other", "new")}
    h1, h2 = g[g["year"] < 2024]["R"], g[g["year"] >= 2024]["R"]
    ok = (all(len(x) and x.mean() > 0 for x in sets.values()) and len(h1) and h1.mean() > 0 and len(h2)
          and h2.mean() > 0 and len(sets["main"]) >= 30 and _t(g["R"]) >= 2.5 and _z(g) >= 2)
    return bool(ok), sets, h1, h2


def report() -> int:
    allp = list(sum(ORIGINAL.values(), ())) + list(NEW)
    d = pd.concat([pd.read_csv(OUT / f"v72_{p}.csv") for p in allp if (OUT / f"v72_{p}.csv").exists()],
                  ignore_index=True)
    d["year"] = pd.to_datetime(d["t_fill"], unit="ns", utc=True).dt.year
    setof = {p: s for s, ps in ORIGINAL.items() for p in ps}
    d["set"] = d["pair"].map(setof).fillna("new")
    base = d[d["variant"] == "base"]
    ok, sets, h1, h2 = verdict(base)
    L = ["# Spec v72: return to the M15 order block that swept liquidity and started the leg", "",
         "Spec: `docs/spec-v72-leg-origin-ob.md` (written before the run). After spread. Cells: trades · avg R · total R "
         "· win rate. z = wins (R > 0) vs chance (risk / (risk + reward)). t = pooled t-statistic.", "",
         "## The rule as written (base)", "", "| Set | Trades · avg R · total · win |", "|---|---|"]
    for s, x in sets.items():
        L.append(f"| {s} | {_cell(x)} |")
    L += [f"| all 24 markets | {_cell(base['R'])} |", "",
          f"Before 2024 {_cell(h1)}; from 2024 {_cell(h2)}; t {_t(base['R']):+.2f}; z {_z(base):+.1f}; average "
          f"reward:risk {base['rr'].mean():.1f}; target hit {base['hit'].mean() * 100:.1f}% vs chance "
          f"{base['chance'].mean() * 100:.1f}%.", "", f"**Base rule {'WORKS' if ok else 'FAILS'}** (pre-registered test).",
          "", "By year:", "", "| Year | Trades · avg R · total · win |", "|---|---|"]
    for y, g in base.groupby("year"):
        L.append(f"| {y} | {_cell(g['R'])} |")
    L += ["", "By market:", "", "| Market | Set | Trades · avg R · total · win |", "|---|---|---|"]
    for p_ in allp:
        L.append(f"| {p_} | {setof.get(p_, 'new')} | {_cell(base[base['pair'] == p_]['R'])} |")
    L += ["", "## Variants (one change at a time; a pass here is only a lead)", "",
          "| Variant | main | fresh | other | new 15 | all | t | z | meets every test |",
          "|---|---|---|---|---|---|---|---|---|"]
    for v in VARIANTS:
        g = d[d["variant"] == v]
        if not len(g):
            L.append(f"| {v} | 0 | | | | | | | |")
            continue
        okv, sv, _, _ = verdict(g)
        L.append(f"| {v} | " + " | ".join(_cell(sv[s]) for s in ("main", "fresh", "other", "new")) +
                 f" | {_cell(g['R'])} | {_t(g['R']):+.2f} | {_z(g):+.1f} | {'yes' if okv else 'no'} |")
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "audit-fvg":
        kw = {"tag": "v72c", "variant": "fvg near edge (v72c)", "p": {**BASE, "entry": "fvg"}}
        r = audit(**kw)
        print((r["problems"] != "").sum(), "of", len(r), "FVG trades with problems")
        print(r[r["problems"] != ""].to_string())
        rc = audit(corrupt=16, **kw)
        print("corrupted rows flagged:", (rc["problems"] != "").sum(), "of 100 checked (16 corrupted)")
    elif len(sys.argv) > 1 and sys.argv[1] == "audit":
        r = audit()
        print((r["problems"] != "").sum(), "of", len(r), "trades with problems")
        print(r[r["problems"] != ""].to_string())
        rc = audit(corrupt=16)
        print("corrupted rows flagged:", (rc["problems"] != "").sum(), "of 100 checked (16 corrupted)")
        print(rc[rc["problems"] != ""]["problems"].value_counts().to_string())
    elif len(sys.argv) > 2 and sys.argv[2] == "fvg":
        run_pair(sys.argv[1], VARIANTS_C, "v72c")
    elif len(sys.argv) > 1:
        run_pair(sys.argv[1])
    else:
        report()


# -------------------------------------------------------------------- v72b: daily trend + London/NY session
def in_session(t_ns) -> bool:
    """The live CRT session rule: London 07:00-16:00 or New York 08:00-17:00 local time, not Friday from 15:00 NY."""
    from engine.sessions import friday_late, session_flags
    t = pd.Timestamp(int(t_ns), tz="UTC")
    return session_flags(t) != "" and not friday_late(t)


def report_b() -> int:
    allp = list(sum(ORIGINAL.values(), ())) + list(NEW)
    d = pd.concat([pd.read_csv(OUT / f"v72_{p}.csv") for p in allp if (OUT / f"v72_{p}.csv").exists()],
                  ignore_index=True)
    d["year"] = pd.to_datetime(d["t_fill"], unit="ns", utc=True).dt.year
    setof = {p: s for s, ps in ORIGINAL.items() for p in ps}
    d["set"] = d["pair"].map(setof).fillna("new")
    d["fill_sess"] = d["t_fill"].map(in_session)
    d["top_sess"] = d["t_top"].map(in_session)
    rows = {"base (no filter)": d[d["variant"] == "base"],
            "session only": d[(d["variant"] == "base") & d["fill_sess"]],
            "D1 trend only": d[d["variant"] == "D1 trend agrees"],
            "**D1 trend + London/NY (v72b)**": d[(d["variant"] == "D1 trend agrees") & d["fill_sess"]],
            "D1 trend + London/NY, block also formed in London/NY":
                d[(d["variant"] == "D1 trend agrees") & d["fill_sess"] & d["top_sess"]]}
    prim = rows["**D1 trend + London/NY (v72b)**"]
    ok, sets, h1, h2 = verdict(prim)
    L = ["", "## v72b: daily trend + London/NY session (Ore's request)", "",
         "Pre-registered addendum in `docs/spec-v72-leg-origin-ob.md`. Fill inside London 07:00-16:00 London time or "
         "New York 08:00-17:00 New York time, not Friday after 15:00 NY; D1 = live D1 external trend at the order time.",
         "", "| Filter | main | fresh | other | new 15 | all | t | z |", "|---|---|---|---|---|---|---|---|"]
    for name, g in rows.items():
        sv = {s: g[g["set"] == s]["R"] for s in ("main", "fresh", "other", "new")}
        L.append(f"| {name} | " + " | ".join(_cell(sv[s]) for s in ("main", "fresh", "other", "new")) +
                 f" | {_cell(g['R'])} | {_t(g['R']):+.2f} | {_z(g):+.1f} |")
    L += ["", f"Primary: before 2024 {_cell(h1)}; from 2024 {_cell(h2)}; target hit {prim['hit'].mean() * 100:.1f}% vs "
          f"chance {prim['chance'].mean() * 100:.1f}%. **v72b {'WORKS' if ok else 'FAILS'}.**", "", "By year (primary):", "",
          "| Year | Trades · avg R · total · win |", "|---|---|"]
    for y, g in prim.groupby("year"):
        L.append(f"| {y} | {_cell(g['R'])} |")
    L += ["", "By market (primary):", "", "| Market | Set | Trades · avg R · total · win |", "|---|---|---|"]
    for p_ in allp:
        L.append(f"| {p_} | {setof.get(p_, 'new')} | {_cell(prim[prim['pair'] == p_]['R'])} |")
    txt = REPORT.read_text().split("\n## v72b")[0].rstrip("\n") + "\n" + "\n".join(L) + "\n"
    REPORT.write_text(txt)
    print("\n".join(L))
    return 0


# -------------------------------------------------------------------- v72c / v72d: FVG entry (+ daily trend + sessions)
def report_c() -> int:
    allp = list(sum(ORIGINAL.values(), ())) + list(NEW)
    d = pd.concat([pd.read_csv(OUT / f"v72c_{p}.csv") for p in allp if (OUT / f"v72c_{p}.csv").exists()],
                  ignore_index=True)
    ob = pd.concat([pd.read_csv(OUT / f"v72_{p}.csv") for p in allp if (OUT / f"v72_{p}.csv").exists()],
                   ignore_index=True)
    setof = {p: s for s, ps in ORIGINAL.items() for p in ps}
    for x in (d, ob):
        x["year"] = pd.to_datetime(x["t_fill"], unit="ns", utc=True).dt.year
        x["set"] = x["pair"].map(setof).fillna("new")
        x["fill_sess"] = x["t_fill"].map(in_session)
        x["top_sess"] = x["t_top"].map(in_session)
    V = lambda v: d[d["variant"] == v]  # noqa: E731
    prim_c = V("fvg near edge (v72c)")
    prim_d = V("fvg + D1 trend")[V("fvg + D1 trend")["fill_sess"]]
    rows = {"order block entry (v72, reference)": ob[ob["variant"] == "base"],
            "**FVG near edge (v72c)**": prim_c, "FVG middle": V("fvg middle"), "last FVG near edge": V("last fvg near edge"),
            "FVG + London/NY only": prim_c[prim_c["fill_sess"]], "FVG + D1 trend only": V("fvg + D1 trend"),
            "**FVG + D1 trend + London/NY (v72d)**": prim_d,
            "FVG + D1 trend + London/NY, block also in London/NY": prim_d[prim_d["top_sess"]]}
    L = ["", "## v72c / v72d: fair value gap entry (Ore's request)", "",
         "Pre-registered addendum in `docs/spec-v72-leg-origin-ob.md`. Same setups as v72; entry = sell limit at the "
         "near edge of the first untouched bearish M15 FVG of the leg (formed by the order time). Sessions = the live "
         "London/NY rule at the fill; D1 = live D1 external trend at the order time.", "",
         "| Version | main | fresh | other | new 15 | all | t | z |", "|---|---|---|---|---|---|---|---|"]
    for name, g in rows.items():
        sv = {s: g[g["set"] == s]["R"] for s in ("main", "fresh", "other", "new")}
        L.append(f"| {name} | " + " | ".join(_cell(sv[s]) for s in ("main", "fresh", "other", "new")) +
                 f" | {_cell(g['R'])} | {_t(g['R']):+.2f} | {_z(g):+.1f} |")
    for name, g in (("v72c (FVG near edge)", prim_c), ("v72d (FVG + D1 trend + London/NY)", prim_d)):
        ok, _, h1, h2 = verdict(g)
        L += ["", f"**{name} {'WORKS' if ok else 'FAILS'}.** Before 2024 {_cell(h1)}; from 2024 {_cell(h2)}; average "
              f"reward:risk {g['rr'].mean():.1f}; target hit {g['hit'].mean() * 100:.1f}% vs chance "
              f"{g['chance'].mean() * 100:.1f}%.", "", "| Year | Trades · avg R · total · win |", "|---|---|"]
        for y, gy in g.groupby("year"):
            L.append(f"| {y} | {_cell(gy['R'])} |")
        L += ["", "| Market | Set | Trades · avg R · total · win |", "|---|---|---|"]
        for p_ in allp:
            L.append(f"| {p_} | {setof.get(p_, 'new')} | {_cell(g[g['pair'] == p_]['R'])} |")
    txt = REPORT.read_text().split("\n## v72c")[0].rstrip("\n") + "\n" + "\n".join(L) + "\n"
    REPORT.write_text(txt)
    print("\n".join(L))
    return 0
