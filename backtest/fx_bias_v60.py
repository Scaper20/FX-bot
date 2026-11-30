"""Spec v60 addendum 1: on currency pairs, drop the D1/H4 trend part of each strategy's bias, or reverse it.
Judged on FX only (sets GBP/USD; EUR/USD; the five other pairs) with the v60 rule. Data: backtest/out/v60_*.csv.

    python -m backtest.fx_bias_v60      -> backtest/reports/fx_bias_v60.md
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.deep_v60 import NAMES, live_mask, stats  # noqa: E402

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "fx_bias_v60.md"
FX = {"GBP/USD": ("GBPUSD",), "EUR/USD": ("EURUSD",), "other 5": ("USDCHF", "GBPAUD", "AUDJPY", "EURNZD", "EURCAD")}


def mask(g, key, how):
    d = g["dir"]
    rng = ~g["ranging"].astype(bool)
    ses = g["session"].astype(bool) if key == "lingard" else True
    if how == "none":
        b = (g["ie4"] == d) if key == "irl_erl" else True
    else:                                                 # reversed: against the D1 trend
        b = ((g["ie4"] == d) if key == "irl_erl" else True) & (g["d1"] == -d)
    return b & rng & ses


def main():
    d = pd.concat([pd.read_csv(OUT / f"v60_{p}.csv") for ps in FX.values() for p in ps], ignore_index=True)
    d["tag"] = d["tag"].fillna("")
    d = d[(d["struct"] == "live") & (d["tag"] == "") & d["R"].notna()]
    d["set"] = d["pair"].map({p: s for s, ps in FX.items() for p in ps})
    d["year"] = pd.to_datetime(d["t_dec"], unit="ns", utc=True).dt.year
    f = lambda x: f"{x['n']} · {x['avg']:+.2f} · {x['tot']:+.1f}" if x["n"] else "0"
    L = ["# Spec v60 addendum 1: the trend bias on currency pairs", "",
         "Currency pairs only, Nov 2021 (Twelve Data pairs mid-2022) - Nov 2026, after spread. Cells: trades · avg R · "
         "total R. Pass = the v60 rule on these three sets.", "",
         "| Strategy | Bias | GBP/USD | EUR/USD | Other 5 | Before 2024 | From 2024 | All | Pass |", "|---|---|---|---|---|---|---|---|---|"]
    passes = []
    for key in NAMES:
        g = d[d["strategy"] == key]
        base = g[live_mask(g, key)]
        for how, lab in (("live", "live (with the trend)"), ("none", "no trend bias"), ("rev", "against the D1 trend")):
            new = base if how == "live" else g[mask(g, key, how)]
            cells = [stats(new[new["set"] == k]) for k in FX] + [stats(new[new["year"] < 2024]),
                                                                  stats(new[new["year"] >= 2024]), stats(new)]
            ok = ""
            if how != "live":
                A, B = stats(base), stats(new)
                p = all(stats(new[new["set"] == k])["n"] >= 20 and stats(new[new["set"] == k])["avg"]
                        >= stats(base[base["set"] == k])["avg"] for k in FX)
                p &= all(stats(new[m(new)])["avg"] >= stats(base[m(base)])["avg"]
                         for m in (lambda x: x["year"] < 2024, lambda x: x["year"] >= 2024))
                p &= B["avg"] - A["avg"] >= 0.05 and B["tot"] >= A["tot"]
                ok = "**YES**" if p else "no"
                if p:
                    passes.append(f"{NAMES[key]}: {lab}")
            L.append(f"| {NAMES[key] if how == 'live' else ''} | {lab} | " + " | ".join(f(x) for x in cells) + f" | {ok} |")
    L += ["", "**Passes:** " + (", ".join(passes) if passes else "none")]
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
