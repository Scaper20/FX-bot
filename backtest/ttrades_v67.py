"""Spec v67 Parts A3 and B (docs/spec-v67-four-packs.md): TTrades' CISD entry model and A+ ICT checklist.

    python -m backtest.ttrades_v67 PAIR   -> backtest/out/v67t_PAIR.csv (every candidate, filters as columns)

Bearish logic on 'bear-space' arrays; longs run the same code on mirrored prices (high <-> -low) and are converted back.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.advanced import START, Outcome  # noqa: E402
from backtest.irl_fvg_v49 import market  # noqa: E402
from backtest.ob_v21 import ohlc, trend_lookup  # noqa: E402
from engine import structure as S  # noqa: E402
from engine.candles import clean, load_m1_csv, resample  # noqa: E402
from engine.smc_poi import first_touch, htf_zones, tapped_zone  # noqa: E402
from engine.smc_structure import external_structure, ore_order_block  # noqa: E402

OUT = ROOT / "backtest" / "out"
TFS = ("M5", "M15", "H1")
SWING_LOOK, RAID_TO_SIGNAL, VALID = 50, 20, 20
HOLD = {"M5": "2D", "M15": "2D", "H1": "4D"}
STEP = {"M5": 300, "M15": 900, "H1": 3600}


def run_pair(pair: str) -> pd.DataFrame:
    mk = market(pair)
    sp = mk["spread"]
    m1, _ = clean(load_m1_csv(ROOT / mk["file"]))
    m1 = m1[m1.index >= START - pd.Timedelta("400D")]
    fr = {tf: resample(m1, tf, "utc0") for tf in ("D1", "H4", "H1", "M15", "M5")}
    d1 = trend_lookup(fr["D1"])
    Z = pd.concat([htf_zones(fr["H4"], "H4"), htf_zones(fr["H1"], "H1")], ignore_index=True)
    Z["touch"] = first_touch(Z, fr["H1"])
    rows = []
    for tf in TFS:
        F = fr[tf]
        to = F.index.as_unit("ns").asi8
        tc = pd.DatetimeIndex(F["close_time_utc"]).as_unit("ns").asi8
        ro, rh, rl, rc = ohlc(F)
        n = len(rc)
        ev = external_structure(ro, rh, rl, rc, "close")
        oc = Outcome(m1, sp, tf)
        oc.hold = pd.Timedelta(HOLD[tf]).value
        for d in (-1, 1):
            sg = 1.0 if d == -1 else -1.0                      # bear space -> real price: real = sg * x
            if d == -1:
                o, h, l, c = ro, rh, rl, rc
            else:
                o, h, l, c = S.mirror(ro, rh, rl, rc)
            sh, sl = S.swing_flags(h, l)
            brk = sorted(e["j"] for e in ev if e["dir"] == d)   # structure breaks in the trade direction
            brk = np.array(brk, dtype=np.int64)
            side = "long" if d == 1 else "short"

            def score(base, e, stop, tgt, t_dec, win=None, t1=None):
                risk, reward = stop - e, e - tgt
                if risk <= 0 or reward <= 0:
                    return
                er, sr, gr = sg * e, sg * stop, sg * tgt
                res = oc(side, er, sr, None, gr, None, win) if win else oc(side, er, sr, None, gr, t_dec, None)
                if not res or res["R"] is None:
                    return
                rec = {**base, "pair": pair, "tf": tf, "dir": d, "t_dec": t_dec, "time": int(res["time"]),
                       "entry": er, "stop": sr, "tgt": gr, "rr": reward / risk, "R": res["R"], "hit": res["hit_T2"],
                       "chance": res["p_T2"], "d1": d1(t_dec) == d}
                if t1 is not None and tgt < t1 < e:
                    r2 = oc(side, er, sr, sg * t1, gr, None, win) if win else oc(side, er, sr, sg * t1, gr, t_dec, None)
                    rec["R_m2"] = r2["R"] if r2 else None
                rows.append(rec)

            last_sh, used_a, used_b = None, set(), set()
            for j in range(5, n - 2):
                if sh[j - 2]:
                    last_sh = j - 2
                s = last_sh
                if s is None or j - s > SWING_LOOK or j <= s + 2 or h[j] <= h[s] or tc[j] < START.value:
                    continue
                # ---------------- A3: manipulation -> CISD (close below the open of the up-close run that made the high)
                if s not in used_a:
                    used_a.add(s)
                    for k in range(j + 1, min(j + RAID_TO_SIGNAL, n - 1)):
                        top = j + int(np.argmax(h[j:k + 1]))
                        got = S.cisd_level(o, c, top)
                        if got is None or k <= top:
                            continue
                        lvl, last_up = got
                        if c[k] >= lvl:
                            continue
                        lo = float(l[top:k + 1].min())
                        leg = h[top] - lo
                        if leg <= 0:
                            break
                        stop = h[top] + 2 * sp
                        z = tapped_zone(Z, d, int(to[top]), float(sg * h[top]),
                                        RAID_TO_SIGNAL * STEP[tf] * 10**9)
                        base = {"model": "cisd", "zone": z is not None, "zone_type": z["type"] if z is not None else ""}
                        for tname, mult in (("-2", 2.0), ("-2.5", 2.5)):
                            tgt = lo - mult * leg
                            score({**base, "entry_type": "E1", "target": tname}, float(c[k]), stop, tgt, int(tc[k]))
                            if k + 1 < n:
                                score({**base, "entry_type": "E2", "target": tname}, float(lvl), stop, tgt, int(tc[k]),
                                      (int(to[k + 1]), int(tc[min(k + VALID, n - 1)])))
                        break
                # ---------------- B: A+ checklist (raid by more than a spread -> MSS -> OTE PD array)
                if s in used_b or h[j] <= h[s] + sp:
                    continue
                used_b.add(s)
                q = int(np.searchsorted(brk, j, side="right"))
                if q >= len(brk) or brk[q] - j > RAID_TO_SIGNAL:
                    continue
                m = int(brk[q])
                top = j + int(np.argmax(h[j:m + 1]))
                hi, lo = float(h[top]), float(l[top:m + 1].min())
                leg = hi - lo
                if leg <= 0 or m + 1 >= n:
                    continue
                ote_lo, ote_hi, mid = lo + 0.62 * leg, lo + 0.79 * leg, lo + 0.5 * leg
                fvg = None
                for x in range(m - 2, top - 1, -1):                 # latest bearish FVG of the leg
                    if h[x + 2] < l[x] and l[x] >= ote_lo and h[x + 2] <= ote_hi:
                        fvg = (float(h[x + 2]), float(l[x]))
                        break
                ob = ore_order_block(o, h, l, c, top, -1, ahead=max(0, min(2, m - top)))
                ob_e = float(ob["near"]) if ob else None
                ob_in = ob_e is not None and ote_lo <= ob_e <= ote_hi
                arrays = 1 + (fvg is not None) + bool(ob_in)
                pick = ("FVG", max(fvg[0], mid)) if fvg else (("OB", ob_e) if ob_in else ("OTE", lo + 0.705 * leg))
                e = pick[1]
                if e <= c[m]:
                    continue
                # target: nearest untaken confirmed swing low below the leg low
                tgt = None
                for x in range(m - 2, max(0, m - 300), -1):
                    if sl[x] and l[x] < lo and l[x + 1:m + 1].min() > l[x]:
                        tgt = float(l[x])
                        break
                if tgt is None:
                    continue
                stop = hi + 2 * sp
                base = {"model": "aplus", "entry_type": pick[0], "arrays": arrays, "has_fvg": fvg is not None,
                        "ob_in": ob_in, "target": "liquidity"}
                score(base, e, stop, tgt, int(tc[m]), (int(to[m + 1]), int(tc[min(m + VALID, n - 1)])), t1=lo)
        print(pair, tf, len(rows), flush=True)
    out = pd.DataFrame(rows)
    out.to_csv(OUT / f"v67t_{pair}.csv", index=False)
    return out


if __name__ == "__main__":
    run_pair(sys.argv[1])
