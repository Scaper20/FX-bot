"""Spec v77 (docs/spec-v77-win-rate.md): raising the win rate.

    python -m backtest.winrate_v77 score   -> backtest/out/v77_trades.csv (every active v61 fill x every exit scheme)
    python -m backtest.winrate_v77 prop    -> backtest/out/v77_prop.csv
    python -m backtest.winrate_v77         -> backtest/reports/winrate_v77.md
"""
from __future__ import annotations

import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "winrate_v77.md"
ACTIVE = ("crt", "irl_erl", "lingard", "ore_poi")
NAMES = {"crt": "CRT", "irl_erl": "IRL/ERL", "lingard": "Lingard", "ore_poi": "Ore's model"}
# scheme -> (kind, target, partial point); target None = the trade's own target
SCHEMES = {"current": ("simple", None, None), "1R": ("simple", 1.0, None), "1.5R": ("simple", 1.5, None),
           "2R": ("simple", 2.0, None), "breakeven at 1R": ("be", None, 1.0),
           "half at 1R + BE": ("partial", None, 1.0), "half at 2R + BE": ("partial", None, 2.0)}
HALF = 2024


# -------------------------------------------------------------------- exit simulator
def _first(mask: np.ndarray, start: int = 0) -> int:
    """First index >= start where mask is True, else len(mask)."""
    if start >= len(mask):
        return len(mask)
    i = int(np.argmax(mask[start:]))
    return start + i if mask[start + i] else len(mask)


def exit_r(fav: np.ndarray, adv: np.ndarray, close: np.ndarray, kind: str, T: float, P: float | None):
    """Gross R and exit bar for one trade. fav / adv = best / worst point of each bar in R from the entry (stop = -1),
    close = each bar's close in R. Stop is checked first inside a bar. Returns (R, exit_index, best R reached)."""
    n = len(fav)
    if n == 0:
        return np.nan, -1, 0.0
    end = n - 1

    def run(stop_r, start, target):
        ks, kt = _first(adv <= stop_r, start), _first(fav >= target, start)
        if ks < n and ks <= kt:
            return stop_r, ks
        if kt < n:
            return target, kt
        return float(close[end]), end

    if kind == "simple":
        r, k = run(-1.0, 0, T)
    else:
        k1 = _first(fav >= P)
        ks = _first(adv <= -1.0)
        if k1 == n or ks <= k1:                              # never reached the trigger, or stopped first
            r, k = run(-1.0, 0, T)
        elif kind == "be":
            if fav[k1] >= T:
                r, k = T, k1
            else:
                r, k = run(0.0, k1 + 1, T)
                if k1 + 1 > end:
                    r, k = float(close[end]), end
        else:                                                # partial: half at P, rest at T with the stop at entry
            if fav[k1] >= T:
                rest, k = T, k1
            elif k1 + 1 > end:
                rest, k = float(close[end]), end
            else:
                rest, k = run(0.0, k1 + 1, T)
            r = 0.5 * P + 0.5 * rest
    return float(r), int(k), float(max(0.0, fav[:k + 1].max()))


def score() -> pd.DataFrame:
    from backtest.inducement_v74 import load
    from backtest.perf_v61 import load_replay, trades
    tr = trades(load_replay())
    tr = tr[tr["strategy"].isin(ACTIVE)].copy()
    rows = []
    for pair, g in tr.groupby("pair"):
        sp, m1, _ = load(pair)
        t = m1.index.as_unit("ns").asi8
        step = int(np.median(np.diff(t[:1000])))
        H, L, C = (m1[k].to_numpy(float) for k in ("high", "low", "close"))
        for r in g.itertuples():
            d = 1 if r.direction == "long" else -1
            e, st, tg = float(r.entry), float(r.stop), float(r.target)
            risk = abs(e - st)
            fill = int(pd.Timestamp(r.time).value)
            hold = pd.Timedelta("10D" if r.strategy == "lingard" else "5D").value
            ia = int(np.searchsorted(t, fill, side="left"))
            ib = int(np.searchsorted(t, fill + hold, side="left"))
            if risk <= 0 or ib >= len(t) or ib <= ia:
                continue                                      # past the end of the candle data
            if d == 1:
                fav, adv, cl = (H[ia:ib] - e) / risk, (L[ia:ib] - e) / risk, (C[ia:ib] - e) / risk
            else:
                fav, adv, cl = (e - L[ia:ib]) / risk, (e - H[ia:ib]) / risk, (e - C[ia:ib]) / risk
            own = d * (tg - e) / risk
            cost = sp / risk
            for name, (kind, T, P) in SCHEMES.items():
                Tn = own if T is None else T
                R, k, mfe = exit_r(fav, adv, cl, kind, Tn, P)
                rows.append({"pair": pair, "strategy": r.strategy, "id": r.id, "fill": fill, "year": r.year,
                             "direction": r.direction, "entry": e, "stop": st, "target_R": Tn, "scheme": name,
                             "R_gross": R, "R": R - cost, "cost": cost, "exit": int(t[ia + k] + step),
                             "mfe": mfe, "replay_R": r.R})
        print(pair, len(g), flush=True)
    out = pd.DataFrame(rows)
    out.to_csv(OUT / "v77_trades.csv", index=False)
    return out


