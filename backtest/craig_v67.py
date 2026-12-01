"""Spec v67 Part D (docs/spec-v67-four-packs.md): Craig Percoco's 15m context + 1m entry scalp, and the live-feasible
H1 context + M5 entry version.

    python -m backtest.craig_v67 PAIR   -> backtest/out/v67d_PAIR.csv

Bullish logic on 'bull-space' arrays; shorts run on mirrored prices. Scored on 1-minute candles where they exist
(else 5-minute) with the spread: a long fills when the ask (bid + spread) reaches the limit, exits at the bid.
Break-even: the stop moves to the entry at the close of the first entry-TF bullish BOS after the fill.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.advanced import START  # noqa: E402
from backtest.irl_fvg_v49 import market  # noqa: E402
from backtest.ob_v21 import ohlc  # noqa: E402
from engine import structure as S  # noqa: E402
from engine.candles import clean, load_m1_csv, resample  # noqa: E402
from engine.smc_structure import dealing_range, external_structure  # noqa: E402

OUT = ROOT / "backtest" / "out"
VALID, HOLD = 30, pd.Timedelta("1D").value


def first(mask, a):
    k = np.flatnonzero(mask)
    return a + int(k[0]) if len(k) else -1


def trade(t, Lf, Ls, Ht, Cx, e, stop, tgt, t_from, t_until, be_times):
    """A long in bull space. Lf: price that fills the limit (long: ask low; mirrored short: bid high), Ls: price that
    hits the stop, Ht: price that reaches the target, Cx: exit price at the time stop. Returns (R with break-even,
    R without, target reached before the stop) or None if never filled."""
    a = int(np.searchsorted(t, t_from, side="left"))
    b = int(np.searchsorted(t, t_until, side="left"))
    f = first(Lf[a:b] <= e, a)
    if f < 0:
        return None
    end = min(int(np.searchsorted(t, t[f] + HOLD, side="left")), len(t))
    risk = e - stop
    s_i = first(Ls[f:end] <= stop, f)
    g_i = first(Ht[f + 1:end] >= tgt, f + 1)
    hit = g_i >= 0 and (s_i < 0 or g_i < s_i)

    def res(stop_i, lvl):
        if stop_i >= 0 and (g_i < 0 or stop_i <= g_i):
            return (lvl - e) / risk
        if g_i >= 0:
            return (tgt - e) / risk
        return (Cx[end - 1] - e) / risk
    r_plain = res(s_i, stop)
    q = int(np.searchsorted(be_times, t[f], side="right"))
    if q >= len(be_times) or be_times[q] >= t[end - 1]:
        return r_plain, r_plain, hit
    k = int(np.searchsorted(t, be_times[q], side="left"))      # from the BOS close on, the stop sits at the entry
    if (s_i >= 0 and s_i < k) or (g_i >= 0 and g_i < k):
        return r_plain, r_plain, hit
    s2 = first(Ls[k:end] <= e, k)
    return res(s2, e), r_plain, hit


def run_pair(pair: str) -> pd.DataFrame:
    mk = market(pair)
    sp = mk["spread"]
    m1, _ = clean(load_m1_csv(ROOT / mk["file"]))
    m1 = m1[m1.index >= START - pd.Timedelta("200D")]
    fine_tf = "M1" if (m1.index[1:] - m1.index[:-1]).min() < pd.Timedelta("5min") else "M5"
    versions = ([("15m-1m", "M15", "M1")] if fine_tf == "M1" else []) + [("H1-M5", "H1", "M5")]
    fine = m1 if fine_tf == "M1" else resample(m1, "M5", "utc0")
    ft = fine.index.as_unit("ns").asi8
    rows = []
    for name, ctf, etf in versions:
        Cf = resample(m1, ctf, "utc0")
        Ef = fine if etf == fine_tf else resample(m1, etf, "utc0")
        ctc = pd.DatetimeIndex(Cf["close_time_utc"]).as_unit("ns").asi8
        eto = Ef.index.as_unit("ns").asi8
        etc_ = pd.DatetimeIndex(Ef["close_time_utc"]).as_unit("ns").asi8 if "close_time_utc" in Ef else \
            eto + pd.Timedelta(etf.replace("M", "") + "min").value
        cro, crh, crl, crc = ohlc(Cf)
        ero, erh, erl, erc = ohlc(Ef)
        ev_e = external_structure(ero, erh, erl, erc, "close")
        rng_hi, rng_lo = dealing_range(cro, crh, crl, crc, "close")
        for d in (1, -1):
            sg = 1.0 if d == 1 else -1.0
            if d == 1:
                co, ch, cl_, cc = cro, crh, crl, crc
                eo, eh, el, ec = ero, erh, erl, erc
                bH, bL, bC = (fine[k].to_numpy(float) for k in ("high", "low", "close"))
                Lf, Ls, Ht, Cx = bL + sp, bL, bH, bC                     # buy at the ask, sell at the bid
                rhi, rlo = rng_hi, rng_lo
            else:
                co, ch, cl_, cc = S.mirror(cro, crh, crl, crc)
                eo, eh, el, ec = S.mirror(ero, erh, erl, erc)
                mH, mL, mC = -fine["low"].to_numpy(float), -fine["high"].to_numpy(float), -fine["close"].to_numpy(float)
                Lf, Ls, Ht, Cx = mL, mL - sp, mH - sp, mC - sp           # sell at the bid, buy back at the ask
                rhi, rlo = -rng_lo, -rng_hi
            # bullish context FVGs (bull space): created at candle x+2's close, bottom ch[x], top cl_[x+2]
            xs = np.flatnonzero(cl_[2:] > ch[:-2])
            fv = pd.DataFrame({"created": ctc[xs + 2], "bot": ch[xs], "top": cl_[xs + 2], "x": xs + 2})
            mid_rng = (rhi + rlo) / 2
            fv["disc"] = (fv["bot"] + fv["top"]) / 2 <= mid_rng[fv["x"]]
            # bearish context FVGs above (targets): bottom = cl_[x], top = ch[x+2] mirrored... in bull space a
            # bearish gap is h[x+2] < l[x]: zone [ch[x+2], cl_[x]]
            ys = np.flatnonzero(ch[2:] < cl_[:-2])
            bear = pd.DataFrame({"created": ctc[ys + 2], "lo": ch[ys + 2], "hi": cl_[ys], "x": ys + 2})
            be_times = np.array(sorted(int(etc_[e["j"]]) for e in ev_e if e["dir"] == d and e["kind"] == "BOS"),
                                dtype=np.int64)
            for e_ in ev_e:
                if e_["dir"] != d or e_["kind"] != "MSS":
                    continue
                j, p = e_["j"], e_["protected"]
                if etc_[j] < START.value or j + 1 >= len(ec):
                    continue
                low = el[p]
                tp_ = int(eto[p])
                act = fv[(fv["created"] <= tp_) & (fv["bot"] <= low) & (low <= fv["top"]) & fv["disc"]]
                if act.empty:
                    continue
                z = act.iloc[-1]
                a = int(np.searchsorted(eto, int(z["created"]), side="left"))
                if a < p and el[a:p].min() < z["bot"]:                 # filled before: not unmitigated
                    continue
                hi = float(eh[p:j + 1].max())
                leg = hi - low
                if leg <= 0:
                    continue
                gap = None
                for x in range(j - 2, p - 1, -1):
                    if el[x + 2] > eh[x] and (eh[x] + el[x + 2]) / 2 <= low + 0.5 * leg:
                        gap = (eh[x], el[x + 2])
                        break
                if gap is None:
                    continue
                e = (gap[0] + gap[1]) / 2
                if e >= ec[j]:
                    continue
                k = p
                while k >= max(0, p - 3) and not ec[k] < eo[k]:
                    k -= 1
                ob_low = el[k] if k >= max(0, p - 3) and ec[k] < eo[k] else low
                stop = min(low, ob_low) - 2 * sp
                risk = e - stop
                if risk <= 0:
                    continue
                above = bear[(bear["created"] <= int(etc_[j])) & (bear["lo"] > e)]
                jc = int(np.searchsorted(ctc, int(etc_[j]), side="right")) - 1     # last closed context candle
                fvg_t = None
                for lo_, x_ in sorted(zip(above["lo"], above["x"])):             # nearest unfilled one above
                    if x_ + 1 > jc or ch[x_ + 1:jc + 1].max() < lo_:
                        fvg_t = float(lo_)
                        break
                tgt = max(e + 4 * risk, fvg_t) if fvg_t is not None else e + 4 * risk
                out = trade(ft, Lf, Ls, Ht, Cx, e, stop, tgt, int(eto[j + 1]), int(etc_[min(j + VALID, len(ec) - 1)]),
                            be_times)
                if out is None:
                    continue
                r_be, r_plain, hit = out
                r4 = trade(ft, Lf, Ls, Ht, Cx, e, stop, e + 4 * risk, int(eto[j + 1]),
                           int(etc_[min(j + VALID, len(ec) - 1)]), np.array([], dtype=np.int64))
                rows.append({"pair": pair, "version": name, "dir": d, "t_dec": int(etc_[j]), "entry": sg * e,
                             "stop": sg * stop, "tgt": sg * tgt, "rr": (tgt - e) / risk, "R": r_be, "R_noBE": r_plain,
                             "R_4R": r4[1] if r4 else None, "hit": hit, "chance": risk / (tgt - stop)})
        print(pair, name, len(rows), flush=True)
    out = pd.DataFrame(rows)
    out.to_csv(OUT / f"v67d_{pair}.csv", index=False)
    return out


if __name__ == "__main__":
    run_pair(sys.argv[1])
