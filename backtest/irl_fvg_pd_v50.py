"""Spec v50 (docs/spec-v50-irl-erl-fvg-pd.md): IRL/ERL H1 FVG pullback in premium/discount; entries and waits.

    python -m backtest.irl_fvg_pd_v50 PAIR     (one market -> backtest/out/v50_PAIR.csv)
    python -m backtest.irl_fvg_pd_v50          (report -> backtest/reports/irl_fvg_pd_v50.md)
"""
from __future__ import annotations

import itertools
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.advanced import START, Outcome  # noqa: E402
from backtest.irl_erl_v23 import bias_lookup  # noqa: E402
from backtest.irl_fvg_v49 import SETS, closes, h1_fvgs, market  # noqa: E402
from backtest.ob_v21 import ohlc, trend_lookup  # noqa: E402
from engine.candles import clean, load_m1_csv, resample  # noqa: E402
from engine.smc_models import orderblock_setups  # noqa: E402
from engine.smc_poi import first_touch  # noqa: E402
from engine.smc_structure import dealing_range, external_structure  # noqa: E402

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "irl_fvg_pd_v50.md"
HOUR = 3_600_000_000_000
MAX_WAIT_H = 120                         # "until the gap is closed through", at most 5 days
WAITS = (1, 2, 4, 8, 24, MAX_WAIT_H)
ZONES = ("none", "H1", "H4")
ENTRIES = ("E1", "OB", "LFVG")


def range_at(F):
    """t_ns -> (dealing-range high, low) known at t on frame F."""
    hi, lo = dealing_range(*ohlc(F))
    cl = closes(F)

    def at(t):
        i = int(np.searchsorted(cl, t, side="right")) - 1
        return (hi[i], lo[i]) if i >= 0 else (np.nan, np.nan)
    return at


def in_zone(rng, d, mid):
    hi, lo = rng
    if not (np.isfinite(hi) and np.isfinite(lo)) or hi <= lo:
        return False
    eq = (hi + lo) / 2
    return mid > eq if d == -1 else mid < eq