# -------------------------------------------------------------------- Part B filters
def filters(cur: pd.DataFrame) -> pd.DataFrame:
    """Per trade (current scheme): agree = another strategy's setup, same pair + direction, in the 24 h before the fill;
    dol_ok = the nearest untaken DOL beyond the entry (known at the fill) is at or beyond the target."""
    from backtest.dol_v76 import pools_for
    from backtest.inducement_v74 import load
    from backtest.perf_v61 import load_replay
    rp = load_replay()
    rp["t"] = pd.DatetimeIndex(pd.to_datetime(rp["first_seen"], utc=True, format="mixed")).as_unit("ns").asi8
    day = pd.Timedelta("24h").value
    agree, dol_ok = [], []
    for pair, g in cur.groupby("pair", sort=False):
        sp, m1, F = load(pair)
        _, P = pools_for(pair, sp, m1, F)
        o = rp[rp["pair"] == pair]
        for r in g.itertuples():
            m = o[(o["direction"] == r.direction) & (o["strategy"] != r.strategy) & (o["t"] <= r.fill)
                  & (o["t"] >= r.fill - day)]
            agree.append((r.Index, len(m) > 0))
            d = 1 if r.direction == "long" else -1
            tgt = r.entry + d * r.target_R * abs(r.entry - r.stop)
            p = P.nearest(int(r.fill), r.entry, d, 0.0)
            dol_ok.append((r.Index, p is not None and d * (p["level"] - tgt) >= -1e-12))
    cur = cur.copy()
    cur["agree"] = pd.Series(dict(agree))
    cur["dol_ok"] = pd.Series(dict(dol_ok))
    cur["both"] = cur["agree"] & cur["dol_ok"]
    return cur


def luck(R: np.ndarray, keep: np.ndarray, draws: int = 10000, seed: int = 7) -> float:
    rng = np.random.default_rng(seed)
    k, obs = int(keep.sum()), R[keep].mean()
    if k == 0 or k == len(R):
        return np.nan
    sims = np.array([R[rng.choice(len(R), k, replace=False)].mean() for _ in range(draws)])
    return float((sims >= obs).mean())


# -------------------------------------------------------------------- prop
def prop() -> pd.DataFrame:
    from backtest import prop_v47 as PV
    d = pd.read_csv(OUT / "v77_trades.csv")
    d["fill"] = pd.to_datetime(d["fill"], utc=True)
    d["exit"] = pd.to_datetime(d["exit"], utc=True)
    PV.SETS = {"Current plan (Ore's model + IRL/ERL)": ("ore_poi", "irl_erl"), "All four active": ACTIVE}
    presets = [("1-Step", 0.015, "base"), ("1-Step", 0.015, "halve+taper"), ("1-Step", 0.01, "halve+taper"),
               ("2-Step", 0.015, "open1")]
    res = []
    for sch in SCHEMES:
        t = d[d["scheme"] == sch].sort_values("fill").reset_index(drop=True)
        jobs = [(s, a, r, v) for s in PV.SETS for a, r, v in presets]
        with Pool(4, initializer=PV._T.update, initargs=({"t": t},)) as pool:
            for x in pool.map(PV._one, jobs):
                res.append({"scheme": sch, **x})
        print(sch, flush=True)
    out = pd.DataFrame(res)
    out.to_csv(OUT / "v77_prop.csv", index=False)
    return out


# -------------------------------------------------------------------- report
def _cell(x):
    return f"{len(x)} · {x.mean():+.2f} · {x.sum():+.1f} · {(x > 0).mean() * 100:.0f}%" if len(x) else "0"


