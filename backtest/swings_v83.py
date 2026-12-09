"""Spec v83: Ore's swing rules (A shape, B size) and the H4-pullback POI rule (C, C0) vs the live rules (v61 replay).

    SWING_RULE=shape python -m backtest.replay_live ... --only irl_erl,lingard,ore_poi --out backtest/out/v83_A.csv
    (B: SWING_RULE=size; C: SWING_RULE=size PULLBACK_POI=1; C0: PULLBACK_POI=1)
    python -m backtest.swings_v83 crt        # CRT: weekly-structure rule re-checked on its v61 trades
    python -m backtest.swings_v83            # report
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.perf_v61 import PAIRS, load_replay, summ, trades  # noqa: E402

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "swings_v83.md"
SM = ("ore_poi", "irl_erl", "lingard")
NAMES = {"ore_poi": "Ore's model", "irl_erl": "IRL/ERL", "lingard": "Lingard", "crt": "CRT"}
VARIANTS = {"A": "A: 3 candles each side", "B": "B: A + leg >= 1x ATR", "C": "C: B + H4 pullback only at an H4 zone",
            "C0": "C0: H4 pullback rule on today's swings"}
SPLIT = pd.Timestamp("2024-05-01", tz="UTC")
SET_A = ("GBPUSD", "XAUUSD", "EURUSD")


def crt_check():
    """Weekly structure at every v61 CRT trade (time first seen), with the live rule and with A / B."""
    import engine.smc_structure as S
    from backtest.replay_live import load
    from engine.htf_bias import signals, weekly
    t = trades(load_replay())
    t = t[t["strategy"] == "crt"].copy()
    t["seen"] = pd.to_datetime(t["first_seen"], utc=True, format="mixed")
    rows = []
    for pair in PAIRS:
        g = t[t["pair"] == pair]
        if g.empty:
            continue
        D = load(pair, pd.Timestamp("2022-06-01", tz="UTC"), False)["d1"]
        W = weekly(D).iloc[1:]
        end = (W.index + pd.Timedelta("5D")).as_unit("ns").asi8
        cols = {}
        for rule in (None, "shape", "size"):
            S.SWING_RULE = rule
            cols[rule or "live"] = signals(W, warmup=20)["structure"].to_numpy()
        S.SWING_RULE = None
        for _, r in g.iterrows():
            i = int(np.searchsorted(end, r["seen"].value, side="right")) - 1   # last week ended by then
            d = 1 if r["direction"] == "long" else -1
            rows.append({"id": r["id"], "pair": pair, "time": r["time"], "R": r["R"], "dir": d,
                         **{f"w_{k}": int(v[i]) if i >= 20 + 3 - 1 else 0 for k, v in cols.items()}})
    x = pd.DataFrame(rows)
    x.to_csv(OUT / "v83_crt_weekly.csv", index=False)
    print(f"{len(x)} CRT trades; live weekly against the trade: {(x['w_live'] == -x['dir']).sum()} (should be 0)")


def _check(h, l, c, e, rule, atr):
    """Independent re-check of one event's swings (not the engine's helpers). Returns a list of problems."""
    k, j, p = e["broken"], e["j"], e["protected"]
    hh, ll = (h, l) if e["dir"] == 1 else (-l, -h)
    bad = []
    if k >= 20:
        if not (k >= 3 and hh[k - 3:k].max() < hh[k] and j - k >= 4 and hh[k + 1:k + 4].max() < hh[k]):
            bad.append("leg swing without 3 lower candles each side")
        elif rule == "size" and not (hh[k] - ll[k + 1:j].min() >= atr[k] or hh[k] - ll[max(0, k - 200):k + 1].min() >= atr[k]):
            bad.append("leg swing smaller than 1x ATR")
    if e["kind"] == "BOS" and k < p < j:
        if not (ll[p - 3:p].min() > ll[p] and j - p >= 3 and ll[p + 1:p + 4].min() > ll[p]):
            bad.append("protected swing without 3 higher candles each side")
    return bad


def audit():
    """Re-check every swing the engine used (GBP/USD + gold, H1 and H4, 2024-26) with an independent checker,
    then corrupt one candle beside each checked swing and confirm the checker flags it."""
    from backtest.replay_live import load
    import engine.smc_structure as S
    out = []
    for pair in ("GBPUSD", "XAUUSD"):
        fr = load(pair, pd.Timestamp("2024-01-01", tz="UTC"), False)["frames"]
        for tf in ("H1", "H4"):
            df = fr["H1"] if tf == "H1" else fr["H1"].resample("4h").agg(
                {"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
            o, h, l, c = (df[x].to_numpy() for x in ("open", "high", "low", "close"))
            tr = np.maximum(h[1:], c[:-1]) - np.minimum(l[1:], c[:-1])
            atr = np.concatenate([[np.nan], pd.Series(tr).rolling(14).mean().to_numpy()])
            for rule in ("shape", "size"):
                ev = S.external_structure(o, h, l, c, "close", rule=rule)
                n = probs = flagged = tried = 0
                for e in ev:
                    if e["broken"] < 20:
                        continue
                    n += 1
                    probs += bool(_check(h, l, c, e, rule, atr))
                    k = e["broken"]                             # corrupt: candle before the swing pokes above it
                    h2, l2 = h.copy(), l.copy()
                    if e["dir"] == 1:
                        h2[k - 1] = h[k] + 1e-6
                    else:
                        l2[k - 1] = l[k] - 1e-6
                    tried += 1
                    flagged += bool(_check(h2, l2, c, e, rule, atr))
                out.append(f"| {pair} | {tf} | {rule} | {len(ev)} | {n} | {probs} | {flagged}/{tried} |")
                print(out[-1], flush=True)
    return out


def verdict(base, new):
    """Spec pass: avg R up in both halves and both pair sets, total R not lower."""
    def parts(t):
        return {"early": t[t["time"] < SPLIT], "late": t[t["time"] >= SPLIT],
                "setA": t[t["pair"].isin(SET_A)], "setB": t[~t["pair"].isin(SET_A)]}
    pb, pn = parts(base), parts(new)
    avg = lambda d: d["R"].mean() if len(d) else float("nan")  # noqa: E731
    ok = all(avg(pn[k]) > avg(pb[k]) for k in pb) and new["R"].sum() >= base["R"].sum()
    return ok, {k: (avg(pb[k]), len(pb[k]), avg(pn[k]), len(pn[k])) for k in pb}


def fmt(s):
    if not s["n"]:
        return "0 | | | | |"
    return f"{s['n']} | {s['win']:.0f}% | {s['avg']:+.2f} | {s['tot']:+.1f} | {s['dd']:.1f}"


def report():
    base = trades(load_replay())
    lo, hi = base["time"].min(), base["time"].max()
    L = ["# Spec v83: Ore's swing rules and HTF pullbacks", "",
         "Live-scanner replay, every 15 minutes, 8 live pairs, Jun 2022 - 18 Nov 2026, live tracker, R after spreads. "
         "Live = the spec v61 replay. Pass (per strategy): average R higher than live in both halves (split 1 May 2024) "
         "and both pair sets (A = GBP/USD, gold, EUR/USD; B = the other 5), and total R not lower.", "",
         "| Strategy | Version | Trades | Win | Avg R | Total R | Worst drawdown | Pass |", "|---|---|---|---|---|---|---|---|"]
    detail, results = [], {}
    for key in SM:
        b = base[base["strategy"] == key]
        L.append(f"| {NAMES[key]} | live | {fmt(summ(b))} | |")
        for v, name in VARIANTS.items():
            p = OUT / f"v83_{v}.csv"
            if not p.exists():
                L.append(f"| {NAMES[key]} | {name} | not run | | | | | |")
                continue
            n = trades(pd.read_csv(p))
            n = n[(n["strategy"] == key) & (n["time"] >= lo) & (n["time"] <= hi)]
            ok, parts = verdict(b, n)
            results[(key, v)] = ok
            L.append(f"| {NAMES[key]} | {name} | {fmt(summ(n))} | {'**PASS**' if ok else 'fail'} |")
            detail.append(f"| {NAMES[key]} | {v} | " + " | ".join(
                f"{a:+.2f} ({na}) -> {c:+.2f} ({nc})" for a, na, c, nc in parts.values()) + " |")
    L += ["", "Average R (trades) live -> rule, by part:", "",
          "| Strategy | Version | 2022 - Apr 2024 | May 2024 - 2026 | Set A | Set B |", "|---|---|---|---|---|---|"] + detail
    cp = OUT / "v83_crt_weekly.csv"
    if cp.exists():
        x = pd.read_csv(cp, parse_dates=["time"])
        L += ["", "## CRT: weekly-structure rule re-checked on its live trades", "",
              f"{len(x)} CRT trades of the live replay. With a rule, a trade is dropped when the weekly structure now "
              "points against it (CRT setups the rule would newly allow are not counted).", "",
              "| Version | Kept | Avg R kept | Total R kept | Dropped | Avg R dropped | Total R dropped |",
              "|---|---|---|---|---|---|---|"]
        for k, name in (("shape", "A"), ("size", "B")):
            drop = x[f"w_{k}"] == -x["dir"]
            kept, dr = x[~drop], x[drop]
            L.append(f"| {name} | {len(kept)} | {kept['R'].mean():+.2f} | {kept['R'].sum():+.1f} | {len(dr)} | "
                     f"{dr['R'].mean() if len(dr) else 0:+.2f} | {dr['R'].sum():+.1f} |")
        ch = {k: int((x[f"w_{k}"] != x["w_live"]).sum()) for k in ("shape", "size")}
        L.append(f"\nWeekly structure differs from live at {ch['shape']} (A) / {ch['size']} (B) of these trades.")
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return results


if __name__ == "__main__":
    if sys.argv[1:] == ["crt"]:
        crt_check()
    elif sys.argv[1:] == ["audit"]:
        rows = audit()
        (OUT / "v83_audit.md").write_text("| Pair | TF | Rule | Events | Swings checked | Problems | Corrupted flagged |\n"
                                          "|---|---|---|---|---|---|---|\n" + "\n".join(rows) + "\n")
    else:
        report()
