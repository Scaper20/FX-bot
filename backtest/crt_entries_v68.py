"""Spec v68 (docs/spec-v68-crt-entry-models.md): lower-timeframe entry models paired with CRT, on every CRT setup the
live engine finds, and whether they catch the setups the live triggers miss.

    python -m backtest.crt_entries_v68 PAIR   -> backtest/out/v68_PAIR.csv (+ v68f_PAIR.csv funnel)
    python -m backtest.crt_entries_v68        -> backtest/reports/crt_entries_v68.md

Bearish logic on the engine's views (bullish setups use its mirrored prices), as engine/setups.py does.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.anatomy_v62 import hold_fn, sim  # noqa: E402
from backtest.irl_fvg_v49 import market  # noqa: E402
from engine import config as K  # noqa: E402
from engine import live as LV  # noqa: E402
from engine import smc_structure as SMC  # noqa: E402
from engine import structure as S  # noqa: E402
from engine.candles import clean, load_m1_csv  # noqa: E402
from engine.htf_bias import sentiment  # noqa: E402
from engine.sessions import friday_late, session_flags  # noqa: E402
from engine.setups import Market, _htf_features, _idx_closed_by, _t3, find_orders, window_ends  # noqa: E402

OUT = ROOT / "backtest" / "out"
START = pd.Timestamp("2021-11-15", tz="UTC")
TESTED = {"D1": ("H1", "M15"), "H4": ("H1", "M15", "M5")}
SB_HOURS = (3, 10, 14)
FUNNEL = ("option_1to3", "session", "direction", "weekly", "monthly", "fvg", "spread", "pair")
CONFIRM = ("cisd", "mss", "cisd_loose", "ifvg", "engulf", "pin")


def signals(E, top, e_s_last, scan_end, atr, etf):
    """Model -> (signal candle, limit price or None) in bear space. A market entry uses the decision close."""
    o, h, l, c = E.o, E.h, E.l, E.c
    out = {"cisd": S.first_cisd(o, c, top, scan_end), "mss": S.first_mss(l, c, top, scan_end, K.SWING_N)}
    # cisd_loose: the up-close run may contain small opposite candles
    j = top
    while j >= 0 and top - j <= 10 and not c[j] > o[j]:
        j -= 1
    sig = -1
    if j >= 0 and top - j <= 10:
        last_up, first = j, j
        k = j - 1
        while k >= 0:
            small = abs(c[k] - o[k]) < 0.3 * atr[k] if np.isfinite(atr[k]) else False
            if c[k] > o[k]:
                first = k
            elif not small:
                break
            k -= 1
        lvl = o[first]
        for x in range(max(last_up + 1, top), scan_end):
            if c[x] < lvl:
                sig = x
                break
    out["cisd_loose"] = sig
    # ifvg: the latest bullish FVG of the move into the top, closed through
    sig = -1
    for x in range(top - 2, max(top - 30, 0) - 1, -1):
        if l[x + 2] > h[x]:
            bot = h[x]
            for y in range(top + 1, scan_end):
                if c[y] < bot:
                    sig = y
                    break
            break
    out["ifvg"] = sig
    # engulf: bearish engulfing within 6 candles of the top
    sig = -1
    for x in range(max(top, 1), min(top + 7, scan_end)):
        if c[x] < o[x] and c[x - 1] > o[x - 1] and c[x] < o[x - 1] and o[x] >= c[x - 1]:
            sig = x
            break
    out["engulf"] = sig
    # pin: the top candle or the next is a pin bar
    sig = -1
    for x in (top, top + 1):
        if x >= scan_end:
            break
        rng, body = h[x] - l[x], abs(c[x] - o[x])
        up = h[x] - max(o[x], c[x])
        if rng > 0 and up >= 2 * body and up >= 0.5 * rng and c[x] <= l[x] + 0.5 * rng:
            sig = x
            break
    out["pin"] = sig
    lim = {}
    m = out["mss"]
    if m >= 0:
        lo = float(l[top:m + 1].min())
        leg = h[top] - lo
        fvgs = [g for a in range(top, m - 1) if (g := S.bear_fvg_at(h, l, a)) is not None]
        # unicorn: an FVG of the drop overlapping the breaker (down-close run at the swing low the MSS broke)
        t = S.last_swing_low(l, top, K.SWING_N, 60)
        if t >= 0:
            b = t
            while b >= max(t - 3, 0) and not c[b] < o[b]:
                b -= 1
            if b >= max(t - 3, 0):
                f = b
                while f - 1 >= 0 and c[f - 1] < o[f - 1]:
                    f -= 1
                zlo, zhi = float(l[f:b + 1].min()), float(h[f:b + 1].max())
                for bot, tp in fvgs:
                    a_, b_ = max(bot, zlo), min(tp, zhi)
                    if a_ < b_:
                        lim["unicorn"] = (m, a_)
                        break
        # ote: 2022 model - an FVG of the leg overlaps the 0.62-0.79 band, limit at 0.705
        if leg > 0 and any(tp >= lo + 0.62 * leg and bot <= lo + 0.79 * leg for bot, tp in fvgs):
            lim["ote"] = (m, lo + 0.705 * leg)
    if etf in ("M5", "M15"):
        for a in range(top, scan_end - 2):
            g = S.bear_fvg_at(h, l, a)
            if g is None:
                continue
            ny = pd.Timestamp(int(E.t_close[a + 2]), tz="UTC").tz_convert("America/New_York")
            if ny.hour in SB_HOURS:
                lim["sb"] = (a + 2, g[0])
                break
    if etf == "H1":
        ob = SMC.sr_order_block(o, h, l, c, top, -1, j=e_s_last, quality=False)
        if ob:
            lim["h1ob"] = (e_s_last, float(ob["near"]))
    return out, lim


def run_pair(pair: str) -> None:
    mk = market(pair)
    sp = mk["spread"]
    m1, _ = clean(load_m1_csv(ROOT / mk["file"]))
    mkt = Market(m1, data_end=m1.index[-1] + pd.Timedelta("1min"))
    M5 = mkt.frames["M5"]
    t5, h5, l5, c5 = M5.index.as_unit("ns").asi8, *(M5[k].to_numpy(float) for k in ("high", "low", "close"))
    rc = {tf: pd.DatetimeIndex(mkt.frames[tf]["close_time_utc"]).as_unit("ns").asi8 for tf in ("H4", "D1")}
    D1 = mkt.frames["D1"]
    htf_cache: dict = {}

    def htf(t_ns):
        day = t_ns // (3600 * 10**9)
        if day not in htf_cache:
            htf_cache[day] = sentiment(D1, t_ns)
        return htf_cache[day]

    rows, funnel = [], []
    for range_tf, etfs in TESTED.items():
        R0 = mkt.view[(range_tf, False)]
        for i in range(len(R0.o) - 3):
            if R0.t_open[i] < START.value:
                continue
            for k in (1, 2):
                for mir in (False, True):
                    R = mkt.view[(range_tf, mir)]
                    s = i + k
                    if s + 2 >= len(R.o):
                        continue
                    rh, rl = R.h[i], R.l[i]
                    if rh <= rl or (k == 2 and (R.h[i + 1] > rh or R.l[i + 1] < rl)):
                        continue
                    if not (R.h[s] > rh and S.crt_inside(R.o, R.h, R.l, R.c, i, R.c[s])) or R.l[s] < rl:
                        continue
                    d = 1 if mir else -1
                    sg = -1.0 if mir else 1.0
                    sweep = R.h[s]
                    end2 = window_ends(mkt, range_tf, R, s)
                    sid = f"{pair}-{range_tf}-{int(R.t_open[i])}-k{k}-{'L' if mir else 'S'}"
                    # live: any option meeting every current rule on the live entry timeframes
                    live_trig, live_rec = False, False
                    stages = dict.fromkeys(FUNNEL, False)
                    for etf in K.RANGE_TO_ENTRY[range_tf]:
                        orders, why = find_orders(mkt, range_tf, etf, i, k, mir, sp)
                        live_trig |= why in ("ok", "rr_too_small")
                        for o_ in orders:
                            for op in LV._options(pair, range_tf, etf, o_, mir, sp):
                                hb = htf(int(o_["t_dec"]))
                                r = op["rules"]
                                seq = [True, r["session_ok"], r["direction_ok"],
                                       hb.get("W", {}).get("structure", 0) != -d, hb.get("M", {}).get("crt", 0) != -d,
                                       r["fvg_ok"], r["cost_ok"], pair not in K.CRT_OFF_PAIRS]
                                for q, name in enumerate(FUNNEL):
                                    stages[name] |= all(seq[:q + 1])
                                live_rec |= all(seq)
                    funnel.append({"sid": sid, "pair": pair, "range_tf": range_tf, "dir": d, "t": int(R.t_close[s]),
                                   "live_trigger": live_trig, "live_rec": live_rec, **stages})
                    D = mkt.view[("D1", mir)]
                    di = _idx_closed_by(D, R.t_open[s])
                    trend_with = di >= 0 and int(mkt.d1_struct[di]) == d
                    T = {"T2": rl, "T3": _t3(R, i, s, rl)}
                    t1 = (rh + rl) / 2
                    for etf in etfs:
                        E = mkt.view[(etf, mir)]
                        e0 = int(np.searchsorted(E.t_open, R.t_open[s], side="left"))
                        e_s_last = _idx_closed_by(E, R.t_close[s])
                        e_end = _idx_closed_by(E, end2[2]) + 1
                        if e_s_last < e0:
                            continue
                        top = e0 + int(np.argmax(E.h[e0:e_s_last + 1]))
                        inv = S.first_true(E.h[top + 1:e_end] > sweep)
                        scan_end = top + 1 + inv if inv >= 0 else e_end
                        feats = _htf_features(mkt, range_tf, mir, i, s, top_time=E.t_open[top])
                        backed = bool(feats.get("htf_fvg") or feats.get("htf_ob"))
                        sig, lim = signals(E, top, e_s_last, scan_end, mkt.atr[etf], etf)
                        cand = []
                        for name in CONFIRM:
                            x = sig[name]
                            if x < 0:
                                continue
                            dec = max(x, e_s_last)
                            if dec >= scan_end:
                                continue
                            cand.append((name, "market", dec, float(E.c[dec]), True))
                            fv = S.latest_open_bear_fvg(E.h, E.l, top, dec)
                            if fv and fv["bottom"] > E.c[dec]:
                                cand.append((name, "limit", dec, float(fv["bottom"]), False))
                        for name, (x, px) in lim.items():
                            dec = max(x, e_s_last)
                            if dec < scan_end and px > E.c[dec]:
                                cand.append((name, "limit", dec, float(px), False))
                        for name, kind, dec, e, mkt_ in cand:
                            stop = sweep + 2 * sp
                            risk = stop - e
                            if risk <= 0:
                                continue
                            tg = None
                            for tn in ("T2", "T3"):
                                p = T[tn]
                                if p is not None and p < e and (e - p - sp) / (risk + sp) >= K.MIN_RR:
                                    tg = p
                                    break
                            if tg is None:
                                continue
                            t_dec = int(E.t_close[dec])
                            ts = pd.Timestamp(t_dec, tz="UTC")
                            hb = htf(t_dec)
                            res = sim(t5, h5, l5, c5, d=d, entry=sg * e, stop=sg * stop, target=sg * tg, t1=sg * t1,
                                      market=mkt_, t_dec=t_dec, t_end=int(end2[2]),
                                      hold_end=lambda q: hold_fn({"range_tf": range_tf}, {"order": {}}, rc)(q, t5),
                                      spread=sp)
                            if res["status"] != "filled":
                                continue
                            rows.append({
                                "sid": sid, "pair": pair, "range_tf": range_tf, "etf": etf, "dir": d, "model": name,
                                "entry": kind, "t_dec": t_dec, "R": res["R"], "hit": res.get("reason") == "target",
                                "chance": risk / (risk + e - tg), "cost": sp / risk,
                                "session_ok": session_flags(ts) in ("london", "newyork", "overlap") and not friday_late(ts),
                                "direction_ok": bool(trend_with or backed),
                                "weekly_ok": hb.get("W", {}).get("structure", 0) != -d,
                                "monthly_ok": hb.get("M", {}).get("crt", 0) != -d,
                                "has_fvg": S.latest_open_bear_fvg(E.h, E.l, top, dec) is not None,
                                "live_trigger": live_trig, "live_rec": live_rec})
        print(pair, range_tf, len(funnel), len(rows), flush=True)
    pd.DataFrame(rows).to_csv(OUT / f"v68_{pair}.csv", index=False)
    pd.DataFrame(funnel).to_csv(OUT / f"v68f_{pair}.csv", index=False)




# -------------------------------------------------------------------- report
SETS = {"main": ("GBPUSD", "XAUUSD"), "fresh": ("EURUSD", "XAGUSD"),
        "other": ("USDCHF", "GBPAUD", "AUDJPY", "EURNZD", "EURCAD")}
REPORT = ROOT / "backtest" / "reports" / "crt_entries_v68.md"
NAMES = {"cisd": "CISD (live trigger)", "mss": "MSS (live trigger)", "cisd_loose": "CISD, loose run",
         "ifvg": "Inversion FVG", "engulf": "Engulfing candle", "pin": "Pin bar", "unicorn": "Unicorn (breaker + FVG)",
         "ote": "2022 model / OTE", "sb": "Silver Bullet FVG", "h1ob": "H1 order block (Romeo Model 1)"}


def _cell(g):
    return f"{len(g)} · {g['R'].mean():+.2f} · {g['R'].sum():+.1f} · {(g['R'] > 0).mean() * 100:.0f}%" if len(g) else "0"


def _z(g, col="win"):
    """Wins (R > 0, the spec v62 measure; a time stop in profit counts) - or target reached (col='hit') - vs chance."""
    p = g["chance"].to_numpy(float)
    v = (p * (1 - p)).sum()
    x = (g["R"] > 0) if col == "win" else g["hit"].astype(bool)
    return (x.astype(float).sum() - p.sum()) / np.sqrt(v) if v > 0 else np.nan


def report() -> int:
    ps = [p for s in SETS.values() for p in s]
    d = pd.concat([pd.read_csv(OUT / f"v68_{p}.csv") for p in ps if (OUT / f"v68_{p}.csv").exists()], ignore_index=True)
    f = pd.concat([pd.read_csv(OUT / f"v68f_{p}.csv") for p in ps if (OUT / f"v68f_{p}.csv").exists()], ignore_index=True)
    setmap = {p: s for s, ps_ in SETS.items() for p in ps_}
    f["pair_stage"] = f["pair"].astype(bool)            # the funnel's 'pair' column was overwritten by the pair-rule stage
    f["pair"] = f["sid"].str.split("-").str[0]
    for g, col in ((d, "t_dec"), (f, "t")):
        g["set"] = g["pair"].map(setmap)
        g["year"] = pd.to_datetime(g[col], unit="ns", utc=True).dt.year
    L = ["# Spec v68: lower-timeframe entry models paired with CRT", "",
         "Spec: `docs/spec-v68-crt-entry-models.md` (written before the run). Every CRT setup the live engine finds, 9 "
         "markets, Nov 2021 - Nov 2026. After spread. Cells: trades · avg R · total R · win rate.", "",
         "## 1. Where CRT setups are lost (live engine and rules)", "",
         "Share of valid CRT sweeps (C2 swept one side and closed inside C1's body) that still have at least one live "
         "option after each rule, in order:", "",
         "| Stage | Main | Fresh | Other | All |", "|---|---|---|---|---|"]
    stages = [("valid CRT sweeps", None), ("a CISD or MSS trigger in time", "live_trigger")] + \
        [(n, "pair_stage" if n == "pair" else n) for n in FUNNEL]
    label = {"option_1to3": "an entry option with 1:3 or more", "session": "+ London / New York session",
             "direction": "+ D1 trend or HTF-backed", "weekly": "+ not against the weekly structure",
             "monthly": "+ not against a monthly CRT", "fvg": "+ an FVG in the entry move",
             "spread": "+ spread <= 30% of the risk", "pair": "+ not GBP/AUD (= a live order)"}
    for nm, col in stages:
        cells = []
        for s in ("main", "fresh", "other", None):
            g = f if s is None else f[f["set"] == s]
            cells.append(f"{len(g):,}" if col is None else f"{g[col].mean() * 100:.0f}%")
        L.append(f"| {label.get(nm, nm)} | " + " | ".join(cells) + " |")
    # what the setups removed by each rule would have made with the live CISD trigger (limit at the FVG, else market)
    L += ["", "What the setups each rule removes would have made, traded with the live CISD trigger (limit at the latest "
          "FVG of the move when there is one, else market at the close), by the first rule they fail:", "",
          "| First rule failed | Main | Fresh | Other | All |", "|---|---|---|---|---|"]
    c0 = d[d["model"] == "cisd"].sort_values(["entry"]).drop_duplicates(["sid", "etf"], keep="last")
    c0 = c0.sort_values("t_dec").drop_duplicates("sid")
    first = np.select([~c0["session_ok"].astype(bool), ~c0["direction_ok"].astype(bool), ~c0["weekly_ok"].astype(bool),
                       ~c0["monthly_ok"].astype(bool), ~c0["has_fvg"].astype(bool), c0["cost"] > 0.30,
                       c0["pair"] == "GBPAUD"],
                      ["session", "D1 trend / HTF-backed", "weekly structure", "monthly CRT", "FVG in the entry move",
                       "spread over 30%", "GBP/AUD"], "passes every rule")
    c0 = c0.assign(first=first)
    for nm in ("session", "D1 trend / HTF-backed", "weekly structure", "monthly CRT", "FVG in the entry move",
               "spread over 30%", "GBP/AUD", "passes every rule"):
        g = c0[c0["first"] == nm]
        L.append(f"| {nm} | " + " | ".join(_cell(g[g["set"] == s]) for s in SETS) + f" | {_cell(g)} |")
    ok = d["session_ok"] & d["direction_ok"] & d["weekly_ok"] & d["monthly_ok"] & (d["cost"] <= 0.30) & \
        (d["pair"] != "GBPAUD")
    g0 = d[ok].sort_values("t_dec").drop_duplicates(["sid", "model", "entry"])
    L += ["", "## 2. The models on the setups the live rules miss (no live order), all live rules except the FVG one",
          "", "Works = average R > 0 on all three sets and both halves, 20+ trades a set, targets above chance (z >= 2).",
          "z = wins (R > 0) vs chance, as in spec v62 (a time stop in profit counts; the far CRT targets are rarely "
          "reached inside the time stop, so target-only z is negative for every model, the live trigger included).",
          "", "| Model | Entry | Main | Fresh | Other | Before 2024 | From 2024 | z | Works |",
          "|---|---|---|---|---|---|---|---|---|"]
    works = []
    miss = g0[~g0["live_rec"].astype(bool)]
    for (m, e), g in miss.groupby(["model", "entry"]):
        sets = {s: g[g["set"] == s] for s in SETS}
        h1, h2 = g[g["year"] < 2024], g[g["year"] >= 2024]
        z = _z(g)
        ok_ = (all(len(sets[s]) >= 20 and sets[s]["R"].mean() > 0 for s in SETS) and len(h1) and h1["R"].mean() > 0
               and len(h2) and h2["R"].mean() > 0 and z >= 2)
        if ok_:
            works.append(f"{NAMES[m]} ({e})")
        L.append(f"| {NAMES[m]} | {e} | " + " | ".join(_cell(sets[s]) for s in SETS) +
                 f" | {_cell(h1)} | {_cell(h2)} | {z:+.1f} | {'**YES**' if ok_ else 'no'} |")
    L += ["", "Same, with the live FVG rule too:", "", "| Model | Entry | All sets | z |", "|---|---|---|---|"]
    for (m, e), g in miss[miss["has_fvg"].astype(bool)].groupby(["model", "entry"]):
        L.append(f"| {NAMES[m]} | {e} | {_cell(g)} | {_z(g):+.1f} |")
    L += ["", "## 3. The models on the setups the live rules do take (context)", "",
          "| Model | Entry | Main | Fresh | Other | All | z |", "|---|---|---|---|---|---|---|"]
    took = g0[g0["live_rec"].astype(bool)]
    for (m, e), g in took.groupby(["model", "entry"]):
        L.append(f"| {NAMES[m]} | {e} | " + " | ".join(_cell(g[g["set"] == s]) for s in SETS) +
                 f" | {_cell(g)} | {_z(g):+.1f} |")
    L += ["", f"**Models that catch missed setups profitably (pre-registered rule): {', '.join(works) if works else 'none'}.**"]
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        run_pair(sys.argv[1])
    else:
        sys.exit(report())
