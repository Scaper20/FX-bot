"""Example trades of the two spec v74b leads, drawn on H1: (1) order-block zones only, limit at the zone, H4-leg target;
(2) M5 shift entry, H4-leg target, D1 agrees + weekly not against. Two target hits and two full losses each, 2025-26
where available (else 2022-26), picked at random with a fixed seed (not chosen by eye).

    python -m backtest.chart_v74 docs/v74_examples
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
from backtest.inducement_v74 import NEW, ORIGINAL, load  # noqa: E402

OUT = ROOT / "backtest" / "out"
GREEN, RED, AMBER, INK, BLUE = "#0B7A5A", "#C8473B", "#D99A1E", "#0F1B2D", "#3B6FB6"
LEADS = {"1_ob_zones": ("Lead 1: order-block zones only, limit at the H1 zone, H4-leg target",
                        lambda d: (d.variant == "OB zones only") & (d.entry_type == "zone") & (d.target_type == "leg")),
         "2_m5_shift": ("Lead 2: M5 shift entry, H4-leg target, daily agrees + weekly not against",
                        lambda d: (d.variant == "M5 shift") & (d.target_type == "leg") & (d.d1 == 1) & (d.wk >= 0))}


def pick(g):
    out = []
    for k, pool in enumerate((g[g["hit"] == 1], g[g["R"] <= -0.95])):
        used = set()
        for _, r in pool.sample(frac=1, random_state=21 + k).iterrows():
            if r["pair"] not in used:
                out.append(r)
                used.add(r["pair"])
            if len(used) == 2:
                break
    return out


def candles(ax, df):
    for i, (o, h, l, c) in enumerate(df[["open", "high", "low", "close"]].values):
        col = GREEN if c >= o else RED
        ax.plot([i, i], [l, h], color=col, lw=0.6)
        ax.add_patch(plt.Rectangle((i - 0.35, min(o, c)), 0.7, max(abs(c - o), 1e-9), color=col))


def draw(ax, r, H1):
    d = int(r["dir"])
    t = H1.index.as_unit("ns").asi8
    ix = lambda v: min(len(t) - 1, int(np.searchsorted(t, int(v), side="right")) - 1)  # noqa: E731
    ls, ind, z, od, f = (ix(r[k]) for k in ("t_leg_start", "t_ind", "t_zone", "t_order", "time"))
    hi_, lo_ = H1["high"].to_numpy(float), H1["low"].to_numpy(float)
    end = ix(int(r["time"]) + pd.Timedelta("5D").value)
    ex, why = end, "time"
    for x in range(f, end + 1):
        hit_s = lo_[x] <= r["stop"] if d == 1 else hi_[x] >= r["stop"]
        hit_t = hi_[x] >= r["tgt"] if d == 1 else lo_[x] <= r["tgt"]
        if hit_s:
            ex, why = x, "stop"
            break
        if hit_t:
            ex, why = x, "target"
            break
    a, b = max(0, ls - 6), min(len(t), ex + 8)
    w = H1.iloc[a:b]
    candles(ax, w)
    X = lambda i: i - a  # noqa: E731
    leg_lo, leg_hi, eq = r["leg_lo"], r["leg_hi"], r["eq"]
    ax.add_patch(plt.Rectangle((X(ls) - 0.5, min(leg_lo, leg_hi)), X(od) - X(ls) + 1, abs(leg_hi - leg_lo),
                               fill=False, ec=BLUE, lw=0.9, ls="--"))
    ax.hlines(eq, X(ls), X(od) + 1, color=BLUE, lw=0.9, ls=":")
    ax.text(X(ls), eq, " H4 leg 50%", fontsize=7, color=BLUE, va="bottom")
    ax.hlines(r["ind"], X(ind), X(f), color=INK, lw=0.9, ls=":")
    ax.plot(X(ind), r["ind"], marker="^" if d == 1 else "v", color=RED, ms=7, ls="none")
    ax.text(X(ind), r["ind"], " inducement (premium)" if d == 1 else " inducement (discount)", fontsize=7,
            va="top" if d == 1 else "bottom")
    zlo, zhi = sorted((r["zone_bot"], r["zone_top"]))
    ax.add_patch(plt.Rectangle((X(z) - 0.5, zlo), X(f) - X(z) + 1, zhi - zlo, color=AMBER, alpha=0.25, lw=0))
    ax.text(X(z), zhi if d == -1 else zlo, f" H1 {r['zone_kind']}", fontsize=7, color="#8a5d00",
            va="bottom" if d == -1 else "top")
    for y, col, s in ((r["entry"], INK, "E"), (r["stop"], RED, "S"), (r["tgt"], GREEN, "T")):
        ax.hlines(y, X(od), X(ex) + 2, color=col, lw=1)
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
    filled = pd.Timestamp(int(r["time"]), tz="UTC").strftime("%d %b %Y %H:%M")
    ax.set_title(f"{r['pair']} {'buy' if d == 1 else 'sell'} · filled {filled} · E {r['entry']:.5g} "
                 f"S {r['stop']:.5g} T {r['tgt']:.5g} · {r['rr']:.1f}R planned · {res}: {r['R']:+.2f}R", fontsize=8.5)
    return {"pair": r["pair"], "dir": "buy" if d == 1 else "sell", "zone": r["zone_kind"],
            "fill": f"{pd.Timestamp(int(r['time']), tz='UTC'):%Y-%m-%d %H:%M}", "entry": r["entry"], "stop": r["stop"],
            "target": r["tgt"], "rr": round(r["rr"], 2), "R": round(r["R"], 2), "result": res}


def main(outd: Path) -> int:
    outd.mkdir(parents=True, exist_ok=True)
    allp = list(sum(ORIGINAL.values(), ())) + list(NEW)
    d = pd.concat([pd.read_csv(OUT / f"v74b_{p}.csv") for p in allp], ignore_index=True)
    t25 = pd.Timestamp("2025-01-01", tz="UTC").value
    cache, notes = {}, []
    for key, (name, sel) in LEADS.items():
        g = d[sel(d)]
        recent = g[g["time"] >= t25]
        use, period = (recent, "2025-26") if len(pick(recent)) == 4 else (g, "2022-26")
        fig, axes = plt.subplots(2, 2, figsize=(20, 11.5), dpi=105)
        for ax, r in zip(axes.flat, pick(use)):
            if r["pair"] not in cache:
                cache[r["pair"]] = load(r["pair"])[2]["H1"]
            notes.append({"lead": name, **draw(ax, r, cache[r["pair"]])})
        fig.suptitle(f"{name}: two target hits (top), two full losses (bottom), {period}, picked at random. All "
                     f"{len(g)} trades on 24 markets: {(g['R'] > 0).mean() * 100:.0f}% winners, {g['R'].mean():+.2f}R "
                     "a trade.", fontsize=10.5)
        fig.text(0.5, 0.005, "blue dashed box = the H4 leg (start -> end), dotted = its 50% · red triangle + dotted line "
                 "= the H1 inducement (liquidity) · amber = the H1 zone beyond it · E entry, S stop, T target (H4 leg "
                 "end) · black triangle = fill · dot = exit · H1 candles, GMT+0", ha="center", fontsize=8.5)
        fig.tight_layout(rect=(0, 0.02, 1, 0.96))
        fig.savefig(outd / f"{key}.png")
        plt.close(fig)
    pd.DataFrame(notes).to_csv(outd / "examples.csv", index=False)
    print(pd.DataFrame(notes).to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1] if len(sys.argv) > 1 else "docs/v74_examples")))
