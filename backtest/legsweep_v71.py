"""Spec v71 (docs/spec-v71-h4-leg-sweep.md): Ore's H4 leg-origin sweep - an M15 order block sweeps the H4 swing high
that started the last down leg; sell limit in the block, stop above the sweep, target the leg low (buy = mirror).

    python -m backtest.legsweep_v71 PAIR    -> backtest/out/v71_PAIR.csv
    python -m backtest.legsweep_v71 audit   -> backtest/out/v71_audit.csv
    python -m backtest.legsweep_v71         -> backtest/reports/legsweep_v71.md
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from engine import structure as S  # noqa: E402

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "legsweep_v71.md"
ORIGINAL = {"main": ("GBPUSD", "XAUUSD"), "fresh": ("EURUSD", "XAGUSD"),
            "other": ("USDCHF", "GBPAUD", "AUDJPY", "EURNZD", "EURCAD")}
NEW = ("USDJPY", "AUDUSD", "GBPJPY", "EURJPY", "USDCAD", "NZDUSD", "EURGBP", "GBPCHF", "GBPNZD", "AUDCHF", "NZDCHF",
       "GBPCAD", "CADJPY", "CADCHF", "AUDCAD")
BASE = {"swing": 1, "leg": 1.0, "age": 30, "sweep": 0.0, "entry": "mid", "tgt": "L", "trend": None}
VARIANTS = {"base": {}, "entry near edge": {"entry": "near"}, "entry market": {"entry": "market"},
            "leg >= 0 ATR": {"leg": 0.0}, "leg >= 2 ATR": {"leg": 2.0}, "sweep >= 1 spread": {"sweep": 1.0},
            "H = 5-candle swing": {"swing": 2}, "age 15": {"age": 15}, "age 60": {"age": 60},
            "D1 trend agrees": {"trend": "D1"}, "H4 trend agrees": {"trend": "H4"}, "target 3R": {"tgt": "3R"}}
BACK_BELOW = 4          # M15 candles, the sweep candle included
VALID = 16              # M15 candles the limit stays valid
HOLD = "3D"
MIN_RR = 3.0


def atr14(h, l, c):
    """Mean true range of the last 14 candles, known at each candle's close."""
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum.reduce([h - l, np.abs(h - pc), np.abs(l - pc)])
    return pd.Series(tr).rolling(14, min_periods=14).mean().to_numpy()


def frame(df: pd.DataFrame, width: str) -> pd.DataFrame:
    """Candles indexed by open time with a close_time_utc column (as engine.candles.resample makes them)."""
    if "close_time_utc" not in df:
        df = df.copy()
        df["close_time_utc"] = df.index + pd.Timedelta(width)
    return df


