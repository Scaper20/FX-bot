"""Spec v73 (docs/spec-v73-every-leg-pd.md): a setup on every leg of the trend, and premium/discount as the test of a
valid pullback. Bullish logic; sells run the same code on mirrored candles.

    python -m backtest.everyleg_v73 PAIR    -> backtest/out/v73_PAIR.csv (trades) + v73_bos_PAIR.csv (every BOS)
    python -m backtest.everyleg_v73 audit   -> backtest/out/v73_audit.csv (+ corrupted-row check)
    python -m backtest.everyleg_v73         -> backtest/reports/everyleg_v73.md
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.legsweep_v71 import NEW, ORIGINAL, _cell, _t, _z  # noqa: E402
from engine import structure as S  # noqa: E402
from engine.smc_structure import external_structure, ore_order_block  # noqa: E402

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "everyleg_v73.md"
VALID, HOLD, MIN_RR, SWEEP_N = "5D", "5D", 3.0, (20, 50)


def bull_arrays(F: pd.DataFrame, d: int):
    """Candles in bull space (a sell becomes a buy on mirrored prices) + open/close times."""
    o, h, l, c = (F[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    if d == -1:
        o, h, l, c = S.mirror(o, h, l, c)
    return o, h, l, c, F.index.as_unit("ns").asi8, pd.DatetimeIndex(F["close_time_utc"]).as_unit("ns").asi8


def structure_pd(o, h, l, c, warmup: int = 20):
    """Version B structure (Ore's premium/discount rule): engine.smc_structure.external_structure (close mode) with one
    change - on a BOS, the new higher low becomes the protected low only if it went below the equilibrium (50%) of the
    leg it pulled back from (the low that launched that leg -> the high being broken, as in version A); otherwise
    (premium pullback = inducement) the old protected low stays, so only a close below the last valid higher low is an
    MSS. Mirror rule for bearish legs. Events carry 'valid_new' (protected moved) and 'ref' (the leg's low)."""
    from engine.smc_structure import CONFIRM
    n = len(c)
    if n <= warmup + 2:
        return []
    hi, lo = int(np.argmax(h[:warmup])), int(np.argmin(l[:warmup]))
    trend, hi_fixed, lo_fixed, events = 0, True, True, []
    leg_lo, leg_hi = None, None                              # the swing that launched the last bull / bear leg
    for j in range(warmup, n):
        if trend >= 0 and not hi_fixed:
            if h[j] >= h[hi]:
                hi = j
            elif j - hi >= CONFIRM and h[hi + 1:j + 1].max() < h[hi]:
                hi_fixed = True
        if trend <= 0 and not lo_fixed:
            if l[j] <= l[lo]:
                lo = j
            elif j - lo >= CONFIRM and l[lo + 1:j + 1].min() > l[lo]:
                lo_fixed = True
        bull_break = hi_fixed and c[j] > h[hi] and hi != j
        bear_break = lo_fixed and c[j] < l[lo] and lo != j
        if bull_break and not bear_break:
            kind = "MSS" if trend == -1 else "BOS"
            cand = int(hi + np.argmin(l[hi:j + 1]))
            ref, moved, prot = leg_lo if leg_lo is not None else lo, True, cand
            if trend == -1:
                prot = cand = lo if l[lo] <= l[cand] else cand
            elif trend == 1 and not l[cand] < (l[ref] + h[hi]) / 2:
                prot, moved = lo, False                       # premium pullback: keep the valid higher low
            events.append({"kind": kind, "dir": 1, "j": j, "broken": hi, "protected": prot, "level": float(h[hi]),
                           "valid_new": moved, "ref": ref})
            leg_lo = cand
            trend, lo, lo_fixed, hi, hi_fixed = 1, prot, True, j, False
        elif bear_break and not bull_break:
            kind = "MSS" if trend == 1 else "BOS"
            cand = int(lo + np.argmax(h[lo:j + 1]))
            ref, moved, prot = leg_hi if leg_hi is not None else hi, True, cand
            if trend == 1:
                prot = cand = hi if h[hi] >= h[cand] else cand
            elif trend == -1 and not h[cand] > (h[ref] + l[lo]) / 2:
                prot, moved = hi, False                       # discount pullback in a downtrend: keep the lower high
            events.append({"kind": kind, "dir": -1, "j": j, "broken": lo, "protected": prot, "level": float(l[lo]),
                           "valid_new": moved, "ref": ref})
            leg_hi = cand
            trend, hi, hi_fixed, lo, lo_fixed = -1, prot, True, j, False
    return events


def legs(o, h, l, c):
    """Every bullish BOS with its pullback classified. Yields dicts (bull space, candle indices).
    prev_low = the previous bullish event's protected low (the HL before, or the MSS low); A uses it.
    valid = the last valid HL for version B (moves only on a discount pullback; reset by each bullish MSS)."""
    ev = external_structure(o, h, l, c, "close")
    for i, e in enumerate(ev):
        if e["dir"] != 1 or e["kind"] != "BOS":
            continue
        prev = ev[i - 1] if i > 0 else None
        if prev is None or prev["dir"] != 1:
            continue
        eq = (l[prev["protected"]] + h[e["broken"]]) / 2
        nxt = ev[i + 1]["j"] if i + 1 < len(ev) else None
        yield {"j": e["j"], "prot": e["protected"], "broken": e["broken"], "prev_prot": prev["protected"],
               "eq": eq, "disc": bool(l[e["protected"]] < eq), "next_j": nxt}


def legs_b(o, h, l, c):
    """Version B: every bullish BOS of the premium/discount structure, with its protected (valid) higher low."""
    ev = structure_pd(o, h, l, c)
    for i, e in enumerate(ev):
        if e["dir"] != 1 or e["kind"] != "BOS":
            continue
        nxt = ev[i + 1]["j"] if i + 1 < len(ev) else None
        yield {"j": e["j"], "prot": e["protected"], "broken": e["broken"], "prev_prot": e["ref"],
               "eq": (l[e["ref"]] + h[e["broken"]]) / 2, "valid_new": e["valid_new"], "next_j": nxt}


def order(o, h, l, c, to, tc, zone_at, j, nxt, sp):
    """Buy limit at Ore's block at candle `zone_at`, placed at the close of BOS candle j. Returns the trade dict up to
    the fill (target fixed at the fill from closed candles) or None."""
    ob = ore_order_block(o, h, l, c, zone_at, 1, ahead=max(0, min(2, j - zone_at)))
    if ob is None:
        return None
    e = ob["near"]
    stop = min(l[zone_at], ob["far"]) - 2 * sp
    if not (stop < e < c[j]):
        return None
    n = len(c)
    end = int(np.searchsorted(to, tc[j] + pd.Timedelta(VALID).value, side="left"))
    if nxt is not None:
        end = min(end, nxt + 1)                         # cancelled at the close of the next event's candle
    i = S.first_true(l[j + 1:min(end, n)] <= e)
    if i < 0:
        return None
    f = j + 1 + i
    tgt = float(h[j:f].max())
    risk = e - stop
    rr = (tgt - e) / risk
    if rr < MIN_RR - 1e-12:
        return None
    return {"zone": zone_at, "ob_first": ob["first"], "f": f, "entry": e, "stop": stop, "tgt": tgt, "rr": rr}


def setups(F: pd.DataFrame, sp: float, d: int):
    """All v73 trades (versions A and B) in direction d, real prices out. Uses only candles closed by each decision."""
    sg = 1.0 if d == 1 else -1.0
    o, h, l, c, to, tc = bull_arrays(F, d)
    base = lambda g: {"dir": d, "t_bos": int(to[g["j"]]), "t_order": int(tc[g["j"]]),  # noqa: E731
                      "t_broken": int(to[g["broken"]]), "leg_hi_broken": sg * h[g["broken"]],
                      "t_hl": int(to[g["prot"]]), "t_prev_low": int(to[g["prev_prot"]]), "hl": sg * l[g["prot"]],
                      "eq": sg * g["eq"]}
    for g in legs(o, h, l, c):
        x = order(o, h, l, c, to, tc, g["prot"], g["j"], g["next_j"], sp)
        if x:
            yield {**base(g), "version": "A", "pd": "discount" if g["disc"] else "premium", **_px(x, to, tc, sg)}
    used = set()
    for g in legs_b(o, h, l, c):
        if g["prot"] in used:                                # one trade per zone
            continue
        y = order(o, h, l, c, to, tc, g["prot"], g["j"], g["next_j"], sp)
        if y:
            used.add(g["prot"])
            yield {**base(g), "version": "B", "pd": "new valid HL" if g["valid_new"] else "older valid HL",
                   **_px(y, to, tc, sg)}


def _px(x, to, tc, sg):
    return {"t_zone": int(to[x["ob_first"]]), "t_fill": int(to[x["f"]]), "t_fill_end": int(tc[x["f"]]),
            "entry": sg * x["entry"], "stop": sg * x["stop"], "tgt": sg * x["tgt"], "rr": x["rr"]}


def bos_stats(F: pd.DataFrame, d: int):
    """Every BOS: premium/discount pullback and whether its HL low is traded through within 20 / 50 candles."""
    o, h, l, c, to, _ = bull_arrays(F, d)
    pc = np.r_[c[0], c[:-1]]
    atr = pd.Series(np.maximum.reduce([h - l, np.abs(h - pc), np.abs(l - pc)])).rolling(14).mean().to_numpy()
    for g in legs(o, h, l, c):
        j, hl = g["j"], l[g["prot"]]
        row = {"dir": d, "t_bos": int(to[g["j"]]), "pd": "discount" if g["disc"] else "premium",
               "dist_atr": (c[j] - hl) / atr[j] if atr[j] > 0 else np.nan}
        for k in SWEEP_N:
            seg = l[j + 1:j + 1 + k]
            row[f"swept{k}"] = bool(len(seg) == k and seg.min() < hl) if len(seg) == k else np.nan
        yield row


def load(pair):
    from backtest.legsweep_v71 import load_pair
    from engine.candles import resample
    sp, m1, F = load_pair(pair)
    F["H1"] = resample(m1, "H1", "utc0")
    return sp, m1, F


def run_pair(pair: str):
    from backtest.advanced import Outcome
    sp, m1, F = load(pair)
    oc = Outcome(m1, sp, "H1")
    oc.hold = pd.Timedelta(HOLD).value
    t22 = pd.Timestamp("2022-01-01", tz="UTC").value
    rows, bos = [], []
    for tf in ("H1", "H4"):
        for d in (1, -1):
            for x in setups(F[tf], sp, d):
                if x["t_fill"] < t22:
                    continue
                res = oc("long" if d == 1 else "short", x["entry"], x["stop"], None, x["tgt"], None,
                         (x["t_fill"], x["t_fill_end"]))
                if not res or res["R"] is None:
                    continue
                rows.append({"pair": pair, "tf": tf, **x, "time": int(res["time"]), "R": res["R"],
                             "hit": res["hit_T2"], "chance": res["p_T2"], "spread": sp})
            bos += [{"pair": pair, "tf": tf, **r} for r in bos_stats(F[tf], d) if r["t_bos"] >= t22]
    out = pd.DataFrame(rows)
    out.to_csv(OUT / f"v73_{pair}.csv", index=False)
    pd.DataFrame(bos).to_csv(OUT / f"v73_bos_{pair}.csv", index=False)
    print(pair, len(out), flush=True)
    return out


# -------------------------------------------------------------------- audit
def _check(r, F, m1, sp):
    """Re-derive one version-A trade from the raw candles with separate code. Returns a list of problems."""
    pr = []
    d = int(r["dir"])
    g = (lambda v: v) if d == 1 else (lambda v: -v)
    H = g(F["high"] if d == 1 else F["low"]).to_numpy(float)
    Lo = g(F["low"] if d == 1 else F["high"]).to_numpy(float)
    C = g(F["close"]).to_numpy(float)
    t = F.index.as_unit("ns").asi8
    tcl = pd.DatetimeIndex(F["close_time_utc"]).as_unit("ns").asi8
    ix = lambda v: int(np.searchsorted(t, int(v)))  # noqa: E731
    j, hl, br, pl, z, f = (ix(r[k]) for k in ("t_bos", "t_hl", "t_broken", "t_prev_low", "t_zone", "t_fill"))
    if not (C[j] > H[br] and all(C[br + 1:j] <= H[br]) and br <= hl <= j):
        pr.append("BOS")
    if abs(Lo[hl] - Lo[br:j + 1].min()) > 1e-9 or abs(g(r["hl"]) - Lo[hl]) > 1e-9:
        pr.append("HL")
    eq = (Lo[pl] + H[br]) / 2
    if abs(g(r["eq"]) - eq) > 1e-9 or (r["pd"] == "discount") != (Lo[hl] < eq) or not pl <= br:
        # pl == br happens when one big candle made the previous leg's low and the broken high (same-candle leg)
        pr.append("premium/discount")
    # Ore's block: 2-candle (up candle then a down close below its open) or 3-candle, containing the HL candle
    if not (z <= hl <= z + 2 and abs(g(r["entry"]) - H[z]) < 1e-9):
        pr.append("block / entry")
    st = g(r["stop"])
    if not (st <= Lo[hl] - 2 * sp + 1e-9 and st >= Lo[max(z, 0):hl + 3].min() - 2 * sp - 1e-9):
        pr.append("stop")
    e = g(r["entry"])
    if not (Lo[f] <= e and (f == j + 1 or Lo[j + 1:f].min() > e) and t[f] - tcl[j] < pd.Timedelta("5D").value):
        pr.append("fill")
    if abs(g(r["tgt"]) - H[j:f].max()) > 1e-9 or (g(r["tgt"]) - e) < 3 * (e - g(r["stop"])) - 1e-9:
        pr.append("target / rr")
    ft = m1.index.as_unit("ns").asi8
    fl = g(m1["low"] if d == 1 else m1["high"]).to_numpy(float)
    a1, b1 = int(np.searchsorted(ft, t[f])), int(np.searchsorted(ft, tcl[f]))
    hit = np.flatnonzero(fl[a1:b1] <= e)
    if not len(hit) or ft[a1 + hit[0]] != r["time"]:
        pr.append("fill minute")
    cut = pd.Timestamp(int(r["t_fill_end"]), tz="UTC")
    Fx = F[pd.DatetimeIndex(F["close_time_utc"]) <= cut]
    if not any(y["version"] == "A" and y["t_fill"] == r["t_fill"] and abs(y["entry"] - r["entry"]) < 1e-9
               and abs(y["stop"] - r["stop"]) < 1e-9 and abs(y["tgt"] - r["tgt"]) < 1e-9 for y in setups(Fx, sp, d)):
        pr.append("look-ahead")
    return pr


def audit(n_trades: int = 100, seed: int = 3, corrupt: int = 0) -> pd.DataFrame:
    allp = list(sum(ORIGINAL.values(), ())) + list(NEW)
    dd = pd.concat([pd.read_csv(OUT / f"v73_{p}.csv") for p in allp if (OUT / f"v73_{p}.csv").exists()],
                   ignore_index=True)
    pick = dd[(dd["version"] == "A") & (dd["tf"] == "H1")].sample(n_trades, random_state=seed).copy()
    if corrupt:
        rng = np.random.default_rng(seed)
        for i, ix in enumerate(rng.choice(pick.index, corrupt, replace=False)):
            col = ("entry", "tgt", "eq", "t_hl")[i % 4]
            pick.loc[ix, col] = pick.loc[ix, col] + (pd.Timedelta("1h").value if col == "t_hl"
                                                     else 3 * pick.loc[ix, "spread"])
    out = []
    for pair, gp in pick.groupby("pair"):
        sp, m1, F = load(pair)
        for _, r in gp.iterrows():
            try:
                pr = ", ".join(_check(r, F["H1"], m1, sp))
            except (ValueError, IndexError) as e:
                pr = f"check failed ({type(e).__name__})"
            out.append({"pair": pair, "t_fill": r["t_fill"], "dir": r["dir"], "problems": pr})
    res = pd.DataFrame(out)
    res.to_csv(OUT / ("v73_audit_corrupt.csv" if corrupt else "v73_audit.csv"), index=False)
    return res


# -------------------------------------------------------------------- report
def verdict(g):
    sets = {s: g[g["set"] == s]["R"] for s in ("main", "fresh", "other", "new")}
    h1, h2 = g[g["year"] < 2024]["R"], g[g["year"] >= 2024]["R"]
    ok = (all(len(x) and x.mean() > 0 for x in sets.values()) and len(h1) and h1.mean() > 0 and len(h2)
          and h2.mean() > 0 and len(sets["main"]) >= 30 and _t(g["R"]) >= 2.5 and _z(g) >= 2)
    return bool(ok), sets, h1, h2


def _same(g):
    """Legs where the HL, the broken high or the previous leg's low are on the same candle (one big candle)."""
    return (g["t_hl"] == g["t_broken"]) | (g["t_hl"] == g["t_prev_low"]) | (g["t_prev_low"] == g["t_broken"])


def report() -> int:
    allp = list(sum(ORIGINAL.values(), ())) + list(NEW)
    d = pd.concat([pd.read_csv(OUT / f"v73_{p}.csv") for p in allp if (OUT / f"v73_{p}.csv").exists()],
                  ignore_index=True)
    b = pd.concat([pd.read_csv(OUT / f"v73_bos_{p}.csv") for p in allp if (OUT / f"v73_bos_{p}.csv").exists()],
                  ignore_index=True)
    setof = {p: s for s, ps in ORIGINAL.items() for p in ps}
    d["year"] = pd.to_datetime(d["t_fill"], unit="ns", utc=True).dt.year
    d["set"] = d["pair"].map(setof).fillna("new")
    b["set"] = b["pair"].map(setof).fillna("new")
    A = lambda tf: d[(d["version"] == "A") & (d["tf"] == tf)]  # noqa: E731
    rows = {"A-all H1 (every BOS)": A("H1"), "**A-discount H1 (primary)**": A("H1")[A("H1")["pd"] == "discount"],
            "A-premium H1 (inducement)": A("H1")[A("H1")["pd"] == "premium"],
            "B H1 (premium = inducement)": d[(d["version"] == "B") & (d["tf"] == "H1")],
            "A-discount H1 without same-candle legs (check)": A("H1")[(A("H1")["pd"] == "discount") & ~_same(A("H1"))],
            "A-premium H1 without same-candle legs (check)": A("H1")[(A("H1")["pd"] == "premium") & ~_same(A("H1"))],
            "A-all H4": A("H4"), "A-discount H4": A("H4")[A("H4")["pd"] == "discount"],
            "A-premium H4": A("H4")[A("H4")["pd"] == "premium"], "B H4": d[(d["version"] == "B") & (d["tf"] == "H4")]}
    L = ["# Spec v73: a setup on every leg of the trend; premium/discount pullbacks", "",
         "Spec: `docs/spec-v73-every-leg-pd.md` (written before the run). After spread. Cells: trades · avg R · total R "
         "· win rate. z = wins (R > 0) vs chance (risk / (risk + reward)). t = pooled t-statistic.", "",
         "| Version | main | fresh | other | new 15 | all | t | z |", "|---|---|---|---|---|---|---|---|"]
    for name, g in rows.items():
        sv = {s: g[g["set"] == s]["R"] for s in ("main", "fresh", "other", "new")}
        L.append(f"| {name} | " + " | ".join(_cell(sv[s]) for s in ("main", "fresh", "other", "new")) +
                 f" | {_cell(g['R'])} | {_t(g['R']):+.2f} | {_z(g):+.1f} |")
    prim = rows["**A-discount H1 (primary)**"]
    prem = rows["A-premium H1 (inducement)"]
    ok, sets, h1, h2 = verdict(prim)
    diff = {s: (prim[prim["set"] == s]["R"].mean() - prem[prem["set"] == s]["R"].mean())
            for s in ("main", "fresh", "other", "new")}
    sep = all(np.isfinite(v) and v > 0 for v in diff.values())
    L += ["", f"**Primary A-discount H1 {'WORKS' if ok else 'FAILS'}.** Before 2024 {_cell(h1)}; from 2024 {_cell(h2)}; "
          f"average reward:risk {prim['rr'].mean():.1f}; target hit {prim['hit'].mean() * 100:.1f}% vs chance "
          f"{prim['chance'].mean() * 100:.1f}%.", "",
          "**Does premium/discount separate valid from invalid pullbacks?** Discount minus premium, average R: " +
          ", ".join(f"{s} {v:+.2f}" for s, v in diff.items()) + f" -> **{'yes' if sep else 'no'}** (needs all four > 0).",
          "", "## Are premium (inducement) higher lows taken out later more often?", "",
          "Every BOS 2022-26 (bull and bear), share whose HL / LH was traded through within 20 and 50 candles after "
          "the BOS.", "", "| TF | Pullback | BOS | swept in 20 | swept in 50 |", "|---|---|---|---|---|"]
    for tf in ("H1", "H4"):
        for pdv in ("discount", "premium"):
            g = b[(b["tf"] == tf) & (b["pd"] == pdv)]
            L.append(f"| {tf} | {pdv} | {len(g)} | {g['swept20'].mean() * 100:.0f}% | {g['swept50'].mean() * 100:.0f}% |")
    L += ["", "Check added after seeing the table above (not pre-registered): a premium HL sits closer to price, so it is "
          "hit more often for that reason alone. Same comparison within bands of distance from the BOS close to the "
          "HL, in ATR(14) of that timeframe (swept within 20 candles):", "",
          "| TF | distance | discount: BOS · swept | premium: BOS · swept |", "|---|---|---|---|"]
    bands = [(0, 1), (1, 2), (2, 3), (3, 5), (5, 99)]
    for tf in ("H1", "H4"):
        for a_, b_ in bands:
            cells = []
            for pdv in ("discount", "premium"):
                g = b[(b["tf"] == tf) & (b["pd"] == pdv) & (b["dist_atr"] >= a_) & (b["dist_atr"] < b_)]
                cells.append(f"{len(g)} · {g['swept20'].mean() * 100:.0f}%" if len(g) else "0")
            L.append(f"| {tf} | {a_}-{b_ if b_ < 99 else '+'} ATR | {cells[0]} | {cells[1]} |")
    L += ["", "By year (primary):", "", "| Year | Trades · avg R · total · win |", "|---|---|"]
    for y, gy in prim.groupby("year"):
        L.append(f"| {y} | {_cell(gy['R'])} |")
    L += ["", "By market (primary):", "", "| Market | Set | Trades · avg R · total · win |", "|---|---|---|"]
    for p_ in allp:
        L.append(f"| {p_} | {setof.get(p_, 'new')} | {_cell(prim[prim['pair'] == p_]['R'])} |")
    REPORT.write_text("\n".join(L) + "\n")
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
    elif len(sys.argv) > 1:
        run_pair(sys.argv[1])
    else:
        report()
