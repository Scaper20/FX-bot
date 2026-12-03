"""Spec v80: what does a daily candle's story tell about the next day?

    python -m backtest.candles_v80 PAIR        # build backtest/out/v80_PAIR.csv (D1) and v80h4_PAIR.csv (H4)
    python -m backtest.candles_v80 all         # every market, 4 processes
    python -m backtest.candles_v80             # report -> backtest/reports/candle_stories_v80.md
    python -m backtest.candles_v80 audit       # independent re-check of 200 random days

Pre-registered rules: docs/spec-v80-candle-stories.md. Classifier: engine/candle_story.py.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from engine.candle_story import STORIES, atr_before, classify  # noqa: E402

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "candle_stories_v80.md"
SETS = {"main": ("GBPUSD", "XAUUSD"), "fresh": ("EURUSD", "XAGUSD"),
        "other": ("USDCHF", "GBPAUD", "AUDJPY", "EURNZD", "EURCAD"),
        "new": ("USDJPY", "AUDUSD", "GBPJPY", "EURJPY", "USDCAD", "NZDUSD", "EURGBP", "GBPCHF", "GBPNZD", "AUDCHF",
                "NZDCHF", "GBPCAD", "CADJPY", "CADCHF", "AUDCAD")}
ALL = [p for ps in SETS.values() for p in ps]
SET_OF = {p: s for s, ps in SETS.items() for p in ps}
HALF = pd.Timestamp("2024-05-01", tz="UTC")
T_PASS = 3.0
N_MIN = 150


# ------------------------------------------------------------------ candles
def load_raw(pair: str) -> tuple[pd.DataFrame, float]:
    from backtest.daytrade_v70 import market_file
    from engine.candles import clean, load_m1_csv
    mk = market_file(pair)
    raw, _ = clean(load_m1_csv(ROOT / mk["file"]))
    return raw[["open", "high", "low", "close"]], float(mk["spread"])


def daily(raw: pd.DataFrame) -> pd.DataFrame:
    """GMT+0 days; the Sunday evening candle joins Monday; Saturdays dropped. Adds the time of the
    day's high and low (first bar that made it) and a completeness flag."""
    day = raw.index.floor("D")
    wd = day.weekday
    day = day + pd.to_timedelta(np.where(wd == 6, 1, 0), unit="D")
    keep = day.weekday != 5
    r = raw[keep].copy()
    r["day"] = day[keep]
    g = r.groupby("day", sort=True)
    D = pd.DataFrame({"open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(),
                      "close": g["close"].last(), "n": g["open"].size()})
    D["t_high"] = g["high"].idxmax()     # index = bar time, first bar that made the high
    D["t_low"] = g["low"].idxmin()
    mid = D["n"][D.index.weekday.isin([1, 2, 3])].median()
    D["complete"] = D["n"] >= 0.7 * mid
    return D


def h4(raw: pd.DataFrame) -> pd.DataFrame:
    key = raw.index.floor("4h")
    g = raw.groupby(key, sort=True)
    F = pd.DataFrame({"open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(),
                      "close": g["close"].last(), "n": g["open"].size()})
    F = F[F.index.weekday != 5]
    F["complete"] = F["n"] >= 0.7 * F["n"].median()
    return F


def outcomes(F: pd.DataFrame, spread: float, gap_max: pd.Timedelta) -> pd.DataFrame:
    """Classifier flags + next-candle outcomes for one market's candles F."""
    atr = atr_before(F)
    fl = classify(F, atr)
    bad = ~F["complete"].to_numpy()
    # a story needs its own candle and the two before it complete
    badctx = bad | np.roll(bad, 1) | np.roll(bad, 2)
    badctx[:2] = True
    fl.loc[badctx, list(STORIES)] = False
    fl["valid"] &= ~badctx
    c, h, l = F["close"].to_numpy(float), F["high"].to_numpy(float), F["low"].to_numpy(float)
    a = atr.to_numpy(float)
    nxt_ok = np.zeros(len(F), bool)
    t = F.index.to_numpy()
    nxt_ok[:-1] = (~bad[1:]) & ((t[1:] - t[:-1]) <= gap_max.to_timedelta64())
    n3_ok = np.zeros(len(F), bool)
    n3_ok[:-3] = nxt_ok[:-3] & nxt_ok[1:-2] & nxt_ok[2:-1]

    def fwd(x, k):
        y = np.full(len(x), np.nan)
        y[:-k] = x[k:]
        return y

    o = pd.DataFrame(index=F.index)
    o["ret1"] = np.where(nxt_ok, (fwd(c, 1) - c) / a, np.nan)
    o["ret3"] = np.where(n3_ok, (fwd(c, 3) - c) / a, np.nan)
    o["rng1"] = np.where(nxt_ok, (fwd(h, 1) - fwd(l, 1)) / a, np.nan)
    o["take_hi"] = np.where(nxt_ok, (fwd(h, 1) > h).astype(float), np.nan)
    o["take_lo"] = np.where(nxt_ok, (fwd(l, 1) < l).astype(float), np.nan)
    o["d_hi"] = (h - c) / a
    o["d_lo"] = (c - l) / a
    o["sp_atr"] = spread / a
    if "t_high" in F.columns:
        lf = (F["t_low"] < F["t_high"]).astype(float).to_numpy()
        o["low_first1"] = np.where(nxt_ok, fwd(lf, 1), np.nan)
    return pd.concat([fl, o], axis=1)


