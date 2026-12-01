"""Example trades of spec v73 on H1: discount pullbacks (Ore's rule), premium pullbacks (inducement) and version B.
Two target hits and two full losses per version, 2025-26 where available (else 2022-26), from the 9 original markets,
picked at random with a fixed seed (not chosen by eye).

    python -m backtest.chart_v73 docs/v73_examples
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.everyleg_v73 import ORIGINAL, bull_arrays, load  # noqa: E402

OUT = ROOT / "backtest" / "out"
PAIRS = sum(ORIGINAL.values(), ())
GREEN, RED, AMBER, INK, BLUE = "#0B7A5A", "#C8473B", "#D99A1E", "#0F1B2D", "#3B6FB6"
VERSIONS = {"1_discount": ("Valid pullback: buys into discount, sells into premium (your rule, primary)", lambda d: (d.version == "A") & (d.pd == "discount")),
            "2_premium": ("Inducement pullback: buys stay in premium, sells stay in discount", lambda d: (d.version == "A") & (d.pd == "premium")),
            "3_versionB": ("Version B (inducement pullbacks don't move the protected swing)", lambda d: d.version == "B")}


def pick(g):
    out = []
    for k, pool in enumerate((g[g["hit"] == 1], g[g["R"] <= -0.95])):
        used = set()
        for _, r in pool.sample(frac=1, random_state=11 + k).iterrows():
            if r["pair"] not in used:
                out.append(r)
                used.add(r["pair"])
            if len(used) == 2:
                break
    return out


def candles(ax, df):
    for i, (o, h, l, c) in enumerate(df[["open", "high", "low", "close"]].values):
        col = GREEN if c >= o else RED
        ax.plot([i, i], [l, h], color=col, lw=0.7)
        ax.add_patch(plt.Rectangle((i - 0.35, min(o, c)), 0.7, max(abs(c - o), 1e-9), color=col))


def draw(ax, r, F):
    d = int(r["dir"])
    t = F.index.as_unit("ns").asi8
    ix = lambda v: int(np.searchsorted(t, int(v)))  # noqa: E731
    pl, br, hl, j, z, f = (ix(r[k]) for k in ("t_prev_low", "t_broken", "t_hl", "t_bos", "t_zone", "t_fill"))
    o, h, l, c, *_ = bull_arrays(F, d)
    sg = 1.0 if d == 1 else -1.0
    st, tg = sg * r["stop"], sg * r["tgt"]
    end = int(np.searchsorted(t, t[f] + pd.Timedelta("5D").value))
    ex, why = min(end, len(t) - 1), "time"
    for x in range(f, min(end, len(t))):
        if l[x] <= st:
            ex, why = x, "stop"
            break
        if h[x] >= tg:
            ex, why = x, "target"
            break
    a, b = max(0, pl - 8), min(len(t), ex + 8)
    w = F.iloc[a:b]
    candles(ax, w)
    X = lambda i: i - a  # noqa: E731
    prev_low = sg * l[pl]
    leg_hi = r["leg_hi_broken"]
    # the previous leg (prev low -> broken high) with its 50% line
    ax.add_patch(plt.Rectangle((X(pl) - 0.5, min(prev_low, leg_hi)), X(j) - X(pl) + 1, abs(leg_hi - prev_low),
                               fill=False, ec=BLUE, lw=0.9, ls="--"))
    ax.hlines(r["eq"], X(pl), X(j) + 1, color=BLUE, lw=0.9, ls=":")
    ax.text(X(pl), r["eq"], " 50%", fontsize=7, color=BLUE, va="bottom")
    ax.text(X(pl), prev_low, " leg start", fontsize=7, color=BLUE, va="top" if d == 1 else "bottom")
    ax.hlines(leg_hi, X(br), X(j) + 1, color=INK, lw=0.9)
    ax.plot(X(j), w["close"].iloc[j - a], marker="x", color=INK, ms=7)
    ax.text(X(j), leg_hi, " BOS", fontsize=7, va="bottom" if d == 1 else "top")
    ax.plot(X(hl), r["hl"], marker="^" if d == 1 else "v", color=AMBER if r["pd"] != "premium" else RED, ms=7,
            ls="none")
    # pd is stored in buy terms: "discount" = valid pullback. For a sell the valid pullback is in premium.
    lab = ({"discount": "HL in discount (valid)", "premium": "HL in premium (inducement)", "new valid HL": "valid HL",
            "older valid HL": "older valid HL"} if d == 1 else
           {"discount": "LH in premium (valid)", "premium": "LH in discount (inducement)", "new valid HL": "valid LH",
            "older valid HL": "older valid LH"})[r["pd"]]
    ax.text(X(hl), r["hl"], f" {lab}", fontsize=7, va="top" if d == 1 else "bottom")
    ax.add_patch(plt.Rectangle((X(z) - 0.5, min(r["entry"], r["hl"])), X(f) - X(z) + 1, abs(r["entry"] - r["hl"]),
                               color=AMBER, alpha=0.22, lw=0))
    for y, col, s in ((r["entry"], INK, "E"), (r["stop"], RED, "S"), (r["tgt"], GREEN, "T")):
        ax.hlines(y, X(j), X(ex) + 2, color=col, lw=1)
        ax.text(X(ex) + 2.5, y, s, fontsize=8, color=col, va="center")
    ax.plot(X(f), r["entry"], marker="^" if d == 1 else "v", color=INK, ms=8)
    ax.plot(X(ex), {"stop": r["stop"], "target": r["tgt"]}.get(why, w["close"].iloc[ex - a]), marker="o",
            color={"stop": RED, "target": GREEN}.get(why, INK), ms=7)
    step = max(1, (b - a) // 8)
    ax.set_xticks(range(0, b - a, step))
    ax.set_xticklabels([w.index[i].strftime("%d %b\n%H:%M") for i in range(0, b - a, step)], fontsize=7)
    ax.tick_params(axis="y", labelsize=7)
    ax.grid(alpha=0.15)
    res = "target" if r["hit"] == 1 else "stop"
    ax.set_title(f"{r['pair']} {'buy' if d == 1 else 'sell'} H1 · filled "
                 f"{pd.Timestamp(int(r['t_fill']), tz='UTC'):%d %b %Y %H:%M} · {r['rr']:.1f}R planned · {res}: "
                 f"{r['R']:+.2f}R after spread", fontsize=9)
    return {"pair": r["pair"], "dir": "buy" if d == 1 else "sell", "pullback": r["pd"],
            "fill": f"{pd.Timestamp(int(r['t_fill']), tz='UTC'):%Y-%m-%d %H:%M}", "entry": r["entry"],
            "stop": r["stop"], "target": r["tgt"], "rr": round(r["rr"], 2), "R": round(r["R"], 2), "result": res}


def main(outd: Path) -> int:
    outd.mkdir(parents=True, exist_ok=True)
    d = pd.concat([pd.read_csv(OUT / f"v73_{p}.csv") for p in PAIRS], ignore_index=True)
    d = d[d["tf"] == "H1"]
    t25 = pd.Timestamp("2025-01-01", tz="UTC").value
    cache, notes = {}, []
    for key, (name, sel) in VERSIONS.items():
        g = d[sel(d)]
        recent = g[g["t_fill"] >= t25]
        use, period = (recent, "2025-26") if len(pick(recent)) == 4 else (g, "2022-26")
        picks = pick(use)
        fig, axes = plt.subplots(2, 2, figsize=(20, 11.5), dpi=105)
        for ax, r in zip(axes.flat, picks):
            if r["pair"] not in cache:
                cache[r["pair"]] = load(r["pair"])[2]["H1"]
            notes.append({"version": name, **draw(ax, r, cache[r["pair"]])})
        fig.suptitle(f"{name}: two target hits (top), two full losses (bottom), {period}, picked at random. All "
                     f"{len(g)} H1 trades of this version on the 9 original markets: {(g['R'] > 0).mean() * 100:.0f}% "
                     f"winners, {g['R'].mean():+.2f}R a trade.", fontsize=10.5)
        fig.text(0.5, 0.005, "blue dashed box = the previous leg (leg start -> broken high), dotted = its 50% "
                 "(buys: below = discount; sells: above = premium) · x = BOS close · triangle = the HL/LH that launched the break · amber = "
                 "order block · E entry, S stop, T target (leg high at the fill) · dot = exit · times GMT+0",
                 ha="center", fontsize=8.5)
        fig.tight_layout(rect=(0, 0.02, 1, 0.96))
        fig.savefig(outd / f"{key}.png")
        plt.close(fig)
    pd.DataFrame(notes).to_csv(outd / "examples.csv", index=False)
    print(pd.DataFrame(notes).to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1] if len(sys.argv) > 1 else "docs/v73_examples")))
