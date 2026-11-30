"""Spec v48: would cancelling a smart-money limit order once price reaches its target first (before the fill) help?
Reads existing trade files only (see docs/spec-v48-target-before-fill.md). Run: python -m backtest.tgt_first_v48"""
from __future__ import annotations

import numpy as np
import pandas as pd

from engine.candles import clean, load_m1_csv
import engine.config as K

FILES = {p: x["file"] for n in dir(K) if isinstance(getattr(K, n), dict)
         for p, x in getattr(K, n).items() if isinstance(x, dict) and "file" in x}

OUT = "backtest/out/"
MAIN, FRESH = ("GBPUSD", "XAUUSD"), ("EURUSD", "XAGUSD")
_px = {}


def prices(pair):
    if pair not in _px:
        m, _ = clean(load_m1_csv(FILES[pair]))
        _px[pair] = (m.index.as_unit("ns").asi8, m["high"].to_numpy(float), m["low"].to_numpy(float))
    return _px[pair]


def first_touch(pair, t0, t1, lvl, up):
    """Index time (ns) of the first candle in [t0, t1) whose high >= lvl (up) / low <= lvl, or None."""
    t, h, l = prices(pair)
    a, b = np.searchsorted(t, t0, "left"), np.searchsorted(t, t1, "left")
    seg = h[a:b] >= lvl if up else l[a:b] <= lvl
    k = np.flatnonzero(seg)
    return int(t[a + k[0]]) if len(k) else None


def flag(df):
    """df: pair, long (bool), e, tgt, t_dec, t_fill, R (filled trades only) -> adds tgt_first."""
    out = []
    for r in df.itertuples():
        out.append(first_touch(r.pair, r.t_dec, r.t_fill, r.tgt, r.long) is not None)
    return df.assign(tgt_first=out)


def backtest_sets():
    rows = []
    for pair in MAIN + FRESH:
        d = pd.read_csv(f"{OUT}ob38_ore_{pair}_v22.csv")
        d = d[d["R"].notna()]
        d = d[(d["model"] != "smc_ob") | d["d1h4"]]                   # live: order block needs D1 + H4
        d = d[(d["model"] == "smc_ob") | d["d1"]]                     # Toni / Lingard: D1 bias
        d = d[(d["model"] != "lingard") | d["session"]]
        d = d[(d["model"] != "toni") | ((d["tf"] == "H1") & (d["target"] == "liq"))]   # the live Toni variant
        rows.append(pd.DataFrame({"pair": pair, "strategy": d["model"], "long": d["side"] == "long", "e": d["e"],
                                  "tgt": d["tgt"], "t_dec": d["t_dec"], "t_fill": d["time"], "R": d["R"]}))
        p = pd.read_csv(f"{OUT}pb44_live_{pair}.csv")
        p = p[p["filled"] & p["R"].notna()].copy()
        lg = p["side"] == "long"
        risk = (p["e"] - p["stop"]).abs()
        tgt = np.where(lg, p["e"] + 3 * risk, p["e"] - 3 * risk)
        fills = [first_touch(pair, r.t_dec, r.t_dec + pd.Timedelta("3D").value, r.e, not l_)
                 for r, l_ in zip(p.itertuples(), lg)]
        rows.append(pd.DataFrame({"pair": pair, "strategy": "ore_poi", "long": lg, "e": p["e"], "tgt": tgt,
                                  "t_dec": p["t_dec"], "t_fill": fills, "R": p["R"]}).dropna(subset=["t_fill"]))
    b = pd.concat(rows, ignore_index=True)
    b["t_fill"] = b["t_fill"].astype("int64")
    b["set"] = np.where(b["pair"].isin(MAIN), "main", "fresh")
    return flag(b)


def replay_set():
    a = pd.read_csv(f"{OUT}rd45_replay_ore_blocks.csv")
    b = pd.read_csv(f"{OUT}rt41_replay_all.csv")
    b = b[b["strategy"].isin(["toni", "irl_erl", "ore_poi"])]
    d = pd.concat([a, b], ignore_index=True)
    d = d[(d["status"] == "filled") & d["R"].notna() & d["matches_rules"]]
    ns = lambda s: pd.to_datetime(s, utc=True).astype("datetime64[ns, UTC]").astype("int64")
    r = pd.DataFrame({"pair": d["pair"], "strategy": d["strategy"], "long": d["direction"] == "long",
                      "e": d["entry"], "tgt": d["target"], "t_dec": ns(d["first_seen"]), "t_fill": ns(d["fill_time"]),
                      "R": d["R"], "set": "replay"})
    return flag(r)


def report(t):
    rows = []
    for (st, s), g in t.groupby(["strategy", "set"]):
        k = g[~g["tgt_first"]]
        rows.append({"strategy": st, "set": s, "trades": len(g), "avg_R": g["R"].mean(), "removed": int(g["tgt_first"].sum()),
                     "removed_R": g.loc[g["tgt_first"], "R"].sum(), "after_avg_R": k["R"].mean() if len(k) else np.nan})
    r = pd.DataFrame(rows)
    verdict = {}
    for st, g in r.groupby("strategy"):
        hit = g[g["removed"] > 0]
        ok = (hit["after_avg_R"] >= hit["avg_R"] - 1e-12).all() and hit["removed_R"].sum() < 0
        verdict[st] = "ADOPT" if len(hit) and ok else "keep live rule"
    return r, verdict


if __name__ == "__main__":
    t = pd.concat([backtest_sets(), replay_set()], ignore_index=True)
    t.to_csv(f"{OUT}v48_trades.csv", index=False)
    r, v = report(t)
    pd.set_option("display.width", 200)
    print(r.round(3).to_string(index=False))
    print(v)