def build(pair: str) -> None:
    raw, sp = load_raw(pair)
    D = daily(raw)
    out = outcomes(D, sp, pd.Timedelta("4D"))
    out.insert(0, "pair", pair)
    out.to_csv(OUT / f"v80_{pair}.csv")
    H = h4(raw)
    oh = outcomes(H, sp, pd.Timedelta("4h"))
    oh.insert(0, "pair", pair)
    oh = oh.drop(columns=[c for c in ("low_first1",) if c in oh.columns])
    oh.to_csv(OUT / f"v80h4_{pair}.csv")
    print(pair, "D1", int(out["valid"].sum()), "H4", int(oh["valid"].sum()), flush=True)


# ------------------------------------------------------------------ statistics
def load(prefix: str = "v80") -> pd.DataFrame:
    fr = []
    for p in ALL:
        f = OUT / f"{prefix}_{p}.csv"
        if f.exists():
            d = pd.read_csv(f, index_col=0, parse_dates=True)
            fr.append(d)
    df = pd.concat(fr)
    df.index = pd.DatetimeIndex(df.index, tz="UTC") if df.index.tz is None else df.index
    df["set"] = df["pair"].map(SET_OF)
    df["half"] = np.where(df.index < HALF, 1, 2)
    df = df[df["valid"].astype(bool)]
    # drift: each market's mean next-candle move
    df["drift1"] = df.groupby("pair")["ret1"].transform("mean")
    df["drift3"] = df.groupby("pair")["ret3"].transform("mean")
    df["rmean"] = df.groupby("pair")["rng1"].transform("mean")
    return df


def take_curve(df: pd.DataFrame, bins: int = 20):
    """Expected chance that the next candle takes an extreme at distance d (ATR) from the close, from all candles."""
    d = np.concatenate([df["d_hi"].to_numpy(), df["d_lo"].to_numpy()])
    y = np.concatenate([df["take_hi"].to_numpy(), df["take_lo"].to_numpy()])
    m = np.isfinite(d) & np.isfinite(y)
    d, y = d[m], y[m]
    edges = np.unique(np.quantile(d, np.linspace(0, 1, bins + 1)))
    idx = np.clip(np.searchsorted(edges, d, side="right") - 1, 0, len(edges) - 2)
    rate = np.bincount(idx, weights=y, minlength=len(edges) - 1) / np.maximum(np.bincount(idx, minlength=len(edges) - 1), 1)

    def expect(x):
        x = np.asarray(x, float)
        j = np.clip(np.searchsorted(edges, x, side="right") - 1, 0, len(edges) - 2)
        return np.where(np.isfinite(x), rate[j], np.nan)
    return expect


def clustered(vals: pd.Series) -> tuple[int, float, float]:
    """n, mean, t with values averaged per date first (dates across markets move together)."""
    v = vals.dropna()
    if len(v) < 2:
        return len(v), float(v.mean()) if len(v) else np.nan, np.nan
    per = v.groupby(v.index.normalize() if v.index.dtype.kind == "M" else v.index).mean()
    if len(per) < 2 or per.std(ddof=1) == 0:
        return len(v), float(v.mean()), np.nan
    return len(v), float(v.mean()), float(per.mean() / (per.std(ddof=1) / np.sqrt(len(per))))


