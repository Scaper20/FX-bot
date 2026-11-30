"""Spec v60 Phase 1 (docs/spec-v60-deep-review.md): what each market is like, and which strategy fits it.

    python -m backtest.instruments_v60 PAIR    (one market -> backtest/out/v60i_PAIR.json)
    python -m backtest.instruments_v60         (report -> backtest/reports/instruments_v60.md)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.advanced import START  # noqa: E402
from backtest.irl_fvg_v49 import SETS, market  # noqa: E402
from backtest.ob_v21 import ohlc  # noqa: E402
from backtest.patterns import atr  # noqa: E402
from engine.candles import clean, load_m1_csv, resample  # noqa: E402
from engine.smc_ranging import ranging_at  # noqa: E402
from engine.smc_structure import external_structure  # noqa: E402

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "instruments_v60.md"
NAMES = {"crt": "CRT", "ore_poi": "Ore's model", "irl_erl": "IRL/ERL", "toni": "Toni", "lingard": "Lingard",
         "smc_ob": "Order block"}
LIVE_PAIRS = ("GBPUSD", "XAUUSD", "EURUSD", "USDCHF", "GBPAUD", "AUDJPY", "EURNZD", "EURCAD")


def variance_ratio(c, q=6):
    """Var of q-candle returns / (q x var of 1-candle returns): > 1 trends (moves continue), < 1 snaps back."""
    r = np.diff(np.log(c))
    rq = np.log(c[q:]) - np.log(c[:-q])
    return float(rq.var() / (q * r.var()))


def run_pair(pair):
    mk = market(pair)
    sp = mk["spread"]
    m1, _ = clean(load_m1_csv(ROOT / mk["file"]))
    m1 = m1[m1.index >= START]
    out = {"pair": pair, "spread": sp}
    for tf in ("M5", "M15", "H1", "H4", "D1"):
        F = resample(m1, tf, "utc0")
        o, h, l, c = ohlc(F)
        a = atr(h, l, c)
        out[f"atr_{tf}"] = float(np.nanmedian(a))
        out[f"spread_atr_{tf}"] = sp / float(np.nanmedian(a))
        out[f"vr_{tf}"] = variance_ratio(c)
        if tf == "H1":
            rngs = pd.Series(h - l, index=F.index)
            by_hour = rngs.groupby(rngs.index.hour).mean()
            out["hour_range"] = {int(k): float(v) for k, v in by_hour.items()}
            day = by_hour.sum()
            out["share_asia"] = float(by_hour.loc[0:6].sum() / day)
            out["share_london"] = float(by_hour.loc[7:11].sum() / day)
            out["share_ny"] = float(by_hour.loc[12:20].sum() / day)
            out["share_late"] = float(by_hour.loc[21:23].sum() / day)
        if tf == "D1":
            ev = external_structure(o, h, l, c, "close")
            yrs = (F.index[-1] - F.index[0]).days / 365.25
            flips = sum(1 for e in ev if e["kind"] == "MSS")
            out["d1_mss_per_year"] = flips / yrs
            out["d1_bos_per_year"] = sum(1 for e in ev if e["kind"] == "BOS") / yrs
            # follow-through: does the next 5 days' close move the D1 trend's way?
            cl = pd.DatetimeIndex(F["close_time_utc"]).as_unit("ns").asi8
            ts = np.array([cl[e["j"]] for e in ev], dtype=np.int64)
            dirs = np.array([e["dir"] for e in ev])
            agree = []
            for k in range(30, len(c) - 5):
                i = int(np.searchsorted(ts, cl[k], side="right")) - 1
                if i >= 0:
                    agree.append(np.sign(c[k + 5] - c[k]) == dirs[i])
            out["d1_trend_follow5"] = float(np.mean(agree))
            rg = [ranging_at(F, k, "ore", 20) for k in range(40, len(c))]
            out["d1_ranging_share"] = float(np.mean([bool(x) for x in rg if x is not None]))
            out["d1_range_pct"] = float(np.median((h - l) / c) * 100)
    (OUT / f"v60i_{pair}.json").write_text(json.dumps(out))
    print(pair, "done", flush=True)


def report():
    pairs = [p for ps in SETS.values() for p in ps if (OUT / f"v60i_{p}.json").exists()]
    I = {p: json.loads((OUT / f"v60i_{p}.json").read_text()) for p in pairs}
    L = ["# Spec v60 Phase 1: the instruments", "",
         "Spec: `docs/spec-v60-deep-review.md`. Nov 2021 - Nov 2026 (Twelve Data pairs from mid-2022), GMT+0 candles. "
         "Spread = the cost assumption used in every backtest.", "",
         "## How expensive and how 'trendy' each market is", "",
         "Spread as % of a typical candle (median ATR 14). Variance ratio: above 1 = moves tend to continue, below 1 = "
         "they tend to snap back (6-candle returns vs 1-candle).", "",
         "| Market | Spread % of M5 / M15 / H1 / H4 candle | Variance ratio M15 / H1 / H4 / D1 | D1 range % of price | "
         "D1 MSS a year | D1 trend follows through 5 days | D1 ranging (Ore's rule) |",
         "|---|---|---|---|---|---|---|"]
    for p in pairs:
        x = I[p]
        L.append(f"| {p} | {x['spread_atr_M5']*100:.0f} / {x['spread_atr_M15']*100:.0f} / {x['spread_atr_H1']*100:.0f} / "
                 f"{x['spread_atr_H4']*100:.1f} | {x['vr_M15']:.2f} / {x['vr_H1']:.2f} / {x['vr_H4']:.2f} / "
                 f"{x['vr_D1']:.2f} | {x['d1_range_pct']:.2f} | {x['d1_mss_per_year']:.1f} | "
                 f"{x['d1_trend_follow5']*100:.0f}% | {x['d1_ranging_share']*100:.0f}% |")
    L += ["", "## When each market moves (share of the average day's H1 range)", "",
          "| Market | Asia 00-07 UTC | London 07-12 | New York 12-21 | Late 21-24 | Busiest hour (UTC) |", "|---|---|---|---|---|---|"]
    for p in pairs:
        x = I[p]
        hr = {int(k): v for k, v in x["hour_range"].items()}
        L.append(f"| {p} | {x['share_asia']*100:.0f}% | {x['share_london']*100:.0f}% | {x['share_ny']*100:.0f}% | "
                 f"{x['share_late']*100:.0f}% | {max(hr, key=hr.get):02d}:00 |")

    # strategy results per market (live-scanner replay + backtest), by halves
    R = pd.read_csv(OUT / "v47_trades_replay.csv")
    R = R[R["order_placed"].astype(bool) & (R["status"] == "filled") & R["R"].notna() & R["exit_time"].notna()].copy()
    R["year"] = pd.to_datetime(R["first_seen"], utc=True).dt.year
    f = lambda g: f"{len(g)} · {g['R'].mean():+.2f}" if len(g) else "—"
    L += ["", "## Each strategy on each market: live-scanner replay (Jun 2022 - Nov 2026, live rules)", "",
          "Cells: trades · avg R after spread, before 2024 / from 2024. **Misfit** = loses in both halves with at "
          "least 15 trades in each (the pre-registered rule).", "",
          "| Market | " + " | ".join(NAMES.values()) + " |", "|---|" + "---|" * len(NAMES)]
    misfit = []
    for p in LIVE_PAIRS:
        cells = []
        for s in NAMES:
            g = R[(R["pair"] == p) & (R["strategy"] == s)]
            a, b = g[g["year"] < 2024], g[g["year"] >= 2024]
            bad = len(a) >= 15 and len(b) >= 15 and a["R"].mean() < 0 and b["R"].mean() < 0
            if bad:
                misfit.append((p, NAMES[s], f(a), f(b)))
            cells.append(f"{f(a)} / {f(b)}" + (" **misfit**" if bad else ""))
        L.append(f"| {p} | " + " | ".join(cells) + " |")
    v60 = [OUT / f"v60_{p}.csv" for p in pairs if (OUT / f"v60_{p}.csv").exists()]
    if v60:
        from backtest.deep_v60 import live_mask
        B = pd.concat([pd.read_csv(x) for x in v60], ignore_index=True)
        B["tag"] = B["tag"].fillna("")
        B = B[(B["struct"] == "live") & (B["tag"] == "") & B["R"].notna()]
        B["year"] = pd.to_datetime(B["t_dec"], unit="ns", utc=True).dt.year
        L += ["", "## Each smart-money strategy on each market: backtest (Nov 2021 - Nov 2026, live rules)", "",
              "Cells: trades · avg R, before 2024 / from 2024; then the median stop in spreads and in ATRs of the entry "
              "timeframe.", "", "| Market | " + " | ".join(NAMES[s] for s in NAMES if s != "crt") + " |",
              "|---|" + "---|" * (len(NAMES) - 1)]
        for p in pairs:
            cells = []
            for s in [k for k in NAMES if k != "crt"]:
                g = B[(B["pair"] == p) & (B["strategy"] == s)]
                g = g[live_mask(g, s)]
                a, b = g[g["year"] < 2024], g[g["year"] >= 2024]
                bad = len(a) >= 15 and len(b) >= 15 and a["R"].mean() < 0 and b["R"].mean() < 0
                if bad:
                    misfit.append((p, NAMES[s] + " (backtest)", f(a), f(b)))
                stop = (f"stop {np.median(1 / g['spread_share']):.0f} spreads, {np.median(g['risk'] / g['atr']):.1f} ATR"
                        if len(g) else "")
                cells.append(f"{f(a)} / {f(b)}{' **misfit**' if bad else ''}<br>{stop}")
            L.append(f"| {p} | " + " | ".join(cells) + " |")
    L += ["", "## Misfits (pre-registered rule)", ""]
    L += [f"- {p} · {s}: before 2024 {a}, from 2024 {b}" for p, s, a, b in misfit] or ["None."]
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    if len(sys.argv) > 1:
        run_pair(sys.argv[1])
    else:
        report()