def _arrays(F, d):
    o, h, l, c = (F[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    if d == 1:
        o, h, l, c = S.mirror(o, h, l, c)
    to = F.index.as_unit("ns").asi8
    tc = pd.DatetimeIndex(F["close_time_utc"]).as_unit("ns").asi8
    return o, h, l, c, to, tc


def setups(H4: pd.DataFrame, M15: pd.DataFrame, sp: float, p: dict, d: int):
    """Spec v71 setups in direction d (-1 sell, +1 buy). Prices returned in REAL terms. Only candles closed by the
    moment each decision is made are used (H4 swings must be confirmed by a closed H4 candle before the sweep)."""
    sg = 1.0 if d == -1 else -1.0
    o4, h4, l4, c4, t4o, t4c = _arrays(H4, d)
    atr = atr14(*(H4[k].to_numpy(float) for k in ("high", "low", "close")))
    o, h, l, c, mo, mc = _arrays(M15, d)
    n4, n = len(h4), len(h)
    w = p["swing"]
    sw = np.zeros(n4, bool)
    for s in range(w, n4 - w):
        sw[s] = h4[s] > h4[s - w:s].max() and h4[s] > h4[s + 1:s + w + 1].max()
    sw_idx = np.flatnonzero(sw)
    for s in sw_idx:
        H = h4[s]
        conf = t4c[s + w]                                       # swing known when this H4 candle closes
        if not np.isfinite(atr[s]):
            continue
        a = int(np.searchsorted(mo, t4c[s], side="left"))        # first M15 after H's candle
        k0 = int(np.searchsorted(mo, conf, side="left"))
        # within `age` H4 candles of H; while those candles do not exist yet the limit is not reached (no look-ahead)
        kend = int(np.searchsorted(mo, t4c[s + p["age"]], side="left")) if s + p["age"] < n4 else n
        if k0 >= kend:
            continue
        i = S.first_true(h[a:kend] > H)
        if i < 0:
            continue
        k = a + i
        if k < k0 or k == a:                                    # taken before the swing was confirmed / no leg
            continue
        lx = a + int(np.argmin(l[a:k]))
        L = l[lx]
        if H - L < p["leg"] * atr[s]:
            continue
        # no confirmed H4 swing high between H and the low (H must be the last swing high before L)
        later = sw_idx[(sw_idx > s) & (t4o[sw_idx] <= mo[lx])]
        later = later[t4c[np.minimum(later + w, n4 - 1)] <= mo[k]]
        if len(later):
            continue
        qs = [q for q in range(k, min(k + BACK_BELOW, n)) if c[q] < H]
        if not qs:
            continue
        q = qs[0]
        top = k + int(np.argmax(h[k:q + 1]))
        if h[top] - H < p["sweep"] * sp:
            continue
        got = S.cisd_level(o, c, top, 10)
        if got is None:
            continue
        last_up = got[1]
        first = last_up
        while first - 1 >= 0 and c[first - 1] > o[first - 1]:
            first -= 1
        end = max(last_up, top)
        zlo, zhi = float(l[first:end + 1].min()), float(h[top])
        stop = zhi + 2 * sp
        e = {"mid": (zlo + zhi) / 2, "near": zlo, "market": float(c[q])}[p["entry"]]
        risk = stop - e
        if risk <= 0:
            continue
        tgt = L if p["tgt"] == "L" else e - MIN_RR * risk
        if e - tgt < MIN_RR * risk - 1e-12:
            continue
        yield {"dir": d, "s": int(s), "k": int(k), "q": int(q), "lx": int(lx), "top": int(top), "first": int(first),
               "t_H": int(t4o[s]), "t_sweep": int(mo[k]), "t_low": int(mo[lx]), "t_order": int(mc[q]),
               "t_zone": int(mo[first]), "H": sg * H, "L": sg * L, "zone_lo": sg * zlo, "zone_hi": sg * zhi,
               "entry": sg * e, "stop": sg * stop, "tgt": sg * tgt, "rr": (e - tgt) / risk, "atr": float(atr[s]),
               "win_end": int(mc[min(q + VALID, n - 1)])}


# -------------------------------------------------------------------- scoring
def score(x, oc, ft, fbl):
    """Fill + result on the finest candles. fbl = finest lows in bear space (cancel if L is reached before the
    fill). Returns the Outcome dict or None (not filled / cancelled)."""
    side = "long" if x["dir"] == 1 else "short"
    if x["fill"] == "market":
        return oc(side, x["entry"], x["stop"], None, x["tgt"], x["t_order"])
    res = oc(side, x["entry"], x["stop"], None, x["tgt"], None, (x["t_order"], x["win_end"]))
    if not res:
        return None
    a = int(np.searchsorted(ft, x["t_order"], side="left"))
    b = int(np.searchsorted(ft, res["time"], side="left"))
    bl = -x["L"] if x["dir"] == 1 else x["L"]
    if b > a and fbl[a:b].min() <= bl:
        return None
    return res


def load_pair(pair):
    from backtest.irl_fvg_v49 import market
    from backtest.patterns import EXTRA
    from engine.candles import clean, load_m1_csv, resample
    from backtest.advanced import START
    mk = market(pair) if pair not in EXTRA or pair in sum(ORIGINAL.values(), ()) else EXTRA[pair]
    m1, _ = clean(load_m1_csv(ROOT / mk["file"]))
    m1 = m1[m1.index >= START - pd.Timedelta("400D")]
    return mk["spread"], m1, {tf: resample(m1, tf, "utc0") for tf in ("D1", "H4", "M15")}


def run_pair(pair: str) -> pd.DataFrame:
    from backtest.advanced import Outcome
    from backtest.ob_v21 import trend_lookup
    sp, m1, F = load_pair(pair)
    trend = {"D1": trend_lookup(F["D1"]), "H4": trend_lookup(F["H4"])}
    oc = Outcome(m1, sp, "H1")
    oc.hold = pd.Timedelta(HOLD).value
    ft = m1.index.as_unit("ns").asi8
    lo, hi = m1["low"].to_numpy(float), m1["high"].to_numpy(float)
    t22 = pd.Timestamp("2022-01-01", tz="UTC").value
    rows = []
    for vname, ch in VARIANTS.items():
        p = {**BASE, **ch}
        for d in (-1, 1):
            fbl = lo if d == -1 else -hi
            for x in setups(F["H4"], F["M15"], sp, p, d):
                if x["t_order"] < t22:
                    continue
                if p["trend"] and trend[p["trend"]](x["t_order"]) != d:
                    continue
                x["fill"] = "market" if p["entry"] == "market" else "limit"
                res = score(x, oc, ft, fbl)
                if not res or res["R"] is None:
                    continue
                rows.append({"pair": pair, "variant": vname, **{k: v for k, v in x.items()
                             if k not in ("s", "k", "q", "lx", "top", "first")}, "time": int(res["time"]),
                             "R": res["R"], "hit": res["hit_T2"], "chance": res["p_T2"], "spread": sp})
    out = pd.DataFrame(rows)
    OUT.mkdir(exist_ok=True)
    out.to_csv(OUT / f"v71_{pair}.csv", index=False)
    print(pair, len(out), int((out["variant"] == "base").sum()) if len(out) else 0, flush=True)
    return out


# -------------------------------------------------------------------- audit (independent re-check + look-ahead)
def _check(r, H4, M15, m1, sp):
    """Re-derive one base trade from raw candles with separate code. Returns a list of problems."""
    pr = []
    d = int(r["dir"])
    g = (lambda x: x) if d == -1 else (lambda x: -x)          # to bear space
    hi4 = g(H4["high"] if d == -1 else H4["low"]).to_numpy(float)
    t4 = H4.index.as_unit("ns").asi8
    t4c = t4 + pd.Timedelta("4h").value
    s = int(np.searchsorted(t4, r["t_H"]))
    Hb = g(r["H"])
    if not (t4[s] == r["t_H"] and hi4[s] == Hb and hi4[s - 1] < Hb and hi4[s + 1] < Hb):
        pr.append("H not a 3-candle swing")
    mh = g(M15["high"] if d == -1 else M15["low"]).to_numpy(float)
    ml = g(M15["low"] if d == -1 else M15["high"]).to_numpy(float)
    mcl, mop = g(M15["close"]).to_numpy(float), g(M15["open"]).to_numpy(float)
    mt = M15.index.as_unit("ns").asi8
    a = int(np.searchsorted(mt, t4c[s]))
    k = int(np.searchsorted(mt, r["t_sweep"]))
    if not (mh[k] > Hb and mh[a:k].max() <= Hb if k > a else False):
        pr.append("sweep not the first M15 above H")
    if not (mt[k] >= t4c[s + 1] and (s + 30 >= len(t4c) or mt[k] < t4c[s + 30])):
        pr.append("sweep timing")
    if abs(ml[a:k].min() - g(r["L"])) > 1e-9 or mt[a + int(np.argmin(ml[a:k]))] != r["t_low"]:
        pr.append("leg low")
    h_, l_, c_ = (H4[x].to_numpy(float) for x in ("high", "low", "close"))
    tr = [max(h_[i] - l_[i], abs(h_[i] - c_[i - 1]), abs(l_[i] - c_[i - 1])) for i in range(s - 13, s + 1)]
    if not (Hb - g(r["L"]) >= np.mean(tr) - 1e-9):
        pr.append("leg size")
    iL4 = int(np.searchsorted(t4, r["t_low"], side="right")) - 1
    for x in range(s + 1, iL4 + 1):
        if hi4[x] > hi4[x - 1] and hi4[x] > hi4[x + 1] and t4c[x + 1] <= r["t_sweep"]:
            pr.append("swing high between H and L")
            break
    q = int(np.searchsorted(mt, r["t_order"] - pd.Timedelta("15min").value))
    if not (mcl[q] < Hb and all(mcl[k:q] >= Hb) and q - k < 4):
        pr.append("close back below")
    top = k + int(np.argmax(mh[k:q + 1]))
    if abs(mh[top] - g(r["zone_hi"])) > 1e-9 or abs(g(r["stop"]) - (mh[top] + 2 * sp)) > 1e-9:
        pr.append("zone top / stop")
    j = top
    while not mcl[j] > mop[j]:
        j -= 1
    f = j
    while mcl[f - 1] > mop[f - 1]:
        f -= 1
    if mt[f] != r["t_zone"] or abs(ml[f:max(j, top) + 1].min() - g(r["zone_lo"])) > 1e-9:
        pr.append("zone")
    if abs(g(r["entry"]) - (g(r["zone_lo"]) + g(r["zone_hi"])) / 2) > 1e-9:
        pr.append("entry")
    if not (g(r["entry"]) - g(r["L"]) >= 3 * (g(r["stop"]) - g(r["entry"])) - 1e-9):
        pr.append("rr")
    ft = m1.index.as_unit("ns").asi8
    fh = g(m1["high"] if d == -1 else m1["low"]).to_numpy(float)
    fl = g(m1["low"] if d == -1 else m1["high"]).to_numpy(float)
    a1 = int(np.searchsorted(ft, r["t_order"]))
    b1 = int(np.searchsorted(ft, mt[min(q + 16, len(mt) - 1)] + pd.Timedelta("15min").value))
    touch = np.flatnonzero(fh[a1:b1] >= g(r["entry"]))
    if not len(touch) or ft[a1 + touch[0]] != r["time"] or fl[a1:a1 + touch[0]].min(initial=np.inf) <= g(r["L"]):
        pr.append("fill")
    # look-ahead: cut every candle that closes after the order time -> the same setup must be found
    H4x = H4[pd.DatetimeIndex(H4["close_time_utc"]) <= pd.Timestamp(r["t_order"], tz="UTC")]
    M15x = M15[pd.DatetimeIndex(M15["close_time_utc"]) <= pd.Timestamp(r["t_order"], tz="UTC")]
    same = any(y["t_order"] == r["t_order"] and abs(y["entry"] - r["entry"]) < 1e-9 and abs(y["stop"] - r["stop"])
               < 1e-9 and abs(y["tgt"] - r["tgt"]) < 1e-9 for y in setups(H4x, M15x, sp, BASE, d))
    if not same:
        pr.append("look-ahead")
    return pr


def audit(n_trades: int = 100, seed: int = 11, corrupt: int = 0) -> pd.DataFrame:
    allp = list(sum(ORIGINAL.values(), ())) + list(NEW)
    d = pd.concat([pd.read_csv(OUT / f"v71_{p}.csv") for p in allp if (OUT / f"v71_{p}.csv").exists()],
                  ignore_index=True)
    pick = d[d["variant"] == "base"].sample(n_trades, random_state=seed).copy()
    if corrupt:
        rng = np.random.default_rng(seed)
        for i, ix in enumerate(rng.choice(pick.index, corrupt, replace=False)):
            col = ("entry", "stop", "L", "t_sweep")[i % 4]
            pick.loc[ix, col] = pick.loc[ix, col] + (pd.Timedelta("15min").value if col == "t_sweep" else
                                                     3 * pick.loc[ix, "spread"])
    out = []
    for pair, g in pick.groupby("pair"):
        sp, m1, F = load_pair(pair)
        for _, r in g.iterrows():
            try:
                pr = ", ".join(_check(r, F["H4"], F["M15"], m1, sp))
            except (ValueError, IndexError) as e:            # an inconsistent row can break the re-derivation
                pr = f"check failed ({type(e).__name__})"
            out.append({"pair": pair, "t_order": r["t_order"], "dir": r["dir"], "problems": pr})
    res = pd.DataFrame(out)
    res.to_csv(OUT / ("v71_audit_corrupt.csv" if corrupt else "v71_audit.csv"), index=False)
    return res


# -------------------------------------------------------------------- report
def _cell(x):
    return f"{len(x)} · {x.mean():+.2f} · {x.sum():+.1f} · {(x > 0).mean() * 100:.0f}%" if len(x) else "0"


def _z(g):
    p = g["chance"].to_numpy(float)
    v = (p * (1 - p)).sum()
    return ((g["R"] > 0).sum() - p.sum()) / np.sqrt(v) if v > 0 else np.nan


def _t(x):
    return x.mean() / x.std(ddof=1) * np.sqrt(len(x)) if len(x) > 2 and x.std(ddof=1) > 0 else np.nan


def verdict(g):
    sets = {s: g[g["set"] == s]["R"] for s in ("main", "fresh", "other", "new")}
    h1, h2 = g[g["year"] < 2024]["R"], g[g["year"] >= 2024]["R"]
    ok = (all(len(x) and x.mean() > 0 for x in sets.values()) and len(h1) and h1.mean() > 0 and len(h2)
          and h2.mean() > 0 and len(sets["main"]) >= 30 and _t(g["R"]) >= 2.5 and _z(g) >= 2)
    return bool(ok), sets, h1, h2


def report() -> int:
    allp = list(sum(ORIGINAL.values(), ())) + list(NEW)
    d = pd.concat([pd.read_csv(OUT / f"v71_{p}.csv") for p in allp if (OUT / f"v71_{p}.csv").exists()],
                  ignore_index=True)
    d["year"] = pd.to_datetime(d["t_order"], unit="ns", utc=True).dt.year
    setof = {p: s for s, ps in ORIGINAL.items() for p in ps}
    d["set"] = d["pair"].map(setof).fillna("new")
    base = d[d["variant"] == "base"]
    ok, sets, h1, h2 = verdict(base)
    L = ["# Spec v71: Ore's H4 leg-origin sweep (M15 sweep order block to the H4 low)", "",
         "Spec: `docs/spec-v71-h4-leg-sweep.md` (written before the run). After spread. Cells: trades · avg R · "
         "total R · win rate. z = wins (R > 0) vs chance (risk / (risk + reward)). t = pooled t-statistic.", "",
         "## The rule as written (base)", "",
         "| Set | Trades · avg R · total · win |", "|---|---|"]
    for s, x in sets.items():
        L.append(f"| {s} | {_cell(x)} |")
    L += [f"| all 24 markets | {_cell(base['R'])} |", "",
          f"Before 2024 {_cell(h1)}; from 2024 {_cell(h2)}; t {_t(base['R']):+.2f}; z {_z(base):+.1f}; "
          f"average reward:risk {base['rr'].mean():.1f}; target hit {base['hit'].mean() * 100:.1f}% vs chance "
          f"{base['chance'].mean() * 100:.1f}%.", "", f"**Base rule {'WORKS' if ok else 'FAILS'}** (pre-registered test).",
          "", "By year:", "", "| Year | Trades · avg R · total · win |", "|---|---|"]
    for y, g in base.groupby("year"):
        L.append(f"| {y} | {_cell(g['R'])} |")
    L += ["", "By market:", "", "| Market | Set | Trades · avg R · total · win |", "|---|---|---|"]
    for p_ in allp:
        g = base[base["pair"] == p_]
        L.append(f"| {p_} | {setof.get(p_, 'new')} | {_cell(g['R'])} |")
    L += ["", "## Variants (one change at a time; a pass here is only a lead)", "",
          "| Variant | main | fresh | other | new 15 | all | t | z | meets every test |", "|---|---|---|---|---|---|---|---|---|"]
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
    if len(sys.argv) > 1 and sys.argv[1] == "audit":
        r = audit()
        print(r["problems"].replace("", np.nan).notna().sum(), "of", len(r), "trades with problems")
        print(r[r["problems"] != ""].to_string())
        rc = audit(corrupt=16)
        print("corrupted rows flagged:", (rc["problems"] != "").sum(), "of 16 corrupted (100 checked)")
    elif len(sys.argv) > 1:
        run_pair(sys.argv[1])
    else:
        report()