def run_pair(pair: str) -> pd.DataFrame:
    mk = market(pair)
    sp = mk["spread"]
    m1, _ = clean(load_m1_csv(ROOT / mk["file"]))
    m1 = m1[m1.index >= START - pd.Timedelta("400D")]
    D, H4, H1 = resample(m1, "D1", "utc0"), resample(m1, "H4", "utc0"), resample(m1, "H1", "utc0")
    td1, th4, ie4 = trend_lookup(D), trend_lookup(H4), bias_lookup(H4)
    biasA = lambda t, d: ie4(t) == d and td1(t) == d
    biasB = lambda t, d: th4(t) == d and td1(t) == d
    r1, r4 = range_at(H1), range_at(H4)
    oc = Outcome(m1, sp, "H1")
    oc.hold = pd.Timedelta("5D").value
    h1c, h1cl = H1["close"].to_numpy(float), closes(H1)
    Z = h1_fvgs(H1)
    Z["touch"] = first_touch(Z, H1)
    Z = Z[(Z["touch"] != np.iinfo(np.int64).max) & (Z["touch"] >= START.value)].reset_index(drop=True)
    rows = []

    def score(e, stop, d, t=None, win=None):
        if (d == 1 and not stop < e) or (d == -1 and not stop > e):
            return None
        risk = abs(e - stop)
        side = "long" if d == 1 else "short"
        res = oc(side, e, stop, None, e + d * 3 * risk, None, win) if win else oc(side, e, stop, None, e + d * 3 * risk, t, None)
        return None if not res or res["R"] is None else res

    tags = []
    for z in Z.itertuples():
        d, mid = int(z.dir), (z.lo + z.hi) / 2
        rng1 = r1(z.touch)
        tags.append({"pd_h1": in_zone(rng1, d, mid), "pd_h4": in_zone(r4(z.touch), d, mid)})
        # H1FVG: limit at the gap's near edge, stop beyond the H1 dealing range extreme on the far side
        e = z.lo if d == -1 else z.hi
        ext = rng1[0] if d == -1 else rng1[1]
        if np.isfinite(ext):
            res = score(e, ext + 2 * sp * (-1 if d == 1 else 1), d, win=(int(z.touch), int(z.touch) + HOUR))
            if res:
                rows.append({"pair": pair, "tf": "H1", "entry": "H1FVG", "j": -1, "t_dec": int(z.touch), "wait_h": 0.0,
                             "bias_A": biasA(z.touch, d), "bias_B": biasB(z.touch, d), **tags[-1],
                             "R": res["R"], "time": res["time"]})

    for tf in ("M15", "M5"):
        F = resample(m1, tf, "utc0")
        o, h, l, c = ohlc(F)
        n = len(c)
        fo, fcl = F.index.as_unit("ns").asi8, closes(F)
        ev = external_structure(o, h, l, c, "close")
        mss = [x for x in ev if x["kind"] == "MSS"]
        mj = np.array([x["j"] for x in mss], dtype=np.int64)
        obs = {s["decision"]: s for s in orderblock_setups(o, h, l, c, ev, key="irl_erl")}
        cache = {}

        def entries(ms):
            j, d, p = ms["j"], ms["dir"], ms["protected"]
            if j in cache:
                return cache[j]
            t_dec, out = int(fcl[j]), {}
            far = l[p] if d == 1 else h[p]
            stop = far + 2 * sp * (-1 if d == 1 else 1)
            win = (int(fo[j + 1]), int(fcl[min(j + 12, n - 1)]))
            out["E1"] = score(float(c[j]), stop, d, t=t_dec)
            s = obs.get(j)
            if s:
                out["OB"] = score(s["entry"], s["far"] + 2 * sp * (-1 if d == 1 else 1), d, win=win)
            for x in range(j - 2, p - 1, -1):          # last FVG of the MSS move (made by candles x..x+2 <= j)
                if d == 1 and l[x + 2] > h[x] and l[x + 2] < c[j]:
                    out["LFVG"] = score(float(l[x + 2]), stop, d, win=win)
                    break
                if d == -1 and h[x + 2] < l[x] and h[x + 2] > c[j]:
                    out["LFVG"] = score(float(h[x + 2]), stop, d, win=win)
                    break
            cache[j] = out
            return out

        for z, tg in zip(Z.itertuples(), tags):
            d = int(z.dir)
            a0 = int(np.searchsorted(fo, z.touch, side="left"))
            a1 = int(np.searchsorted(fo, z.touch + HOUR, side="left"))
            seg = (h[a0:a1] >= z.lo) if d == -1 else (l[a0:a1] <= z.hi)
            if not seg.any():
                continue
            a = a0 + int(np.argmax(seg))
            k = int(np.searchsorted(mj, a, side="left"))
            pick = None
            while k < len(mss) and fcl[mss[k]["j"]] <= z.touch + MAX_WAIT_H * HOUR:
                if mss[k]["dir"] == d:
                    pick = mss[k]
                    break
                k += 1
            if pick is None or pick["j"] + 1 >= n:
                continue
            t_dec = int(fcl[pick["j"]])
            q0 = int(np.searchsorted(h1cl, z.touch, side="right"))
            q1 = int(np.searchsorted(h1cl, t_dec, side="right"))
            cs = h1c[q0:q1]
            if len(cs) and ((d == 1 and (cs < z.lo).any()) or (d == -1 and (cs > z.hi).any())):
                continue                                # disrespected before the MSS
            bA, bB = biasA(t_dec, d), biasB(t_dec, d)
            if not (bA or bB):
                continue
            for kind, res in entries(pick).items():
                if res:
                    rows.append({"pair": pair, "tf": tf, "entry": kind, "j": pick["j"], "t_dec": t_dec,
                                 "wait_h": (t_dec - z.touch) / HOUR, "bias_A": bA, "bias_B": bB, **tg,
                                 "R": res["R"], "time": res["time"]})
    out = pd.DataFrame(rows)
    print(pair, len(out), flush=True)
    return out


def stats(g):
    n = len(g)
    return {"n": n, "avg": g["R"].mean() if n else np.nan, "tot": g["R"].sum() if n else 0.0}


