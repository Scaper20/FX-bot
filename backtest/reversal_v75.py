"""Spec v75 (docs/spec-v75-reversal-model.md): Ore's reversal model. A fixed range low (level timeframe) is swept, a
turn-timeframe candle body closes above the last small swing high before the low, buy the M15 zone at the low, stop
under the sweep, target the range high (or 3R). Sells run the same code on mirrored prices.

    python -m backtest.reversal_v75 PAIR    -> backtest/out/v75_PAIR.csv
    python -m backtest.reversal_v75 audit   -> backtest/out/v75_audit.csv (+ corrupted-row check)
    python -m backtest.reversal_v75         -> backtest/reports/reversal_v75.md
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.inducement_v74 import load  # noqa: E402
from backtest.legsweep_v71 import NEW, ORIGINAL, _cell, _t, _z  # noqa: E402
from engine.reversal import TARGETS, TFS, setups  # noqa: E402  (the rule lives in the engine since 2 Dec 2026)

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "reversal_v75.md"
REACTS = ("none", "fvg", "atr", "fast")
HOLD = "5D"


# -------------------------------------------------------------------- run
def run_pair(pair: str, versions=("A", "B"), reacts=REACTS, tag="v75", hold=HOLD):
    from backtest.advanced import Outcome
    from backtest.ob_v21 import trend_lookup
    sp, m1, F = load(pair)
    d1 = trend_lookup(F["D1"])
    oc = Outcome(m1, sp, "H1")
    oc.hold = pd.Timedelta(hold).value
    t22 = pd.Timestamp("2022-01-01", tz="UTC").value
    rows = []
    for ver in versions:
        lt, tt, et = TFS[ver]
        for react in reacts:
            for d in (1, -1):
                for x in setups(F[lt], F[tt], F[et], sp, d, react):
                    if x["t_order"] < t22:
                        continue
                    res = oc("long" if d == 1 else "short", x["entry"], x["stop"], None, x["tgt"], None,
                             (x["t_order"], x["t_win_end"]))
                    if not res or res["R"] is None:
                        continue
                    rows.append({"pair": pair, "version": ver, **x, "time": int(res["time"]), "R": res["R"],
                                 "hit": res["hit_T2"], "chance": res["p_T2"], "spread": sp, "d1": d1(x["t_order"]) * d})
    out = pd.DataFrame(rows)
    OUT.mkdir(exist_ok=True)
    out.to_csv(OUT / f"{tag}_{pair}.csv", index=False)
    print(pair, len(out), flush=True)
    return out


# -------------------------------------------------------------------- audit
def _check(r, F, m1, sp):
    """Re-derive one trade from the raw candles with separate code. Returns a list of problems."""
    pr = []
    d = int(r["dir"])
    lt, tt, et = TFS[r["version"]]
    g = (lambda v: v) if d == 1 else (lambda v: -v)
    def arrs(Fr):
        hi = g(Fr["high"] if d == 1 else Fr["low"]).to_numpy(float)
        lo = g(Fr["low"] if d == 1 else Fr["high"]).to_numpy(float)
        return g(Fr["open"]).to_numpy(float), hi, lo, g(Fr["close"]).to_numpy(float), Fr.index.as_unit("ns").asi8, \
            pd.DatetimeIndex(Fr["close_time_utc"]).as_unit("ns").asi8
    Lo_, Lh, Ll, Lc, Lt, Ltc = arrs(F[lt])
    To_, Th, Tl, Tc, Tt, Ttc = arrs(F[tt])
    Eo, Eh, El, Ec, Et, Etc = arrs(F[et])
    lvl, far = g(r["level"]), g(r["range_far"])
    ix = lambda arr, v: int(np.searchsorted(arr, int(v)))  # noqa: E731
    k, b, q, m = ix(Tt, r["t_sweep"]), ix(Tt, r["t_low"]), ix(Tt, r["t_swing"]), ix(Tt, r["t_conf"])
    i = ix(Lt, r["t_level"])
    if not (Ltc[i] <= Tt[k] and (i + 1 >= len(Ltc) or Ltc[i + 1] > Tt[k])):
        pr.append("level candle")
    made = [j for j in range(max(0, i - 400), i + 1) if abs(Ll[j] - lvl) < 1e-12]   # the level candle that made the low
    if not made or not Tl[k] < lvl:
        pr.append("sweep")
    else:
        t0 = Ltc[made[-1]]
        before = [x for x in range(k) if Tt[x] >= t0 and Tl[x] < lvl]
        if before:
            pr.append("not the first sweep")
    if not (k <= b <= m and abs(Tl[b] - Tl[k:m + 1].min()) < 1e-12 and m - k < 24):
        pr.append("low / window")
    if not (q < b and Th[q] > Th[q - 1] and Th[q] > Th[q + 1] and abs(g(r["swing"]) - Th[q]) < 1e-9):
        pr.append("swing")
    later = [x for x in range(q + 1, b) if Th[x] > Th[x - 1] and Th[x] > Th[x + 1]]
    if later:
        pr.append("not the last swing")
    if not (Tc[m] > Th[q] and all(Tc[x] <= Th[q] for x in range(b + 1, m))):
        pr.append("confirmation")
    lv_closes = [j for j in range(i + 1, len(Lc)) if Ltc[j] <= r["t_order"]]
    if any(Lc[j] < lvl for j in lv_closes):
        pr.append("level closed below before the decision")
    e, st, tg = g(r["entry"]), g(r["stop"]), g(r["tgt"])
    eb = ix(Et, r["t_ebottom"])
    if abs(st - (El[eb] - 2 * sp)) > 1e-9 or abs(El[eb] - Tl[b]) > 1e-9:
        pr.append("stop")
    if r["target_type"] == "range" and (abs(tg - far) > 1e-9 or tg - e < 3 * (e - st) - 1e-9):
        pr.append("target")
    ft = m1.index.as_unit("ns").asi8
    fl = g(m1["low"] if d == 1 else m1["high"]).to_numpy(float)
    a1, b1 = int(np.searchsorted(ft, r["t_order"])), int(np.searchsorted(ft, r["t_win_end"]))
    hit = np.flatnonzero(fl[a1:b1] <= e)
    if not len(hit) or ft[a1 + hit[0]] != r["time"]:
        pr.append("fill")
    cut = pd.Timestamp(int(r["t_order"]), tz="UTC")
    Fx = {tf: F[tf][pd.DatetimeIndex(F[tf]["close_time_utc"]) <= cut] for tf in set(TFS[r["version"]])}
    same = [y for y in setups(Fx[lt], Fx[tt], Fx[et], sp, d, r["react"]) if y["t_order"] == r["t_order"]
            and y["target_type"] == r["target_type"]]
    if not (len(same) == 1 and abs(same[0]["entry"] - r["entry"]) < 1e-9 and abs(same[0]["stop"] - r["stop"]) < 1e-9
            and abs(same[0]["tgt"] - r["tgt"]) < 1e-9):
        pr.append("look-ahead")
    return pr


def audit(n_trades: int = 100, seed: int = 12, corrupt: int = 0) -> pd.DataFrame:
    allp = list(sum(ORIGINAL.values(), ())) + list(NEW)
    dd = pd.concat([pd.read_csv(OUT / f"v75_{p}.csv") for p in allp if (OUT / f"v75_{p}.csv").exists()],
                   ignore_index=True)
    pick = dd.sample(n_trades, random_state=seed).copy()
    if corrupt:
        rng = np.random.default_rng(seed)
        for j, ix in enumerate(rng.choice(pick.index, corrupt, replace=False)):
            col = ("entry", "stop", "swing", "t_sweep")[j % 4]
            pick.loc[ix, col] = pick.loc[ix, col] + (pd.Timedelta("1h").value if col == "t_sweep"
                                                     else 3 * pick.loc[ix, "spread"])
    out = []
    for pair, gp in pick.groupby("pair"):
        sp, m1, F = load(pair)
        for _, r in gp.iterrows():
            try:
                pr = ", ".join(_check(r, F, m1, sp))
            except (ValueError, IndexError) as e:
                pr = f"check failed ({type(e).__name__})"
            out.append({"pair": pair, "version": r["version"], "react": r["react"], "t_order": r["t_order"],
                        "problems": pr})
    res = pd.DataFrame(out)
    res.to_csv(OUT / ("v75_audit_corrupt.csv" if corrupt else "v75_audit.csv"), index=False)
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
    d = pd.concat([pd.read_csv(OUT / f"v75_{p}.csv") for p in allp if (OUT / f"v75_{p}.csv").exists()],
                  ignore_index=True)
    setof = {p: s for s, ps in ORIGINAL.items() for p in ps}
    d["year"] = pd.to_datetime(d["t_order"], unit="ns", utc=True).dt.year
    d["set"] = d["pair"].map(setof).fillna("new")
    names = {"A": "H4 level, H1 turn, M15 entry", "B": "H1 level, M15 turn and entry"}
    rn = {"none": "no reaction filter", "fvg": "leaves an FVG", "atr": "1 ATR in 3 candles", "fast": "turn within 3 candles"}
    L = ["# Spec v75: Ore's reversal model", "",
         "Spec: `docs/spec-v75-reversal-model.md` (written before the run). After spread. Cells: trades · avg R · total R "
         "· win rate. z = wins (R > 0) vs chance (risk / (risk + reward)). t = pooled t-statistic.", "",
         "| Timeframes | Reaction | Target | main | fresh | other | new 15 | all | t | z | works |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for v in TFS:
        for rc in REACTS:
            for tg in TARGETS:
                g = d[(d["version"] == v) & (d["react"] == rc) & (d["target_type"] == tg)]
                if not len(g):
                    L.append(f"| {names[v]} | {rn[rc]} | {tg} | 0 | | | | | | | |")
                    continue
                ok, sv, _, _ = verdict(g)
                prim = v == "A" and rc == "none" and tg == "range"
                L.append(f"| {'**' if prim else ''}{names[v]}{'**' if prim else ''} | {rn[rc]} | "
                         f"{'range high/low' if tg == 'range' else 'fixed 3R'} | " +
                         " | ".join(_cell(sv[s]) for s in ("main", "fresh", "other", "new")) +
                         f" | {_cell(g['R'])} | {_t(g['R']):+.2f} | {_z(g):+.1f} | {'yes' if ok else 'no'} |")
    p = d[(d["version"] == "A") & (d["react"] == "none") & (d["target_type"] == "range")]
    ok, sv, h1, h2 = verdict(p)
    L += ["", f"**Primary (H4 level, H1 turn, M15 entry, no reaction filter, range target) {'WORKS' if ok else 'FAILS'}.** "
          f"Before 2024 {_cell(h1)}; from 2024 {_cell(h2)}; average reward:risk {p['rr'].mean():.1f}; target hit "
          f"{p['hit'].mean() * 100:.1f}% vs chance {p['chance'].mean() * 100:.1f}%.", "",
          "Daily trend as context (primary): with " + _cell(p[p["d1"] == 1]["R"]) + "; against " +
          _cell(p[p["d1"] == -1]["R"]) + ".", "", "By year (primary):", "", "| Year | Trades · avg R · total · win |",
          "|---|---|"]
    for y, gy in p.groupby("year"):
        L.append(f"| {y} | {_cell(gy['R'])} |")
    L += ["", "By market (primary):", "", "| Market | Set | Trades · avg R · total · win |", "|---|---|---|"]
    for p_ in allp:
        L.append(f"| {p_} | {setof.get(p_, 'new')} | {_cell(p[p['pair'] == p_]['R'])} |")
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


def report_b(tag: str = "b") -> int:
    allp = list(sum(ORIGINAL.values(), ())) + list(NEW)
    d = pd.concat([pd.read_csv(OUT / f"v75{tag}_{p}.csv") for p in allp
                   if (OUT / f"v75{tag}_{p}.csv").exists() and (OUT / f"v75{tag}_{p}.csv").stat().st_size > 1],
                  ignore_index=True)                               # a market with no trades writes an empty file
    setof = {p: s for s, ps in ORIGINAL.items() for p in ps}
    d["year"] = pd.to_datetime(d["t_order"], unit="ns", utc=True).dt.year
    d["set"] = d["pair"].map(setof).fillna("new")
    d = d[d["target_type"] == "range"]
    rows = {"**against the daily trend (primary)**": d[d["d1"] == -1], "with the daily trend": d[d["d1"] == 1],
            "all D1/H4 reversals": d}
    L = ["", f"## v75{tag}: fair test one timeframe up (D1 level, H4 turn, H1 entry)"
         + (", hold up to 28 days" if tag == "c" else ", hold 5 days"), "",
         "Pre-registered addendum in `docs/spec-v75-reversal-model.md`.", "",
         "| Trades | main | fresh | other | new 15 | all | t | z |", "|---|---|---|---|---|---|---|---|"]
    for name, g in rows.items():
        sv = {s: g[g["set"] == s]["R"] for s in ("main", "fresh", "other", "new")}
        L.append(f"| {name} | " + " | ".join(_cell(sv[s]) for s in ("main", "fresh", "other", "new")) +
                 f" | {_cell(g['R'])} | {_t(g['R']):+.2f} | {_z(g):+.1f} |")
    p = rows["**against the daily trend (primary)**"]
    sets_ok = all(p[p["set"] == s]["R"].mean() > 0 for s in ("main", "fresh", "other", "new") if (p["set"] == s).sum() >= 10)
    h1, h2 = p[p["year"] < 2024]["R"], p[p["year"] >= 2024]["R"]
    ok = bool(len(p) and sets_ok and len(h1) and h1.mean() > 0 and len(h2) and h2.mean() > 0 and _t(p["R"]) >= 2.0
              and _z(p) >= 2)
    L += ["", f"Primary: before 2024 {_cell(h1)}; from 2024 {_cell(h2)}; target hit {p['hit'].mean() * 100:.1f}% vs chance "
          f"{p['chance'].mean() * 100:.1f}%; without the 5 biggest winners {_cell(p.sort_values('R').iloc[:-5]['R'])}. "
          f"**v75{tag} {'HOLDS' if ok else 'FAILS'}.**"]
    keep = REPORT.read_text().split(f"\n## v75{tag}")[0].rstrip("\n")
    rest = REPORT.read_text().split(f"\n## v75{tag}")[1].split("\n## ", 1) if f"\n## v75{tag}" in REPORT.read_text() else []
    txt = keep + "\n" + "\n".join(L) + "\n" + ("\n## " + rest[1] if len(rest) > 1 else "")
    REPORT.write_text(txt)
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "audit":
        r = audit()
        print((r["problems"] != "").sum(), "of", len(r), "trades with problems")
        print(r[r["problems"] != ""].to_string())
        rc = audit(corrupt=16)
        print("corrupted rows flagged:", (rc["problems"] != "").sum(), "of 100 checked (16 corrupted)")
        print(rc[rc["problems"] != ""]["problems"].value_counts().to_string())
    elif len(sys.argv) > 2 and sys.argv[2] in ("b", "c"):
        run_pair(sys.argv[1], versions=("C",), reacts=("none",), tag="v75" + sys.argv[2],
                 hold=HOLD if sys.argv[2] == "b" else "28D")
    elif len(sys.argv) > 1 and sys.argv[1] in ("b", "c"):
        report_b(sys.argv[1])
    elif len(sys.argv) > 1:
        run_pair(sys.argv[1])
    else:
        report()
