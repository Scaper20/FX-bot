"""Draw Ore's Concept Lab drawings on top of the scanner's reading, one PNG per answered example with shapes/notes."""
import json, glob, os, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
SP = sys.argv[1] if len(sys.argv) > 1 else "docs/concept_lab/round1"
D = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "concept_lab", "data.json")))
ex = {e["id"]: (c, e) for c in D["concepts"] for e in c["examples"]}
rv = {r["id"]: r for r in D["reversals"]}
COL = {"bull": "#0B7A5A", "bear": "#C8473B", "zone": "#D99A1E", "liq": "#2D6CB0", "struct": "#6B4FBF", "info": "#5B6575", "ink": "#0F1B2D"}
def candles(ax, cs):
    for i, (t, o, h, l, c) in enumerate(cs):
        col = "#0B7A5A" if c >= o else "#C8473B"
        ax.plot([i, i], [l, h], color=col, lw=0.6, alpha=0.6); ax.add_patch(plt.Rectangle((i - .3, min(o, c)), .6, max(abs(c - o), 1e-9), color=col, alpha=0.6))
def scanner(ax, marks):
    for m in marks:
        col = COL.get(m["c"], "#888")
        if m["t"] == "box": ax.add_patch(plt.Rectangle((m["x0"] - .5, m["y0"]), m["x1"] - m["x0"] + 1, m["y1"] - m["y0"], fill=False, ec=col, lw=1, ls=":"))
        elif m["t"] in ("line", "hline"):
            y0 = m.get("y", m.get("y0")); y1 = m.get("y", m.get("y1")); ax.plot([m["x0"], m["x1"]], [y0, y1], color=col, lw=1, ls=":")
            if m.get("label"): ax.text(m["x1"], y1, m["label"], fontsize=6, color=col)
        elif m["t"] == "dot": ax.plot(m["x"], m["y"], "o", color=col, ms=3, alpha=.7)
def mine(ax, shapes, n):
    for s in shapes:
        col = COL.get(s.get("c"), "#000"); P = s["p"]
        if s["k"] in ("line", "arrow") and len(P) > 1: ax.plot([P[0][0], P[1][0]], [P[0][1], P[1][1]], color=col, lw=2.2)
        elif s["k"] == "hline": ax.plot([P[0][0], n], [P[0][1]] * 2, color=col, lw=2.2, ls="--")
        elif s["k"] == "box" and len(P) > 1: ax.add_patch(plt.Rectangle((min(P[0][0], P[1][0]), min(P[0][1], P[1][1])), abs(P[1][0] - P[0][0]), abs(P[1][1] - P[0][1]), fill=False, ec=col, lw=2.2))
        elif s["k"] == "pen": ax.plot([q[0] for q in P], [q[1] for q in P], color=col, lw=2)
        elif s["k"] == "mark": ax.plot(P[0][0], P[0][1], "x", color=col, ms=10, mew=2.5)
        elif s["k"] == "text": ax.text(P[0][0], P[0][1], s.get("text", ""), fontsize=9, color=col, weight="bold")
        elif s["k"] == "start": ax.plot(P[0][0], P[0][1], "o", mfc="none", mec=col, ms=12, mew=2.5)
        elif s["k"] == "confirm": ax.axvline(P[0][0], color=col, lw=1.8, ls="--")
out = []
for f in sorted(glob.glob(SP + "/lab/concepts/*.json")) + sorted(glob.glob(SP + "/lab/reversals/*.json")):
    d = json.load(open(f)); d = d.get("data", d); k = os.path.basename(f)[:-5]
    if not d.get("shapes") and not d.get("note") and "rev" not in k: continue
    if k in ex: c, e = ex[k]; title = f"{k} · {c['name']} · {e['pair']} {e['tf']} · verdict {d.get('verdict')} · {d.get('note','')[:90]}"; marks = e["marks"]; cs = e["candles"]
    else: e = rv[k]; cs = e["candles"]; title = f"{k} · reversal · {e['pair']} {e['tf']} · {d.get('note','')[:90]}"
    marks = e["marks"] if k in ex else [{"t": "line", "x0": s["broken"], "x1": s["j"], "y0": s["level"], "y1": s["level"], "c": "struct" if s["kind"] == "MSS" else "info", "label": s["kind"]} for s in e["scanner"]] + \
        [{"t": "dot", "x": s["start"], "y": s["start_y"], "c": "struct"} for s in e["scanner"] if s["kind"] == "MSS" and s["start"] >= 0]
    fig, ax = plt.subplots(figsize=(13, 5), dpi=90); candles(ax, cs); scanner(ax, marks); mine(ax, d.get("shapes", []), len(cs))
    ax.set_xlim(-1, len(cs) + 1); ax.set_title(title, fontsize=8.5); ax.grid(alpha=.15)
    fig.tight_layout(); p = f"{SP}/ov_{k}.png"; fig.savefig(p); plt.close(fig); out.append(p)
print(len(out))
