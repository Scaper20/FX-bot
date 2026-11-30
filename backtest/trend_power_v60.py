"""Spec v60 Phase 2: does the external trend (D1 / H4, the bias every smart-money strategy uses) predict the next move?
Share of candles where price is further the trend's way N candles later. 50% = no information.

    python -m backtest.trend_power_v60      -> backtest/reports/trend_power_v60.md
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.advanced import START  # noqa: E402
from backtest.irl_fvg_v49 import SETS, closes, market  # noqa: E402
from backtest.ob_v21 import ohlc  # noqa: E402
from engine.candles import clean, load_m1_csv, resample  # noqa: E402
from engine.smc_structure import external_structure, irl_erl_bias  # noqa: E402

REPORT = ROOT / "backtest" / "reports" / "trend_power_v60.md"
H = {"D1": (1, 5, 20), "H4": (6, 30, 120)}


def power(F, sig):
    c = F["close"].to_numpy(float)
    out = {}
    for n in H[F.attrs["tf"]]:
        m = (sig[:-n] != 0)
        fwd = np.sign(c[n:] - c[:-n])
        out[n] = (float((fwd[m] == sig[:-n][m]).mean()), int(m.sum()))
    return out


def trend_series(F):
    o, h, l, c = ohlc(F)
    s = np.zeros(len(c), dtype=int)
    cur = 0
    ev = {e["j"]: e["dir"] for e in external_structure(o, h, l, c, "close")}
    for k in range(len(c)):
        cur = ev.get(k, cur)
        s[k] = cur
    return s


def main():
    L = ["# Spec v60: how much the D1 / H4 trend predicts", "",
         "Share of candles where the close N candles later is further the trend's way (D1: 1 / 5 / 20 days; H4: 1 / 5 / "
         "20 days = 6 / 30 / 120 candles). 50% = coin flip. Nov 2021 - Nov 2026.", "",
         "| Market | D1 trend 1d / 5d / 20d | H4 trend 1d / 5d / 20d | H4 IRL/ERL 1d / 5d / 20d | D1 + H4 agree 1d / 5d / 20d (D1 candles) |",
         "|---|---|---|---|---|"]
    for p in [p for ps in SETS.values() for p in ps]:
        m1, _ = clean(load_m1_csv(ROOT / market(p)["file"]))
        m1 = m1[m1.index >= START - pd.Timedelta("400D")]
        D, H4 = resample(m1, "D1", "utc0"), resample(m1, "H4", "utc0")
        D.attrs["tf"], H4.attrs["tf"] = "D1", "H4"
        td, t4 = trend_series(D), trend_series(H4)
        ie, _ = irl_erl_bias(*ohlc(H4))
        # D1 + H4 agree, sampled at D1 closes
        h4cl, dcl = closes(H4), closes(D)
        t4_at_d = np.array([t4[i] if i >= 0 else 0 for i in np.searchsorted(h4cl, dcl, side="right") - 1])
        agree = np.where(td == t4_at_d, td, 0)
        keep = D.index >= START
        k4 = H4.index >= START
        f = lambda r: " / ".join(f"{v[0]*100:.0f}%" for v in r.values())
        Dk, H4k = D[keep], H4[k4]
        Dk.attrs["tf"], H4k.attrs["tf"] = "D1", "H4"
        L.append(f"| {p} | {f(power(Dk, td[keep]))} | {f(power(H4k, t4[k4]))} | {f(power(H4k, ie[k4]))} | "
                 f"{f(power(Dk, agree[keep]))} |")
        print(p, flush=True)
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
