"""Spec v78 (docs/spec-v78-techriz.md): Techriz's key level -> session sweep -> CISD model.

Bias D1 trend up + weekly not down; first touch of a bullish H4 FVG / order block in discount; a session low taken by
the move into it; M15 CISD (close above the open of the down-close run that made the low) in London / New York within
48 candles, zone not closed through first; buy limit at the CISD line (else at the source candle's open) when the
nearest untaken H1 swing high is >= 3R away; stop under the low - 2 spreads. Sells run on mirrored prices.

    python -m backtest.techriz_v78 PAIR       -> backtest/out/v78_PAIR.csv
    python -m backtest.techriz_v78 audit      -> backtest/out/v78_audit*.csv
    python -m backtest.techriz_v78            -> backtest/reports/techriz_v78.md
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
from engine.sessions import session_of  # noqa: E402
from engine.smc_poi import htf_zones  # noqa: E402
from engine.smc_ranging import ranging_at  # noqa: E402
from engine.smc_structure import dealing_range  # noqa: E402
from engine.structure import cisd_level  # noqa: E402

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "techriz_v78.md"
NEWS = ROOT / "data" / "news" / "high_impact_2022_2026.csv"
PRE = 12            # confirmation candles before the first touch: the session low must still be untaken then
WAIT = 48           # confirmation candles from the first touch to the CISD
VALID = 12          # confirmation candles the limit stays
MIN_RR = 3.0
HOLD = "5D"
T22 = pd.Timestamp("2022-01-01", tz="UTC").value
PAIRINGS = {"H4": "M15", "D1": "H1", "H1": "M5"}            # key level -> confirmation (his time-frame map)
TF_NS = {tf: pd.Timedelta(x).value for tf, x in (("M5", "5min"), ("M15", "15min"), ("H1", "1h"))}
COMBOS = {"line nearest": ("line", "nearest"), "market nearest": ("market", "nearest"),
          "line fixed 3R": ("line", "fixed3"), "line fixed 5R": ("line", "fixed5"),
          "line nearest >= 3R": ("line", "nearest3"), "line DOL >= 3R": ("line", "dol3")}
NEVER = np.iinfo(np.int64).max


def _ns(x):
    return pd.DatetimeIndex(x).as_unit("ns").asi8


def _space(F: pd.DataFrame, d: int):
    """open, high, low, close in buy space (sells mirrored: a bearish pattern becomes a bullish one)."""
    o, h, l, c = (F[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    return (o, h, l, c) if d == 1 else (-o, -l, -h, -c)


# ------------------------------------------------------------------ the rule (buy space)
def find(o, h, l, c, zlo, zhi, zcreated, op, s_lvl, s_known, s_end, pre=PRE, wait=WAIT):
    """Candidate setups in buy space. o/h/l/c/op = confirmation-TF candles (op = open times ns); zones (zlo, zhi,
    zcreated = ns known); session lows (s_lvl, s_known, s_end = known / taken-or-expired, ns).
    Each: zone index, touch, low (running low at the CISD), cisd (candle), line, source (last down-close candle),
    sweep (a session low untaken `pre` candles before the touch sits above the low)."""
    n = len(c)
    a = np.searchsorted(op, zcreated, side="left")
    touch = dol._first_reach(-l, a, -zhi)                    # first candle with low <= zone high
    out = []
    for z in np.argsort(touch, kind="stable"):
        f = int(touch[z])
        if f >= n:
            continue
        b, cis = f, None
        for m in range(f, min(f + wait + 1, n)):
            if l[m] < l[b]:
                b = m
            if c[m] < zlo[z]:                                # body closed through the zone: broken
                break
            got = cisd_level(-o, -c, b)                      # engine CISD on mirrored prices = buy-side CISD
            if got is None:
                continue
            line, last_dn = -got[0], got[1]
            if m >= max(last_dn + 1, b) and c[m] > line:
                cis = (m, line, last_dn)
                break
        if cis is None:
            continue
        m, line, last_dn = cis
        ts = op[max(f - pre, 0)]
        sweep = bool(np.any((s_known <= ts) & (s_end > ts) & (s_lvl > l[b])))
        out.append({"z": int(z), "touch": f, "low": b, "cisd": m, "line": float(line), "source": float(o[last_dn]),
                    "src_i": int(last_dn), "sweep": sweep})
    return out


def swing_highs(F: pd.DataFrame, base: pd.DataFrame, d: int) -> pd.DataFrame:
    """H1 3-candle swing highs (buys; swing lows for sells): level (real), known (close of the next candle),
    taken (close time of the first base candle that trades through it)."""
    h, l = F["high"].to_numpy(float), F["low"].to_numpy(float)
    tc = _ns(F["close_time_utc"])
    x = h if d == 1 else -l
    j = np.where((x[1:-1] > x[:-2]) & (x[1:-1] > x[2:]))[0] + 1
    df = pd.DataFrame({"level": d * x[j], "side": d, "known": tc[j + 1], "expire": NEVER, "kind": "swing", "tf": "H1",
                       "strict": True})
    df["taken"] = dol.reached(df, base)
    return df


def nearest_high(sw: pd.DataFrame, t: int, e: float, d: int, min_dist: float = 0.0):
    """Nearest untaken swing (real level) beyond entry e by at least min_dist, known at t. None if none."""
    lv = sw["level"].to_numpy(float)
    m = (sw["known"].to_numpy(np.int64) <= t) & (sw["taken"].to_numpy(np.int64) > t) & (d * (lv - e) > min_dist)
    if not m.any():
        return None
    v = lv[m]
    return float(v[np.argmin(d * (v - e))])


# ------------------------------------------------------------------ one market
def candidates(pair, sp, m1, F, kl, d):
    ltf = PAIRINGS[kl]
    L = F[ltf] if ltf in F else resample(m1, ltf, "utc0")
    o, h, l, c = _space(L, d)
    op, tc = _ns(L.index), _ns(L["close_time_utc"])
    Z = htf_zones(F[kl], kl)
    Z = Z[(Z["dir"] == d) & Z["type"].isin(["FVG", "OB"])].reset_index(drop=True)
    Z["prio"] = (Z["type"] != "FVG").astype(int)
    if d == 1:
        zlo, zhi = Z["lo"].to_numpy(float), Z["hi"].to_numpy(float)
    else:
        zlo, zhi = -Z["hi"].to_numpy(float), -Z["lo"].to_numpy(float)
    S = pd.DataFrame(dol.session_pools(L), columns=["level", "side", "known", "expire", "kind", "tf", "strict"])
    S = S[S["side"] == -d].reset_index(drop=True)
    S["taken"] = dol.reached(S, L)
    s_end = np.minimum(S["expire"].to_numpy(np.int64), S["taken"].to_numpy(np.int64))
    raw = find(o, h, l, c, zlo, zhi, Z["created"].to_numpy(np.int64), op, d * S["level"].to_numpy(float),
               S["known"].to_numpy(np.int64), s_end)
    Kf = F[kl]
    ko, kh, kl_, kc = (Kf[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    rh, rl = dealing_range(ko, kh, kl_, kc)
    ktc = _ns(Kf["close_time_utc"])
    rows, seen = [], {}
    for x in raw:
        z = Z.iloc[x["z"]]
        k = int(np.searchsorted(ktc, op[x["touch"]], side="right")) - 1
        eq = (rh[k] + rl[k]) / 2 if k >= 0 else np.nan
        mid = (z["lo"] + z["hi"]) / 2
        pd_ok = bool(np.isfinite(eq) and d * (eq - mid) > 0)
        key = x["cisd"]
        r = {"pair": pair, "kl": kl, "ltf": ltf, "dir": d, "ztype": z["type"], "zlo": z["lo"], "zhi": z["hi"],
             "t_zone": int(z["created"]), "t_touch": int(op[x["touch"]]), "t_low": int(op[x["low"]]),
             "t_cisd": int(op[x["cisd"]]), "t_dec": int(tc[x["cisd"]]), "t_src": int(op[x["src_i"]]),
             "low": d * l[x["low"]], "line": d * x["line"], "source": d * x["source"], "close": d * c[x["cisd"]],
             "stop": d * (l[x["low"]] - 2 * sp), "sweep": x["sweep"], "pd_ok": pd_ok, "prio": int(z["prio"]),
             "session": session_of(pd.Timestamp(int(op[x["cisd"]]), tz="UTC")), "spread": sp}
        if key in seen:                                       # one setup per CISD candle: FVG before OB
            if r["prio"] < rows[seen[key]]["prio"]:
                rows[seen[key]] = r
            continue
        seen[key] = len(rows)
        rows.append(r)
    return rows, L


def _target(kind, sw, P, t, e, risk, d):
    if kind == "fixed3":
        return e + d * 3 * risk
    if kind == "fixed5":
        return e + d * 5 * risk
    if kind == "nearest3":
        return nearest_high(sw, t, e, d, MIN_RR * risk)
    if kind == "dol3":
        p = P.nearest(t, e, d, MIN_RR * risk) if P is not None else None
        return p["level"] if p else None
    return nearest_high(sw, t, e, d)


def plan(r, kind, ent, sw, P):
    """(entry, target, entry label) for a candidate, or None (no entry gives >= 3R)."""
    d, t, st = r["dir"], r["t_dec"], r["stop"]
    tries = [("market", r["close"])] if ent == "market" else [("line", r["line"]), ("source", r["source"])]
    if kind != "nearest":
        tries = tries[:1]
    for lab, e in tries:
        risk = d * (e - st)
        if risk <= 0:
            continue
        tg = _target(kind, sw, P, t, e, risk, d)
        if tg is not None and d * (tg - e) >= MIN_RR * risk - 1e-12:
            return e, tg, lab
    return None


def run_pair(pair: str, kls=("H4", "D1", "H1")) -> pd.DataFrame:
    from backtest.advanced import Outcome
    from backtest.ob_v21 import trend_lookup
    sp, m1, F = load(pair)
    M5 = resample(m1, "M5", "utc0")
    F = {**F, "M5": M5}
    d1, wk = trend_lookup(F["D1"]), weekly_lookup(F["D1"])
    D1 = F["D1"]
    dtc = _ns(D1["close_time_utc"])
    news = dol.load_news(NEWS) if dol.uses_usd_news(pair) else None
    P = dol.build({k: F[k] for k in ("M15", "H1", "H4", "D1")}, M5, M5, sp, news)
    oc = Outcome(m1, sp, "H1")
    oc.hold = pd.Timedelta(HOLD).value
    ot, oH, oL = oc.t, oc.H, oc.L
    rows = []
    for d in (1, -1):
        sw = swing_highs(F["H1"], M5, d)
        for kl in kls:
            cands, L = candidates(pair, sp, m1, F, kl, d)
            step = TF_NS[PAIRINGS[kl]]
            for r in cands:
                t = r["t_dec"]
                if t < T22:
                    continue
                k = int(np.searchsorted(dtc, t, side="right")) - 1
                rg = ranging_at(D1, k, "ore", 20) if k >= 0 else None
                r.update({"trD": d1(t), "wk": wk(t), "ranging": bool(rg) if rg is not None else False})
                for name, (ent, kind) in COMBOS.items():
                    if kind == "dol3" and kl != "H4":
                        continue
                    p = plan(r, kind, ent, sw, P)
                    if p is None:
                        continue
                    e, tg, lab = p
                    if lab == "market":
                        window = None
                    else:                                 # limit: 12 candles, cancelled if the target trades first
                        end = t + VALID * step
                        a, b = np.searchsorted(ot, t, side="left"), np.searchsorted(ot, end, side="left")
                        hit = np.where((oH[a:b] >= tg) if d == 1 else (oL[a:b] <= tg))[0]
                        if len(hit):
                            end = int(ot[a + hit[0]])
                        window = (t, end)
                    res = oc("long" if d == 1 else "short", e, r["stop"], None, tg, t, window)
                    base = {**r, "combo": name, "entry_kind": lab, "e": e, "tgt": tg,
                            "rr": d * (tg - e) / (d * (e - r["stop"]))}
                    if not res or res["R"] is None:
                        rows.append({**base, "filled": False})
                        continue
                    rows.append({**base, "filled": True, "time": int(res["time"]), "R": res["R"],
                                 "hit": res["hit_T2"], "chance": res["p_T2"]})
    out = pd.DataFrame(rows)
    OUT.mkdir(exist_ok=True)
    out.to_csv(OUT / f"v78_{pair}.csv", index=False)
    print(pair, len(out), int(out["filled"].sum()) if len(out) else 0, flush=True)
    return out


# ------------------------------------------------------------------ selections
def bias_ok(g):
    return (g["trD"] == g["dir"]) & (g["wk"] != -g["dir"])


PRIMARY = {"kl": "H4", "combo": "line nearest", "sweep": True, "pd": True, "bias": True, "sess": ("london", "newyork"),
           "ranging": None, "ztype": None}
VARIANTS = {
    "primary": {},
    "no session sweep (control)": {"sweep": None},
    "no premium/discount (control)": {"pd": None},
    "no bias (control)": {"bias": None},
    "D1 key level -> H1 CISD": {"kl": "D1"},
    "H1 key level -> M5 CISD": {"kl": "H1"},
    "market at the CISD close": {"combo": "market nearest"},
    "target fixed 3R": {"combo": "line fixed 3R"},
    "target fixed 5R": {"combo": "line fixed 5R"},
    "target nearest H1 high >= 3R": {"combo": "line nearest >= 3R"},
    "target nearest DOL >= 3R": {"combo": "line DOL >= 3R"},
    "London only": {"sess": ("london",)},
    "+ D1 not ranging": {"ranging": False},
    "FVG zones only": {"ztype": "FVG"},
    "OB zones only": {"ztype": "OB"},
}


def select(d, name, filled=True):
    v = {**PRIMARY, **VARIANTS[name]}
    g = d[(d["kl"] == v["kl"]) & (d["combo"] == v["combo"])]
    if v["sweep"]:
        g = g[g["sweep"].astype(bool)]
    if v["pd"]:
        g = g[g["pd_ok"].astype(bool)]
    if v["bias"]:
        g = g[bias_ok(g)]
    g = g[g["session"].isin(v["sess"])]
    if v["ranging"] is False:
        g = g[~g["ranging"].astype(bool)]
    if v["ztype"]:
        g = g[g["ztype"] == v["ztype"]]
    return g[g["filled"].astype(bool)] if filled else g


# ------------------------------------------------------------------ audit (separate code from raw candles)
def _check(r, sp, m1, F, M5):
    pr = []
    d = int(r["dir"])
    g = (lambda v: v) if d == 1 else (lambda v: -v)
    L = F["M15"]
    op = _ns(L.index)
    O, C = g(L["open"].to_numpy(float)), g(L["close"].to_numpy(float))
    Lo = g((L["low"] if d == 1 else L["high"]).to_numpy(float))
    zlo, zhi = (r["zlo"], r["zhi"]) if d == 1 else (-r["zhi"], -r["zlo"])
    ix = lambda v: int(np.searchsorted(op, int(v)))  # noqa: E731
    f, b, m, s = ix(r["t_touch"]), ix(r["t_low"]), ix(r["t_cisd"]), ix(r["t_src"])
    a = int(np.searchsorted(op, int(r["t_zone"]), side="left"))
    if not (Lo[f] <= zhi and all(Lo[j] > zhi for j in range(a, f))):
        pr.append("first touch")
    if not (f <= b <= m and abs(Lo[b] - Lo[f:m + 1].min()) < 1e-12 and m - f <= WAIT):
        pr.append("low")
    if any(C[j] < zlo for j in range(f, m + 1)):
        pr.append("zone broken")
    j = s                                                   # independent CISD: down-close run at/before the low
    if not (C[s] < O[s] and s <= b and b - s <= 10 and all(not C[x] < O[x] for x in range(s + 1, b + 1))):
        pr.append("source candle")
    while j - 1 >= 0 and C[j - 1] < O[j - 1]:
        j -= 1
    if abs(O[j] - g(r["line"])) > 1e-9 or not C[m] > O[j]:
        pr.append("CISD line")
    if abs(O[s] - g(r["source"])) > 1e-9:
        pr.append("source open")
    if abs(g(r["stop"]) - (Lo[b] - 2 * sp)) > 1e-9:
        pr.append("stop")
    if session_of(pd.Timestamp(int(r["t_cisd"]), tz="UTC")) not in ("london", "newyork"):
        pr.append("session")
    # look-ahead: rebuild from candles cut at the decision
    cut = pd.Timestamp(int(r["t_dec"]), tz="UTC")
    Fx = {tf: F[tf][pd.DatetimeIndex(F[tf]["close_time_utc"]) <= cut] for tf in ("D1", "H4", "H1", "M15")}
    rows, _ = candidates(r["pair"], sp, m1, Fx, "H4", d)
    same = [x for x in rows if x["t_cisd"] == r["t_cisd"]]
    if not same or abs(same[0]["line"] - r["line"]) > 1e-9 or bool(same[0]["sweep"]) != bool(r["sweep"]) \
            or bool(same[0]["pd_ok"]) != bool(r["pd_ok"]):
        pr.append("look-ahead / rebuild")
    # session low swept (separate code): a finished session's low, still untaken at ts, above the running low
    ts = int(op[max(f - PRE, 0)])
    ok = False
    for _, tz, h0, h1 in dol.SESSIONS:
        loc = L.index.tz_convert(tz)
        d0 = pd.Timestamp(ts, tz="UTC").tz_convert(tz).normalize().tz_localize(None)
        for k in range(-2, 1):
            day = (d0 + pd.Timedelta(days=k)).tz_localize(tz)
            known = (day + pd.Timedelta(hours=h1)).value
            if not (known <= ts < known + pd.Timedelta("24h").value):
                continue
            msk = (loc >= day + pd.Timedelta(hours=h0)) & (loc < day + pd.Timedelta(hours=h1))
            if not msk.any():
                continue
            sl = Lo[msk].min()
            after = (op >= known) & (op < ts)
            if (not after.any() or Lo[after].min() >= sl) and sl > Lo[b]:
                ok = True
    if ok != bool(r["sweep"]):
        pr.append("session sweep")
    # target: nearest untaken H1 swing high above the entry, from candles closed by the decision
    H1 = Fx["H1"]
    x = g((H1["high"] if d == 1 else H1["low"]).to_numpy(float))
    htc = _ns(H1["close_time_utc"])
    M5x = M5[_ns(M5["close_time_utc"]) <= int(r["t_dec"])]
    mx = g((M5x["high"] if d == 1 else M5x["low"]).to_numpy(float))
    e = g(r["e"])
    best = None
    for q in range(1, len(x) - 1):
        if not (x[q] > x[q - 1] and x[q] > x[q + 1]) or x[q] <= e or htc[q + 1] > int(r["t_dec"]):
            continue
        later = mx[_ns(M5x.index) >= htc[q + 1]]
        if len(later) and later.max() > x[q]:
            continue
        best = x[q] if best is None else min(best, x[q])
    if r["combo"] == "line nearest" and (best is None or abs(best - g(r["tgt"])) > 1e-9):
        pr.append("target")
    return pr


def audit(n_trades: int = 100, seed: int = 17, corrupt: int = 0) -> pd.DataFrame:
    allp = list(sum(ORIGINAL.values(), ())) + list(NEW)
    dd = pd.concat([pd.read_csv(OUT / f"v78_{p}.csv") for p in allp if (OUT / f"v78_{p}.csv").exists()],
                   ignore_index=True)
    pick = select(dd, "primary").sample(n_trades, random_state=seed).copy()
    if corrupt:
        rng = np.random.default_rng(seed)
        for j, ix in enumerate(rng.choice(pick.index, corrupt, replace=False)):
            col = ("line", "stop", "tgt", "t_low")[j % 4]
            pick.loc[ix, col] = pick.loc[ix, col] + (pd.Timedelta("15min").value if col == "t_low"
                                                     else 3 * pick.loc[ix, "spread"] * pick.loc[ix, "dir"])
    out = []
    for pair, gp in pick.groupby("pair"):
        sp, m1, F = load(pair)
        M5 = resample(m1, "M5", "utc0")
        for _, r in gp.iterrows():
            try:
                pr = ", ".join(_check(r, sp, m1, F, M5))
            except (ValueError, IndexError, KeyError) as e:
                pr = f"check failed ({type(e).__name__})"
            out.append({"pair": pair, "t_cisd": r["t_cisd"], "dir": r["dir"], "problems": pr})
    res = pd.DataFrame(out)
    res.to_csv(OUT / ("v78_audit_corrupt.csv" if corrupt else "v78_audit.csv"), index=False)
    return res


# ------------------------------------------------------------------ report
def verdict(g):
    sets = {s: g[g["set"] == s]["R"] for s in ("main", "fresh", "other", "new")}
    h1, h2 = g[g["year"] < 2024]["R"], g[g["year"] >= 2024]["R"]
    ok = (all(len(x) and x.mean() > 0 for x in sets.values()) and len(h1) and h1.mean() > 0 and len(h2)
          and h2.mean() > 0 and len(sets["main"]) >= 30 and _t(g["R"]) >= 2.5 and _z(g) >= 2)
    return bool(ok), sets, h1, h2


def load_all() -> pd.DataFrame:
    allp = list(sum(ORIGINAL.values(), ())) + list(NEW)
    d = pd.concat([pd.read_csv(OUT / f"v78_{p}.csv") for p in allp if (OUT / f"v78_{p}.csv").exists()],
                  ignore_index=True)
    d["year"] = pd.to_datetime(d["t_dec"], unit="ns", utc=True).dt.year
    setof = {p: s for s, ps in ORIGINAL.items() for p in ps}
    d["set"] = d["pair"].map(setof).fillna("new")
    return d


def report() -> int:
    d = load_all()
    allp = list(sum(ORIGINAL.values(), ())) + list(NEW)
    base = select(d, "primary")
    allc = select(d, "primary", filled=False)
    ok, sets, h1, h2 = verdict(base)
    L = ["# Spec v78: Techriz's key level -> session sweep -> CISD model", "",
         "Spec: `docs/spec-v78-techriz.md` (written before the run). After spread. Cells: trades · avg R · total R · "
         "win rate. z = wins vs chance (risk / (risk + reward)). t = pooled t-statistic.", "",
         "## Primary (H4 key level, M15 CISD, limit at the CISD line else the source candle, nearest H1 high >= 3R)",
         "", "| Set | Trades · avg R · total · win |", "|---|---|"]
    for s, x in sets.items():
        L.append(f"| {s} | {_cell(x)} |")
    L += [f"| all 24 markets | {_cell(base['R'])} |", "",
          f"Before 2024 {_cell(h1)}; from 2024 {_cell(h2)}; t {_t(base['R']):+.2f}; z {_z(base):+.1f}; "
          f"average reward:risk {base['rr'].mean():.1f}; target hit {base['hit'].mean() * 100:.1f}% vs chance "
          f"{base['chance'].mean() * 100:.1f}%; orders {len(allc)}, filled {len(base)}; entries at the CISD line "
          f"{(base['entry_kind'] == 'line').sum()}, at the source candle {(base['entry_kind'] == 'source').sum()}.",
          "", f"**Primary {'WORKS' if ok else 'FAILS'}** (pre-registered test).", "",
          "| Year | Trades · avg R · total · win |", "|---|---|"]
    for y, g in base.groupby("year"):
        L.append(f"| {y} | {_cell(g['R'])} |")
    L += ["", "| Group | Trades · avg R · total · win |", "|---|---|"]
    for k, g in base.groupby("session"):
        L.append(f"| CISD in {k} | {_cell(g['R'])} |")
    for k, g in base.groupby("ztype"):
        L.append(f"| zone {k} | {_cell(g['R'])} |")
    for k, g in base.groupby("entry_kind"):
        L.append(f"| entry at the {k} | {_cell(g['R'])} |")
    L.append(f"| without the top 5 winners | {_cell(base['R'].sort_values().iloc[:-5])} |")
    L += ["", "| Market | Set | Trades · avg R · total · win |", "|---|---|---|"]
    setof = {p: s for s, ps in ORIGINAL.items() for p in ps}
    for p_ in allp:
        L.append(f"| {p_} | {setof.get(p_, 'new')} | {_cell(base[base['pair'] == p_]['R'])} |")
    L += ["", "## Variants (shown, not judged: a pass here is only a lead)", "",
          "| Variant | main | fresh | other | new 15 | all | before 2024 | from 2024 | t | z | every test |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for v in VARIANTS:
        g = select(d, v)
        okv, sv, a, b = verdict(g)
        L.append(f"| {v} | " + " | ".join(_cell(sv[s]) for s in ("main", "fresh", "other", "new")) +
                 f" | {_cell(g['R'])} | {_cell(a)} | {_cell(b)} | {_t(g['R']):+.2f} | {_z(g):+.1f} | "
                 f"{'yes' if okv else 'no'} |")
    funnel = d[(d["kl"] == "H4") & (d["combo"] == "line nearest")]
    L += ["", "Funnel (H4 key level, every CISD found after a first touch, before the 3R check drops some): "
          f"session sweep {funnel['sweep'].mean() * 100:.0f}%, discount/premium {funnel['pd_ok'].mean() * 100:.0f}%, "
          f"bias {bias_ok(funnel).mean() * 100:.0f}%, London/NY {funnel['session'].isin(['london', 'newyork']).mean() * 100:.0f}%."]
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "audit":
        r = audit()
        print((r["problems"] != "").sum(), "of", len(r), "trades with problems")
        print(r[r["problems"] != ""].to_string())
        rc = audit(corrupt=16)
        print("corrupted rows flagged:", (rc["problems"] != "").sum(), "of 16 corrupted (100 checked)")
    elif a:
        for p in a:
            run_pair(p)
    else:
        report()
