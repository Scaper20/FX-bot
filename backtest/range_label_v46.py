"""Spec v46 prep: windows for Ore to label as Range / Partly / Trending, and the measured features of each window.

    python -m backtest.range_label_v46 sample OUT_DIR   -> OUT_DIR/charts.json (+ backtest/out/rl46_windows.csv)
    python -m backtest.range_label_v46 features         -> backtest/out/rl46_features.csv (all candidate windows)

Windows are the last N candles before a point (D1 N=20, H4 N=30, as spec v45), drawn with 25 earlier candles for
context and nothing after (the label must not see the outcome). Sample: 12 the v45 box rule calls ranging, 12 it does
not but whose price drifted little, 12 at random; fixed seed.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.range_def_v45 import BASE_N, PAIRS, _alternations  # noqa: E402
from engine import structure as S  # noqa: E402

OUT = ROOT / "backtest" / "out"
NAMES = {"GBPUSD": "GBP/USD", "XAUUSD": "Gold", "EURUSD": "EUR/USD", "XAGUSD": "Silver", "USDCHF": "USD/CHF",
         "GBPAUD": "GBP/AUD", "AUDJPY": "AUD/JPY", "EURCAD": "EUR/CAD", "EURNZD": "EUR/NZD"}
# Ore's four answers in chat (30 Nov 2026) on the v45 example charts: window end (candle open time) -> label
# (exact last candle; GBP/USD's was a Sunday stub, so its window ends on the Friday before)
ORE_CHAT = {("GBPUSD", "D1", "2024-01-28T00:00"): "range", ("XAUUSD", "D1", "2023-06-27T00:00"): "partly",
            ("EURUSD", "H4", "2025-08-21T08:00"): "trending", ("GBPAUD", "H4", "2026-03-10T20:00"): "trending"}


def window_features(h, l, c, atr) -> dict:
    """Measures of one window (arrays of its N candles)."""
    n = len(c)
    hi, lo = h.max(), l.min()
    box = hi - lo
    t = np.arange(n)
    slope = np.polyfit(t, c, 1)[0]
    half = n // 2
    m1 = (h[:half].max() + l[:half].min()) / 2
    m2 = (h[half:].max() + l[half:].min()) / 2
    sh, sl = S.swing_flags(h, l)
    hs, ls = h[sh], l[sl]
    w = box if box > 0 else np.nan
    return {"alternations": _alternations(h, l, hi - 0.25 * w, lo + 0.25 * w),
            "drift": abs(slope * n) / w,                     # regression move over the window, share of the box
            "half_shift": abs(m2 - m1) / w,                  # middle of the second half vs the first
            "net_move": abs(c[-1] - c[0]) / w,
            "hs_spread": (hs.max() - hs.min()) / w if len(hs) > 1 else np.nan,
            "ls_spread": (ls.max() - ls.min()) / w if len(ls) > 1 else np.nan,
            "hs_slope": np.polyfit(np.flatnonzero(sh), hs, 1)[0] * n / w if len(hs) > 1 else np.nan,
            "ls_slope": np.polyfit(np.flatnonzero(sl), ls, 1)[0] * n / w if len(ls) > 1 else np.nan,
            "n_sh": int(len(hs)), "n_sl": int(len(ls)), "box_atr": box / atr if atr > 0 else np.nan}


def _frame(pair, tf):
    f = pd.read_csv(OUT / f"rd45_{pair}.csv")
    x = f[f["tf"] == tf].reset_index(drop=True)
    x["open_time"] = pd.to_datetime(x["open_time"], utc=True)
    pc = np.r_[x["c"].iloc[0], x["c"].to_numpy()[:-1]]
    tr = np.maximum(x["h"] - x["l"], np.maximum((x["h"] - pc).abs(), (x["l"] - pc).abs()))
    x["atr"] = tr.rolling(14).mean()
    return x


def features() -> pd.DataFrame:
    rows = []
    for pair in PAIRS:
        for tf in ("D1", "H4"):
            x = _frame(pair, tf)
            n = BASE_N[tf]
            h, l, c = x["h"].to_numpy(), x["l"].to_numpy(), x["c"].to_numpy()
            for k in range(n + 40, len(x)):
                if x["open_time"][k].dayofweek == 6:          # Sunday stub candles never end a window
                    continue
                f = window_features(h[k - n + 1:k + 1], l[k - n + 1:k + 1], c[k - n + 1:k + 1], x["atr"][k])
                rows.append({"pair": pair, "tf": tf, "k": k, "end": x["open_time"][k].isoformat(),
                             "box_v45": bool(x[f"box_{n}"][k]), **f})
    d = pd.DataFrame(rows)
    d.to_csv(OUT / "rl46_features.csv", index=False)
    return d


def sample(out_dir: str, seed: int = 46) -> None:
    from web.charts import candles_svg
    d = pd.read_csv(OUT / "rl46_features.csv") if (OUT / "rl46_features.csv").exists() else features()
    rng = np.random.default_rng(seed)
    picks = []
    groups = [d[d["box_v45"]], d[~d["box_v45"] & (d["drift"] < 0.35)], d]
    for g in groups:
        for tf in ("D1", "H4"):
            gg = g[g["tf"] == tf]
            for i in rng.choice(len(gg), 6, replace=False):
                picks.append(gg.iloc[i])
    for (pair, tf, day), lab in ORE_CHAT.items():               # Ore's chat answers, as labelled windows
        x = d[(d["pair"] == pair) & (d["tf"] == tf) & (d["end"] <= day + ":00+00:00")]   # that window, or the one before
        picks.append(x.iloc[-1])                                                       # a Sunday stub candle
    W = pd.DataFrame(picks).reset_index(drop=True)
    order = rng.permutation(len(W) - 4)                          # the 36 new ones shuffled; chat ones last
    W = pd.concat([W.iloc[order], W.iloc[len(W) - 4:]], ignore_index=True)
    W["id"] = [f"w{i + 1:02d}" for i in range(len(W))]
    W["chat_label"] = [None] * (len(W) - 4) + list(ORE_CHAT.values())
    charts = []
    for r in W.itertuples():
        x = _frame(r.pair, r.tf)
        n = BASE_N[r.tf]
        a0, k = max(0, r.k - n + 1 - 25), r.k
        cs = [[t.isoformat(), o, h, l, c] for t, o, h, l, c in
              zip(x["open_time"][a0:k + 1], x["o"][a0:k + 1], x["h"][a0:k + 1], x["l"][a0:k + 1], x["c"][a0:k + 1])]
        start = x["open_time"][k - n + 1]
        svg = candles_svg(cs, pair=r.pair, width=760, height=300,
                          shade=[{"start": start.isoformat(), "end": x["open_time"][k].isoformat(), "color": "#8FA3BF"}])
        tfw = "daily" if r.tf == "D1" else "4-hour"
        charts.append({"id": r.id, "title": f"{NAMES[r.pair]}, {tfw}",
                       "period": f"{start:%d %b %Y} to {x['open_time'][k]:%d %b %Y}" if r.tf == "D1"
                       else f"{start:%d %b %H:%M} to {x['open_time'][k]:%d %b %Y %H:%M} GMT+0",
                       "n": n, "svg": svg.replace('class="chart" ', ''),
                       "chat_label": r.chat_label if isinstance(r.chat_label, str) else None})
    W.drop(columns=["k"]).to_csv(OUT / "rl46_windows.csv", index=False)
    W.to_csv(OUT / "rl46_windows_k.csv", index=False)
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    Path(out_dir, "charts.json").write_text(json.dumps(charts, allow_nan=False))   # strict JSON: browsers reject NaN
    print(len(charts), "charts ->", out_dir)


def sample2(out_dir: str, seed: int = 47) -> None:
    """Batch 2 (spec v46): 30 new windows, none overlapping batch 1: 15 that Ore's rule (no BOS + intact equal highs/
    lows, 0.25 ATR) calls ranging, 15 random from the rest. Appended to OUT_DIR/charts.json as w41-w70."""
    from backtest.range_fit_v46 import ore_features
    from web.charts import candles_svg
    d = pd.read_csv(OUT / "rl46_features.csv")
    old = pd.read_csv(OUT / "rl46_windows_k.csv")
    rng = np.random.default_rng(seed)
    far = np.ones(len(d), bool)                                   # at least one window length away from batch 1
    for r in old.itertuples():
        same = (d["pair"] == r.pair) & (d["tf"] == r.tf)
        far &= ~(same & ((d["k"] - r.k).abs() < BASE_N[r.tf])).to_numpy()
    pool = d[far].iloc[rng.permutation(int(far.sum()))[:2500]].copy()
    pool["id"] = [f"c{i}" for i in range(len(pool))]
    f = ore_features(pool)
    pool = pool.merge(f, on="id")
    pool["ore_rule"] = (pool["n_bos"] == 0) & (pool["eq_hi_025"] | pool["eq_lo_025"])
    yes, no = pool[pool["ore_rule"]], pool[~pool["ore_rule"]]
    picks = pd.concat([yes.iloc[:15], no.iloc[:15]])
    picks = picks.iloc[rng.permutation(len(picks))].reset_index(drop=True)
    picks["id"] = [f"w{41 + i}" for i in range(len(picks))]
    charts = json.loads(Path(out_dir, "charts.json").read_text())
    charts = [c for c in charts if int(c["id"][1:]) <= 40]
    for r in picks.itertuples():
        x = _frame(r.pair, r.tf)
        n = BASE_N[r.tf]
        a0, k = max(0, r.k - n + 1 - 25), r.k
        cs = [[t.isoformat(), o, h, l, c] for t, o, h, l, c in
              zip(x["open_time"][a0:k + 1], x["o"][a0:k + 1], x["h"][a0:k + 1], x["l"][a0:k + 1], x["c"][a0:k + 1])]
        start = x["open_time"][k - n + 1]
        svg = candles_svg(cs, pair=r.pair, width=760, height=300,
                          shade=[{"start": start.isoformat(), "end": x["open_time"][k].isoformat(), "color": "#7F96B8"}])
        svg = svg.replace('class="chart" ', '').replace('fill="#7F96B8" opacity="0.10"', 'fill="#7F96B8" opacity="0.28"')
        tfw = "daily" if r.tf == "D1" else "4-hour"
        charts.append({"id": r.id, "title": f"{NAMES[r.pair]}, {tfw}",
                       "period": f"{start:%d %b %Y} to {x['open_time'][k]:%d %b %Y}" if r.tf == "D1"
                       else f"{start:%d %b %H:%M} to {x['open_time'][k]:%d %b %Y %H:%M} GMT+0",
                       "n": n, "svg": svg, "chat_label": None, "batch": 2})
    picks.drop(columns=["k"]).to_csv(OUT / "rl46_windows2.csv", index=False)
    picks.to_csv(OUT / "rl46_windows2_k.csv", index=False)
    Path(out_dir, "charts.json").write_text(json.dumps(charts, allow_nan=False))
    print(len(picks), "batch-2 windows,", int(picks["ore_rule"].sum()), "that Ore's rule calls ranging ->", out_dir)


if __name__ == "__main__":
    if sys.argv[1] == "features":
        print(len(features()), "windows")
    elif sys.argv[1] == "sample2":
        sample2(sys.argv[2])
    else:
        sample(sys.argv[2])
