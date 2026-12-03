"""Spec v76 (docs/spec-v76-draw-on-liquidity.md): draw on liquidity.

Part A - the X post's model: D1 + H4 IRL/ERL draw and external trend agree (weekly structure not against), an M5 candle
in a killzone takes the low of the 12 candles before it, an M5 body closes above the last 3-candle swing high before
the low within 12 candles; market at that close, stop under the low - 2 spreads, target the nearest DOL >= 3R
(engine/dol.py). Sells run the same code on mirrored prices.
Part B - every filled trade of the v61 live-scanner replay re-scored with its own target and with the nearest DOL >= 3R.

    python -m backtest.dol_v76 PAIR       -> backtest/out/v76_PAIR.csv          (Part A)
    python -m backtest.dol_v76 B PAIR     -> backtest/out/v76b_PAIR.csv         (Part B, the 8 live pairs)
    python -m backtest.dol_v76 audit      -> backtest/out/v76_audit.csv (+ corrupted-row check)
    python -m backtest.dol_v76            -> backtest/reports/dol_v76.md
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.inducement_v74 import load, weekly_lookup  # noqa: E402
from backtest.legsweep_v71 import NEW, ORIGINAL, _cell, _t, _z  # noqa: E402
from engine import dol  # noqa: E402
from engine.candles import resample  # noqa: E402
from engine.sessions import LONDON, NEW_YORK  # noqa: E402
from engine.smc_structure import irl_erl_bias  # noqa: E402

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "dol_v76.md"
NEWS = ROOT / "data" / "news" / "high_impact_2022_2026.csv"
LOOK = 12          # M5 candles: the low must undercut the 12 before it
WITHIN = 12        # M5 candles from the running low to the body close
SWING_BACK = 24    # the swing high must be within 24 M5 candles before the low
E2_VALID = 12      # M5 candles the FVG limit stays valid
MIN_RR = 3.0
HOLD = "5D"
T22 = pd.Timestamp("2022-01-01", tz="UTC").value
M5_NS = pd.Timedelta("5min").value
COMBOS = {"E1 DOL3": ("E1", "dol3"), "E1 fixed 3R": ("E1", "fixed3"), "E1 DOL1": ("E1", "dol1"),
          "E1 HTF DOL3": ("E1", "htf3"), "E2 DOL3": ("E2", "dol3")}
# variant name -> (combo, bias column)
VARIANTS = {"primary": ("E1 DOL3", "bias"), "E2 FVG limit": ("E2 DOL3", "bias"), "target fixed 3R": ("E1 fixed 3R", "bias"),
            "target DOL >= 1R": ("E1 DOL1", "bias"), "DOLs W1/D1/H4 + timed + gaps": ("E1 HTF DOL3", "bias"),
            "bias D1 only": ("E1 DOL3", "bias_d1"), "no bias (control)": ("E1 DOL3", None)}


def _ns(x):
    return pd.DatetimeIndex(x).as_unit("ns").asi8


def killzones(idx: pd.DatetimeIndex) -> np.ndarray:
    """engine.sessions.in_killzone, vectorised: 'london' / 'newyork' / ''."""
    ld = idx.tz_convert(LONDON)
    ny = idx.tz_convert(NEW_YORK)
    mins = ny.hour * 60 + ny.minute
    return np.where((ld.hour >= 7) & (ld.hour < 10), "london",
                    np.where((mins >= 8 * 60 + 30) & (mins < 11 * 60), "newyork", ""))


def triggers(M5: pd.DataFrame, sp: float, d: int) -> list[dict]:
    """Killzone sweep of the last 12 M5 lows, then an M5 body close above the last 3-candle swing high before the low
    (buys; sells mirrored). One per day, killzone and direction. Prices returned real."""
    o, h, l, c = (M5[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    if d == -1:
        o, h, l, c = -o, -l, -h, -c
    op, tc = _ns(M5.index), _ns(M5["close_time_utc"])
    kz = killzones(pd.DatetimeIndex(M5.index))
    day = op // pd.Timedelta("1D").value
    n, out, done, k = len(c), [], set(), LOOK
    while k < n:
        key = (int(day[k]), kz[k])
        if not kz[k] or key in done or not l[k] < l[k - LOOK:k].min():
            k += 1
            continue
        b, m, trig = k, k + 1, None
        while m < n and m - b <= WITHIN:
            if l[m] < l[b]:
                b, m = m, m + 1
                continue
            q = next((j for j in range(b - 1, max(b - SWING_BACK, 1) - 1, -1) if h[j] > h[j - 1] and h[j] > h[j + 1]), -1)
            if q >= 0 and c[m] > h[q]:
                trig = (b, q, m)
                break
            m += 1
        if trig is None:
            k += 1
            continue
        b, q, m = trig
        done.add(key)
        e2 = None
        for x in range(b, m - 1):                      # first bullish M5 FVG of the move up
            if l[x + 2] > h[x] and l[b] < l[x + 2] < c[m]:
                e2 = (l[x + 2], x)
                break
        out.append({"dir": d, "kz": kz[k], "t_sweep": int(op[k]), "t_low": int(op[b]), "t_swing": int(op[q]),
                    "t_dec": int(tc[m]), "swing": d * h[q], "low": d * l[b], "entry": d * c[m],
                    "stop": d * (l[b] - 2 * sp), "e2": d * e2[0] if e2 else np.nan,
                    "t_fvg": int(op[e2[1]]) if e2 else 0})
        k = m + 1
    return out


def bias_lookup(F: pd.DataFrame):
    """(IRL/ERL draw, external trend) of the last candle of F closed by t."""
    from backtest.ob_v21 import trend_lookup
    o, h, l, c = (F[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    ie, _ = irl_erl_bias(o, h, l, c)
    tc = _ns(F["close_time_utc"])
    tr = trend_lookup(F)

    def at(t):
        i = int(np.searchsorted(tc, t, side="right")) - 1
        return (int(ie[i]) if i >= 0 else 0), tr(t)
    return at


def pools_for(pair, sp, m1, F):
    M5 = resample(m1, "M5", "utc0")
    news = dol.load_news(NEWS) if dol.uses_usd_news(pair) else None
    return M5, dol.build({k: F[k] for k in ("M15", "H1", "H4", "D1")}, M5, M5, sp, news)


def _target(P, t, e, risk, d, kind):
    if kind == "fixed3":
        return {"level": e + d * MIN_RR * risk, "kind": "3R", "tf": "", "group": ""}
    if kind == "dol1":
        return P.nearest(t, e, d, 1.0 * risk)
    if kind == "htf3":
        return P.nearest(t, e, d, MIN_RR * risk, ("W1", "D1", "H4", "Timed", "Gaps"))
    return P.nearest(t, e, d, MIN_RR * risk)


def run_pair(pair: str) -> pd.DataFrame:
    from backtest.advanced import Outcome
    sp, m1, F = load(pair)
    M5, P = pools_for(pair, sp, m1, F)
    bD, bH, wk = bias_lookup(F["D1"]), bias_lookup(F["H4"]), weekly_lookup(F["D1"])
    oc = Outcome(m1, sp, "H1")
    oc.hold = pd.Timedelta(HOLD).value
    rows = []
    for d in (1, -1):
        for x in triggers(M5, sp, d):
            t = x["t_dec"]
            if t < T22:
                continue
            (ieD, trD), (ieH, trH), w = bD(t), bH(t), wk(t)
            d1_ok = ieD == d and trD == d and w != -d
            flags = {"bias": d1_ok and ieH == d and trH == d, "bias_d1": d1_ok,
                     "ieD": ieD, "trD": trD, "ieH": ieH, "trH": trH, "wk": w}
            for name, (ent, tk) in COMBOS.items():
                if ent == "E1":
                    e, window = x["entry"], None
                else:
                    if np.isnan(x["e2"]):
                        continue
                    e, window = x["e2"], (t, t + E2_VALID * M5_NS)
                risk = d * (e - x["stop"])
                if risk <= 0:
                    continue
                tg = _target(P, t, e, risk, d, tk)
                if tg is None:
                    continue
                res = oc("long" if d == 1 else "short", e, x["stop"], None, tg["level"], t, window)
                if not res or res["R"] is None:
                    continue
                rows.append({"pair": pair, "combo": name, **x, **flags, "e": e, "tgt": tg["level"],
                             "tgt_kind": tg["kind"], "tgt_tf": tg["tf"], "rr": d * (tg["level"] - e) / risk,
                             "time": int(res["time"]), "R": res["R"], "hit": res["hit_T2"], "chance": res["p_T2"],
                             "spread": sp})
    out = pd.DataFrame(rows)
    OUT.mkdir(exist_ok=True)
    out.to_csv(OUT / f"v76_{pair}.csv", index=False)
    print(pair, len(out), flush=True)
    return out


# -------------------------------------------------------------------- Part B
LIVE8 = ("GBPUSD", "XAUUSD", "EURUSD", "USDCHF", "GBPAUD", "AUDJPY", "EURNZD", "EURCAD")


def run_b(pair: str) -> pd.DataFrame:
    from backtest.advanced import Outcome
    from backtest.perf_v61 import load_replay, trades
    tr = trades(load_replay())
    tr = tr[tr["pair"] == pair]
    sp, m1, F = load(pair)
    _, P = pools_for(pair, sp, m1, F)
    rows = []
    for hold in ("5D", "10D"):
        oc = Outcome(m1, sp, "H1")
        oc.hold = pd.Timedelta(hold).value
        g = tr[(tr["strategy"] == "lingard") == (hold == "10D")]
        for r in g.itertuples():
            d = 1 if r.direction == "long" else -1
            t = int(pd.Timestamp(r.time).value)
            e, st, own = float(r.entry), float(r.stop), float(r.target)
            risk = d * (e - st)
            if risk <= 0:
                continue
            p = P.nearest(t, e, d, MIN_RR * risk)
            res = {}
            for name, tg in (("own", own), ("dol", p["level"] if p else own)):
                x = oc(r.direction, e, st, None, tg, t)
                res[name] = x["R"] if x and x["R"] is not None else np.nan
            rows.append({"pair": pair, "strategy": r.strategy, "id": r.id, "time": t, "year": r.year, "dir": d,
                         "entry": e, "stop": st, "own_tgt": own, "dol_tgt": p["level"] if p else np.nan,
                         "dol_kind": p["kind"] if p else "", "dol_tf": p["tf"] if p else "",
                         "own_rr": d * (own - e) / risk, "dol_rr": d * (p["level"] - e) / risk if p else np.nan,
                         "replay_R": r.R, "R_own": res["own"], "R_dol": res["dol"]})
    out = pd.DataFrame(rows)
    out.to_csv(OUT / f"v76b_{pair}.csv", index=False)
    print(pair, "B", len(out), flush=True)
    return out


# -------------------------------------------------------------------- audit
def _check(r, F, m1, sp, M5, news):
    """Re-derive one Part A trade from raw candles with separate code."""
    pr = []
    d = int(r["dir"])
    g = (lambda v: v) if d == 1 else (lambda v: -v)
    H = g((M5["high"] if d == 1 else M5["low"]).to_numpy(float))
    Lo = g((M5["low"] if d == 1 else M5["high"]).to_numpy(float))
    C = g(M5["close"].to_numpy(float))
    op = _ns(M5.index)
    ix = lambda v: int(np.searchsorted(op, int(v)))  # noqa: E731
    k, b, q = ix(r["t_sweep"]), ix(r["t_low"]), ix(r["t_swing"])
    m = int(np.searchsorted(_ns(M5["close_time_utc"]), int(r["t_dec"])))
    from engine.sessions import in_killzone
    if not in_killzone(M5.index[k]):
        pr.append("killzone")
    if not Lo[k] < Lo[k - 12:k].min():
        pr.append("sweep")
    if not (k <= b < m and abs(Lo[b] - Lo[k:m + 1].min()) < 1e-12 and m - b <= 12):
        pr.append("low")
    if not (b - 24 <= q < b and H[q] > H[q - 1] and H[q] > H[q + 1]):
        pr.append("swing")
    if any(H[j] > H[j - 1] and H[j] > H[j + 1] for j in range(q + 1, b)):
        pr.append("not the last swing")
    if not (C[m] > H[q] and all(C[j] <= H[q] for j in range(b + 1, m))):
        pr.append("confirmation")
    e, st = g(r["e"]), g(r["stop"])
    if r["combo"].startswith("E1") and abs(e - C[m]) > 1e-9:
        pr.append("entry")
    if abs(st - (Lo[b] - 2 * sp)) > 1e-9:
        pr.append("stop")
    # target: recompute the pools from candles cut at the decision (look-ahead check) and with the full history
    cut = pd.Timestamp(int(r["t_dec"]), tz="UTC")
    Fx = {tf: F[tf][pd.DatetimeIndex(F[tf]["close_time_utc"]) <= cut] for tf in ("M15", "H1", "H4", "D1")}
    M5x = M5[pd.DatetimeIndex(M5["close_time_utc"]) <= cut]
    Px = dol.build(Fx, M5x, M5x, sp, news)
    risk = d * (r["e"] - r["stop"])
    tk = {"E1 DOL3": "dol3", "E2 DOL3": "dol3", "E1 DOL1": "dol1", "E1 HTF DOL3": "htf3",
          "E1 fixed 3R": "fixed3"}[r["combo"]]
    tg = _target(Px, int(r["t_dec"]), r["e"], risk, d, tk)
    if tg is None or abs(tg["level"] - r["tgt"]) > 1e-9:
        pr.append("target / look-ahead")
    elif tk != "fixed3":                                  # independent: no closed candle since it formed reached it
        lv = g(tg["level"])
        seen = M5x[_ns(M5x.index) >= int(tg["known"])]
        hi = g((seen["high"] if d == 1 else seen["low"]).to_numpy(float))
        strict = tg["kind"] not in ("FVG", "NWOG", "NDOG")
        if len(hi) and (hi.max() > lv if strict else hi.max() >= lv):
            pr.append("target already reached")
    return pr


def audit(n_trades: int = 100, seed: int = 13, corrupt: int = 0) -> pd.DataFrame:
    allp = list(sum(ORIGINAL.values(), ())) + list(NEW)
    dd = pd.concat([pd.read_csv(OUT / f"v76_{p}.csv") for p in allp if (OUT / f"v76_{p}.csv").exists()],
                   ignore_index=True)
    pick = dd.sample(n_trades, random_state=seed).copy()
    if corrupt:
        rng = np.random.default_rng(seed)
        for j, ix in enumerate(rng.choice(pick.index, corrupt, replace=False)):
            col = ("e", "stop", "tgt", "t_swing")[j % 4]
            pick.loc[ix, col] = pick.loc[ix, col] + (pd.Timedelta("1h").value if col == "t_swing"
                                                     else 3 * pick.loc[ix, "spread"])
    out = []
    for pair, gp in pick.groupby("pair"):
        sp, m1, F = load(pair)
        M5 = resample(m1, "M5", "utc0")
        news = dol.load_news(NEWS) if dol.uses_usd_news(pair) else None
        for _, r in gp.iterrows():
            try:
                pr = ", ".join(_check(r, F, m1, sp, M5, news))
            except (ValueError, IndexError) as e:
                pr = f"check failed ({type(e).__name__})"
            out.append({"pair": pair, "combo": r["combo"], "t_dec": r["t_dec"], "problems": pr})
    res = pd.DataFrame(out)
    res.to_csv(OUT / ("v76_audit_corrupt.csv" if corrupt else "v76_audit.csv"), index=False)
    return res


# -------------------------------------------------------------------- report
def verdict(g):
    sets = {s: g[g["set"] == s]["R"] for s in ("main", "fresh", "other", "new")}
    h1, h2 = g[g["year"] < 2024]["R"], g[g["year"] >= 2024]["R"]
    ok = (all(len(x) and x.mean() > 0 for x in sets.values()) and len(h1) and h1.mean() > 0 and len(h2)
          and h2.mean() > 0 and len(sets["main"]) >= 30 and _t(g["R"]) >= 2.5 and _z(g) >= 2)
    return bool(ok), sets, h1, h2


def variant(d, name):
    combo, bias = VARIANTS[name]
    g = d[d["combo"] == combo]
    return g[g[bias].astype(bool)] if bias else g


def report() -> int:
    allp = list(sum(ORIGINAL.values(), ())) + list(NEW)
    d = pd.concat([pd.read_csv(OUT / f"v76_{p}.csv") for p in allp if (OUT / f"v76_{p}.csv").exists()],
                  ignore_index=True)
    d["year"] = pd.to_datetime(d["t_dec"], unit="ns", utc=True).dt.year
    setof = {p: s for s, ps in ORIGINAL.items() for p in ps}
    d["set"] = d["pair"].map(setof).fillna("new")
    base = variant(d, "primary")
    ok, sets, h1, h2 = verdict(base)
    L = ["# Spec v76: draw on liquidity (the X post's model, DOL targets, DOL map)", "",
         "Spec: `docs/spec-v76-draw-on-liquidity.md` (written before the run). After spread. Cells: trades · avg R · "
         "total R · win rate. z = wins vs chance (risk / (risk + reward)). t = pooled t-statistic.", "",
         "## Part A: the model as written (primary: market at the M5 close, nearest DOL >= 3R, D1 + H4 bias)", "",
         "| Set | Trades · avg R · total · win |", "|---|---|"]
    for s, x in sets.items():
        L.append(f"| {s} | {_cell(x)} |")
    L += [f"| all 24 markets | {_cell(base['R'])} |", "",
          f"Before 2024 {_cell(h1)}; from 2024 {_cell(h2)}; t {_t(base['R']):+.2f}; z {_z(base):+.1f}; "
          f"average reward:risk {base['rr'].mean():.1f}; target hit {base['hit'].mean() * 100:.1f}% vs chance "
          f"{base['chance'].mean() * 100:.1f}%.", "", f"**Primary {'WORKS' if ok else 'FAILS'}** (pre-registered test).",
          "", "By year:", "", "| Year | Trades · avg R · total · win |", "|---|---|"]
    for y, g in base.groupby("year"):
        L.append(f"| {y} | {_cell(g['R'])} |")
    L += ["", "By killzone and by target kind:", "", "| Group | Trades · avg R · total · win |", "|---|---|"]
    for k, g in base.groupby("kz"):
        L.append(f"| killzone {k} | {_cell(g['R'])} |")
    for k, g in base.groupby(base["tgt_kind"] + " " + base["tgt_tf"].fillna("")):
        L.append(f"| target {k.strip()} | {_cell(g['R'])} |")
    L += ["", "By market:", "", "| Market | Set | Trades · avg R · total · win |", "|---|---|---|"]
    for p_ in allp:
        L.append(f"| {p_} | {setof.get(p_, 'new')} | {_cell(base[base['pair'] == p_]['R'])} |")
    L += ["", "## Part A variants (shown, not judged: a pass here is only a lead)", "",
          "| Variant | main | fresh | other | new 15 | all | t | z | meets every test |", "|---|---|---|---|---|---|---|---|---|"]
    for v in VARIANTS:
        g = variant(d, v)
        okv, sv, _, _ = verdict(g)
        L.append(f"| {v} | " + " | ".join(_cell(sv[s]) for s in ("main", "fresh", "other", "new")) +
                 f" | {_cell(g['R'])} | {_t(g['R']):+.2f} | {_z(g):+.1f} | {'yes' if okv else 'no'} |")
    L += report_b()
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


def report_b() -> list[str]:
    fs = [OUT / f"v76b_{p}.csv" for p in LIVE8 if (OUT / f"v76b_{p}.csv").exists()]
    if not fs:
        return []
    b = pd.concat([pd.read_csv(f) for f in fs], ignore_index=True)
    L = ["", "## Part B: live strategies, own target vs nearest DOL >= 3R (v61 replay fills, same simulator)", "",
         f"{len(b)} filled trades, {b['dol_tgt'].isna().sum()} with no DOL >= 3R (kept their own target). "
         "Own-target R here is re-scored with the backtest simulator (single target, no 50% management), so it can "
         "differ from the replay's R; both columns use the same simulator.", "",
         "| Strategy | Trades | own target 2022-23 | DOL 2022-23 | own 2024-26 | DOL 2024-26 | own total R | DOL total R "
         "| DOL target passes |", "|---|---|---|---|---|---|---|---|---|"]
    for s, g in b.groupby("strategy"):
        g = g.dropna(subset=["R_own", "R_dol"])
        a, c = g[g["year"] < 2024], g[g["year"] >= 2024]
        ok = (len(a) and len(c) and a["R_dol"].mean() > a["R_own"].mean() and c["R_dol"].mean() > c["R_own"].mean()
              and g["R_dol"].sum() >= g["R_own"].sum())
        L.append(f"| {s} | {len(g)} | {a['R_own'].mean():+.2f} ({len(a)}) | {a['R_dol'].mean():+.2f} | "
                 f"{c['R_own'].mean():+.2f} ({len(c)}) | {c['R_dol'].mean():+.2f} | {g['R_own'].sum():+.1f} | "
                 f"{g['R_dol'].sum():+.1f} | {'yes' if ok else 'no'} |")
    L += ["", f"Median reward:risk own {b['own_rr'].median():.1f}, DOL {b['dol_rr'].median():.1f}. DOL kinds used: " +
          ", ".join(f"{k} {v}" for k, v in (b['dol_kind'] + ' ' + b['dol_tf'].fillna('')).str.strip()
                    .value_counts().head(8).items()) + "."]
    return L


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "audit":
        r = audit()
        print((r["problems"] != "").sum(), "of", len(r), "trades with problems")
        print(r[r["problems"] != ""].to_string())
        rc = audit(corrupt=16)
        print("corrupted rows flagged:", (rc["problems"] != "").sum(), "of 16 corrupted (100 checked)")
    elif a and a[0] == "B":
        for p in a[1:] or LIVE8:
            run_b(p)
    elif a:
        for p in a:
            run_pair(p)
    else:
        report()
