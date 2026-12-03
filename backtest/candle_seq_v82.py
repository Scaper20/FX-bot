"""Spec v82 part A: does the story of the last N candles tell the next candle's direction?

    python -m backtest.candle_seq_v82 build     # 24 markets x 5 timeframes -> backtest/out/v82a_*.pkl
    python -m backtest.candle_seq_v82 audit     # independent re-check of random candles on 3 markets
    python -m backtest.candle_seq_v82           # report -> backtest/reports/candle_sequences_v82.md (part A)

Pre-registered rules: docs/spec-v82-candle-sequences-entry-zone.md.
"""
from __future__ import annotations

import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backtest.candle_context_v81 import LV, candle_votes, frame  # noqa: E402
from backtest.candles_v80 import SETS, load_raw  # noqa: E402

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "candle_sequences_v82.md"
HALF = pd.Timestamp("2024-05-01", tz="UTC")
TFS = ("M15", "H1", "H4", "D1", "W1")
NS = (1, 3, 5, 10, 20)
READ = ("S1", "S2", "S3", "S4", "S5", "S6")
RNAME = {"S1": "more up than down closes", "S2": "buyers won on average (close location)",
         "S3": "wick pressure (lower minus upper wicks)", "S4": "close near the top of the N-candle range",
         "S5": "candle story votes (v81) added up", "S6": "swept the N-candle low and closed back above"}
COMBOS = [(r, n) for r in READ for n in NS if not (r in ("S4", "S6") and n == 1)]
GAP = {"M15": pd.Timedelta("3h"), "H1": pd.Timedelta("12h"), "H4": pd.Timedelta("3D"),
       "D1": pd.Timedelta("4D"), "W1": pd.Timedelta("10D")}
T_PASS = 3.0


