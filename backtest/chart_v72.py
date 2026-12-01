"""Example trades of spec v72 (order-block entry), v72c (FVG entry) and v72d (FVG + D1 trend + London/NY), drawn on
the M15 candles they were found on. Two target hits and two full losses per version, 2025-26, GBP/USD / gold / EUR/USD,
picked at random with a fixed seed (not chosen by eye).

    python -m backtest.chart_v72 docs/v72_examples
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
from backtest.obreturn_v72 import _arrays, in_session, load_pair, swing_highs  # noqa: E402

OUT = ROOT / "backtest" / "out"
PAIRS = ("GBPUSD", "XAUUSD", "EURUSD")
GREEN, RED, AMBER, INK, BLUE = "#0B7A5A", "#C8473B", "#D99A1E", "#0F1B2D", "#3B6FB6"


def trades():
    ob = pd.concat([pd.read_csv(OUT / f"v72_{p}.csv") for p in PAIRS])
    fv = pd.concat([pd.read_csv(OUT / f"v72c_{p}.csv") for p in PAIRS])
    d1 = fv[fv["variant"] == "fvg + D1 trend"]
    sets = {"v72  order-block entry": ob[ob["variant"] == "base"],
            "v72c FVG entry": fv[fv["variant"] == "fvg near edge (v72c)"],
            "v72d FVG + daily trend + London/NY": d1[d1["t_fill"].map(in_session)]}
    t25 = pd.Timestamp("2025-01-01", tz="UTC").value
    out = {}
    for name, g in sets.items():
        g = g[g["t_fill"] >= t25]
        wins, losses = g[g["hit"] == 1], g[g["R"] <= -0.95]
        pick = []
        for k, pool in enumerate((wins, losses)):
            used = set()
            for _, r in pool.sample(frac=1, random_state=7 + k).iterrows():   # different pairs where possible
                if r["pair"] not in used:
                    pick.append(r)
                    used.add(r["pair"])
                if len(used) == 2:
                    break
        out[name] = (pick, g)
    return out


def candles(ax, df, x0=0):
    for i, (o, h, l, c) in enumerate(df[["open", "high", "low", "close"]].values):
        col = GREEN if c >= o else RED
        ax.plot([x0 + i, x0 + i], [l, h], color=col, lw=0.7)
        ax.add_patch(plt.Rectangle((x0 + i - 0.35, min(o, c)), 0.7, max(abs(c - o), 1e-9), color=col))


def draw(ax, r, F, sp):
    d = int(r["dir"])
    M = F["M15"]
    t = M.index.as_unit("ns").asi8
    ix = lambda v: int(np.searchsorted(t, int(v)))  # noqa: E731
    top, zone, brk, order, fill, low = (ix(r[k]) for k in ("t_top", "t_zone", "t_break", "t_order", "t_fill", "t_low"))
    order -= 1                                                   # t_order is the order candle's close
    # exit on the M15 candles (stop first if both in one candle), max 3 days; R in the label is the 1-minute result
    o_, h_, l_, c_, mo, _ = _arrays(M, d)
    sg = 1.0 if d == -1 else -1.0
    e, s, tg = sg * r["entry"], sg * r["stop"], sg * r["tgt"]
    end = int(np.searchsorted(t, t[fill] + pd.Timedelta("3D").value))
    ex, why = end, "time"
    for x in range(fill, min(end, len(t))):
        if h_[x] >= s:
            ex, why = x, "stop"
            break
        if l_[x] <= tg:
            ex, why = x, "target"
            break
    # the earlier swing high the top took (bear space)
    sh = swing_highs(h_, 2)
    prev = [x for x in np.flatnonzero(sh[max(0, top - 40):top]) + max(0, top - 40)
            if h_[x] < h_[top] and (x + 1 >= top or h_[x + 1:top].max() <= h_[x])]
    swept = prev[-1] if prev else None
    a = max(0, min(top, swept if swept is not None else top) - 25)
    b = min(len(t), ex + 10)
    w = M.iloc[a:b]
    candles(ax, w)
    X = lambda i: i - a  # noqa: E731
    zlo, zhi = sorted((r["zone_lo"], r["zone_hi"]))
    ax.add_patch(plt.Rectangle((X(zone) - 0.5, zlo), X(fill) - X(zone) + 1, zhi - zlo, color=AMBER, alpha=0.2, lw=0))
    ax.text(X(zone), zhi if d == -1 else zlo, " block", fontsize=7, color="#8a5d00",
            va="bottom" if d == -1 else "top")
    if swept is not None:
        lv = sg * h_[swept]
        ax.hlines(lv, X(swept), X(top) + 1, color=INK, lw=0.8, ls=":")
        ax.text(X(swept), lv, " liquidity", fontsize=7, va="bottom" if d == -1 else "top")
    ax.hlines(r["swing_low"], X(brk) - 12, X(brk) + 1, color=INK, lw=0.7, ls="--")
    ax.plot(X(brk), M["close"].iloc[brk], marker="x", color=INK, ms=6)
    if "gap_lo" in r and pd.notna(r.get("gap_lo")):
        glo, ghi = sorted((r["gap_lo"], r["gap_hi"]))
        g0 = ix(r["t_gap"])
        ax.add_patch(plt.Rectangle((X(g0) - 0.5, glo), X(fill) - X(g0) + 1, ghi - glo, color=BLUE, alpha=0.22, lw=0))
        ax.text(X(g0) + 2, ghi if d == -1 else glo, " FVG", fontsize=7, color=BLUE, va="bottom" if d == -1 else "top")
    for y, col, lab in ((r["entry"], INK, "E"), (r["stop"], RED, "S"), (r["tgt"], GREEN, "T")):
        ax.hlines(y, X(order), X(ex) + 2, color=col, lw=1)
        ax.text(X(ex) + 2.5, y, lab, fontsize=8, color=col, va="center")
    ax.hlines(r["L"], X(low), X(order), color=GREEN, lw=0.7, ls="--")
    ax.plot(X(fill), r["entry"], marker="v" if d == -1 else "^", color=INK, ms=8)
    ax.plot(X(ex), {"stop": r["stop"], "target": r["tgt"]}.get(why, M["close"].iloc[ex]), marker="o",
            color={"stop": RED, "target": GREEN}.get(why, INK), ms=7)
    step = max(1, (b - a) // 8)
    ax.set_xticks(range(0, b - a, step))
    ax.set_xticklabels([w.index[i].strftime("%d %b\n%H:%M") for i in range(0, b - a, step)], fontsize=7)
    ax.tick_params(axis="y", labelsize=7)
    ax.grid(alpha=0.15)
    side = "sell" if d == -1 else "buy"
    res = "target" if r["hit"] == 1 else ("stop" if r["R"] <= -0.95 else "time exit")
    ax.set_title(f"{r['pair']} {side} · filled {pd.Timestamp(int(r['t_fill']), tz='UTC'):%d %b %Y %H:%M} · "
                 f"{r['rr']:.1f}R planned · {res}: {r['R']:+.2f}R after spread", fontsize=9)
    return {"pair": r["pair"], "side": side, "fill": f"{pd.Timestamp(int(r['t_fill']), tz='UTC'):%Y-%m-%d %H:%M}",
            "entry": r["entry"], "stop": r["stop"], "target": r["tgt"], "rr": round(r["rr"], 2),
            "R": round(r["R"], 2), "result": res, "bars_top_to_fill": fill - top}


def main(outd: Path) -> int:
    outd.mkdir(parents=True, exist_ok=True)
    data = {p: load_pair(p) for p in PAIRS}
    notes = []
    for n, (name, (pick, g)) in enumerate(trades().items(), 1):
        fig, axes = plt.subplots(2, 2, figsize=(20, 11.5), dpi=105)
        for ax, r in zip(axes.flat, pick):
            sp, _, F = data[r["pair"]]
            info = draw(ax, r, F, sp)
            notes.append({"version": name, **info})
        wr = (g["R"] > 0).mean() * 100
        fig.suptitle(f"{name}: two target hits (top) and two full losses (bottom), 2025-26, picked at random. "
                     f"Across all {len(g)} trades of this version on GBP/USD, gold, EUR/USD in 2025-26: "
                     f"{wr:.0f}% winners, {g['R'].mean():+.2f}R a trade.", fontsize=10.5)
        fig.text(0.5, 0.005, "amber = order block (swept the dotted liquidity) · x = close through the swing low (dashed)"
                 " · blue = FVG · triangle = fill · E entry, S stop, T target (leg low, green dashed) · dot = exit · "
                 "times GMT+0", ha="center", fontsize=8.5)
        fig.tight_layout(rect=(0, 0.02, 1, 0.96))
        fig.savefig(outd / f"{n}_{name.split()[0]}.png")
        plt.close(fig)
    pd.DataFrame(notes).to_csv(outd / "examples.csv", index=False)
    print(pd.DataFrame(notes).to_string())
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1] if len(sys.argv) > 1 else "docs/v72_examples")))
