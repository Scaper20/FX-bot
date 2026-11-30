"""Spec v45 (docs/spec-v45-ranging-defined.md): a definition of a ranging market (box range, structure range; D1 and
H4) and how each live strategy does inside one.

    python -m backtest.range_def_v45 PAIR      -> backtest/out/rd45_PAIR.csv (flags per D1/H4 candle) + rd45_h1_PAIR.csv
    python -m backtest.range_def_v45           -> parts 1-3 (backtest/out/rd45_*.csv)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.patterns import MAIN  # noqa: E402
from engine.smc_structure import dealing_range, external_structure  # noqa: E402

OUT = ROOT / "backtest" / "out"
PAIRS = ["GBPUSD", "XAUUSD", "EURUSD", "XAGUSD", "USDCHF", "GBPAUD", "AUDJPY", "EURCAD", "EURNZD"]
BASE_N = {"D1": 20, "H4": 30}
NS = {"D1": (15, 20, 30), "H4": (22, 30, 45)}
STRATS = {"crt": "CRT", "smc_ob": "Order block", "irl_erl": "IRL/ERL", "toni": "Toni", "lingard": "Lingard",
          "ore_poi": "Ore's model"}


def _alternations(h, l, top, bot) -> int:
    """Number of alternating visits to the top zone (high >= top) and bottom zone (low <= bot), repeats merged."""
    seq = []
    for hi, lo in zip(h, l):
        for lab in (("T" if hi >= top else None), ("B" if lo <= bot else None)):
            if lab and (not seq or seq[-1] != lab):
                seq.append(lab)
    return len(seq)


def box_range(h, l, c, n):
    """Ranging flag + box high/low at each candle: the last n candles' box, visited top/bottom 25% alternately >= 4
    times (two each side), close inside."""
    m = len(c)
    flag, bh, bl = np.zeros(m, bool), np.full(m, np.nan), np.full(m, np.nan)
    for k in range(n - 1, m):
        hh, ll = h[k - n + 1:k + 1], l[k - n + 1:k + 1]
        hi, lo = hh.max(), ll.min()
        w = hi - lo
        if w <= 0:
            continue
        bh[k], bl[k] = hi, lo
        flag[k] = _alternations(hh, ll, hi - 0.25 * w, lo + 0.25 * w) >= 4 and lo <= c[k] <= hi
    return flag, bh, bl


def structure_range(o, h, l, c, n):
    """Ranging flag + dealing-range high/low: no BOS/MSS in the last n candles and the top/bottom 25% of the current
    dealing range visited alternately >= 4 times within them."""
    m = len(c)
    ev_j = np.array(sorted(e["j"] for e in external_structure(o, h, l, c, "close")), dtype=int)
    rh, rl = dealing_range(o, h, l, c, "close")
    flag = np.zeros(m, bool)
    for k in range(n - 1, m):
        hi, lo = rh[k], rl[k]
        if not (np.isfinite(hi) and np.isfinite(lo)) or hi <= lo:
            continue
        a = np.searchsorted(ev_j, k - n + 1)
        if a < len(ev_j) and ev_j[a] <= k:
            continue                                      # a BOS/MSS inside the window: trending, not ranging
        w = hi - lo
        flag[k] = _alternations(h[k - n + 1:k + 1], l[k - n + 1:k + 1], hi - 0.25 * w, lo + 0.25 * w) >= 4
    return flag, rh, rl


def flags(pair: str) -> None:
    from backtest.replay_live import MKT
    from engine.candles import clean, load_m1_csv, resample
    m1, _ = clean(load_m1_csv(ROOT / MKT[pair]["file"]))
    parts = []
    for tf in ("D1", "H4"):
        F = resample(m1, tf, "utc0")
        o, h, l, c = (F[k].to_numpy(float) for k in ("open", "high", "low", "close"))
        d = pd.DataFrame({"known": pd.DatetimeIndex(F["close_time_utc"]).tz_convert("UTC"), "tf": tf,
                          "open_time": F.index, "o": o, "h": h, "l": l, "c": c})
        for n in NS[tf]:
            f, bh, bl = box_range(h, l, c, n)
            d[f"box_{n}"] = f
            if n == BASE_N[tf]:
                d["box_hi"], d["box_lo"] = bh, bl
            f, rh, rl = structure_range(o, h, l, c, n)
            d[f"str_{n}"] = f
            if n == BASE_N[tf]:
                d["str_hi"], d["str_lo"] = rh, rl
        parts.append(d)
    pd.concat(parts, ignore_index=True).to_csv(OUT / f"rd45_{pair}.csv", index=False)
    H1 = resample(m1, "H1", "utc0")
    pd.DataFrame({"known": pd.DatetimeIndex(H1["close_time_utc"]).tz_convert("UTC"),
                  "px": H1["close"].to_numpy(float)}).to_csv(OUT / f"rd45_h1_{pair}.csv", index=False)
    print(pair, "flags done", flush=True)


# ------------------------------------------------------------------ trades (live settings, engine v2.6)

def _side(x):
    return np.where(x.astype(str).str.lower().isin(["long", "1", "buy"]), 1, -1)


def trades() -> pd.DataFrame:
    from backtest import sr_blocks_v38 as V38
    out = []
    v22 = V38._load("ore", "v22")                         # Ore's block (order block, Toni, Lingard all live on it)
    for name, q in (("Order block", (v22["model"] == "smc_ob") & (v22["tf"] == "H1") & (v22["target"] == "3R") & v22["d1h4"]),
                    ("Toni", (v22["model"] == "toni") & (v22["tf"] == "H1") & (v22["target"] == "liq") & v22["d1"]),
                    ("Lingard", (v22["model"] == "lingard") & (v22["tf"] == "H4") & (v22["target"] == "5R") & v22["d1"]
                     & v22["session"])):
        x = v22[q]
        out.append(pd.DataFrame({"strategy": name, "pair": x["pair"], "R": x["R"], "dir": _side(x["side"]),
                                 "when": pd.to_datetime(x["t_dec"], unit="ns", utc=True)}))
    v23 = V38._load("ore", "v23")
    x = v23[(v23["entry"] == "OB") & v23["ie_h4_d1trend"]]
    out.append(pd.DataFrame({"strategy": "IRL/ERL", "pair": x["pair"], "R": x["R"], "dir": _side(x["side"]),
                             "when": pd.to_datetime(x["t_dec"], unit="ns", utc=True)}))
    v26 = V38._load("ore", "v26")
    x = v26[v26["filled"].astype(bool)]
    out.append(pd.DataFrame({"strategy": "Ore's model", "pair": x["pair"], "R": x["R"], "dir": _side(x["side"]),
                             "when": pd.to_datetime(x["t_dec"], unit="ns", utc=True)}))
    crt = pd.concat([pd.read_csv(OUT / f"rt41_{p}_crt.csv", low_memory=False)
                     for p in ("GBPUSD", "XAUUSD", "EURUSD", "XAGUSD")], ignore_index=True)
    out.append(pd.DataFrame({"strategy": "CRT", "pair": crt["pair"], "R": crt["R"], "dir": _side(crt["direction"]),
                             "when": pd.to_datetime(crt["decision_time"], utc=True)}))
    a = pd.concat(out, ignore_index=True)
    a["set"] = np.where(a["pair"].isin(list(MAIN)), "1 main", "2 fresh")
    b = pd.read_csv(OUT / "rt41_replay_all.csv")
    b = b[~b["strategy"].isin(["smc_ob", "lingard"])]
    ore = OUT / "rd45_replay_ore_blocks.csv"                # spec v43 Ore's-block replays (order block, Lingard)
    b = pd.concat([b, pd.read_csv(ore)], ignore_index=True)
    b = b[(b["status"] == "filled") & b["R"].notna()]
    b = pd.DataFrame({"strategy": b["strategy"].map(STRATS), "pair": b["pair"], "R": b["R"], "dir": _side(b["direction"]),
                      "when": pd.to_datetime(b["first_seen"], utc=True), "set": "3 live replay"})
    t = pd.concat([a, b], ignore_index=True)
    t["when"] = pd.to_datetime(t["when"], utc=True).astype("datetime64[ns, UTC]")
    return t


def tagged() -> pd.DataFrame:
    t = trades()
    out = []
    for pair, g in t.groupby("pair"):
        f = pd.read_csv(OUT / f"rd45_{pair}.csv")
        f["known"] = pd.to_datetime(f["known"], utc=True).astype("datetime64[ns, UTC]")
        g = g.sort_values("when")
        for tf in ("D1", "H4"):
            x = f[f["tf"] == tf].drop(columns=["tf", "open_time", "o", "h", "l", "c"]).sort_values("known")
            x = x.rename(columns={col: f"{tf}_{col}" for col in x.columns if col != "known"})
            g = pd.merge_asof(g, x, left_on="when", right_on="known", direction="backward").drop(columns="known")
        px = pd.read_csv(OUT / f"rd45_h1_{pair}.csv")
        px["known"] = pd.to_datetime(px["known"], utc=True).astype("datetime64[ns, UTC]")
        g = pd.merge_asof(g, px.sort_values("known"), left_on="when", right_on="known", direction="backward").drop(columns="known")
        out.append(g)
    return pd.concat(out, ignore_index=True)


# ------------------------------------------------------------------ analysis

def describe() -> pd.DataFrame:
    rows = []
    for pair in PAIRS:
        f = pd.read_csv(OUT / f"rd45_{pair}.csv")
        for tf in ("D1", "H4"):
            x = f[f["tf"] == tf]
            for kind in ("box", "str"):
                s = x[f"{kind}_{BASE_N[tf]}"].astype(bool).to_numpy()
                e = np.flatnonzero(np.diff(np.r_[0, s.astype(int), 0]))   # starts and ends of ranging runs
                runs = e[1::2] - e[0::2]
                rows.append({"pair": pair, "tf": tf, "definition": "box" if kind == "box" else "structure",
                             "ranging_share": round(float(s.mean()), 3), "ranges": len(runs),
                             "median_length": float(np.median(runs)) if len(runs) else 0})
    return pd.DataFrame(rows)


def _helps(g, keep_mask) -> bool:
    keep, drop = g[keep_mask], g[~keep_mask]
    return bool(len(keep) >= 0.5 * len(g) and len(drop) > 0 and keep["R"].mean() > g["R"].mean()
                and drop["R"].mean() < keep["R"].mean())


KIND_NAMES = {"box": "box range", "str": "structure range", "fit": "fitted range (v46)", "ore": "Ore's rule (v46)"}


def part2(t: pd.DataFrame, draws: int = 2000, seed: int = 45, kinds=("box", "str")) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for st, gs in t.groupby("strategy"):
        modes = [("skip ranging", False)] + ([("only ranging", True)] if st in ("IRL/ERL", "CRT") else [])
        for tf in ("D1", "H4"):
            for kind in kinds:
                for mode, keep_ranging in modes:
                    r = {"strategy": st, "filter": f"{tf} {KIND_NAMES[kind]}", "mode": mode}
                    ok = gs["set"].nunique() == 3
                    for n in NS[tf]:
                        good = True
                        for s, g in gs.groupby("set"):
                            rg = g[f"{tf}_{kind}_{n}"].fillna(False).astype(bool)
                            keep = rg if keep_ranging else ~rg
                            if n == BASE_N[tf]:
                                r[f"{s} all"] = round(g["R"].mean(), 3)
                                r[f"{s} kept"] = round(g.loc[keep, "R"].mean(), 3) if keep.any() else None
                                r[f"{s} removed"] = round(g.loc[~keep, "R"].mean(), 3) if (~keep).any() else None
                                r[f"{s} n"] = f"{int(keep.sum())}/{len(g)}"
                            good &= _helps(g, keep.to_numpy())
                        r[f"passes N={n}"] = good
                        ok &= good
                    hits = np.ones(draws, bool)
                    for s, g in gs.groupby("set"):
                        rg = g[f"{tf}_{kind}_{BASE_N[tf]}"].fillna(False).astype(bool).to_numpy()
                        keep = rg if keep_ranging else ~rg
                        k = int(keep.sum())
                        if k == 0:
                            hits[:] = False
                            continue
                        target = g["R"].to_numpy()[keep].mean()
                        rr = g["R"].to_numpy()
                        hits &= np.array([rng.choice(rr, k, replace=False).mean() for _ in range(draws)]) >= target
                    r["luck p"] = round(float(hits.mean()), 4)
                    r["verdict"] = "HELPS" if ok and r["luck p"] < 0.05 else "no"
                    rows.append(r)
    return pd.DataFrame(rows)


def part3(t: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for tf in ("D1", "H4"):
        for kind in ("box", "str"):
            hi, lo = t[f"{tf}_{kind}_hi"], t[f"{tf}_{kind}_lo"]
            rg = t[f"{tf}_{kind}_{BASE_N[tf]}"].fillna(False).astype(bool) & hi.notna()
            x = t[rg].copy()
            pos = (x["px"] - lo[rg]) / (hi[rg] - lo[rg])
            x["where"] = np.select([pos < 0.25, pos > 0.75], ["bottom 25%", "top 25%"], "middle 50%")
            x["towards"] = np.where(((x["dir"] == 1) & (pos < 0.5)) | ((x["dir"] == -1) & (pos >= 0.5)),
                                    "towards the middle", "towards the edge")
            for keys in (["where"], ["towards"]):
                for (st, *k), g in x.groupby(["strategy"] + keys):
                    rows.append({"filter": f"{tf} {'box' if kind == 'box' else 'structure'}", "strategy": st,
                                 "group": " ".join(k), "trades": len(g), "avg_R": round(g["R"].mean(), 3)})
    return pd.DataFrame(rows)


def main() -> int:
    d = describe()
    d.to_csv(OUT / "rd45_describe.csv", index=False)
    print(d.pivot_table(index=["tf", "definition"], columns="pair", values="ranging_share").round(2).to_string(), "\n")
    print(d.groupby(["tf", "definition"])["median_length"].median().to_string(), "\n")
    t = tagged()
    t.to_csv(OUT / "rd45_trades.csv", index=False)
    p2 = part2(t)
    p2.to_csv(OUT / "rd45_part2.csv", index=False)
    with pd.option_context("display.width", 260, "display.max_columns", 40, "display.max_rows", 200):
        print(p2.to_string(index=False), "\n")
        p3 = part3(t)
        p3.to_csv(OUT / "rd45_part3.csv", index=False)
        print(p3.pivot_table(index=["strategy", "group"], columns="filter", values="avg_R").round(2).to_string())
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        flags(sys.argv[1])
    else:
        raise SystemExit(main())
