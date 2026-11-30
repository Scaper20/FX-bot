"""Spec v55 (docs/spec-v55-news-days.md): do high-impact news releases help or hurt the trades?

    python -m backtest.news_v55        -> backtest/reports/news_v55.md
Calendar: data/news/high_impact_2022_2026.csv (date, event, currency, time, tz) from the official Fed / BLS / BoE / ECB
schedules (read 30 Nov 2026). Trades: the spec v47 live-scanner replay.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

OUT = ROOT / "backtest" / "out"
CAL = ROOT / "data" / "news" / "high_impact_2022_2026.csv"
REPORT = ROOT / "backtest" / "reports" / "news_v55.md"
NAMES = {"crt": "CRT", "smc_ob": "Order block", "irl_erl": "IRL/ERL", "toni": "Toni", "lingard": "Lingard",
         "ore_poi": "Ore's model"}
HOUR = pd.Timedelta("1h")


def calendar() -> pd.DataFrame:
    c = pd.read_csv(CAL)
    c["t"] = [pd.Timestamp(f"{d} {t}").tz_localize(z).tz_convert("UTC") for d, t, z in zip(c["date"], c["time"], c["tz"])]
    c["ny_date"] = [t.tz_convert("America/New_York").date() for t in c["t"]]
    return c


def currencies(pair: str) -> set:
    a, b = pair[:3], pair[3:]
    return {"USD"} if a in ("XAU", "XAG") else {a, b}


def flags(tr: pd.DataFrame, cal: pd.DataFrame) -> pd.DataFrame:
    tr = tr.copy()
    fill = pd.to_datetime(tr["fill_time"], utc=True)
    exit_ = pd.to_datetime(tr["exit_time"], utc=True)
    seen = pd.to_datetime(tr["first_seen"], utc=True)
    during, newsday, pre2h, which = [], [], [], []
    for pair, f, x, s in zip(tr["pair"], fill, exit_, seen):
        ev = cal[cal["currency"].isin(currencies(pair))]
        t = ev["t"]
        hit = ev[(t > f) & (t <= x)]
        during.append(len(hit) > 0)
        which.append(";".join(sorted(set(hit["event"]))))
        newsday.append(bool((ev["ny_date"] == s.tz_convert("America/New_York").date()).any()))
        pre2h.append(bool(((t > f) & (t <= f + 2 * HOUR)).any()))
    tr["news_during"], tr["news_day"], tr["news_2h"], tr["events"] = during, newsday, pre2h, which
    return tr


def st(g):
    return {"n": len(g), "win": (g["R"] > 0).mean() * 100 if len(g) else np.nan,
            "avg": g["R"].mean() if len(g) else np.nan, "tot": g["R"].sum() if len(g) else 0.0}


def welch(a, b):
    if len(a) < 2 or len(b) < 2:
        return np.nan
    se = np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return (a.mean() - b.mean()) / se if se > 0 else np.nan


def report() -> int:
    d = pd.read_csv(OUT / "v47_trades_replay.csv")
    d = d[d["order_placed"].astype(bool) & (d["status"] == "filled") & d["R"].notna() & d["exit_time"].notna()]
    cal = calendar()
    t = flags(d, cal)
    t.to_csv(OUT / "v55_trades.csv", index=False)
    f = lambda x: f"{x['n']} · {x['win']:.0f}% · {x['avg']:+.2f} · {x['tot']:+.1f}R" if x["n"] else "0"
    L = ["# Spec v55 result: high-impact news and the trades", "",
         f"Spec: `docs/spec-v55-news-days.md` (written before the run). Calendar: {len(cal)} releases "
         f"({', '.join(f'{k} {v}' for k, v in cal['event'].value_counts().items())}), "
         f"{cal['t'].min():%b %Y} - {cal['t'].max():%b %Y}. Trades: live-scanner replay, Jun 2022 - Nov 2026, 8 pairs.",
         "", "Cells: trades · win rate · avg R · total R. t = Welch t against 'no news' (no release during the trade "
         "and not a news day).", "",
         "| Strategy | No news | News during the trade (t) | News day (t) | Filled ≤2h before a release (t) | Verdict |",
         "|---|---|---|---|---|---|"]
    verdicts = {}
    for key in list(NAMES) + ["all"]:
        g = t if key == "all" else t[t["strategy"] == key]
        none = g[~g["news_during"] & ~g["news_day"]]
        cells, tv = [], {}
        for col in ("news_during", "news_day", "news_2h"):
            x = g[g[col]]
            tv[col] = welch(x["R"], none["R"])
            cells.append(f"{f(st(x))} ({tv[col]:+.1f})" if len(x) else "0")
        worst, best = min(tv["news_during"], tv["news_2h"]), max(tv["news_during"], tv["news_2h"])
        v = "hurts" if worst <= -2 else "helps" if best >= 2 else "no measurable effect"
        verdicts[key] = v
        L.append(f"| {'All six' if key == 'all' else NAMES[key]} | {f(st(none))} | " + " | ".join(cells) + f" | {v} |")
    L += ["", "## By release (all strategies, news during the trade)", "", "| Release | Trades | Win | Avg R | Total |",
          "|---|---|---|---|---|"]
    for ev in sorted(cal["event"].unique()):
        x = t[t["events"].str.contains(ev, regex=False, na=False)]
        s = st(x)
        if s["n"]:
            L.append(f"| {ev} | {s['n']} | {s['win']:.0f}% | {s['avg']:+.2f} | {s['tot']:+.1f}R |")
    L += ["", f"**Verdict (all strategies together): {verdicts['all']}.**"]
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    sys.exit(report())
