"""Draw Ore's EUR/USD trade of 1 Dec 2026 (H4 leg from a swept high + M15 sweep order block) from the live candles.
python backtest/chart_ore_trade.py docs/ore_trade_eurusd_2026-12-01"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

D = Path(sys.argv[1] if len(sys.argv) > 1 else "docs/ore_trade_eurusd_2026-12-01")


def load(name):
    rows = [r.split(",") for r in (D / name).read_text().strip().split(";")]
    df = pd.DataFrame(rows, columns=["t", "o", "h", "l", "c"]).astype(float)
    df.index = pd.to_datetime(df.t.astype(int), unit="s", utc=True)
    return df.drop(columns="t")


def candles(ax, df, w=0.6):
    for i, (o, h, l, c) in enumerate(df[["o", "h", "l", "c"]].values):
        col = "#0B7A5A" if c >= o else "#C8473B"
        ax.plot([i, i], [l, h], color=col, lw=0.9)
        ax.add_patch(plt.Rectangle((i - w / 2, min(o, c)), w, max(abs(c - o), 1e-6), color=col))


def xt(ax, df, every, fmt):
    idx = list(range(0, len(df), every))
    ax.set_xticks(idx)
    ax.set_xticklabels([df.index[i].strftime(fmt) for i in idx], fontsize=8, rotation=0)
    ax.set_xlim(-1, len(df) + 1)
    ax.grid(alpha=0.2)


H4, M15 = load("h4.csv"), load("m15.csv")
T = lambda s: pd.Timestamp(s, tz="UTC")  # noqa: E731
H_T, H = T("2026-11-30 08:00"), 1.09255          # H4 high that launched the last down leg
L_T, L = T("2026-11-30 16:00"), 1.08643          # leg low (target)
SW_T, SW = T("2026-12-01 10:30"), 1.09259        # M15 candle that swept H
OB0, OB1 = T("2026-12-01 10:15"), T("2026-12-01 10:30")
ob = M15.loc[OB0:OB1]
ob_lo, ob_hi = ob.l.min(), ob.h.max()
entry = round((ob_lo + ob_hi) / 2, 5)
spread = 0.00008
stop = round(SW + 2 * spread, 5)
risk = stop - entry
rr = (entry - L) / risk

# ---------- H4 ----------
h = H4.loc[T("2026-11-24 00:00"):]
fig, ax = plt.subplots(figsize=(13, 6), dpi=110)
candles(ax, h)
ih, il, isw = h.index.get_loc(H_T), h.index.get_loc(L_T), h.index.get_loc(T("2026-12-01 08:00"))
ax.hlines(H, ih, len(h), color="#0F1B2D", lw=1, ls="--")
ax.text(ih, H + 0.0004, "H = 1.09255 (30 Nov 08:00 H4 high,\nstarted the last down leg)", fontsize=8)
ax.hlines(L, il, len(h), color="#0B7A5A", lw=1, ls="--")
ax.text(il, L - 0.0009, "L = 1.08643 leg low = target", fontsize=8, color="#0B7A5A")
ax.annotate("sweep of H\n1 Dec 10:30 (M15)", (isw, 1.09259), (isw - 5, 1.0985), fontsize=8,
            arrowprops=dict(arrowstyle="->", color="#D99A1E"), color="#D99A1E")
ax.annotate("1 Dec 15:00: 1.08527\n(below L)", (isw + 1, 1.08527), (isw - 6, 1.0848), fontsize=8,
            arrowprops=dict(arrowstyle="->"))
xt(ax, h, 6, "%d %b\n%H:%M")
ax.set_title("EUR/USD H4 (GMT+0): the last down leg came from H; price came back, swept H, and fell to below L")
fig.tight_layout()
fig.savefig(D / "1_h4.png")
plt.close(fig)

# ---------- M15 ----------
m = M15.loc[T("2026-11-30 07:00"):T("2026-12-01 16:00")]
fig, ax = plt.subplots(figsize=(15, 6.5), dpi=110)
candles(ax, m, 0.7)
i_h = m.index.get_loc(T("2026-11-30 09:15"))
i0, i1 = m.index.get_loc(OB0), m.index.get_loc(OB1)
i_cl = m.index.get_loc(T("2026-12-01 10:45"))
i_ret = m.index.get_loc(T("2026-12-01 12:30"))
i_cisd = m.index.get_loc(T("2026-12-01 12:45"))
i_tgt = m.index.get_loc(T("2026-12-01 15:00"))
ax.hlines(H, i_h, len(m), color="#0F1B2D", lw=1, ls="--")
ax.text(i_h + 1, H + 0.00012, "H 1.09255 (M15 high 30 Nov 09:15)", fontsize=8)
ax.add_patch(plt.Rectangle((i0 - 0.5, ob_lo), i_tgt - i0 + 1, ob_hi - ob_lo, color="#D99A1E", alpha=0.18))
ax.text(i0 - 34, ob_hi + 0.00035, f"M15 order block 10:15-10:30\n{ob_lo:.5f}-{ob_hi:.5f}\n(its 10:30 candle swept H)",
        fontsize=8, color="#8a5d00")
ax.hlines(entry, i0, i_tgt + 1, color="#0F1B2D", lw=1)
ax.text(i_tgt + 1.5, entry, f"E {entry:.5f}", fontsize=8, va="center")
ax.hlines(stop, i0, i_tgt + 1, color="#C8473B", lw=1)
ax.text(i_tgt + 1.5, stop + 0.00005, f"S {stop:.5f}", fontsize=8, va="center", color="#C8473B")
ax.hlines(L, m.index.get_loc(L_T), len(m), color="#0B7A5A", lw=1, ls="--")
ax.text(i_tgt + 1.5, L, f"T {L:.5f} (H4 leg low)", fontsize=8, va="center", color="#0B7A5A")
for i, y, s in ((i1, 1.09330, "10:30 sweeps H, closes\nback below (order placed)"), (i_cl, 1.0937, "10:45 high 1.09254\n(fills E)"),
                (i_cisd, 1.08990, "12:45 close 1.09082\n(CISD / MSS)")):
    ax.annotate(s, (i, m.h.iloc[i] if y > H else m.l.iloc[i]), (i - 3, y), fontsize=8,
                arrowprops=dict(arrowstyle="->", lw=0.8))
ax.annotate("15:00 low 1.08527\ntarget hit", (i_tgt, 1.08527), (i_tgt - 9, 1.0853), fontsize=8,
            arrowprops=dict(arrowstyle="->", lw=0.8))
xt(ax, m, 8, "%d %b\n%H:%M")
ax.set_ylim(1.0848, 1.0942)
ax.set_title(f"EUR/USD M15: sweep of H by an M15 order block, sell limit in the block, stop above the sweep, "
             f"target the H4 low ({rr:.1f}R before spread)")
fig.tight_layout()
fig.savefig(D / "2_m15.png")
plt.close(fig)

after_conf = M15.loc[T("2026-12-01 10:45"):]  # order placed at the 10:30 close (the sweep candle closed back below H)
filled = after_conf[after_conf.h >= entry].index[0]
after = M15.loc[filled:]
hit_s = after[after.h >= stop].index.min()
hit_t = after[after.l <= L].index.min()
print(f"OB {ob_lo:.5f}-{ob_hi:.5f} entry {entry:.5f} stop {stop:.5f} target {L:.5f} risk {risk*1e4:.1f} pips "
      f"rr {rr:.2f}; filled {filled}; stop hit {hit_s}; target hit {hit_t}")

# ---------- M15, the corrected reading (spec v72): the block that started the leg had swept an earlier high ----------
m = M15.loc[T("2026-11-30 03:00"):T("2026-12-01 16:00")]
fig, ax = plt.subplots(figsize=(15, 6.5), dpi=110)
candles(ax, m, 0.7)
gi = lambda s: m.index.get_loc(T(s))  # noqa: E731
liq, ob_t, top_t, brk = gi("2026-11-30 04:45"), gi("2026-11-30 09:00"), gi("2026-11-30 09:15"), gi("2026-11-30 09:45")
fill, tgt_t, sl_t = gi("2026-12-01 08:00"), gi("2026-12-01 15:00"), gi("2026-11-30 08:00")
E2, S2, L2 = 1.09143, 1.09255 + 2 * 0.0001, 1.08643
ax.hlines(1.09252, liq, top_t + 1, color="#0F1B2D", lw=1, ls=":")
ax.text(liq - 3, 1.09275, "04:45 high 1.09252 (liquidity)", fontsize=8)
ax.add_patch(plt.Rectangle((ob_t - 0.5, E2), tgt_t - ob_t + 1, 1.09255 - E2, color="#D99A1E", alpha=0.18))
ax.text(ob_t - 10, 1.0935, "order block: 09:00 up candle 1.09143-1.09251;\n09:15 made 1.09255 and swept 1.09252",
        fontsize=8, color="#8a5d00")
ax.hlines(1.09108, sl_t, brk + 2, color="#0F1B2D", lw=0.8, ls="--")
ax.annotate("09:45 closes 1.09015, below the\n08:00 swing low 1.09108 (break)", (brk, 1.09015), (brk + 3, 1.0893),
            fontsize=8, arrowprops=dict(arrowstyle="->", lw=0.8))
for y, s, col in ((E2, f"E {E2:.5f} sell limit at the block's low (yours 1.09136)", "#0F1B2D"),
                  (S2, f"S {S2:.5f} (yours 1.09273)", "#C8473B"), (L2, f"T {L2:.5f} leg low (yours 1.08577)", "#0B7A5A")):
    ax.hlines(y, fill - 2, tgt_t + 1, color=col, lw=1)
    ax.text(tgt_t + 1.5, y, s, fontsize=8, va="center", color=col)
ax.hlines(L2, gi("2026-11-30 17:00"), fill - 2, color="#0B7A5A", lw=0.8, ls="--")
ax.annotate("1 Dec 08:00 first return\nto the block: filled", (fill, 1.09144), (fill - 14, 1.0937), fontsize=8,
            arrowprops=dict(arrowstyle="->", lw=0.8))
ax.annotate("high 1.09259, stop not hit", (gi("2026-12-01 10:30"), 1.09259), (gi("2026-12-01 10:30") - 6, 1.0940),
            fontsize=8, arrowprops=dict(arrowstyle="->", lw=0.8))
ax.annotate("15:00 low 1.08527: target", (tgt_t, 1.08527), (tgt_t - 12, 1.0852), fontsize=8,
            arrowprops=dict(arrowstyle="->", lw=0.8))
xt(ax, m, 8, "%d %b\n%H:%M")
ax.set_ylim(1.0848, 1.0944)
ax.set_title("EUR/USD M15 (GMT+0), your actual entry: sell the return to the block that swept liquidity and started "
             f"the leg ({(E2 - L2) / (S2 - E2):.1f}R before spread)")
fig.tight_layout()
fig.savefig(D / "3_m15_origin_block.png")
plt.close(fig)