def report() -> int:
    d = pd.concat([pd.read_csv(OUT / f"v50_{p}.csv") for ps in SETS.values() for p in ps], ignore_index=True)
    d["set"] = d["pair"].map({p: s for s, ps in SETS.items() for p in ps})
    v49 = pd.concat([pd.read_csv(f) for f in sorted(OUT.glob("v49_*.csv"))], ignore_index=True)
    v49["set"] = v49["pair"].map({p: s for s, ps in SETS.items() for p in ps})
    live = v49[v49["row"] == "live"]
    base = {k: stats(live[live["set"] == k]) for k in SETS}

    res = []
    combos = [(b, z, tf, e, w) for b, z, tf, e, w in itertools.product("AB", ZONES, ("M15", "M5"), ENTRIES, WAITS)]
    combos += [(b, z, "H1", "H1FVG", 0) for b, z in itertools.product("AB", ZONES)]
    for b, z, tf, e, w in combos:
        g = d[(d["tf"] == tf) & (d["entry"] == e) & d[f"bias_{b}"].astype(bool)]
        if z != "none":
            g = g[g[f"pd_{z.lower()}"].astype(bool)]
        if e != "H1FVG":
            g = g[g["wait_h"] <= w].sort_values("wait_h").drop_duplicates(["pair", "tf", "entry", "j"])
        s = {k: stats(g[g["set"] == k]) for k in SETS}
        ok = all(s[k]["n"] and s[k]["avg"] > 0 for k in SETS) and s["main"]["n"] >= 30 \
            and s["main"]["avg"] >= base["main"]["avg"] and s["fresh"]["avg"] >= base["fresh"]["avg"]
        res.append({"bias": b, "zone": z, "tf": tf, "entry": e, "wait": w, "ok": ok, "pooled": g["R"].mean(),
                    **{f"{k}_{m}": s[k][m] for k in SETS for m in ("n", "avg", "tot")}})
    r = pd.DataFrame(res)
    r.to_csv(OUT / "v50_grid.csv", index=False)
    wn = lambda w: "until closed through" if w == MAX_WAIT_H else ("—" if w == 0 else f"{w}h")
    cell = lambda x, k: f"{int(x[k + '_n'])} · {x[k + '_avg']:+.2f}" if x[k + "_n"] else "0"
    L = ["# Spec v50 result: IRL/ERL H1 FVG in premium/discount, best entry, best wait", "",
         "Spec: `docs/spec-v50-irl-erl-fvg-pd.md` (written before the run). After spread, 3R, 5-day time stop. "
         f"{len(r)} rows tried.", "",
         f"Live IRL/ERL on the same data: main {base['main']['n']} · {base['main']['avg']:+.2f}R, fresh "
         f"{base['fresh']['n']} · {base['fresh']['avg']:+.2f}R, other {base['other']['n']} · {base['other']['avg']:+.2f}R.", "",
         f"**Rows meeting the rule: {int(r['ok'].sum())} of {len(r)}.**", "",
         "## Best 15 rows by main-set average (at least 30 main trades)", "",
         "| Bias | Zone | TF | Entry | Wait | Main (trades · avg R) | Fresh | Other | Pooled | Rule |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    top = r[r["main_n"] >= 30].sort_values("main_avg", ascending=False).head(15)
    for x in top.to_dict("records"):
        L.append(f"| {x['bias']} | {x['zone']} | {x['tf']} | {x['entry']} | {wn(x['wait'])} | {cell(x, 'main')} | "
                 f"{cell(x, 'fresh')} | {cell(x, 'other')} | {x['pooled']:+.2f} | {'**YES**' if x['ok'] else 'no'} |")
    for col, title, order in (("zone", "Premium/discount (median of the row averages)", ZONES),
                              ("entry", "Entry (median of the row averages)", ENTRIES + ("H1FVG",)),
                              ("wait", "Wait for the MSS (median of the row averages; LTF entries)", WAITS)):
        L += ["", f"## {title}", "", "| " + col.capitalize() + " | Rows | Main | Fresh | Other |", "|---|---|---|---|---|"]
        for v in order:
            g = r[(r[col] == v) & (r["entry"] != "H1FVG")] if col == "wait" else r[r[col] == v]
            L.append(f"| {wn(v) if col == 'wait' else v} | {len(g)} | {g['main_avg'].median():+.2f} | "
                     f"{g['fresh_avg'].median():+.2f} | {g['other_avg'].median():+.2f} |")
    ok = r[r["ok"]]
    L.append("")
    if len(ok):
        b = ok.sort_values("pooled", ascending=False).iloc[0]
        L.append(f"**Verdict: {len(ok)} row(s) meet the rule; best: bias {b['bias']}, zone {b['zone']}, {b['tf']}, "
                 f"{b['entry']}, wait {wn(b['wait'])} (pooled {b['pooled']:+.2f}R).**")
    else:
        L.append("**Verdict: no row meets the rule; the live IRL/ERL stays as it is.**")
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        run_pair(sys.argv[1]).to_csv(OUT / f"v50_{sys.argv[1]}.csv", index=False)
    else:
        sys.exit(report())
