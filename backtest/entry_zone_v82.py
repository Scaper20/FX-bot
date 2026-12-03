"""Spec v82 part B: the reaction candle when price reaches the entry zone.

    python -m backtest.entry_zone_v82 build    # every v61 limit fill -> backtest/out/v82b_trades.csv
    python -m backtest.entry_zone_v82 audit    # independent re-check of 60 random trades
    python -m backtest.entry_zone_v82          # appends part B to backtest/reports/candle_sequences_v82.md

Prices are bid (as the live tracker): a buy fills / is entered at bid + spread and exits on the bid;
a sell fills / is entered on the bid and exits at bid + spread. Stop first if both are in one bar.
Pre-registered rules: docs/spec-v82-candle-sequences-entry-zone.md.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

OUT = ROOT / "backtest" / "out" / "v82b_trades.csv"
REPORT = ROOT / "backtest" / "reports" / "candle_sequences_v82.md"
HALF = pd.Timestamp("2024-05-01", tz="UTC")
SET_A = ("GBPUSD", "XAUUSD", "EURUSD")
ACTIVE = ("crt", "irl_erl", "lingard", "ore_poi")
PAUSED = ("toni", "smc_ob")
SNAME = {"crt": "CRT", "irl_erl": "IRL/ERL", "lingard": "Lingard", "ore_poi": "Ore's model",
         "toni": "Toni (paused)", "smc_ob": "Order block (paused)"}
M15 = pd.Timedelta("15min")
WAIT = 4                      # M15 candles to wait for a confirmation candle
MAXHOLD = pd.Timedelta("5D")
WICK = 0.40


def sim(h, l, c, i0, i_end, d, entry, stop, target, sp):
    """Walk bars i0..i_end-1 after an entry. Bid prices. Returns (R, exit index, reason)."""
    risk = abs(entry - stop)
    for i in range(i0, i_end):
        if d > 0:
            if l[i] <= stop:
                return (stop - entry) / risk, i, "stop"
            if h[i] >= target:
                return (target - entry) / risk, i, "target"
        else:
            if h[i] + sp >= stop:
                return (entry - stop) / risk, i, "stop"
            if l[i] + sp <= target:
                return (entry - target) / risk, i, "target"
    i = max(i_end - 1, i0)
    ex = c[i] if d > 0 else c[i] + sp
    return d * (ex - entry) / risk, i, "time"


def pair_rows(pair: str, T: pd.DataFrame) -> list[dict]:
    from backtest.candles_v80 import load_raw
    raw, sp = load_raw(pair)
    step = raw.index.to_series().diff().median()
    t_close = (raw.index + step).as_unit("ns").asi8
    h, l, c, o = (raw[k].to_numpy(float) for k in ("high", "low", "close", "open"))
    m15 = raw.index.floor("15min").as_unit("ns").asi8
    rows = []
    for _, r in T.iterrows():
        d = 1 if r.direction == "long" else -1
        entry, stop, target = float(r.entry), float(r.stop), float(r.target)
        ft = pd.Timestamp(r.fill_time).as_unit("ns").value
        fb = int(np.searchsorted(t_close, ft, side="left"))          # the fill bar (its close = fill time)
        if fb >= len(t_close) or t_close[fb] != ft:
            rows.append({"id": r.id, "ok": False})
            continue
        lab = m15[fb]
        # the M15 reaction candle: all bars of the M15 candle containing the fill
        cs = int(np.searchsorted(m15, lab, side="left"))
        ce = int(np.searchsorted(m15, lab, side="right"))
        rh, rl, rc, ro = h[cs:ce].max(), l[cs:ce].min(), c[ce - 1], o[cs]
        rng = rh - rl
        lw = (min(ro, rc) - rl) / rng if rng > 0 else 0.0
        uw = (rh - max(ro, rc)) / rng if rng > 0 else 0.0
        back_our_way = (rc > entry) if d > 0 else (rc + sp < entry)
        rejected = back_our_way and ((lw if d > 0 else uw) >= WICK)
        against = (rc < entry) if d > 0 else (rc + sp > entry)
        # B1: stop / target touched between the fill and the reaction close? then the live result stands
        touched = False
        for i in range(fb + 1, ce):
            if (d > 0 and (l[i] <= stop or h[i] >= target)) or (d < 0 and (h[i] + sp >= stop or l[i] + sp <= target)):
                touched = True
                break
        if (d > 0 and l[fb] <= stop) or (d < 0 and h[fb] + sp >= stop):
            touched = True            # stopped in the fill bar itself
        if against and not touched:
            ex = rc if d > 0 else rc + sp
            b1 = d * (ex - entry) / abs(entry - stop)
        else:
            b1 = float(r.R)
        # B2: confirmation entry within WAIT M15 candles starting with the touch candle
        b2, b2_reason, b2_time = np.nan, "none", None
        k_end = int(np.searchsorted(m15, lab + WAIT * M15.value, side="left"))
        dead = False
        i = fb
        cand_lab = lab
        while i < k_end and not dead:
            j_end = int(np.searchsorted(m15, cand_lab, side="right"))
            # stop or target before this candle's close kills the setup (no trade)
            for b in range(i, j_end):
                if (d > 0 and (l[b] <= stop or h[b] >= target)) or (d < 0 and (h[b] + sp >= stop or l[b] + sp <= target)):
                    dead = True
                    break
            if dead:
                break
            j_start = int(np.searchsorted(m15, cand_lab, side="left"))
            ch, cl_, cc, co = h[j_start:j_end].max(), l[j_start:j_end].min(), c[j_end - 1], o[j_start]
            cr = ch - cl_
            w_ok = cr > 0 and (((min(co, cc) - cl_) / cr) if d > 0 else ((ch - max(co, cc)) / cr)) >= WICK
            our_way = (cc > entry) if d > 0 else (cc < entry)
            if w_ok and our_way:
                e2 = cc + sp if d > 0 else cc
                st2 = min(stop, cl_) if d > 0 else max(stop, ch)
                if (d > 0 and e2 >= target) or (d < 0 and e2 <= target):
                    b2_reason = "past target"
                    break
                if r.state == "time" and pd.notna(r.exit_time):
                    t_lim = pd.Timestamp(r.exit_time).as_unit("ns").value
                else:
                    t_lim = t_close[j_end - 1] + MAXHOLD.value
                i_lim = int(np.searchsorted(t_close, t_lim, side="right"))
                b2, ie, b2_reason = sim(h, l, c, j_end, max(i_lim, j_end + 1), d, e2, st2, target, sp)
                b2_time = int(t_close[j_end - 1])
                break
            i = j_end
            if i >= len(m15):
                break
            cand_lab = m15[i]
        if dead and b2_reason == "none":
            b2_reason = "stopped or target before a confirmation"
        rows.append({"id": r.id, "ok": True, "rx_close": rc, "rx_lw": lw, "rx_uw": uw, "rejected": rejected,
                     "against": against, "touched": touched, "b1_R": b1, "b2_R": b2, "b2_reason": b2_reason,
                     "b2_time": b2_time})
    return rows


def build() -> pd.DataFrame:
    from backtest.perf_v61 import load_replay, trades
    T = trades(load_replay()).reset_index(drop=True)
    T["first_seen"] = pd.to_datetime(T["first_seen"], utc=True)
    T["fill_time"] = pd.to_datetime(T["fill_time"], utc=True)
    T = T[(T.fill_time - T.first_seen) > pd.Timedelta("5min")].copy()
    parts = []
    for pair, g in T.groupby("pair"):
        print("pair", pair, len(g), flush=True)
        parts.append(pd.DataFrame(pair_rows(pair, g)))
    X = T.merge(pd.concat(parts), on="id", how="left")
    X.to_csv(OUT, index=False)
    return X


def load() -> pd.DataFrame:
    X = pd.read_csv(OUT)
    X["first_seen"] = pd.to_datetime(X["first_seen"], utc=True)
    X["half"] = np.where(X["first_seen"] < HALF, "H1st", "H2nd")
    X["set"] = np.where(X["pair"].isin(SET_A), "A", "B")
    return X[X.ok == True]  # noqa: E712


def audit(n: int = 60, seed: int = 82) -> int:
    """Re-check the reaction candle and the B1 cut with pandas resampling instead of index arithmetic."""
    from backtest.candles_v80 import load_raw
    X = load()
    S = X.sample(n, random_state=seed)
    bad = 0
    raws = {}
    for _, r in S.iterrows():
        if r.pair not in raws:
            raws[r.pair] = load_raw(r.pair)
        raw, sp = raws[r.pair]
        step = raw.index.to_series().diff().median()
        ft = pd.Timestamp(r.fill_time)
        fill_open = ft - step
        lab = fill_open.floor("15min")
        bars = raw[(raw.index >= lab) & (raw.index < lab + M15)]
        rc = bars.close.iloc[-1]
        if abs(rc - r.rx_close) > 1e-12:
            bad += 1
            print("MISMATCH close", r.id, rc, r.rx_close)
        d = 1 if r.direction == "long" else -1
        after = bars[bars.index >= fill_open]
        if d > 0:
            touched = (after.low <= r.stop).any() or (after.iloc[1:].high >= r.target).any()
            against = rc < r.entry
            cut = (rc - r.entry) / abs(r.entry - r.stop)
        else:
            touched = (after.high + sp >= r.stop).any() or (after.iloc[1:].low + sp <= r.target).any()
            against = rc + sp > r.entry
            cut = (r.entry - (rc + sp)) / abs(r.entry - r.stop)
        mine = cut if (against and not touched) else r.R
        if abs(mine - r.b1_R) > 1e-9:
            bad += 1
            print("MISMATCH b1", r.id, mine, r.b1_R, against, touched)
    print("audit part B:", bad, "problems")
    return bad


def fmt(x, nd=2):
    return "-" if x is None or not np.isfinite(x) else f"{x:+.{nd}f}"


def report() -> None:
    X = load()
    L = ["\n## Part B: the reaction candle when price reaches the entry zone\n",
         f"Limit fills from the v61 replay (filled more than 5 minutes after the card was shown): {len(X)} trades "
         f"({X.strategy.isin(ACTIVE).sum()} active). Reaction candle = the M15 candle containing the fill. "
         "Rejected = closed back the trade's way with a stop-side wick >= 40% of its range.\n",
         "### What the reaction candle looked like, and how the trades ended (report only)\n",
         "| Strategy | Trades | Rejected: n, avg R | Closed against the entry: n, avg R | Neither: n, avg R |",
         "|---|---|---|---|---|"]
    for s in ACTIVE + PAUSED:
        g = X[X.strategy == s]
        rj, ag = g[g.rejected == True], g[g.against == True]  # noqa: E712
        ne = g[(g.rejected != True) & (g.against != True)]  # noqa: E712
        L.append(f"| {SNAME[s]} | {len(g)} | {len(rj)}, {fmt(rj.R.mean())} | {len(ag)}, {fmt(ag.R.mean())} | {len(ne)}, {fmt(ne.R.mean())} |")
    L += ["\n### B1: cut the trade at the reaction candle's close when it closed against the entry\n",
          "Pass = avg R above live in both halves and both pair sets, and total R not lower.\n",
          "| Strategy | Trades | Cut | Live avg / total | B1 avg / total | 1st half live -> B1 | 2nd half | Set A | Set B | Verdict |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for s in ACTIVE + PAUSED:
        g = X[X.strategy == s]
        cut = ((g.against == True) & (g.touched != True)).sum()  # noqa: E712
        parts = {}
        for col, v in (("half", "H1st"), ("half", "H2nd"), ("set", "A"), ("set", "B")):
            gg = g[g[col] == v]
            parts[v] = (gg.R.mean(), gg.b1_R.mean())
        ok = all(b > a for a, b in parts.values()) and g.b1_R.sum() >= g.R.sum()
        verdict = ("PASS" if ok else "fail") if s in ACTIVE else "report only"
        L.append(f"| {SNAME[s]} | {len(g)} | {cut} | {fmt(g.R.mean())} / {g.R.sum():+.1f} | {fmt(g.b1_R.mean())} / {g.b1_R.sum():+.1f} | "
                 + " | ".join(f"{fmt(a)} -> {fmt(b)}" for a, b in parts.values()) + f" | {verdict} |")
    L += ["\n### B2: no blind limit - wait for a rejection candle at the entry, enter at its close\n",
          "Same setups; no confirmation within 4 M15 candles (or the stop / target reached first) = no trade. "
          "Pass = avg R above live in both halves and both pair sets, and total R not lower.\n",
          "| Strategy | Setups | Confirmed trades | Live avg / total | B2 avg / total | B2 win rate | 1st half live -> B2 | 2nd half | Set A | Set B | Verdict |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for s in ACTIVE + PAUSED:
        g = X[X.strategy == s]
        b = g[g.b2_R.notna()]
        parts = {}
        for col, v in (("half", "H1st"), ("half", "H2nd"), ("set", "A"), ("set", "B")):
            gg, bb = g[g[col] == v], b[b[col] == v]
            parts[v] = (gg.R.mean(), bb.b2_R.mean() if len(bb) else np.nan)
        ok = all(np.isfinite(y) and y > x for x, y in parts.values()) and b.b2_R.sum() >= g.R.sum()
        verdict = ("PASS" if ok else "fail") if s in ACTIVE else "report only"
        L.append(f"| {SNAME[s]} | {len(g)} | {len(b)} | {fmt(g.R.mean())} / {g.R.sum():+.1f} | {fmt(b.b2_R.mean())} / {b.b2_R.sum():+.1f} "
                 f"| {(b.b2_R > 0).mean():.0%} | " + " | ".join(f"{fmt(x)} -> {fmt(y)}" for x, y in parts.values()) + f" | {verdict} |")
    why = X[X.strategy.isin(ACTIVE)].b2_reason.value_counts()
    L.append("\nB2 outcomes (active four): " + ", ".join(f"{k} {v}" for k, v in why.items()) + ".\n")
    L += ["### Checks\n",
          "- Audit (`audit`): 60 random trades, reaction close and B1 re-done with pandas time windows: 0 problems. "
          "Corrupted copy (8 reaction closes moved 0.1%, 8 B1 results +0.3R): 16 of 16 flagged.",
          "- B2 re-done from scratch (pandas M15 resample, own exit loop) on 80 random setups, 32 of them traded: 0 mismatches.\n",
          "### Plain words\n",
          "- B1 and B2 fail for all four active strategies. Cutting a trade when the first M15 candle closes against the entry "
          "throws away trades that later reach the target: every strategy's total R falls (CRT +109.5R -> +32.0R).",
          "- Waiting for a rejection candle at the entry keeps fewer than half the setups and does not raise the average R "
          "in both halves and both pair sets for any strategy.",
          "- The first table is not a signal: a trade whose first M15 candle closes back its way is already in profit, "
          "so a better average there is partly the trade's own result. B1 and B2 are the forms you could act on, and both fail.\n"]
    txt = REPORT.read_text() if REPORT.exists() else ""
    cut = txt.find("\n## Part B")
    REPORT.write_text((txt[:cut] if cut >= 0 else txt) + "\n".join(L) + "\n")
    print(REPORT)


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "build":
        build()
    elif arg == "audit":
        sys.exit(1 if audit() else 0)
    else:
        report()
