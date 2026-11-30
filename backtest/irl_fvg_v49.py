"""Spec v49 (docs/spec-v49-irl-erl-h1-fvg.md): IRL/ERL bias -> pullback into an H1 FVG -> M5/M15 MSS entry.

    python -m backtest.irl_fvg_v49 PAIR     (one market -> backtest/out/v49_PAIR.csv)
    python -m backtest.irl_fvg_v49          (report -> backtest/reports/irl_fvg_v49.md)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.advanced import START, Outcome  # noqa: E402
from backtest.irl_erl_v23 import bias_lookup  # noqa: E402
from backtest.ob_v21 import ohlc, trend_lookup  # noqa: E402
from engine import config as K  # noqa: E402
from engine.candles import clean, load_m1_csv, resample  # noqa: E402
from engine.smc_models import orderblock_setups  # noqa: E402
from engine.smc_poi import first_touch  # noqa: E402
from engine.smc_structure import external_structure  # noqa: E402

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "irl_fvg_v49.md"
SETS = {"main": ("GBPUSD", "XAUUSD"), "fresh": ("EURUSD", "XAGUSD"),
        "other": ("USDCHF", "GBPAUD", "AUDJPY", "EURNZD", "EURCAD")}
WINDOW = 30           # entry candles after the tap for the MSS
YEARS = range(2022, 2027)


def market(pair):
    for name in ("PAIRS", "LIVE_PAIRS", "PAID_PLAN_PAIRS"):
        d = getattr(K, name, {})
        if pair in d and "file" in d[pair]:
            return d[pair]
    raise KeyError(pair)


def closes(F):
    return pd.DatetimeIndex(F["close_time_utc"]).as_unit("ns").asi8


def h1_fvgs(H1):
    o, h, l, c = ohlc(H1)
    cl = closes(H1)
    rows = []
    for x in range(len(c) - 2):
        if l[x + 2] > h[x]:
            rows.append((int(cl[x + 2]), h[x], l[x + 2], 1))
        if h[x + 2] < l[x]:
            rows.append((int(cl[x + 2]), h[x + 2], l[x], -1))
    return pd.DataFrame(rows, columns=["created", "lo", "hi", "dir"])


def run_pair(pair: str) -> pd.DataFrame:
    mk = market(pair)
    sp = mk["spread"]
    m1, _ = clean(load_m1_csv(ROOT / mk["file"]))
    m1 = m1[m1.index >= START - pd.Timedelta("400D")]
    D, H4, H1 = resample(m1, "D1", "utc0"), resample(m1, "H4", "utc0"), resample(m1, "H1", "utc0")
    td1, th4, ie4 = trend_lookup(D), trend_lookup(H4), bias_lookup(H4)
    bias = {"A": lambda t, d: ie4(t) == d and td1(t) == d, "B": lambda t, d: th4(t) == d and td1(t) == d}
    oc = Outcome(m1, sp, "H1")
    oc.hold = pd.Timedelta("5D").value
    h1o, h1c, h1cl = H1.index.as_unit("ns").asi8, H1["close"].to_numpy(float), closes(H1)

    Z = h1_fvgs(H1)
    Z["touch"] = first_touch(Z, H1)
    Z = Z[(Z["touch"] != np.iinfo(np.int64).max) & (Z["touch"] >= START.value)].reset_index(drop=True)

    rows = []

    def score(kind, tf, s, d, t_dec, e, stop, win=None, extra=None):
        if (d == 1 and not stop < e) or (d == -1 and not stop > e):
            return
        risk = abs(e - stop)
        tgt = e + d * 3 * risk
        side = "long" if d == 1 else "short"
        res = oc(side, e, stop, None, tgt, None, win) if win else oc(side, e, stop, None, tgt, t_dec, None)
        if not res or res["R"] is None:
            return
        rows.append({"pair": pair, "row": kind, "tf": tf, "side": side, "t_dec": t_dec, "time": res["time"],
                     "R": res["R"], "hit": res["hit_T2"], "chance": res["p_T2"], "risk": risk, **(extra or {})})

    # baseline: the live IRL/ERL (H1 MSS, H1 Ore block, bias A)
    o, h, l, c = ohlc(H1)
    for s in orderblock_setups(o, h, l, c, external_structure(o, h, l, c, "close"), key="irl_erl"):
        j, d = s["decision"], s["dir"]
        t = int(h1cl[j])
        if t < START.value or j + 1 >= len(c) or not bias["A"](t, d):
            continue
        stop = s["far"] + 2 * sp * (-1 if d == 1 else 1)
        score("live", "H1", s, d, t, s["entry"], stop, (int(h1o[j + 1]), int(h1cl[min(j + 12, len(c) - 1)])))

    stats = {"taps": 0, "disrespected": 0, "no_mss": 0}
    for tf in ("M15", "M5"):
        F = resample(m1, tf, "utc0")
        o, h, l, c = ohlc(F)
        fo, fcl = F.index.as_unit("ns").asi8, closes(F)
        ev = external_structure(o, h, l, c, "close")
        mss = [x for x in ev if x["kind"] == "MSS"]
        mj = np.array([x["j"] for x in mss], dtype=np.int64)
        obs = {s["decision"]: s for s in orderblock_setups(o, h, l, c, ev, key="irl_erl")}
        used = set()
        for z in Z.itertuples():
            d = int(z.dir)
            # the entry candle inside the touch hour that first reaches the gap
            a0 = int(np.searchsorted(fo, z.touch, side="left"))
            a1 = int(np.searchsorted(fo, z.touch + 3_600_000_000_000, side="left"))
            seg = (h[a0:a1] >= z.lo) if d == -1 else (l[a0:a1] <= z.hi)
            if not seg.any():
                continue
            a = a0 + int(np.argmax(seg))
            if tf == "M15":
                stats["taps"] += 1
            # first MSS in the bias direction within WINDOW entry candles of the tap
            k = int(np.searchsorted(mj, a, side="left"))
            pick = None
            while k < len(mss) and mss[k]["j"] <= a + WINDOW:
                if mss[k]["dir"] == d:
                    pick = mss[k]
                    break
                k += 1
            if pick is None:
                if tf == "M15":
                    stats["no_mss"] += 1
                continue
            j = pick["j"]
            t_dec = int(fcl[j])
            # disrespected: an H1 candle closed beyond the gap's far side between the tap and the MSS
            q0 = int(np.searchsorted(h1cl, z.touch, side="right"))
            q1 = int(np.searchsorted(h1cl, t_dec, side="right"))
            cs = h1c[q0:q1]
            if len(cs) and ((d == 1 and (cs < z.lo).any()) or (d == -1 and (cs > z.hi).any())):
                if tf == "M15":
                    stats["disrespected"] += 1
                continue
            if j in used or j + 1 >= len(c):
                continue
            used.add(j)
            ok = {b: bias[b](t_dec, d) for b in ("A", "B")}
            if not (ok["A"] or ok["B"]):
                continue
            p = pick["protected"]
            extra = {"bias_A": ok["A"], "bias_B": ok["B"], "fvg_lo": z.lo, "fvg_hi": z.hi}
            far = l[p] if d == 1 else h[p]
            score("E1", tf, pick, d, t_dec, float(c[j]), far + 2 * sp * (-1 if d == 1 else 1), None, extra)
            s = obs.get(j)
            if s:
                stop = s["far"] + 2 * sp * (-1 if d == 1 else 1)
                score("OB", tf, s, d, t_dec, s["entry"], stop,
                      (int(fo[j + 1]), int(fcl[min(j + s["valid"], len(c) - 1)])), extra)
    out = pd.DataFrame(rows)
    out.attrs["stats"] = stats
    pd.Series(stats).to_json(OUT / f"v49_{pair}_taps.json")
    print(pair, len(out), stats, flush=True)
    return out


def worst_run(r):
    run = best = 0
    for x in r:
        run = run + 1 if x < 0 else 0
        best = max(best, run)
    return best


def summary(g):
    n = len(g)
    if not n:
        return {"n": 0, "avg": np.nan, "tot": 0.0, "win": np.nan, "pos": 0, "run": 0}
    yr = g.groupby("year")["R"].mean()
    return {"n": n, "avg": g["R"].mean(), "tot": g["R"].sum(), "win": (g["R"] > 0).mean() * 100,
            "pos": int(sum(1 for y in YEARS if yr.get(y, -1) > 0)), "run": worst_run(g.sort_values("time")["R"])}


def report() -> int:
    d = pd.concat([pd.read_csv(f) for f in sorted(OUT.glob("v49_*.csv"))], ignore_index=True)
    d["year"] = pd.to_datetime(d["t_dec"], unit="ns", utc=True).dt.year
    d["set"] = d["pair"].map({p: s for s, ps in SETS.items() for p in ps})
    rows = [("live", "H1", None)] + [(e, tf, b) for b in ("A", "B") for tf in ("M15", "M5") for e in ("E1", "OB")]
    L = ["# Spec v49 result: IRL/ERL with an H1 FVG pullback and an M5/M15 MSS entry", "",
         "Spec: `docs/spec-v49-irl-erl-h1-fvg.md` (written before the run). After spread, 3R, 5-day time stop.",
         "Main = GBP/USD + gold, fresh = EUR/USD + silver (Dukascopy M1, Nov 2021 - Nov 2026); other = USD/CHF, "
         "GBP/AUD, AUD/JPY, EUR/NZD, EUR/CAD (Twelve Data M5, mid-2022 - Nov 2026).", "",
         "| Row | Main: trades · avg R · total · win · yrs+ · worst run | Fresh | Other | Candidate |",
         "|---|---|---|---|---|"]
    base = {}
    res = []
    for e, tf, b in rows:
        g = d[(d["row"] == e) & (d["tf"] == tf)]
        if b:
            g = g[g[f"bias_{b}"].astype(bool)]
        s = {k: summary(g[g["set"] == k]) for k in SETS}
        name = "Live IRL/ERL (H1 MSS, H1 order block, bias A)" if e == "live" else \
            f"Bias {b} · {tf} MSS · {'market at MSS close' if e == 'E1' else 'order block limit'}"
        if e == "live":
            base = s
            cand = ""
        else:
            ok = all(s[k]["n"] and s[k]["avg"] > 0 for k in SETS) and s["main"]["n"] >= 30 \
                and s["main"]["avg"] >= base["main"]["avg"] and s["fresh"]["avg"] >= base["fresh"]["avg"]
            pooled = g["R"].mean() if len(g) else np.nan
            res.append((name, ok, pooled))
            cand = "**YES**" if ok else "no"
        cell = lambda x: (f"{x['n']} · {x['avg']:+.2f} · {x['tot']:+.1f}R · {x['win']:.0f}% · {x['pos']} · {x['run']}"
                          if x["n"] else "0")
        L.append(f"| {name} | {cell(s['main'])} | {cell(s['fresh'])} | {cell(s['other'])} | {cand} |")
    taps = {p: pd.read_json(OUT / f"v49_{p}_taps.json", typ="series") for ps in SETS.values() for p in ps
            if (OUT / f"v49_{p}_taps.json").exists()}
    t = pd.DataFrame(taps).T.sum()
    L += ["", f"H1 gaps tapped (M15 count): {int(t['taps'])}; no M15 MSS within {WINDOW} candles: {int(t['no_mss'])}; "
          f"disrespected (H1 close through) before the MSS: {int(t['disrespected'])}.", ""]
    win = [r for r in res if r[1]]
    if win:
        best = max(win, key=lambda r: r[2])
        L.append(f"**Verdict: {len(win)} candidate row(s); proposed: {best[0]} (pooled {best[2]:+.2f}R).**")
    else:
        L.append("**Verdict: no row meets the rule; the live IRL/ERL stays as it is.**")
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        run_pair(sys.argv[1]).to_csv(OUT / f"v49_{sys.argv[1]}.csv", index=False)
    else:
        sys.exit(report())