def report() -> int:
    d = pd.read_csv(OUT / "v77_trades.csv")
    L = ["# Spec v77: raising the win rate", "",
         "Spec: `docs/spec-v77-win-rate.md` (written before the run). Active strategies' fills from the v61 live-scanner "
         f"replay ({d['id'].nunique()} trades with candles to the end of their hold), re-scored by one simulator. "
         "Cells: trades · avg R · total R · win rate (R > 0 after spread; a breakeven exit counts as a loss).", "",
         "## Part A: exits, all four active strategies", "",
         "| Exit | All | 2022-23 | 2024-26 | beats current |", "|---|---|---|---|---|"]
    cur = d[d["scheme"] == "current"]

    def beats(g, c):
        w = (g["R"] > 0).mean() > (c["R"] > 0).mean()
        h = all(g[(g.year < HALF) == b]["R"].mean() >= c[(c.year < HALF) == b]["R"].mean() for b in (True, False))
        return w and h
    for s in SCHEMES:
        g = d[d["scheme"] == s]
        L.append(f"| {s} | {_cell(g['R'])} | {_cell(g[g.year < HALF]['R'])} | {_cell(g[g.year >= HALF]['R'])} | "
                 f"{'—' if s == 'current' else ('yes' if beats(g, cur) else 'no')} |")
    L += ["", "By strategy (avg R · win rate):", "",
          "| Exit | " + " | ".join(NAMES[k] for k in ACTIVE) + " |", "|---|" + "---|" * len(ACTIVE)]
    for s in SCHEMES:
        cells = []
        for k in ACTIVE:
            g, c = d[(d.scheme == s) & (d.strategy == k)], cur[cur.strategy == k]
            mark = "" if s == "current" else (" ✓" if beats(g, c) else "")
            cells.append(f"{g['R'].mean():+.2f} · {(g['R'] > 0).mean() * 100:.0f}%{mark}")
        L.append(f"| {s} | " + " | ".join(cells) + " |")
    L += ["", "✓ = higher win rate and average R not lower in either half (the pre-registered test).", ""]

    pf = OUT / "v77_prop.csv"
    if pf.exists():
        p = pd.read_csv(pf)
        L += ["## Part A: prop (Equity Edge, the four Prop-page presets)", "",
              "| Exit | Set | 1-Step 1.5% | 1-Step 1.5% protect | 1-Step 1.0% safe | 2-Step 1.5% one trade | presets better |",
              "|---|---|---|---|---|---|---|"]
        key = ["account", "risk", "variant"]
        for st in p["set"].unique():
            base = p[(p.scheme == "current") & (p.set == st)].set_index(key)
            for s in SCHEMES:
                g = p[(p.scheme == s) & (p.set == st)].set_index(key)
                cells, n = [], 0
                for ix in g.index:
                    x, c = g.loc[ix], base.loc[ix]
                    better = x.pass_h1 > c.pass_h1 and x.pass_h2 > c.pass_h2 and x.value_per_account > c.value_per_account
                    n += better
                    cells.append(f"{x['pass'] * 100:.0f}% · ${x.value_per_account:+.0f}{' ✓' if better else ''}")
                L.append(f"| {s} | {st} | " + " | ".join(cells) + f" | {'—' if s == 'current' else n} |")
        L += ["", "Cells: pass rate · value per account (pass rate x funded payout - fee). ✓ = pass rate higher in both "
              "halves and value higher; a scheme helps the prop plan on >= 3 of 4.", ""]

    ff = OUT / "v77_filters.csv"
    if ff.exists():
        c = pd.read_csv(ff)
        L += ["## Part B: picking trades (current exit)", "",
              "| Filter | Kept | Skipped | kept 2022-23 | kept 2024-26 | all 2022-23 / 2024-26 | luck | passes |",
              "|---|---|---|---|---|---|---|---|"]
        R = c["R"].to_numpy()
        for f, name in (("agree", "another strategy agrees (24 h)"), ("dol_ok", "no liquidity between entry and target"),
                        ("both", "both")):
            k = c[f].astype(bool).to_numpy()
            kept, skip = c[k], c[~k]
            a1, a2 = c[c.year < HALF]["R"].mean(), c[c.year >= HALF]["R"].mean()
            k1, k2 = kept[kept.year < HALF]["R"], kept[kept.year >= HALF]["R"]
            s1, s2 = skip[skip.year < HALF]["R"], skip[skip.year >= HALF]["R"]
            p_ = luck(R, k)
            ok = (len(k1) and len(k2) and k1.mean() > s1.mean() and k2.mean() > s2.mean() and k1.mean() > a1
                  and k2.mean() > a2 and (kept["R"] > 0).mean() > (skip["R"] > 0).mean() and p_ < 0.05)
            L.append(f"| {name} | {_cell(kept['R'])} | {_cell(skip['R'])} | {_cell(k1)} | {_cell(k2)} | "
                     f"{a1:+.2f} / {a2:+.2f} | {p_:.3f} | {'yes' if ok else 'no'} |")
        L += ["", "By strategy, kept vs skipped avg R:", "", "| Filter | " + " | ".join(NAMES[k] for k in ACTIVE) + " |",
              "|---|" + "---|" * len(ACTIVE)]
        for f in ("agree", "dol_ok", "both"):
            cells = []
            for k_ in ACTIVE:
                g = c[c.strategy == k_]
                m = g[f].astype(bool)
                cells.append(f"{g[m]['R'].mean():+.2f} ({m.sum()}) vs {g[~m]['R'].mean():+.2f} ({(~m).sum()})")
            L.append(f"| {f} | " + " | ".join(cells) + " |")
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "score":
        score()
    elif a and a[0] == "filters":
        c = pd.read_csv(OUT / "v77_trades.csv")
        filters(c[c["scheme"] == "current"].reset_index(drop=True)).to_csv(OUT / "v77_filters.csv", index=False)
    elif a and a[0] == "prop":
        prop()
    else:
        report()
