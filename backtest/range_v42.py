"""Spec v42 (docs/spec-v42-ranging-filter.md): skip trades taken while the market is ranging.

Five standard "no clear direction" measures on H4 and D1 (plus a 3-of-5 composite), known before each setup's
decision time, applied to the trades already scored in spec v41 (backtest 2021-26 on 4 markets, live-scanner replay
2025-26 on 8 pairs).

    python -m backtest.range_v42 PAIR   -> backtest/out/rg42_ind_PAIR.csv (indicators per H4/D1 candle)
    python -m backtest.range_v42        -> summary + verdict (backtest/out/rg42_summary.csv)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.patterns import MAIN  # noqa: E402
from engine.candles import clean, load_m1_csv, resample  # noqa: E402
from engine.smc_structure import external_structure  # noqa: E402

OUT = ROOT / "backtest" / "out"
PAIRS_A = ["GBPUSD", "XAUUSD", "EURUSD", "XAGUSD"]
PAIRS_B = ["GBPUSD", "XAUUSD", "EURUSD", "USDCHF", "GBPAUD", "AUDJPY", "EURCAD", "EURNZD"]
MEASURES = ["adx", "chop", "er", "flips", "xings"]
NAMES = {"adx": "ADX(14) < 20", "chop": "Choppiness(14) > 61.8", "er": "Efficiency ratio(20) < 0.30",
         "flips": "2+ structure flips in last 4 events", "xings": "4+ EMA(50) crossings in 30 candles",
         "any3": "3 of the 5 measures"}
STRATS = {"crt": "CRT", "smc_ob": "Order block", "irl_erl": "IRL/ERL", "toni": "Toni", "lingard": "Lingard",
          "ore_poi": "Ore's model"}


def _wilder(x: np.ndarray, n: int) -> np.ndarray:
    out = np.full(len(x), np.nan)
    if len(x) <= n:
        return out
    out[n] = np.nanmean(x[1:n + 1])
    for k in range(n + 1, len(x)):
        out[k] = out[k - 1] + (x[k] - out[k - 1]) / n
    return out


def ranging_flags(F: pd.DataFrame) -> pd.DataFrame:
    """One row per candle of F (known at its close): True where the measure says 'ranging'."""
    o, h, l, c = (F[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    n = len(c)
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - l, np.maximum(np.abs(h - pc), np.abs(l - pc)))
    up, dn = h - np.r_[h[0], h[:-1]], np.r_[l[0], l[:-1]] - l
    pdm = np.where((up > dn) & (up > 0), up, 0.0)
    ndm = np.where((dn > up) & (dn > 0), dn, 0.0)
    atr = _wilder(tr, 14)
    pdi, ndi = 100 * _wilder(pdm, 14) / atr, 100 * _wilder(ndm, 14) / atr
    dx = 100 * np.abs(pdi - ndi) / (pdi + ndi)
    adx = np.full(n, np.nan)
    ok = np.where(~np.isnan(dx))[0]
    if len(ok) > 14:
        adx[ok] = _wilder(dx[ok], 14)
    s = pd.Series
    trs = s(tr).rolling(14).sum()
    span = s(h).rolling(14).max() - s(l).rolling(14).min()
    chop = (100 * np.log10(trs / span) / np.log10(14)).to_numpy()
    er = (s(c).diff(20).abs() / s(c).diff().abs().rolling(20).sum()).to_numpy()
    flips = np.full(n, np.nan)
    dirs, k0 = [], 0
    ev = external_structure(o, h, l, c, "close")
    for k in range(n):
        while k0 < len(ev) and ev[k0]["j"] <= k:
            dirs.append(ev[k0]["dir"])
            k0 += 1
        if len(dirs) >= 4:
            last = dirs[-4:]
            flips[k] = sum(1 for a, b in zip(last[:-1], last[1:]) if a != b)
    ema = s(c).ewm(span=50, adjust=False).mean().to_numpy()
    side = np.sign(c - ema)
    cross = np.r_[0, (side[1:] * side[:-1] < 0).astype(float)]
    xings = s(cross).rolling(30).sum().to_numpy(copy=True)
    xings[:80] = np.nan                                 # EMA(50) not settled yet
    out = pd.DataFrame({"known": pd.DatetimeIndex(F["close_time_utc"]).tz_convert("UTC"),
                        "adx": np.where(np.isnan(adx), np.nan, adx < 20),
                        "chop": np.where(np.isnan(chop), np.nan, chop > 61.8),
                        "er": np.where(np.isnan(er), np.nan, er < 0.30),
                        "flips": np.where(np.isnan(flips), np.nan, flips >= 2),
                        "xings": np.where(np.isnan(xings), np.nan, xings >= 4)})
    out["any3"] = np.where(out[MEASURES].isna().any(axis=1), np.nan, out[MEASURES].sum(axis=1) >= 3)
    return out


def indicators(pair: str) -> None:
    from backtest.replay_live import MKT
    m1, _ = clean(load_m1_csv(ROOT / MKT[pair]["file"]))
    parts = []
    for tf in ("H4", "D1"):
        r = ranging_flags(resample(m1, tf, "utc0"))
        parts.append(r.rename(columns={m: f"{tf}_{m}" for m in MEASURES + ["any3"]}).assign(tf=tf))
    pd.concat(parts, ignore_index=True).to_csv(OUT / f"rg42_ind_{pair}.csv", index=False)
    print(pair, "indicators done", flush=True)


def trades() -> pd.DataFrame:
    from backtest import retest_v41
    a = retest_v41.rows()
    a = a[a["strategy"] != "CRT (order-block entries)"].copy()
    a["strategy"] = a["strategy"].replace({"CRT (all options, your rules)": "CRT"})
    a["set"] = np.where(a["pair"].isin(list(MAIN)), "1 main", "2 fresh")
    b = pd.read_csv(OUT / "rt41_replay_all.csv")
    b = b[(b["status"] == "filled") & b["R"].notna()].copy()
    b = b.assign(strategy=b["strategy"].map(STRATS), set="3 live replay",
                 when=pd.to_datetime(b["first_seen"], utc=True))[["strategy", "set", "pair", "when", "R"]]
    return pd.concat([a[["strategy", "set", "pair", "when", "R"]], b], ignore_index=True)


def tagged() -> pd.DataFrame:
    t = trades()
    t["when"] = pd.to_datetime(t["when"], utc=True).astype("datetime64[ns, UTC]")
    out = []
    for pair, g in t.groupby("pair"):
        ind = pd.read_csv(OUT / f"rg42_ind_{pair}.csv")
        ind["known"] = pd.to_datetime(ind["known"], utc=True).astype("datetime64[ns, UTC]")
        g = g.sort_values("when")
        for tf in ("H4", "D1"):
            x = ind[ind["tf"] == tf].drop(columns="tf").dropna(axis=1, how="all").sort_values("known")
            x = x[["known"] + [c for c in x.columns if c.startswith(tf + "_")]]
            g = pd.merge_asof(g, x, left_on="when", right_on="known", direction="backward").drop(columns="known")
        out.append(g)
    return pd.concat(out, ignore_index=True)


def summary() -> int:
    d = tagged()
    rows, verdict = [], []
    for st, gs in d.groupby("strategy"):
        for tf in ("H4", "D1"):
            for m in MEASURES + ["any3"]:
                col = f"{tf}_{m}"
                ok_all = True
                for s, g in gs.groupby("set"):
                    g = g[g[col].notna()]
                    rng = g[col].astype(bool)
                    keep, drop = g[~rng], g[rng]
                    r = {"strategy": st, "filter": f"{tf} {NAMES[m]}", "set": s, "trades": len(g),
                         "ranging_share": round(rng.mean(), 3) if len(g) else None,
                         "all_avg": round(g["R"].mean(), 3), "kept_avg": round(keep["R"].mean(), 3) if len(keep) else None,
                         "removed_avg": round(drop["R"].mean(), 3) if len(drop) else None,
                         "kept_total": round(keep["R"].sum(), 1), "all_total": round(g["R"].sum(), 1)}
                    rows.append(r)
                    good = (len(keep) >= 0.5 * len(g) and len(drop) > 0 and keep["R"].mean() > g["R"].mean()
                            and drop["R"].mean() < keep["R"].mean())
                    ok_all &= bool(good)
                ok_all &= gs["set"].nunique() == 3
                verdict.append({"strategy": st, "filter": f"{tf} {NAMES[m]}", "helps": ok_all})
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "rg42_summary.csv", index=False)
    v = pd.DataFrame(verdict)
    v.to_csv(OUT / "rg42_verdict.csv", index=False)
    with pd.option_context("display.width", 250, "display.max_rows", 500):
        print(t.to_string(index=False))
        print()
        print(v[v["helps"]].to_string(index=False) if v["helps"].any() else "No filter helps any strategy on all 3 sets.")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        indicators(sys.argv[1])
    else:
        raise SystemExit(summary())
