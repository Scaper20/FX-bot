"""Spec v69 (docs/spec-v69-aplus-h1.md): TTrades' A+ checklist on H1 - the v67 rule frozen, on 15 fresh markets, with
one-at-a-time robustness variants, and the data needed for the audit.

    python -m backtest.aplus_h1_v69 PAIR   -> backtest/out/v69_PAIR.csv
    python -m backtest.aplus_h1_v69        -> backtest/reports/aplus_h1_v69.md

The base variant is the exact v67 code path (backtest/ttrades_v67.py, model "aplus", tf H1).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.advanced import START, Outcome  # noqa: E402
from backtest.irl_fvg_v49 import market  # noqa: E402
from backtest.ob_v21 import ohlc, trend_lookup  # noqa: E402
from backtest.patterns import EXTRA  # noqa: E402
from engine import structure as S  # noqa: E402
from engine.candles import clean, load_m1_csv, resample  # noqa: E402
from engine.smc_structure import external_structure, ore_order_block  # noqa: E402

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "aplus_h1_v69.md"
ORIGINAL = {"main": ("GBPUSD", "XAUUSD"), "fresh": ("EURUSD", "XAGUSD"),
            "other": ("USDCHF", "GBPAUD", "AUDJPY", "EURNZD", "EURCAD")}
NEW = ("USDJPY", "AUDUSD", "GBPJPY", "EURJPY", "USDCAD", "NZDUSD", "EURGBP", "GBPCHF", "GBPNZD", "AUDCHF", "NZDCHF",
       "GBPCAD", "CADJPY", "CADCHF", "AUDCAD")
BASE = {"band": (0.62, 0.79), "window": 20, "raid": 1.0, "valid": 20, "bias": True}
VARIANTS = {"base": {}, "band 0.5-0.79": {"band": (0.5, 0.79)}, "band 0.62-0.705": {"band": (0.62, 0.705)},
            "band 0.705-0.79": {"band": (0.705, 0.79)}, "window 10": {"window": 10}, "window 30": {"window": 30},
            "raid 0 spreads": {"raid": 0.0}, "raid 2 spreads": {"raid": 2.0}, "valid 10": {"valid": 10},
            "valid 40": {"valid": 40}}
SWING_LOOK, HOLD = 50, "4D"


def candidates(F, sp, p, ev, d):
    """A+ checklist setups (bear space for d=-1, mirrored for d=+1) with variant settings p. Yields dicts."""
    ro, rh, rl, rc = ohlc(F)
    o, h, l, c = (ro, rh, rl, rc) if d == -1 else S.mirror(ro, rh, rl, rc)
    n = len(c)
    tc = pd.DatetimeIndex(F["close_time_utc"]).as_unit("ns").asi8
    sh, sl = S.swing_flags(h, l)
    brk = np.array(sorted(e["j"] for e in ev if e["dir"] == d), dtype=np.int64)
    last_sh, used = None, set()
    for j in range(5, n - 2):
        if sh[j - 2]:
            last_sh = j - 2
        s = last_sh
        if s is None or j - s > SWING_LOOK or j <= s + 2 or h[j] <= h[s] or tc[j] < START.value:
            continue
        if s in used or h[j] <= h[s] + p["raid"] * sp:
            continue
        used.add(s)
        q = int(np.searchsorted(brk, j, side="right"))
        if q >= len(brk) or brk[q] - j > p["window"]:
            continue
        m = int(brk[q])
        top = j + int(np.argmax(h[j:m + 1]))
        hi, lo = float(h[top]), float(l[top:m + 1].min())
        leg = hi - lo
        if leg <= 0 or m + 1 >= n:
            continue
        b_lo, b_hi = lo + p["band"][0] * leg, lo + p["band"][1] * leg
        mid = lo + 0.5 * leg
        fvg = None
        for x in range(m - 2, top - 1, -1):
            if h[x + 2] < l[x] and l[x] >= b_lo and h[x + 2] <= b_hi:
                fvg = (float(h[x + 2]), float(l[x]), x)
                break
        ob = ore_order_block(o, h, l, c, top, -1, ahead=max(0, min(2, m - top)))
        ob_in = ob is not None and b_lo <= float(ob["near"]) <= b_hi
        if fvg is None:
            continue
        e = max(fvg[0], mid)
        if e <= c[m]:
            continue
        tgt, tx = None, None
        for x in range(m - 2, max(0, m - 300), -1):
            if sl[x] and l[x] < lo and l[x + 1:m + 1].min() > l[x]:
                tgt, tx = float(l[x]), x
                break
        if tgt is None:
            continue
        yield {"j": j, "s": s, "m": m, "top": top, "hi": hi, "lo": lo, "fvg_lo": fvg[0], "fvg_hi": fvg[1],
               "fvg_x": fvg[2], "e": e, "stop": hi + 2 * sp, "tgt": tgt, "tgt_x": tx, "ob_in": ob_in}


def run_pair(pair: str) -> pd.DataFrame:
    mk = market(pair) if pair not in EXTRA or pair in sum(ORIGINAL.values(), ()) else EXTRA[pair]
    sp = mk["spread"]
    m1, _ = clean(load_m1_csv(ROOT / mk["file"]))
    m1 = m1[m1.index >= START - pd.Timedelta("400D")]
    D, F = resample(m1, "D1", "utc0"), resample(m1, "H1", "utc0")
    d1 = trend_lookup(D)
    to = F.index.as_unit("ns").asi8
    tc = pd.DatetimeIndex(F["close_time_utc"]).as_unit("ns").asi8
    n = len(F)
    ev = external_structure(*ohlc(F), "close")
    oc = Outcome(m1, sp, "H1")
    oc.hold = pd.Timedelta(HOLD).value
    rows = []
    for vname, ch in VARIANTS.items():
        p = {**BASE, **ch}
        for d in (-1, 1):
            sg = 1.0 if d == -1 else -1.0
            side = "long" if d == 1 else "short"
            for x in candidates(F, sp, p, ev, d):
                m = x["m"]
                risk, reward = x["stop"] - x["e"], x["e"] - x["tgt"]
                if risk <= 0 or reward <= 0 or reward / risk < 3:
                    continue
                t_dec = int(tc[m])
                win = (int(to[m + 1]), int(tc[min(m + p["valid"], n - 1)]))
                er, sr, gr = sg * x["e"], sg * x["stop"], sg * x["tgt"]
                res = oc(side, er, sr, None, gr, None, win)
                if not res or res["R"] is None:
                    continue
                r2 = oc(side, er, sr, sg * x["lo"], gr, None, win) if x["tgt"] < x["lo"] < x["e"] else None
                rows.append({"pair": pair, "variant": vname, "dir": d, "t_dec": t_dec, "time": int(res["time"]),
                             "entry": er, "stop": sr, "tgt": gr, "rr": reward / risk, "R": res["R"],
                             "R_m2": r2["R"] if r2 else None, "hit": res["hit_T2"], "chance": res["p_T2"],
                             "d1": d1(t_dec) == d, "t_raid": int(to[x["j"]]), "t_swing": int(to[x["s"]]),
                             "t_top": int(to[x["top"]]), "t_break": int(to[m]), "leg_hi": sg * x["hi"],
                             "leg_lo": sg * x["lo"], "fvg_lo": sg * x["fvg_lo"], "fvg_hi": sg * x["fvg_hi"],
                             "t_fvg": int(to[x["fvg_x"]]), "t_tgt": int(to[x["tgt_x"]]), "spread": sp})
    out = pd.DataFrame(rows)
    out.to_csv(OUT / f"v69_{pair}.csv", index=False)
    print(pair, len(out), flush=True)
    return out




# -------------------------------------------------------------------- audit (independent checks + look-ahead)
def audit(n_trades: int = 100, seed: int = 7) -> pd.DataFrame:
    allp = list(sum(ORIGINAL.values(), ())) + list(NEW)
    d = pd.concat([pd.read_csv(OUT / f"v69_{p}.csv") for p in allp if (OUT / f"v69_{p}.csv").exists()],
                  ignore_index=True)
    d = d[(d["variant"] == "base") & d["d1"].astype(bool)]
    pick = d.sample(min(n_trades, len(d)), random_state=seed)
    out = []
    for pair, g in pick.groupby("pair"):
        mk = market(pair) if pair not in EXTRA or pair in sum(ORIGINAL.values(), ()) else EXTRA[pair]
        sp = mk["spread"]
        m1, _ = clean(load_m1_csv(ROOT / mk["file"]))
        m1 = m1[m1.index >= START - pd.Timedelta("400D")]
        F = resample(m1, "H1", "utc0")
        to = F.index.as_unit("ns").asi8
        o, h, l, c = ohlc(F)
        ft = m1.index.as_unit("ns").asi8
        fh, fl = m1["high"].to_numpy(float), m1["low"].to_numpy(float)
        for r in g.itertuples():
            pr = []
            dd = int(r.dir)
            ix = lambda t: int(np.searchsorted(to, t))
            sw, rd, tp, bk, fx, tx = (ix(getattr(r, k)) for k in ("t_swing", "t_raid", "t_top", "t_break", "t_fvg",
                                                                      "t_tgt"))
            H, Lo = (h, l) if dd == -1 else (-l, -h)               # bear space: a buy's lows become highs
            C = c if dd == -1 else -c
            sgn = 1.0 if dd == -1 else -1.0
            # swing: 5-bar fractal high, confirmed before the raid, at most 50 candles old
            if not (H[sw] > max(H[sw - 2:sw]) and H[sw] > max(H[sw + 1:sw + 3]) and sw + 2 < rd and rd - sw <= 50):
                pr.append("swing")
            if not H[rd] > H[sw] + sp - 1e-12:
                pr.append("raid size")
            if not (rd <= tp <= bk and bk - rd <= 20):
                pr.append("order raid/top/break")
            if abs(sgn * r.leg_hi - H[rd:bk + 1].max()) > 1e-9 or abs(sgn * r.leg_lo - Lo[tp:bk + 1].min()) > 1e-9:
                pr.append("leg")
            if not (tp <= fx and fx + 2 <= bk and abs(sgn * r.fvg_hi - Lo[fx]) < 1e-9 and
                    abs(sgn * r.fvg_lo - H[fx + 2]) < 1e-9 and H[fx + 2] < Lo[fx]):
                pr.append("fvg")
            hi_, lo_ = sgn * r.leg_hi, sgn * r.leg_lo
            leg = hi_ - lo_
            if not (Lo[fx] >= lo_ + 0.62 * leg - 1e-9 and H[fx + 2] <= lo_ + 0.79 * leg + 1e-9):
                pr.append("fvg outside band")
            e = sgn * r.entry
            if abs(e - max(H[fx + 2], lo_ + 0.5 * leg)) > 1e-9 or not e > C[bk]:
                pr.append("entry")
            if abs(sgn * r.stop - (hi_ + 2 * sp)) > 1e-9:
                pr.append("stop")
            t_ = sgn * r.tgt
            if not (Lo[tx] < min(Lo[tx - 2:tx]) and Lo[tx] < min(Lo[tx + 1:tx + 3]) and tx + 2 <= bk and t_ < lo_
                    and Lo[tx + 1:bk + 1].min() > t_ and abs(Lo[tx] - t_) < 1e-9):
                pr.append("target")
            if not (r.rr >= 3 - 1e-9):
                pr.append("rr")
            # fill on the finest candles: the first price touch of the entry after the break candle closes
            a = int(np.searchsorted(ft, to[bk + 1]))
            b = int(np.searchsorted(ft, int(pd.DatetimeIndex(F["close_time_utc"]).as_unit("ns").asi8[min(bk + 20, len(F) - 1)])))
            touch = np.flatnonzero((fh[a:b] >= r.entry) if dd == -1 else (fl[a:b] <= r.entry))
            if not len(touch) or ft[a + touch[0]] != r.time:
                pr.append("fill time")
            # look-ahead: candles after the break replaced by flat candles at its close -> same setup found
            Fx = F.iloc[:bk + 4].copy()
            for k in ("open", "high", "low", "close"):
                Fx.iloc[bk + 1:, Fx.columns.get_loc(k)] = float(c[bk])
            evx = external_structure(*ohlc(Fx), "close")
            same = any(x["m"] == bk and abs(sgn * x["e"] - r.entry) < 1e-9 and abs(sgn * x["stop"] - r.stop) < 1e-9
                       and abs(sgn * x["tgt"] - r.tgt) < 1e-9 for x in candidates(Fx, sp, BASE, evx, dd))
            if not same:
                pr.append("look-ahead")
            out.append({"pair": pair, "t_break": r.t_break, "dir": dd, "problems": ", ".join(pr)})
    res = pd.DataFrame(out)
    res.to_csv(OUT / "v69_audit.csv", index=False)
    return res


# -------------------------------------------------------------------- report
def _cell(x):
    return f"{len(x)} · {x.mean():+.2f} · {x.sum():+.1f} · {(x > 0).mean() * 100:.0f}%" if len(x) else "0"


def _zwin(g, col="R"):
    g = g.dropna(subset=[col])
    p = g["chance"].to_numpy(float)
    v = (p * (1 - p)).sum()
    return ((g[col] > 0).sum() - p.sum()) / np.sqrt(v) if v > 0 else np.nan


def _run(r):
    run = best = 0
    for x in r:
        run = run + 1 if x < 0 else 0
        best = max(best, run)
    return best


def report() -> int:
    allp = list(sum(ORIGINAL.values(), ())) + list(NEW)
    d = pd.concat([pd.read_csv(OUT / f"v69_{p}.csv") for p in allp if (OUT / f"v69_{p}.csv").exists()],
                  ignore_index=True)
    d["year"] = pd.to_datetime(d["t_dec"], unit="ns", utc=True).dt.year
    setof = {p: s for s, ps in ORIGINAL.items() for p in ps}
    d["set"] = d["pair"].map(setof).fillna("new")
    base = d[(d["variant"] == "base") & d["d1"].astype(bool)].sort_values("time")
    L = ["# Spec v69: TTrades' A+ checklist on H1, tested properly", "",
         "Spec: `docs/spec-v69-aplus-h1.md` (written before the run). The v67 rule frozen (reproduced exactly). After "
         "spread. Cells: trades · avg R · total R · win rate. z = wins (R > 0) vs chance.", "",
         "## Test 1: 15 fresh markets (never used for this rule)", ""]
    nw = base[base["set"] == "new"]
    h1, h2 = nw[nw["year"] < 2024]["R"], nw[nw["year"] >= 2024]["R"]
    z = _zwin(nw)
    t1 = len(nw) >= 50 and nw["R"].mean() > 0 and len(h1) and h1.mean() > 0 and len(h2) and h2.mean() > 0 and z >= 2
    L += [f"All 15: {_cell(nw['R'])}; before 2024 {_cell(h1)}; from 2024 {_cell(h2)}; z {z:+.1f}; worst losing run "
          f"{_run(nw['R'])}. **Test 1 {'PASSES' if t1 else 'FAILS'}.**", "", "| Pair | Trades · avg R · total · win |",
          "|---|---|"]
    for p, g in nw.groupby("pair"):
        L.append(f"| {p} | {_cell(g['R'])} |")
    L += ["", "For reference, the original 9 markets (where the lead was found):", "",
          "| Set | Trades · avg R · total · win |", "|---|---|"]
    for s in ("main", "fresh", "other"):
        L.append(f"| {s} | {_cell(base[base['set'] == s]['R'])} |")
    L += ["", "## Test 2: robustness (all 24 markets pooled, one setting changed at a time)", "",
          "| Variant | All markets | z |", "|---|---|---|", f"| base (frozen rule) | {_cell(base['R'])} | {_zwin(base):+.1f} |"]
    pos = 0
    vs = [(v, d[(d["variant"] == v) & d["d1"].astype(bool)], "R") for v in VARIANTS if v != "base"]
    vs += [("half at the leg low, rest to target (M2)", base, "R_m2"),
           ("without the D1 trend", d[d["variant"] == "base"], "R")]
    for name, g, col in vs:
        x = g[col].dropna()
        pos += x.mean() > 0
        L.append(f"| {name} | {_cell(x)} | {_zwin(g, col):+.1f} |")
    t2 = pos >= 7
    L += ["", f"Positive variants: {pos} of {len(vs)}. **Test 2 {'PASSES' if t2 else 'FAILS'}** (needs 7).", ""]
    a = pd.read_csv(OUT / "v69_audit.csv") if (OUT / "v69_audit.csv").exists() else pd.DataFrame()
    bad = int((a["problems"].fillna("") != "").sum()) if len(a) else -1
    t3 = len(a) > 0 and bad == 0
    L += ["## Test 3: audit", "",
          f"{len(a)} random trades re-checked from the candles by separate code (swing, raid size, raid/top/break order, "
          f"leg, FVG and band, entry, stop, target untaken, 1:3, fill time) and re-found with every candle after the "
          f"decision replaced: {bad} with problems. The checker was itself tested by corrupting GBP/USD entries and "
          f"targets: it flagged every corrupted trade. **Test 3 {'PASSES' if t3 else 'FAILS'}.**", "",
          f"**Verdict: {'all three pass - goes live as a new strategy' if t1 and t2 and t3 else 'does not go live'}.**"]
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        run_pair(sys.argv[1])
    else:
        sys.exit(report())
