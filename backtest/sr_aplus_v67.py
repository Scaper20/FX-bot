"""Spec v67 Part C (docs/spec-v67-four-packs.md): Smart Risk A+ = the spec v37 Smart Risk order-block model plus the
pack's premium / discount check (H4), on all 9 markets.

    python -m backtest.sr_aplus_v67 PAIR   -> backtest/out/v67c_PAIR.csv (aggressive) + v67cb_PAIR.csv (conservative)

Same detector, levels, zones and scoring as backtest/ob_quality_v37.py (imported, not copied); new columns: pd_ok
(the zone's near edge in the discount half for buys / premium half for sells of its timeframe's dealing range at the
decision, engine dealing_range) and p (chance of the target, for the z test).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest import ob_quality_v37 as Q  # noqa: E402
from backtest.advanced import START, Outcome  # noqa: E402
from backtest.irl_fvg_v49 import market  # noqa: E402
from backtest.ob_v21 import trend_lookup  # noqa: E402
from engine.candles import clean, load_m1_csv, resample  # noqa: E402
from engine.smc_poi import tapped_zone  # noqa: E402
from engine.smc_structure import dealing_range, external_structure  # noqa: E402

OUT = ROOT / "backtest" / "out"


def run_pair(pair: str):
    mk = market(pair)
    sp = mk["spread"]
    m1, _ = clean(load_m1_csv(ROOT / mk["file"]))
    m1 = m1[m1.index >= START - pd.Timedelta("400D")]
    fr = {tf: resample(m1, tf, "utc0") for tf in ("D1", "H4", "H1", "M30", "M15", "M5")}
    d1 = trend_lookup(fr["D1"])
    lev = Q.Levels(fr["M5"])
    zones = {tf: Q.zone_frame(fr[tf], tf) for tf in ("H4", "D1")}
    rows, brows = [], []
    for tf in sorted(set(Q.DIRECT_TFS) | set(Q.ZONE_TFS)):
        F = fr[tf]
        Eo = F.index.as_unit("ns").asi8
        Ec = pd.DatetimeIndex(F["close_time_utc"]).as_unit("ns").asi8
        n = len(F)
        rh, rl = dealing_range(*Q.ohlc(F), "close")
        oc = Outcome(m1, sp, tf)
        oc.hold = pd.Timedelta("5D").value
        for d, G, L in ((1, F, lev), (-1, Q.mirrored(F), Q.MirLevels(lev))):
            side = "long" if d == 1 else "short"
            for x in Q.detect(G, L, zones[Q.HTF_OF[tf]], d):
                t = x["t_dec"]
                if t < START.value:
                    continue
                e, far = d * x["top"], d * x["far"]
                stop = far - d * 2 * sp
                risk = abs(e - stop)
                tl = d * x["liq"] if x["liq"] is not None else None
                q4 = tl is not None and abs(tl - e) >= 2.5 * risk
                mid = (rh[x["dec"]] + rl[x["dec"]]) / 2
                pd_ok = bool(np.isfinite(mid) and ((d == 1 and e <= mid) or (d == -1 and e >= mid)))
                rec = {"pair": pair, "tf": tf, "side": side, "kind": x["kind"], "t_dec": t, "q1": x["q1"],
                       "q2": x["q2"], "q4": q4, "c1": x["c1"], "pd_ok": pd_ok, "d1": d1(t) == d, "e": e,
                       "stop": stop, "zlo": min(e, far), "zhi": max(e, far)}
                if tf in Q.DIRECT_TFS:
                    win = (int(Eo[x["dec"] + 1]), int(Ec[min(x["dec"] + Q.VALID, n - 1)]))
                    r3 = oc(side, e, stop, None, e + d * Q.RR * risk, None, win)
                    rows.append({**rec, "R": r3["R"] if r3 else None, "hit": r3["hit_T2"] if r3 else None,
                                 "p": r3["p_T2"] if r3 else None})
                if tf in Q.ZONE_TFS and x["kind"] == "body":
                    brows.append({**rec, "created": int(Ec[x["dec"]])})
        print(pair, tf, len(rows), len(brows), flush=True)
    pd.DataFrame(rows).to_csv(OUT / f"v67c_{pair}.csv", index=False)
    # conservative: zone (M30 / H1) tapped -> M5 MSS -> M5 order block (v37 model B), zone flags carried over
    E = fr["M5"]
    o, h, l, c = Q.ohlc(E)
    n = len(c)
    Eo, Ec = E.index.as_unit("ns").asi8, pd.DatetimeIndex(E["close_time_utc"]).as_unit("ns").asi8
    oc = Outcome(m1, sp, "M5")
    oc.hold = pd.Timedelta("2D").value
    Zall = pd.DataFrame(brows)
    out = []
    if len(Zall):
        Zall["dir"] = np.where(Zall["side"] == "long", 1, -1)
        Zall["lo"], Zall["hi"], Zall["type"] = Zall["zlo"], Zall["zhi"], "OB"
        ev = external_structure(o, h, l, c, "close")
        for ztf in Q.ZONE_TFS:
            Z = Zall[Zall["tf"] == ztf].reset_index(drop=True)
            Z["touch"] = Q.first_touch_m5(Z, E)
            for e_ in ev:
                if e_["kind"] != "MSS":
                    continue
                j, d, p = e_["j"], e_["dir"], e_["protected"]
                px = float(l[p] if d == 1 else h[p])
                z = tapped_zone(Z, d, int(Eo[p]), px, 20 * 300 * 10**9, ("OB",))
                if z is None or j + 1 >= n:
                    continue
                run = Q.ob_run(o, c, p, j) if d == 1 else Q.ob_run(-o, -c, p, j)
                if run is None:
                    continue
                if d == 1:
                    ent = float(h[run[0]:run[1] + 1].max())
                    far = min(float(l[run[0]:run[1] + 1].min()), float(l[p]))
                    ok = ent < c[j]
                else:
                    ent = float(l[run[0]:run[1] + 1].min())
                    far = max(float(h[run[0]:run[1] + 1].max()), float(h[p]))
                    ok = ent > c[j]
                if not ok:
                    continue
                side = "long" if d == 1 else "short"
                stop = far - d * 2 * sp
                risk = abs(ent - stop)
                t = int(Ec[j])
                if t < START.value or risk <= 0:
                    continue
                win = (int(Eo[j + 1]), int(Ec[min(j + 12, n - 1)]))
                r = oc(side, ent, stop, None, ent + d * Q.RR * risk, None, win)
                out.append({"pair": pair, "zone_tf": ztf, "side": side, "t_dec": t, "q1": bool(z["q1"]),
                            "q2": bool(z["q2"]), "q4": bool(z["q4"]), "c1": bool(z["c1"]), "pd_ok": bool(z["pd_ok"]),
                            "d1": d1(t) == d, "R": r["R"] if r else None, "hit": r["hit_T2"] if r else None,
                            "p": r["p_T2"] if r else None})
    pd.DataFrame(out).to_csv(OUT / f"v67cb_{pair}.csv", index=False)
    print(pair, "conservative", len(out), flush=True)


if __name__ == "__main__":
    run_pair(sys.argv[1])