def story_frame(df: pd.DataFrame, expect) -> dict[str, pd.DataFrame]:
    """Per story: the outcome values (already signed by the claimed direction)."""
    res = {}
    for s, d in STORIES.items():
        sub = df[df[s].astype(bool)]
        if not len(sub):
            continue
        o = pd.DataFrame(index=sub.index)
        o["set"], o["half"], o["pair"] = sub["set"], sub["half"], sub["pair"]
        if d != 0:
            o["O1"] = d * (sub["ret1"] - sub["drift1"])
            o["O1net"] = o["O1"] - sub["sp_atr"]
            o["O3"] = d * (sub["ret3"] - sub["drift3"])
            dist = sub["d_hi"] if d > 0 else sub["d_lo"]
            took = sub["take_hi"] if d > 0 else sub["take_lo"]
            o["O2"] = took - expect(dist)
            o["took"] = took
        o["O4"] = sub["rng1"] - sub["rmean"]
        if "low_first1" in sub:
            o["lowfirst"] = sub["low_first1"]
        res[s] = o
    return res


def verdict(o: pd.DataFrame, col: str, sign_needed: int | None) -> dict:
    n, m, t = clustered(o[col])
    sets = {k: clustered(o.loc[o["set"] == k, col])[1] for k in SETS}
    halves = {h: clustered(o.loc[o["half"] == h, col])[1] for h in (1, 2)}
    sg = np.sign(m) if sign_needed is None else sign_needed
    consistent = all(np.isfinite(v) and np.sign(v) == sg for v in list(sets.values()) + list(halves.values()))
    passed = bool(n >= N_MIN and np.isfinite(t) and sg * t >= T_PASS and consistent)
    reverse = bool(sign_needed is not None and n >= N_MIN and np.isfinite(t) and t <= -T_PASS and
                   all(np.isfinite(v) and v < 0 for v in list(sets.values()) + list(halves.values())))
    return {"n": n, "mean": m, "t": t, **{f"s_{k}": v for k, v in sets.items()},
            "h1": halves[1], "h2": halves[2], "pass": passed, "reverse": reverse}


def table(df: pd.DataFrame) -> pd.DataFrame:
    expect = take_curve(df)
    fr = story_frame(df, expect)
    rows = []
    for s, o in fr.items():
        d = STORIES[s]
        base = {"story": s, "dir": d}
        if d != 0:
            for col in ("O1", "O2"):
                v = verdict(o, col, +1)
                rows.append({**base, "outcome": col, **v})
            n, m, t = clustered(o["O1net"])
            rows.append({**base, "outcome": "O1net", "n": n, "mean": m, "t": t})
            n, m, t = clustered(o["O3"])
            rows.append({**base, "outcome": "O3", "n": n, "mean": m, "t": t})
            rows.append({**base, "outcome": "took", "n": int(o["took"].notna().sum()), "mean": float(o["took"].mean())})
        v = verdict(o, "O4", None)
        rows.append({**base, "outcome": "O4", **v})
        if "lowfirst" in o:
            rows.append({**base, "outcome": "lowfirst", "n": int(o["lowfirst"].notna().sum()),
                         "mean": float(o["lowfirst"].mean())})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ audit
