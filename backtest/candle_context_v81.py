"""Spec v81: candle stories on every timeframe as context for every live strategy.

    python -m backtest.candle_context_v81 build     # votes for every v61 replay trade -> backtest/out/v81_votes.csv
    python -m backtest.candle_context_v81 audit     # independent re-check of 100 random trades
    python -m backtest.candle_context_v81           # report -> backtest/reports/candle_context_v81.md

Pre-registered rules: docs/spec-v81-candle-context.md. Classifier: engine/candle_story.py (v80).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine.candle_story import STORIES, atr_before, classify, narrate  # noqa: E402

OUT = ROOT / "backtest" / "out" / "v81_votes.csv"
REPORT = ROOT / "backtest" / "reports" / "candle_context_v81.md"
HALF = pd.Timestamp("2024-05-01", tz="UTC")
SET_A = ("GBPUSD", "XAUUSD", "EURUSD")
ACTIVE = ("crt", "irl_erl", "lingard", "ore_poi")
PAUSED = ("toni", "smc_ob")
SNAME = {"crt": "CRT", "irl_erl": "IRL/ERL", "lingard": "Lingard", "ore_poi": "Ore's model",
         "toni": "Toni (paused)", "smc_ob": "Order block (paused)"}
TFS = ("M15", "H1", "H4", "D1", "W1")
FORMING = ("H1", "H4", "D1", "W1")
LV = ("L1", "L2", "L3", "L4", "L5", "L6")
NV = ("N1", "N2")
VOTES = [f"{tf}_{v}" for tf in TFS for v in LV] + [f"{tf}_{v}" for tf in FORMING for v in NV]
VNAME = {"L1": "close location", "L2": "rejection wick", "L3": "named patterns", "L4": "vs previous candle",
         "L5": "displacement", "L6": "failed pattern", "N1": "forming: power of three (vs open)",
         "N2": "forming: sweep in progress"}
DUR = {"M15": pd.Timedelta("15min"), "H1": pd.Timedelta("1h"), "H4": pd.Timedelta("4h")}


# ------------------------------------------------------------------ candles
def labels(idx: pd.DatetimeIndex, tf: str) -> tuple[pd.DatetimeIndex, pd.Timedelta]:
    """Candle label for each bar (and the candle length): GMT+0, Sunday joins Monday for D1/W1."""
    if tf in DUR:
        return idx.floor({"M15": "15min", "H1": "1h", "H4": "4h"}[tf]), DUR[tf]
    day = idx.floor("D")
    day = day + pd.to_timedelta(np.where(day.weekday == 6, 1, 0), unit="D")
    if tf == "D1":
        return day, pd.Timedelta("1D")
    return day - pd.to_timedelta(day.weekday, unit="D"), pd.Timedelta("5D")


def frame(raw: pd.DataFrame, tf: str) -> tuple[pd.DataFrame, np.ndarray]:
    """Candles of one timeframe + the candle number of every raw bar."""
    lab, dur = labels(raw.index, tf)
    keep = lab.weekday != 5
    g = raw.groupby(lab, sort=True)
    F = pd.DataFrame({"open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(),
                      "close": g["close"].last(), "n": g["open"].size()})
    F = F[F.index.weekday != 5]
    F["end"] = F.index + dur
    if tf == "D1":
        mid = F["n"][F.index.weekday.isin([1, 2, 3])].median()
    else:
        mid = F["n"].median()
    F["complete"] = F["n"] >= 0.7 * mid
    pos = pd.Series(np.arange(len(F)), index=F.index)
    num = np.full(len(raw), -1)
    num[keep] = pos.reindex(lab[keep]).to_numpy()
    return F, num


def candle_votes(F: pd.DataFrame) -> pd.DataFrame:
    """Direction votes (+1 up, -1 down, 0) of each candle as the LAST closed candle (L1-L6)."""
    atr = atr_before(F)
    fl = classify(F, atr)
    o, h, l, c = (F[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    a = atr.to_numpy(float)
    R = h - l
    CL, U, W, B = (fl[k].to_numpy(float) for k in ("CL", "U", "W", "B"))
    ph, pl = np.roll(h, 1), np.roll(l, 1)
    v = pd.DataFrame(index=F.index)
    v["L1"] = np.where(CL >= 0.67, 1, np.where(CL <= 0.33, -1, 0))
    v["L2"] = np.where((W >= 0.4) & (W >= 2 * U), 1, np.where((U >= 0.4) & (U >= 2 * W), -1, 0))
    net = sum(fl[s].to_numpy(int) * d for s, d in STORIES.items() if d)
    v["L3"] = np.sign(net)
    up_brk, dn_brk = c > ph, c < pl
    sw_lo = (l < pl) & (c > pl) & ~up_brk
    sw_hi = (h > ph) & (c < ph) & ~dn_brk
    v["L4"] = np.where(up_brk, 1, np.where(dn_brk, -1, np.where(sw_lo & ~sw_hi, 1, np.where(sw_hi & ~sw_lo, -1, 0))))
    v["L5"] = np.where((B >= 0.6) & (R >= 1.2 * a), np.sign(c - o), 0)
    X = np.roll(v["L3"].to_numpy(), 1)
    v["L6"] = np.where((X > 0) & (c < pl), -1, np.where((X < 0) & (c > ph), 1, 0))
    bad = ~F["complete"].to_numpy() | ~np.roll(F["complete"].to_numpy(), 1)
    bad[:2] = True
    v.loc[bad, list(LV)] = 0
    v.loc[np.isnan(a), "L5"] = 0
    v = v.fillna(0).astype(int)
    for k in ("small", "nr7", "big", "wr7"):
        v[k] = fl[k].to_numpy() & ~bad
    v["atr"] = a
    return v


def pair_votes(pair: str, T: pd.DataFrame) -> pd.DataFrame:
    """All 38 votes (times the trade direction) for the trades of one pair."""
    from backtest.candles_v80 import load_raw
    raw, _ = load_raw(pair)
    step = raw.index.to_series().diff().median()
    bar_close = (raw.index + step).as_unit("ns").asi8
    t = pd.DatetimeIndex(T["first_seen"]).as_unit("ns").asi8
    d = np.where(T["direction"].to_numpy() == "long", 1, -1)
    ib = np.searchsorted(bar_close, t, side="right") - 1           # last bar closed by the decision
    out = pd.DataFrame(index=T.index)
    for tf in TFS:
        F, num = frame(raw, tf)
        V = candle_votes(F)
        k = np.searchsorted(pd.DatetimeIndex(F["end"]).as_unit("ns").asi8, t, side="right") - 1
        ok = k >= 0
        for vn in LV:
            out[f"{tf}_{vn}"] = np.where(ok, V[vn].to_numpy()[np.clip(k, 0, None)], 0) * d
        if tf == "D1":
            for s in ("small", "nr7", "big", "wr7"):
                out[f"D1_{s}"] = np.where(ok, V[s].to_numpy()[np.clip(k, 0, None)], False)
        if tf not in FORMING:
            continue
        g = pd.Series(num)
        cmax = raw["high"].groupby(g.to_numpy()).cummax().to_numpy()
        cmin = raw["low"].groupby(g.to_numpy()).cummin().to_numpy()
        fopen = F["open"].to_numpy(float)
        ends = pd.DatetimeIndex(F["end"]).as_unit("ns").asi8
        h, l, a = F["high"].to_numpy(float), F["low"].to_numpy(float), V["atr"].to_numpy(float)
        n1 = np.zeros(len(T), int)
        n2 = np.zeros(len(T), int)
        for i in range(len(T)):
            b = ib[i]
            if b < 0:
                continue
            j = num[b]
            if j < 1 or ends[j] <= t[i]:          # no bar of the forming candle closed yet
                continue
            px, fo, at = raw["close"].iat[b], fopen[j], a[j]
            if np.isfinite(at):
                n1[i] = 1 if px <= fo - 0.1 * at else (-1 if px >= fo + 0.1 * at else 0)
            took_lo = cmin[b] < l[j - 1] and px > l[j - 1]
            took_hi = cmax[b] > h[j - 1] and px < h[j - 1]
            n2[i] = 1 if (took_lo and not took_hi) else (-1 if (took_hi and not took_lo) else 0)
        out[f"{tf}_N1"] = n1 * d
        out[f"{tf}_N2"] = n2 * d
    return out


def build() -> pd.DataFrame:
    from backtest.perf_v61 import load_replay, trades
    T = trades(load_replay()).reset_index(drop=True)
    T["first_seen"] = pd.to_datetime(T["first_seen"], utc=True)
    parts = []
    for pair, g in T.groupby("pair"):
        print("votes", pair, len(g), flush=True)
        parts.append(pair_votes(pair, g))
    V = pd.concat(parts).sort_index()
    keep = ["first_seen", "pair", "strategy", "direction", "R", "state", "option", "entry", "stop", "target"]
    out = pd.concat([T[keep], V], axis=1)
    out["S"] = out[VOTES].sum(axis=1)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT, index=False)
    return out


def load() -> pd.DataFrame:
    V = pd.read_csv(OUT)
    V["first_seen"] = pd.to_datetime(V["first_seen"], utc=True)
    V["half"] = np.where(V["first_seen"] < HALF, "H1st", "H2nd")
    V["set"] = np.where(V["pair"].isin(SET_A), "A", "B")
    V["day"] = V["first_seen"].dt.floor("D")
    return V


# ------------------------------------------------------------------ audit
def audit(n: int = 100, seed: int = 81, corrupt: bool = False) -> int:
    """Rebuild each sampled trade's candles straight from raw bars (no frames, no cumulative arrays)
    and recompute every vote with simple loops."""
    from backtest.candles_v80 import load_raw
    V = load()
    rng = np.random.default_rng(seed)
    S = V.iloc[rng.choice(len(V), n, replace=False)].copy()
    if corrupt:            # flip 16 non-zero checked votes: the audit must flag every one
        cells = [(i, c) for i in S.index for c in S.columns
                 if c.endswith(("_L1", "_L4", "_N1", "_N2")) and S.at[i, c] != 0]
        for j in rng.choice(len(cells), 16, replace=False):
            i, c = cells[j]
            S.at[i, c] = -S.at[i, c]
    raws: dict[str, pd.DataFrame] = {}
    bad = 0
    for _, r in S.iterrows():
        if r.pair not in raws:
            raws[r.pair] = load_raw(r.pair)[0]
        raw = raws[r.pair]
        step = raw.index.to_series().diff().median()
        t = r.first_seen
        d = 1 if r.direction == "long" else -1
        for tf in TFS:
            lab, dur = labels(raw.index, tf)
            ok = lab.weekday != 5
            # candles by label, independent groupby on a slice
            lab_t = lab[ok]
            closed = sorted(set(lab_t[(lab_t + dur) <= t]))
            if len(closed) < 3:
                continue
            k_lab, p_lab = closed[-1], closed[-2]

            def ohlc(L):
                b = raw[ok][lab_t == L]
                return b["open"].iloc[0], b["high"].max(), b["low"].min(), b["close"].iloc[-1]
            o, h, l, c = ohlc(k_lab)
            _, ph, pl, _ = ohlc(p_lab)
            rng_ = h - l
            # L1, L2, L4 by hand (complete-candle checks skipped: only compare where the stored vote is non-zero
            # or the candle is clearly complete)
            CL = (c - l) / rng_ if rng_ > 0 else np.nan
            U = (h - max(o, c)) / rng_ if rng_ > 0 else np.nan
            W = (min(o, c) - l) / rng_ if rng_ > 0 else np.nan
            v1 = 1 if CL >= 0.67 else (-1 if CL <= 0.33 else 0)
            v2 = 1 if (W >= 0.4 and W >= 2 * U) else (-1 if (U >= 0.4 and U >= 2 * W) else 0)
            if c > ph:
                v4 = 1
            elif c < pl:
                v4 = -1
            else:
                slo, shi = l < pl and c > pl, h > ph and c < ph
                v4 = 1 if (slo and not shi) else (-1 if (shi and not slo) else 0)
            for name, mine in (("L1", v1), ("L2", v2), ("L4", v4)):
                got = int(r[f"{tf}_{name}"])
                if got != 0 and got != mine * d:
                    bad += 1
                    print("MISMATCH", r.pair, t, tf, name, got, mine * d)
            if tf in FORMING:
                # forming candle = the candle of the last bar closed by t, if that candle has not ended by t
                closed_bars = raw.index[ok][(raw.index[ok] + step) <= t]
                if len(closed_bars):
                    Lf = lab_t[(raw.index[ok] + step) <= t][-1]
                    if Lf > k_lab and Lf + dur > t:
                        sel = (lab_t == Lf) & ((raw.index[ok] + step) <= t)
                        b2 = raw[ok][sel]
                        px, hi, lo = b2["close"].iloc[-1], b2["high"].max(), b2["low"].min()
                        # N1: price vs the forming candle's open, 0.1 ATR of the 20 candles before it
                        fo = raw[ok][lab_t == Lf]["open"].iloc[0]
                        prev20 = closed[-21:]
                        if len(prev20) == 21:
                            trs = []
                            for a0, a1 in zip(prev20[:-1], prev20[1:]):
                                _, h0, l0, c0 = ohlc(a0)
                                _, h1_, l1_, _ = ohlc(a1)
                                trs.append(max(h1_ - l1_, abs(h1_ - c0), abs(l1_ - c0)))
                            at = float(np.mean(trs))
                            n1 = 1 if px <= fo - 0.1 * at else (-1 if px >= fo + 0.1 * at else 0)
                            got1 = int(r[f"{tf}_N1"])
                            if got1 != n1 * d and abs(abs(px - fo) - 0.1 * at) > 1e-9 * max(1, abs(px)):
                                bad += 1
                                print("MISMATCH", r.pair, t, tf, "N1", got1, n1 * d)
                        tl, th = lo < l and px > l, hi > h and px < h
                        n2 = 1 if (tl and not th) else (-1 if (th and not tl) else 0)
                        got = int(r[f"{tf}_N2"])
                        if got != n2 * d:
                            bad += 1
                            print("MISMATCH", r.pair, t, tf, "N2", got, n2 * d)
    print(f"audit: {n} trades, {bad} problems")
    return bad


# ------------------------------------------------------------------ statistics
def clustered_t(x: np.ndarray, y: np.ndarray, cl: np.ndarray) -> tuple[float, float]:
    """Slope of y on x with standard errors clustered by cl."""
    x = x - x.mean()
    b = (x * (y - y.mean())).sum() / (x * x).sum()
    e = y - y.mean() - b * x
    s = pd.Series(x * e).groupby(cl).sum().to_numpy()
    se = np.sqrt((s * s).sum()) / (x * x).sum()
    return b, b / se if se > 0 else 0.0


def filter_test(g: pd.DataFrame, mask_skip: np.ndarray, draws: int = 2000, seed: int = 81) -> dict:
    kept, skip = g[~mask_skip], g[mask_skip]
    r = {"n": len(g), "all": g.R.mean(), "n_kept": len(kept), "kept": kept.R.mean(), "n_skip": len(skip),
         "skip": skip.R.mean() if len(skip) else np.nan, "skip_total": skip.R.sum()}
    for col, vals in (("half", ("H1st", "H2nd")), ("set", ("A", "B"))):
        for v in vals:
            gg = g[g[col] == v]
            kk = gg[~mask_skip[(g[col] == v).to_numpy()]]
            r[f"{v}_all"], r[f"{v}_kept"], r[f"{v}_n"] = gg.R.mean(), kk.R.mean(), len(kk)
    rng = np.random.default_rng(seed)
    R = g.R.to_numpy()
    ns = int(mask_skip.sum())
    if 0 < ns < len(R):
        sims = np.array([np.delete(R, rng.choice(len(R), ns, replace=False)).mean() for _ in range(draws)])
        r["p"] = float((sims >= r["kept"]).mean())
    else:
        r["p"] = np.nan
    beats = all(r[f"{v}_kept"] > r[f"{v}_all"] for v in ("H1st", "H2nd", "A", "B"))
    r["pass"] = bool(beats and r["skip_total"] < 0 and r["p"] < 0.05)
    return r


def fmt(x, nd=2, sign=True):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "-"
    return f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}"


def report() -> None:
    V = load()
    A = V[V.strategy.isin(ACTIVE)].copy()
    L: list[str] = []
    L.append("# Spec v81: candle stories on every timeframe as context for every strategy\n")
    L.append("Pre-registered: `docs/spec-v81-candle-context.md`. Trades: engine v2.13 live-scanner replay (spec v61), "
             f"Jun 2022 - Nov 2026, 8 pairs: {len(A)} active trades, {len(V) - len(A)} paused. "
             "Set A = GBP/USD, gold, EUR/USD; set B = the 5 other live pairs. "
             "38 votes per trade (6 readings of the last closed candle on M15, H1, H4, D1, W1 + 2 readings of the forming "
             "H1, H4, D1, W1 candle), each +1 with the trade, -1 against. S = sum.\n")
    L.append(f"S over active trades: median {A.S.median():.0f}, middle half {A.S.quantile(.25):.0f} to {A.S.quantile(.75):.0f}, "
             f"S < 0 on {(A.S < 0).mean():.0%} of trades.\n")
    # ---- primary 1
    L.append("## Primary 1: skip trades whose candles are against them (S < 0)\n")
    L.append("Pass = kept avg R above all trades in both halves and both pair sets, skipped trades negative in total, "
             "random-removal p < 0.05.\n")
    L.append("| Strategy | Trades | All | Kept (n) | Skipped (n) | Skipped total R | 1st half all -> kept | 2nd half | Set A | Set B | p | Verdict |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for s in ACTIVE + PAUSED:
        g = V[V.strategy == s]
        r = filter_test(g, (g.S < 0).to_numpy())
        verdict = ("PASS" if r["pass"] else "fail") if s in ACTIVE else "report only"
        L.append(f"| {SNAME[s]} | {r['n']} | {fmt(r['all'])} | {fmt(r['kept'])} ({r['n_kept']}) | {fmt(r['skip'])} ({r['n_skip']}) "
                 f"| {fmt(r['skip_total'], 1)} | {fmt(r['H1st_all'])} -> {fmt(r['H1st_kept'])} | {fmt(r['H2nd_all'])} -> {fmt(r['H2nd_kept'])} "
                 f"| {fmt(r['A_all'])} -> {fmt(r['A_kept'])} | {fmt(r['B_all'])} -> {fmt(r['B_kept'])} | {fmt(r['p'], 3, False)} | {verdict} |")
    # ---- primary 2
    L.append("\n## Primary 2: does a higher score mean a better trade? (active four pooled)\n")
    A["third"] = pd.qcut(A.S.rank(method="first"), 3, labels=["low", "middle", "high"])
    b, t = clustered_t(A.S.to_numpy(float), A.R.to_numpy(float), A.day.to_numpy())
    ok = True
    L.append("| Score third | S range | Trades | Avg R | Target hit | 1st half | 2nd half | Set A | Set B |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    th = {}
    for k, g in A.groupby("third", observed=True):
        th[k] = {c: g[g[col] == c].R.mean() for col, cs in (("half", ("H1st", "H2nd")), ("set", ("A", "B"))) for c in cs}
        L.append(f"| {k} | {g.S.min()} to {g.S.max()} | {len(g)} | {fmt(g.R.mean())} | {(g.state == 'target').mean():.0%} "
                 f"| {fmt(th[k]['H1st'])} | {fmt(th[k]['H2nd'])} | {fmt(th[k]['A'])} | {fmt(th[k]['B'])} |")
    for c in ("H1st", "H2nd", "A", "B"):
        ok &= th["high"][c] > th["low"][c]
    p2 = ok and t >= 2
    L.append(f"\nRegression of R on S (clustered by decision day): {b:+.4f} R per vote, t {t:+.2f}. "
             f"Top third above bottom third in all four splits: {'yes' if ok else 'no'}. **Primary 2: {'PASS' if p2 else 'fail'}.**\n")
    L.append("By strategy (report only):\n")
    L.append("| Strategy | Trades | slope per vote | t | low third | high third |")
    L.append("|---|---|---|---|---|---|")
    for s in ACTIVE + PAUSED:
        g = V[V.strategy == s].copy()
        b2, t2 = clustered_t(g.S.to_numpy(float), g.R.to_numpy(float), g.day.to_numpy())
        q = pd.qcut(g.S.rank(method="first"), 3, labels=["low", "middle", "high"])
        L.append(f"| {SNAME[s]} | {len(g)} | {b2:+.4f} | {t2:+.2f} | {fmt(g.R[q == 'low'].mean())} | {fmt(g.R[q == 'high'].mean())} |")
    # ---- report only: per timeframe
    L.append("\n## Report only (post-hoc): each timeframe's own score (active four)\n")
    L.append("| Timeframe | votes | share with the trade | share against | slope per vote | t | sub-score < 0: n, avg R | >= 0: avg R |")
    L.append("|---|---|---|---|---|---|---|---|")
    for tf in TFS:
        cols = [c for c in VOTES if c.startswith(tf + "_")]
        sub = A[cols].sum(axis=1)
        vals = A[cols].to_numpy()
        b3, t3 = clustered_t(sub.to_numpy(float), A.R.to_numpy(float), A.day.to_numpy())
        L.append(f"| {tf} | {len(cols)} | {(vals > 0).mean():.0%} | {(vals < 0).mean():.0%} | {b3:+.4f} | {t3:+.2f} "
                 f"| {(sub < 0).sum()}, {fmt(A.R[sub < 0].mean())} | {fmt(A.R[sub >= 0].mean())} |")
    # ---- report only: single votes
    L.append("\n## Report only (post-hoc): each single reading (active four)\n")
    L.append("Against = the reading points the other way. t = Welch t of (with or none) minus (against). A lead needs |t| >= 3 (38 tries).\n")
    L.append("| Reading | With: n, avg R | None: n, avg R | Against: n, avg R | t (not-against minus against) | lead? |")
    L.append("|---|---|---|---|---|---|")
    leads = []
    for c in VOTES:
        w, z, a = A.R[A[c] > 0], A.R[A[c] == 0], A.R[A[c] < 0]
        na = A.R[A[c] >= 0]
        tt = np.nan
        if len(a) > 5 and len(na) > 5:
            tt = (na.mean() - a.mean()) / np.sqrt(na.var() / len(na) + a.var() / len(a))
        lead = np.isfinite(tt) and abs(tt) >= 3
        if lead:
            leads.append(c)
        tf, v = c.split("_")
        L.append(f"| {tf} {VNAME[v]} | {len(w)}, {fmt(w.mean())} | {len(z)}, {fmt(z.mean())} | {len(a)}, {fmt(a.mean())} | {fmt(tt)} | {'LEAD' if lead else ''} |")
    L.append(f"\nLeads (|t| >= 3): {', '.join(leads) if leads else 'none'}.\n")
    # ---- size context
    L.append("## Report only: size of the last daily candle (v80's real story)\n")
    L.append("| Last D1 candle | Trades | Avg R | Target hit |")
    L.append("|---|---|---|---|")
    for k, lab in (("small", "small (<= 0.6 ATR)"), ("nr7", "narrowest of 7"), ("big", "big (>= 1.5 ATR)"), ("wr7", "widest of 7")):
        m = A[f"D1_{k}"].astype(bool)
        L.append(f"| {lab} | {m.sum()} | {fmt(A.R[m].mean())} | {(A.state[m] == 'target').mean():.0%} |")
    m = ~(A[[f"D1_{k}" for k in ('small', 'nr7', 'big', 'wr7')]].astype(bool).any(axis=1))
    L.append(f"| none of these | {m.sum()} | {fmt(A.R[m].mean())} | {(A.state[m] == 'target').mean():.0%} |")
    L.append("\nRead with the spread and trade type in mind: no test, no rule.\n")
    REPORT.write_text("\n".join(L) + "\n")
    print(REPORT)


def example(i: int) -> str:
    """Plain-words story of each timeframe for trade row i (for the write-up)."""
    from backtest.candles_v80 import load_raw
    V = load()
    r = V.iloc[i]
    raw, _ = load_raw(r.pair)
    t = r.first_seen
    lines = [f"{r.pair} {r.strategy} {r.direction} at {t:%Y-%m-%d %H:%M} GMT, S {r.S}, result {r.R:+.2f}R"]
    words = {"M15": "15-minute candle", "H1": "hour", "H4": "4-hour candle", "D1": "day", "W1": "week"}
    for tf in TFS:
        F, _ = frame(raw, tf)
        k = int(np.searchsorted(pd.DatetimeIndex(F["end"]).as_unit("ns").asi8, t.value, side="right")) - 1
        lines.append(f"- {tf}: " + narrate(F, k, tf_word=words[tf]))
    return "\n".join(lines)


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "build":
        build()
    elif arg == "audit":
        sys.exit(1 if audit() else 0)
    elif arg == "audit-corrupt":
        print("flagged", audit(corrupt=True), "of 16 corrupted")
    elif arg.startswith("ex"):
        print(example(int(sys.argv[2])))
    else:
        report()