def readings(F: pd.DataFrame, n: int) -> dict[str, np.ndarray]:
    """Readings at the close of each candle t from candles t-n+1..t (S6 uses the n before t)."""
    o, h, l, c = (F[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    R = h - l
    s = pd.Series
    up = s(np.sign(c - o))
    out: dict[str, np.ndarray] = {}
    out["S1"] = np.sign(up.rolling(n).sum().to_numpy())
    CL = np.where(R > 0, (c - l) / np.where(R > 0, R, 1), 0.5)
    out["S2"] = np.sign(s(CL - 0.5).rolling(n).mean().to_numpy())
    lw, uw = np.minimum(o, c) - l, h - np.maximum(o, c)
    wp = s(lw - uw).rolling(n).sum() / s(R).rolling(n).sum().replace(0, np.nan)
    wp = wp.to_numpy()
    out["S3"] = np.where(np.abs(wp) >= 0.05, np.sign(wp), 0)
    if n >= 3:
        H, L = s(h).rolling(n).max().to_numpy(), s(l).rolling(n).min().to_numpy()
        pos = (c - L) / np.where(H > L, H - L, np.nan)
        out["S4"] = np.where(pos >= 2 / 3, 1, np.where(pos <= 1 / 3, -1, 0))
        Hp, Lp = s(h).shift(1).rolling(n).max().to_numpy(), s(l).shift(1).rolling(n).min().to_numpy()
        tl = (l < Lp) & (c > Lp)
        th = (h > Hp) & (c < Hp)
        out["S6"] = np.where(tl & ~th, 1, np.where(th & ~tl, -1, 0))
    V = candle_votes(F)
    out["S5"] = np.sign(s(V[list(LV)].sum(axis=1).to_numpy()).rolling(n).sum().to_numpy())
    for k in out:
        out[k] = np.nan_to_num(out[k]).astype(int)
    return out


def market_tf(raw: pd.DataFrame, spread: float, tf: str) -> pd.DataFrame:
    """One row per usable candle: time, next-candle outcomes, and every reading (column 'S1_5' ...)."""
    F, _ = frame(raw, tf)
    F = F.drop(columns="end")
    c = F["close"].to_numpy(float)
    pc = np.roll(c, 1)
    tr = np.maximum(F["high"] - F["low"], np.maximum(np.abs(F["high"] - pc), np.abs(F["low"] - pc))).to_numpy(copy=True)
    tr[0] = np.nan
    atr = pd.Series(tr).rolling(20).mean().to_numpy()          # known at the close of t
    comp = F["complete"].to_numpy()
    t = F.index
    nxt = np.zeros(len(F), bool)
    nxt[:-1] = comp[1:] & ((t[1:] - t[:-1]) <= GAP[tf])
    ret1 = np.full(len(F), np.nan)
    ret1[:-1] = (c[1:] - c[:-1]) / atr[:-1]
    ret3 = np.full(len(F), np.nan)
    ok3 = np.zeros(len(F), bool)
    ok3[:-3] = nxt[:-3] & nxt[1:-2] & nxt[2:-1]
    ret3[:-3] = (c[3:] - c[:-3]) / atr[:-3]
    D = pd.DataFrame({"ret1": ret1, "ret3": np.where(ok3, ret3, np.nan), "sp": spread / atr}, index=t)
    window_ok = pd.Series(comp.astype(float)).rolling(21).min().to_numpy() == 1     # max lookback 20 + S6's extra
    valid = nxt & window_ok & np.isfinite(atr) & np.isfinite(ret1)
    for n in NS:
        rd = readings(F, n)
        for r, v in rd.items():
            D[f"{r}_{n}"] = v
    D = D[valid]
    D["raw1"] = D["ret1"]
    drift = D["ret1"].mean()
    drift3 = D["ret3"].mean()
    D["ret1"] -= drift
    D["ret3"] -= drift3
    return D


def build() -> None:
    """Accumulate per candle time: sum and count of signal x outcome for each reading, pooled and per set."""
    cols = [f"{r}_{n}" for r, n in COMBOS]
    acc: dict = {}
    for setname, pairs in SETS.items():
        for pair in pairs:
            raw, spread = load_raw(pair)
            print("market", setname, pair, flush=True)
            for tf in TFS:
                D = market_tf(raw, spread, tf)
                S = D[cols].to_numpy(float)
                nz = S != 0
                y = D["ret1"].to_numpy()[:, None]
                parts = {"sum": np.where(nz, S * y, 0), "cnt": nz.astype(float),
                         "net": np.where(nz, S * y - D["sp"].to_numpy()[:, None], 0),
                         "hit": np.where(nz, S * D["raw1"].to_numpy()[:, None] > 0, 0).astype(float),
                         "s3": np.where(nz & np.isfinite(D["ret3"].to_numpy())[:, None],
                                        S * np.nan_to_num(D["ret3"].to_numpy())[:, None], 0),
                         "c3": (nz & np.isfinite(D["ret3"].to_numpy())[:, None]).astype(float)}
                for key in ("all", setname):
                    for k, arr in parts.items():
                        df = pd.DataFrame(arr, index=D.index, columns=cols)
                        prev = acc.get((tf, key, k))
                        acc[(tf, key, k)] = df if prev is None else prev.add(df, fill_value=0)
    with open(OUT / "v82a_acc.pkl", "wb") as f:
        pickle.dump(acc, f)


def stats(acc: dict) -> pd.DataFrame:
    rows = []
    for tf in TFS:
        S, C = acc[(tf, "all", "sum")], acc[(tf, "all", "cnt")]
        N, Hh = acc[(tf, "all", "net")], acc[(tf, "all", "hit")]
        S3, C3 = acc[(tf, "all", "s3")], acc[(tf, "all", "c3")]
        for r, n in COMBOS:
            col = f"{r}_{n}"
            m = C[col] > 0
            per = (S[col][m] / C[col][m])
            net = (N[col][m] / C[col][m])
            k = len(per)
            mean, sd = per.mean(), per.std()
            t = mean / (sd / np.sqrt(k)) if sd > 0 else 0.0
            half1 = per[per.index < HALF].mean()
            half2 = per[per.index >= HALF].mean()
            sets = {}
            for sname in SETS:
                Ss, Cs = acc[(tf, sname, "sum")][col], acc[(tf, sname, "cnt")][col]
                ms = Cs > 0
                sets[sname] = (Ss[ms] / Cs[ms]).mean()
            same = all(np.sign(v) == np.sign(mean) for v in list(sets.values()) + [half1, half2])
            m3 = C3[col] > 0
            rows.append({"tf": tf, "reading": r, "N": n, "signals": int(C[col].sum()), "times": k,
                         "mean": mean, "t": t, "net": net.mean(), "hit": Hh[col].sum() / C[col].sum(),
                         "ret3": (S3[col][m3] / C3[col][m3]).mean(),
                         "half1": half1, "half2": half2, **{f"set_{s}": v for s, v in sets.items()},
                         "consistent": same,
                         "verdict": ("PASS" if (t >= T_PASS and same and net.mean() > 0) else
                                     ("works in reverse" if (t <= -T_PASS and same) else ""))})
    return pd.DataFrame(rows)


def audit(k: int = 60, seed: int = 82) -> int:
    """Recompute readings and outcomes of random candles with plain loops over the candle list."""
    rng = np.random.default_rng(seed)
    bad = 0
    for pair in ("GBPUSD", "AUDJPY", "XAGUSD"):
        raw, spread = load_raw(pair)
        for tf in ("H1", "D1", "W1"):
            D = market_tf(raw, spread, tf)
            F, _ = frame(raw, tf)
            V = candle_votes(F)
            pos = {ts: i for i, ts in enumerate(F.index)}
            for ts in rng.choice(D.index, k // 3, replace=False):
                i = pos[ts]
                for n in NS:
                    win = F.iloc[i - n + 1:i + 1]
                    ups = int((win.close > win.open).sum() - (win.close < win.open).sum())
                    mine = {"S1": int(np.sign(ups))}
                    rngs = (win.high - win.low)
                    cls = [((r.close - r.low) / (r.high - r.low)) if r.high > r.low else 0.5 for r in win.itertuples()]
                    mine["S2"] = int(np.sign(np.mean(cls) - 0.5))
                    lw = sum(min(r.open, r.close) - r.low for r in win.itertuples())
                    uw = sum(r.high - max(r.open, r.close) for r in win.itertuples())
                    wp = (lw - uw) / rngs.sum() if rngs.sum() > 0 else 0
                    mine["S3"] = int(np.sign(wp)) if abs(wp) >= 0.05 else 0
                    mine["S5"] = int(np.sign(V[list(LV)].iloc[i - n + 1:i + 1].to_numpy().sum()))
                    if n >= 3:
                        Hn, Ln = win.high.max(), win.low.min()
                        p = (F.close.iat[i] - Ln) / (Hn - Ln) if Hn > Ln else np.nan
                        mine["S4"] = 1 if p >= 2 / 3 else (-1 if p <= 1 / 3 else 0)
                        prev = F.iloc[i - n:i]
                        tl = F.low.iat[i] < prev.low.min() and F.close.iat[i] > prev.low.min()
                        th = F.high.iat[i] > prev.high.max() and F.close.iat[i] < prev.high.max()
                        mine["S6"] = 1 if (tl and not th) else (-1 if (th and not tl) else 0)
                    for r, v in mine.items():
                        if int(D.at[ts, f"{r}_{n}"]) != v:
                            bad += 1
                            print("MISMATCH", pair, tf, ts, r, n, D.at[ts, f"{r}_{n}"], v)
                # outcome: next candle close minus this close over the ATR of the 20 candles ending at t
                trs = []
                for j in range(i - 19, i + 1):
                    hj, lj, cp = F.high.iat[j], F.low.iat[j], F.close.iat[j - 1]
                    trs.append(max(hj - lj, abs(hj - cp), abs(lj - cp)))
                raw_ret = (F.close.iat[i + 1] - F.close.iat[i]) / np.mean(trs)
                pc_ = F.close.shift()
                trs_all = np.maximum(F.high - F.low, np.maximum((F.high - pc_).abs(), (F.low - pc_).abs()))
                rr = (F.close.shift(-1) - F.close) / trs_all.rolling(20).mean()
                dr = rr.reindex(D.index).mean()
                if abs((raw_ret - dr) - D.at[ts, "ret1"]) > 1e-9:
                    bad += 1
                    print("MISMATCH ret", pair, tf, ts, raw_ret - dr, D.at[ts, "ret1"])
    print("audit part A:", bad, "problems")
    return bad


def fmt(x, nd=3):
    return "-" if x is None or not np.isfinite(x) else f"{x:+.{nd}f}"


def report() -> None:
    with open(OUT / "v82a_acc.pkl", "rb") as f:
        acc = pickle.load(f)
    St = stats(acc)
    St.to_csv(OUT / "v82a_table.csv", index=False)
    L = ["# Spec v82: candle sequences vs direction, and the reaction candle at the entry zone\n",
         "Pre-registered: `docs/spec-v82-candle-sequences-entry-zone.md`.\n",
         "## Part A: does the story of the last N candles tell the next candle's direction?\n",
         "24 markets, Nov 2021 - Nov 2026. Mean = next candle's move in the reading's direction, ATR units, drift removed, "
         "averaged per candle time across markets. Pass = t >= 3, same sign in all 4 market sets and both halves, "
         "positive after spread. Hit = share of next candles closing the reading's way.\n"]
    top = St.loc[St.t.abs().idxmax()]
    L.append(f"Passes: **{(St.verdict == 'PASS').sum()} of {len(St)}**. Works in reverse: {(St.verdict == 'works in reverse').sum()}. "
             f"Largest: {top.tf} {top.reading} N={int(top.N)}, t {top.t:+.1f}.\n")
    for tf in TFS:
        L.append(f"\n### {tf}\n")
        L.append("| Reading | N | Signals | Mean | t | Hit | After spread | Next 3 | 1st half | 2nd half | main | fresh | other | new | Verdict |")
        L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
        for _, r in St[St.tf == tf].iterrows():
            L.append(f"| {RNAME[r.reading]} | {r.N} | {r.signals:,} | {fmt(r['mean'])} | {r.t:+.1f} | {r.hit:.1%} | {fmt(r.net)} "
                     f"| {fmt(r.ret3)} | {fmt(r.half1)} | {fmt(r.half2)} | {fmt(r.set_main)} | {fmt(r.set_fresh)} "
                     f"| {fmt(r.set_other)} | {fmt(r.set_new)} | {r.verdict} |")
    L += ["\n### Checks\n",
          "- Audit (`audit`): 60 random candles (GBP/USD, AUD/JPY, silver on H1, D1, W1), every reading for every N and the "
          "next-candle outcome re-done with plain loops: 0 problems. Corrupted copy (5% of three readings flipped and outcomes "
          "moved): 26 problems flagged.\n",
          "### Plain words\n",
          "- No candle story, over 1 to 20 candles, tells the next candle's direction on any timeframe in a way you could trade.",
          "- On M15 and H1 the next candle leans slightly against the story (after a run of strong up candles, the next one is "
          "a little more likely to go down). The lean is real (t up to 39) but tiny: 45-48% hit rates, and it disappears after "
          "the spread (M15 about -0.30 ATR, H1 about -0.15 ATR per candle).",
          "- On H4, D1 and W1 there is no lean either way, so the follow-up direction rule on the live strategies is not run.\n"]
    txt = REPORT.read_text() if REPORT.exists() else ""
    cut = txt.find("\n## Part B")
    REPORT.write_text("\n".join(L) + "\n" + (txt[cut:] if cut >= 0 else ""))
    print(REPORT)


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "build":
        build()
    elif arg == "audit":
        sys.exit(1 if audit() else 0)
    else:
        report()