def audit(n: int = 200, seed: int = 80) -> int:
    """Re-derive flags and outcomes for random days with plain loops (no shared code)."""
    rng = np.random.default_rng(seed)
    bad = 0
    for pair in rng.choice(ALL, 8, replace=False):
        raw, sp = load_raw(pair)
        D = daily(raw)
        F = pd.read_csv(OUT / f"v80_{pair}.csv", index_col=0, parse_dates=True)
        rows = np.flatnonzero(F["valid"].to_numpy())
        for k in rng.choice(rows[rows < len(D) - 4], n // 8, replace=False):
            O, H, L, C = (D[x].to_numpy(float) for x in ("open", "high", "low", "close"))
            tr = [max(H[j] - L[j], abs(H[j] - C[j - 1]), abs(L[j] - C[j - 1])) for j in range(k - 20, k)]
            a = sum(tr) / 20
            R = H[k] - L[k]
            b = abs(C[k] - O[k]) / R
            exp = {
                "inside_day": H[k] <= H[k - 1] and L[k] >= L[k - 1],
                "crt_bear": H[k] > H[k - 1] and L[k] >= L[k - 1] and C[k] < H[k - 1],
                "breakout_up": C[k] > H[k - 1],
                "big": R >= 1.5 * a, "small": R <= 0.6 * a,
                "nr7": R <= min(H[j] - L[j] for j in range(k - 6, k)),
                "marubozu_bull": b >= 0.85 and C[k] > O[k],
                "engulf_bull": C[k] > O[k] and C[k - 1] < O[k - 1] and abs(C[k - 1] - O[k - 1]) / (H[k - 1] - L[k - 1]) >= 0.1
                and min(O[k], C[k]) <= min(O[k - 1], C[k - 1]) and max(O[k], C[k]) >= max(O[k - 1], C[k - 1])
                and (min(O[k], C[k]) < min(O[k - 1], C[k - 1]) or max(O[k], C[k]) > max(O[k - 1], C[k - 1])),
            }
            for s, e in exp.items():
                if bool(F[s].iloc[k]) != bool(e):
                    bad += 1
                    print("flag", pair, D.index[k].date(), s, F[s].iloc[k], e)
            if np.isfinite(F["ret1"].iloc[k]):
                if abs(F["ret1"].iloc[k] - (C[k + 1] - C[k]) / a) > 1e-9 or bool(F["take_hi"].iloc[k]) != bool(H[k + 1] > H[k]):
                    bad += 1
                    print("outcome", pair, D.index[k].date())
            # the day's high/low come from the raw bars of that GMT+0 day (Sunday joined to Monday)
            day = D.index[k]
            lo = day - pd.Timedelta("1D") if day.weekday() == 0 else day
            seg = raw[(raw.index >= lo) & (raw.index < day + pd.Timedelta("1D"))]
            if day.weekday() == 0:
                seg = seg[(seg.index >= day) | (seg.index.weekday == 6)]
            if abs(seg["high"].max() - H[k]) > 1e-12 or abs(seg["low"].min() - L[k]) > 1e-12:
                bad += 1
                print("ohlc", pair, day.date())
    print("audit problems:", bad)
    return bad


# ------------------------------------------------------------------ report
def fmt(x, nd=3):
    return "" if x is None or (isinstance(x, float) and not np.isfinite(x)) else f"{x:+.{nd}f}"


def report() -> None:
    from engine.candle_story import NAMES
    df = load("v80")
    T = table(df)
    T.to_csv(OUT / "v80_table.csv", index=False)
    dh = load("v80h4")
    TH = table(dh)
    TH.to_csv(OUT / "v80h4_table.csv", index=False)
    base_take = np.nanmean(np.concatenate([df["take_hi"], df["take_lo"]]))
    lines = ["# Spec v80: daily candle stories vs the next day", "",
             f"Pre-registered: `docs/spec-v80-candle-stories.md`. {len(df):,} valid daily candles, "
             f"{df['pair'].nunique()} markets, {df.index.min().date()} to {df.index.max().date()} (GMT+0 days, Sunday joined to Monday).",
             f"All days: next day takes today's high or low {base_take:.1%} of the time (each side); "
             f"next day's low comes before its high {np.nanmean(df['low_first1']):.1%}.", ""]

    def section(T, title):
        out = [f"## {title}", "",
               "O1 = next close-to-close move in the claimed direction, ATR units, drift removed. O2 = next day takes the claimed-side extreme, minus the rate expected for that distance. t clustered by date; pass = t >= 3, same sign in all 4 market sets and both halves, n >= 150.", "",
               "| Story | Claim | n | O1 mean | O1 t | O1 after spread | O2 excess | O2 t | Takes it | 3-day | Verdict |",
               "|---|---|---|---|---|---|---|---|---|---|---|"]
        for s, d in STORIES.items():
            if d == 0:
                continue
            g = T[T["story"] == s].set_index("outcome")
            if "O1" not in g.index:
                continue
            o1, o2 = g.loc["O1"], g.loc["O2"]
            v = []
            if o1["pass"]: v.append("O1 PASS")
            if o2["pass"]: v.append("O2 PASS")
            if o1["reverse"]: v.append("O1 works in reverse")
            if o2["reverse"]: v.append("O2 works in reverse")
            out.append(f"| {NAMES[s]} | {'up' if d > 0 else 'down'} | {int(o1['n'])} | {fmt(o1['mean'])} | {o1['t']:+.1f} | "
                       f"{fmt(g.loc['O1net','mean'])} | {o2['mean']*100:+.1f} pts | {o2['t']:+.1f} | {g.loc['took','mean']:.0%} | "
                       f"{fmt(g.loc['O3','mean'])} | {', '.join(v) or 'no'} |")
        out += ["", "Neutral / volatility stories: O4 = next range minus the market's average range (ATR units).", "",
                "| Story | n | O4 mean | t | main | fresh | other | new | half 1 | half 2 | Verdict |",
                "|---|---|---|---|---|---|---|---|---|---|---|"]
        for s, d in STORIES.items():
            g = T[(T["story"] == s) & (T["outcome"] == "O4")]
            if not len(g):
                continue
            r = g.iloc[0]
            out.append(f"| {NAMES[s]}{' (dir ' + ('up' if d > 0 else 'down') + ')' if d else ''} | {int(r['n'])} | {fmt(r['mean'])} | {r['t']:+.1f} | "
                       f"{fmt(r['s_main'],2)} | {fmt(r['s_fresh'],2)} | {fmt(r['s_other'],2)} | {fmt(r['s_new'],2)} | {fmt(r['h1'],2)} | {fmt(r['h2'],2)} | "
                       f"{'PASS' if r['pass'] else 'no'} |")
        return out

    lines += section(T, "Part A: daily candles (D1)")
    lf = T[T["outcome"] == "lowfirst"].set_index("story")["mean"]
    lines += ["", "### Which extreme does the next day make first? (report only)", "",
              "| Story | n | next day's low came first |", "|---|---|---|"]
    for s in STORIES:
        if s in lf.index:
            n = int(T[(T["story"] == s) & (T["outcome"] == "lowfirst")]["n"].iloc[0])
            lines.append(f"| {NAMES[s]} | {n} | {lf[s]:.1%} |")
    passed = sorted(set(T[(T["outcome"].isin(["O1", "O2"])) & (T["pass"] == True)]["story"]))  # noqa: E712
    lines += ["", "## Part B: story of the latest finished D1 candle vs live-strategy trades", "",
              f"Stories that passed O1 or O2 in Part A: {', '.join(passed) or 'none'}. Rule: skip trades against the story only if "
              "kept trades beat all trades in both halves and the skipped trades lose in total.", ""]
    lines += part_b(passed) if passed else ["Nothing to test."]
    o1 = T[T["outcome"] == "O1"]
    top = list(o1.reindex(o1["t"].abs().sort_values(ascending=False).index)["story"].head(5))
    lines += ["", "Post-hoc (not pre-registered, report only): the five stories with the largest |t| on O1.", ""] + part_b(top)
    for pre, title in (("v80", "D1"), ("v80h4", "H4")):
        P = posthoc(pre)
        lines += ["", f"## Post-hoc check ({title}): claimed side minus opposite side", "",
                  "A bigger next candle takes both extremes more often, which can make O2 look good. Here the claimed-side excess "
                  "minus the opposite-side excess (points) removes that. Same consistency rule; report only.", "",
                  "| Story | n | claimed side | opposite side | net | t | consistent and t >= 3 |" + (" claimed side made first | t |" if "first" in P else ""),
                  "|---|---|---|---|---|---|---|" + ("---|---|" if "first" in P else "")]
        for _, r in P.iterrows():
            extra = f" {r['first']:.1%} | {r['first_t']:+.1f} |" if "first" in P else ""
            lines.append(f"| {NAMES[r['story']]} | {int(r['n'])} | {r['claim']*100:+.1f} | {r['opp']*100:+.1f} | {r['mean']*100:+.1f} | "
                         f"{r['t']:+.1f} | {'yes' if r['pass'] else 'no'} |{extra}")
    lines += [""] + section(TH, "Part C: 4-hour candles (H4, report only)")
    REPORT.write_text("\n".join(lines) + "\n")
    print("\n".join(lines[:8]))
    print("D1 passes:", T[T.get("pass", False) == True][["story", "outcome", "n", "mean", "t"]].to_string())  # noqa: E712
    print("D1 reverse:", T[T.get("reverse", False) == True][["story", "outcome", "n", "mean", "t"]].to_string())  # noqa: E712
    print("H4 passes:", TH[TH.get("pass", False) == True][["story", "outcome", "n", "mean", "t"]].to_string())  # noqa: E712



# ------------------------------------------------------------------ post-hoc checks (labelled as such in the report)
def posthoc(prefix: str = "v80") -> pd.DataFrame:
    """For each directional story: claimed-side take excess minus opposite-side take excess (removes the
    'next candle is just bigger' effect), with the same consistency columns as the pass rule."""
    df = load(prefix)
    expect = take_curve(df)
    rows = []
    for s, d in STORIES.items():
        if d == 0:
            continue
        sub = df[df[s].astype(bool)]
        cl_d, cl_t = (sub["d_hi"], sub["take_hi"]) if d > 0 else (sub["d_lo"], sub["take_lo"])
        op_d, op_t = (sub["d_lo"], sub["take_lo"]) if d > 0 else (sub["d_hi"], sub["take_hi"])
        o = pd.DataFrame(index=sub.index)
        o["set"], o["half"] = sub["set"], sub["half"]
        o["claim"] = cl_t - expect(cl_d)
        o["opp"] = op_t - expect(op_d)
        o["net"] = o["claim"] - o["opp"]
        if "low_first1" in sub:
            o["first"] = (1 - sub["low_first1"]) if d > 0 else sub["low_first1"]   # claimed side made first
        v = verdict(o, "net", +1)
        r = {"story": s, "claim": float(o["claim"].mean()), "opp": float(o["opp"].mean()), **v}
        if "first" in o:
            fv = verdict(o.assign(first=o["first"] - 0.5), "first", None)
            r.update({"first": float(o["first"].mean()), "first_t": fv["t"], "first_pass": fv["pass"]})
        rows.append(r)
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ part B: story of the last finished D1 candle vs live-strategy trades
def part_b(stories: list[str]) -> list[str]:
    from backtest.perf_v61 import ACTIVE, load_replay, trades as v61_trades
    t = v61_trades(load_replay(), paused_as_info=False)
    t = t[t["strategy"].isin(ACTIVE)].copy()
    t["seen"] = pd.to_datetime(t["first_seen"], utc=True, format="mixed")
    t["dir"] = np.where(t["direction"] == "long", 1, -1)
    parts = []
    for pair, g in t.groupby("pair"):
        F = pd.read_csv(OUT / f"v80_{pair}.csv", index_col=0, parse_dates=True)
        F.index = pd.DatetimeIndex(F.index, tz="UTC") if F.index.tz is None else F.index
        done = (F.index + pd.Timedelta("1D")).as_unit("ns").asi8          # a GMT+0 day is finished at the next 00:00
        i = np.searchsorted(done, g["seen"].astype("datetime64[ns, UTC]").astype("int64").to_numpy(), side="right") - 1
        g = g.copy()
        for s in stories:
            v = F[s].astype(bool).to_numpy() & F["valid"].astype(bool).to_numpy()
            g[s] = np.where(i >= 0, v[np.clip(i, 0, None)], False)
        parts.append(g)
    d = pd.concat(parts)
    d["half"] = np.where(d["seen"] < HALF, 1, 2)
    L = ["| Story (latest finished day) | Trades with it | agree n / avg R | against n / avg R | all trades avg R h1 / h2 | kept avg R h1 / h2 | skipped total R | Passes |",
         "|---|---|---|---|---|---|---|---|"]
    for s in stories:
        on = d[d[s]]
        sd = STORIES[s]
        agree, against = on[on["dir"] == sd], on[on["dir"] == -sd]
        kept = d.drop(against.index)
        allh = [d.loc[d["half"] == h, "R"].mean() for h in (1, 2)]
        kh = [kept.loc[kept["half"] == h, "R"].mean() for h in (1, 2)]
        ok = bool(sd != 0 and len(against) and all(k > a for k, a in zip(kh, allh)) and against["R"].sum() < 0)
        L.append(f"| {s} | {len(on)} | {len(agree)} / {agree['R'].mean():+.2f} | {len(against)} / {against['R'].mean():+.2f} | "
                 f"{allh[0]:+.3f} / {allh[1]:+.3f} | {kh[0]:+.3f} / {kh[1]:+.3f} | {against['R'].sum():+.1f} | {'yes' if ok else 'no'} |")
    L.append("")
    L.append(f"{len(d)} active-strategy fills (v61 replay, engine v2.13 rules, 8 live pairs, Jun 2022 - Nov 2026), all strategies avg R {d['R'].mean():+.3f}.")
    return L

if __name__ == "__main__":
    a = sys.argv[1] if len(sys.argv) > 1 else ""
    if a == "all":
        from multiprocessing import Pool
        with Pool(4) as pool:
            pool.map(build, ALL)
    elif a == "audit":
        audit()
    elif a:
        build(a)
    else:
        report()
