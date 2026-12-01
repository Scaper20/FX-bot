"""Draw how the live scanner finds a CRT CISD trigger on real placed trades (engine functions). python backtest/chart_cisd.py docs/cisd_examples"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path("/home/user/crt-scanner")
sys.path.insert(0, str(ROOT))
from backtest.perf_v61 import load_replay  # noqa: E402
from backtest.replay_live import LIVE_N, MKT, load  # noqa: E402
from engine import live as LV  # noqa: E402
from engine import structure as S  # noqa: E402
from engine.setups import Market, _idx_closed_by  # noqa: E402

OUTD = Path(sys.argv[1])
OUTD.mkdir(parents=True, exist_ok=True)
R = load_replay()
R = R[(R.strategy == "crt") & R.order_placed.astype(bool) & (R.status == "filled") & R.option.str.contains("-CISD-")]
picks = []
for pair, tf, dr in (("GBPUSD", "M5", "short"), ("XAUUSD", "M15", "long"), ("EURUSD", "M15", "short"),
                     ("AUDJPY", "M5", "long"), ("XAUUSD", "M5", "short"), ("EURNZD", "M15", "short")):
    g = R[(R.pair == pair) & R.option.str.startswith(tf + "-") & (R.direction == dr)]
    if len(g):
        picks.append(g.iloc[len(g) // 2])
cache = {}
lines = []
for n, r in enumerate(picks, 1):
    pair = r.pair
    sp = MKT[pair]["spread"]
    if pair not in cache:
        cache[pair] = load(pair, pd.Timestamp("2022-06-01", tz="UTC"), False)
    raw, d1 = cache[pair]["frames"], cache[pair]["d1"]
    t = pd.Timestamp(r.first_seen)
    fr = {k: df[df.index < t].iloc[-LIVE_N[k]:] for k, df in raw.items()}
    mkt = Market.from_frames({**fr, "D1_hist": d1}, t)
    c = next(c for c in LV.scan_pair(mkt, pair, sp) if c["id"] == r.id)
    op = next(o for o in c["options"] if o["id"] == r.option)
    etf, mir = op["entry_tf"], c["direction"] == "long"
    E = mkt.view[(etf, mir)]
    so, sc = pd.Timestamp(c["sweep_open"]).value, pd.Timestamp(c["sweep_close"]).value
    e0 = int(np.searchsorted(E.t_open, so, side="left"))
    e_last = _idx_closed_by(E, sc)
    top = e0 + int(np.argmax(E.h[e0:e_last + 1]))
    level, last_up = S.cisd_level(E.o, E.c, top)
    first = last_up
    while first - 1 >= 0 and E.c[first - 1] > E.o[first - 1]:
        first -= 1
    trig = S.first_cisd(E.o, E.c, top, len(E.c))
    dec = max(trig, e_last)
    sg = -1 if mir else 1                                   # back to real prices
    o, c_, h, l = sg * E.o, sg * E.c, (sg * E.h if not mir else -E.l), (sg * E.l if not mir else -E.h)
    lvl = sg * level
    a, b = max(0, e0 - 12), min(len(E.o), dec + 14)
    x = np.arange(a, b)
    fig, ax = plt.subplots(figsize=(13, 6.2), dpi=110)
    ax.axvspan(e0 - 0.5, e_last + 0.5, color="#D99A1E", alpha=0.12, label="C2 (sweep candle) on the entry TF")
    for i in x:
        up = c_[i] >= o[i]
        col = "#0B7A5A" if up else "#C8473B"
        ax.vlines(i, l[i], h[i], color=col, lw=1)
        ax.add_patch(plt.Rectangle((i - 0.33, min(o[i], c_[i])), 0.66, max(abs(c_[i] - o[i]), 1e-9),
                                   facecolor=col, edgecolor=col))
    for i in range(first, last_up + 1):                     # the run of candles that made the top
        ax.add_patch(plt.Rectangle((i - 0.45, l[i]), 0.9, h[i] - l[i], fill=False, edgecolor="#2457C5", lw=2))
    ax.hlines(c["range_high"], a, b, colors="#0F1B2D", linestyles="--", lw=1)
    ax.hlines(c["range_low"], a, b, colors="#0F1B2D", linestyles="--", lw=1)
    ax.text(a + 0.3, c["range_high"], " C1 high", va="bottom", fontsize=8)
    ax.text(a + 0.3, c["range_low"], " C1 low", va="top", fontsize=8)
    ax.hlines(lvl, first - 0.5, trig + 0.5, colors="#2457C5", lw=2.2, label="CISD level = open of the first candle of the run")
    ax.annotate("top" if not mir else "bottom", (top, h[top] if not mir else l[top]),
                xytext=(0, 12 if not mir else -16), textcoords="offset points", ha="center", fontsize=9, color="#7a4a00")
    ax.annotate("CISD close", (trig, c_[trig]), xytext=(18, -26 if not mir else 22), textcoords="offset points",
                arrowprops=dict(arrowstyle="->", color="#2457C5"), color="#2457C5", fontsize=9)
    if dec != trig:
        ax.axvline(dec + 0.5, color="#888", ls=":", lw=1)
        ax.text(dec + 0.6, ax.get_ylim()[1], " order placed when C2 closes", va="top", fontsize=8, color="#555")
    for nm, y, col in (("entry", op["entry"], "#0F1B2D"), ("stop", op["stop"], "#C8473B"), ("target", op["target"], "#0B7A5A")):
        ax.hlines(y, dec + 0.5, b, colors=col, lw=1.3)
        ax.text(b - 0.5, y, f"{nm} ({op['entry_type'] if nm == 'entry' else op['stop_type'] if nm == 'stop' else op['mgmt']})",
                ha="right", va="bottom", fontsize=8, color=col)
    ts = pd.to_datetime(E.t_open[x])
    ticks = x[:: max(1, len(x) // 10)]
    ax.set_xticks(ticks)
    ax.set_xticklabels([pd.Timestamp(E.t_open[i]).strftime("%d %b %H:%M") for i in ticks], fontsize=8, rotation=0)
    ax.set_xlim(a - 1, b)
    ax.set_title(f"{n}. {pair} {c['range_tf']} CRT {c['direction']} · entry TF {etf} · {r.option} · result {r.R:+.2f}R  "
                 f"(times GMT+0)", fontsize=10, loc="left")
    ax.legend(loc="lower left" if not mir else "upper left", fontsize=8)
    ax.grid(alpha=0.15)
    fig.tight_layout()
    f = OUTD / f"cisd_{n}_{pair}_{etf}_{c['direction']}.png"
    fig.savefig(f)
    plt.close(fig)
    run = [pd.Timestamp(E.t_open[i]).strftime("%H:%M") for i in range(first, last_up + 1)]
    lines.append(f"{n}. {pair} {etf} {c['direction']}: C2 {pd.Timestamp(so):%d %b %H:%M}-{pd.Timestamp(sc):%H:%M}, "
                 f"top candle {pd.Timestamp(E.t_open[top]):%H:%M}, run {run[0]}-{run[-1]} ({len(run)} candles), level {lvl:.5g}, "
                 f"CISD close {pd.Timestamp(E.t_open[trig]):%d %b %H:%M} (close {c_[trig]:.5g}), "
                 f"{'inside C2' if trig <= e_last else 'after C2'}, top {top - first + 1 - (top - last_up)} | "
                 f"top-last_up gap {top - last_up}; decision {pd.Timestamp(E.t_close[dec]):%H:%M}; "
                 f"option {r.option} entry {op['entry']:.5g} stop {op['stop']:.5g} R {r.R:+.2f}")
    print(lines[-1], flush=True)
(OUTD / "notes.txt").write_text("\n".join(lines) + "\n")
