"""Spec v62 (docs/spec-v62-win-loss-anatomy.md): rule/execution audit of every engine v2.13 replay trade, does each
strategy work (vs chance and random baselines), and what separates winners from losers.

    python -m backtest.anatomy_v62 PAIR     (one pair -> backtest/out/v62_PAIR.csv)
    python -m backtest.anatomy_v62          (report -> backtest/reports/anatomy_v62.md)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.replay_live import LIVE_N, MKT, load  # noqa: E402
from engine import config as K  # noqa: E402
from engine.candles import clean, load_m1_csv  # noqa: E402
from engine import live as LV  # noqa: E402
from engine.live import scan_pair  # noqa: E402
from engine.sessions import session_flags  # noqa: E402
from engine.setups import Market  # noqa: E402
from engine.smc_live import scan_smc_pair  # noqa: E402

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "anatomy_v62.md"
PARTS = (OUT / "v61_replay_2022_24.csv", OUT / "v61_replay_2025_26.csv")
NAMES = {"crt": "CRT", "ore_poi": "Ore's model", "irl_erl": "IRL/ERL", "lingard": "Lingard",
         "toni": "Toni (paused)", "smc_ob": "Order block (paused)"}
ACTIVE = ("crt", "ore_poi", "irl_erl", "lingard")
TF_NS = {"H4": 4 * 3600 * 10**9, "D1": 24 * 3600 * 10**9}
NEWS = ROOT / "data" / "news" / "high_impact_2022_2026.csv"


def trades() -> pd.DataFrame:
    d = pd.concat([pd.read_csv(p) for p in PARTS if p.exists()], ignore_index=True)
    placed = d["order_placed"].astype(bool) | (d["strategy"].isin(["toni", "smc_ob"]) & d["actionable"].astype(bool))
    t = d[placed & (d["status"] == "filled") & d["R"].notna() & d["exit_time"].notna()].copy()
    for c in ("first_seen", "fill_time", "exit_time"):
        t[c] = pd.to_datetime(t[c], utc=True, format="mixed")
    return t.sort_values("first_seen").reset_index(drop=True)


# ------------------------------------------------------------------ independent order simulation (real prices)
def sim(t, h, l, c, *, d, entry, stop, target, t1, market, t_dec, t_end, hold_end, spread, m2=False):
    """My own re-implementation of the trade rules on candles (t = open times, ns). d = +1 long / -1 short.
    Bid data: a long buys at ask (bid + spread) and sells at bid; a short sells at bid and buys back at ask.
    Returns dict(status, R, fill_i, exit_i, reason)."""
    a = int(np.searchsorted(t, t_dec, side="left"))
    b = int(np.searchsorted(t, t_end, side="left"))
    n = len(t)
    def first(mask, i0, i1):
        i1 = min(i1, n)
        k = np.flatnonzero(mask[i0:i1]) if i1 > i0 else []
        return i0 + int(k[0]) if len(k) else -1
    if market:
        fill, epx = a - 1, entry + (spread if d == 1 else 0.0)
        s0 = t0 = a
    else:
        fill = first(h >= entry, a, b) if d == -1 else first(l <= entry - spread, a, b)
        if fill < 0:
            return {"status": "expired"}
        if t1 is not None:
            canc = first((h >= t1) if d == 1 else (l + spread <= t1), a, fill)
            if canc >= 0:
                return {"status": "cancelled"}
        epx, s0, t0 = entry, fill, fill + 1
    risk = abs(stop - epx)
    end = min(int(np.searchsorted(t, hold_end(fill if fill >= 0 else a), side="left")), n)
    if d == 1:
        st_m, tg = (l <= stop), (h >= target)
    else:
        st_m, tg = (h + spread >= stop), (l + spread <= target)
    si = first(st_m, s0, end)
    ti = first(tg, t0, end)
    exit_px = lambda: (c[end - 1] + (spread if d == -1 else 0.0)) if end - 1 >= s0 else epx
    if not m2:
        if si >= 0 and (ti < 0 or si <= ti):
            return {"status": "filled", "R": -1.0 * abs(epx - stop) / risk, "fill_i": fill, "exit_i": si, "reason": "stop"}
        if ti >= 0:
            return {"status": "filled", "R": abs(target - epx) / risk, "fill_i": fill, "exit_i": ti, "reason": "target"}
        return {"status": "filled", "R": d * (exit_px() - epx) / risk, "fill_i": fill, "exit_i": end - 1, "reason": "time"}
    h1 = first((h >= t1) if d == 1 else (l + spread <= t1), t0, end)
    if si >= 0 and (h1 < 0 or si <= h1):
        return {"status": "filled", "R": -1.0, "fill_i": fill, "exit_i": si, "reason": "stop"}
    if h1 < 0:
        return {"status": "filled", "R": d * (exit_px() - epx) / risk, "fill_i": fill, "exit_i": end - 1, "reason": "time"}
    half = 0.5 * abs(t1 - epx) / risk
    be = first((l <= epx) if d == 1 else (h + spread >= epx), h1 + 1, end)
    ti = first(tg, h1 + 1, end)
    if be >= 0 and (ti < 0 or be <= ti):
        return {"status": "filled", "R": half, "fill_i": fill, "exit_i": be, "reason": "breakeven"}
    if ti >= 0:
        return {"status": "filled", "R": half + 0.5 * abs(target - epx) / risk, "fill_i": fill, "exit_i": ti, "reason": "target"}
    return {"status": "filled", "R": half + 0.5 * d * (exit_px() - epx) / risk, "fill_i": fill, "exit_i": end - 1, "reason": "time"}


def hold_fn(card, op, rc):
    """Time stop as the tracker: the close of the hold_n-th range candle (CRT: range TF, HOLD_RANGE_CANDLES; smart
    money: D1, hold_n) closing at or after the fill candle's close. rc = {tf: close times (ns) of real candles}."""
    order = op["order"]
    tf = order.get("hold_tf", card["range_tf"])
    n_ = int(order.get("hold_n", K.HOLD_RANGE_CANDLES))
    closes = rc[tf]
    step = 5 * 60 * 10**9

    def f(i, t):
        t0 = int(t[min(max(i, 0), len(t) - 1)]) + step
        j = int(np.searchsorted(closes, t0, side="left")) + n_ - 1
        return int(closes[min(j, len(closes) - 1)])
    return f


def session_ok(ts: pd.Timestamp) -> bool:
    ld, ny = ts.tz_convert("Europe/London"), ts.tz_convert("America/New_York")
    return (7 <= ld.hour < 16 or 8 <= ny.hour < 17) and not (ny.weekday() == 4 and ny.hour >= 15)


def check_rules(card, op, pair, spread):
    """Independent checks from the card's prices and times. Returns a list of problems (empty = clean)."""
    p = []
    d = 1 if card["direction"] == "long" else -1
    e, s, tg = op["entry"], op["stop"], op["target"]
    if not ((s < e < tg) if d == 1 else (s > e > tg)):
        p.append("entry/stop/target on the wrong side")
    dec = pd.Timestamp(op["decision_time"])
    if not op.get("recommended"):
        p.append("placed option does not match the rules")
    if card.get("strategy", "crt") == "crt":
        if spread / abs(e - s) > 0.30 + 1e-9:
            p.append("spread over 30% of the risk")
        if not session_ok(dec):
            p.append("decision outside London/NY or Friday late")
        if pair in K.CRT_OFF_PAIRS:
            p.append("CRT on a pair where it is off")
        if not op["rules"].get("fvg_ok"):
            p.append("no FVG")
        rh, rl, sx = card["range_high"], card["range_low"], card["sweep_extreme"]
        if rh is not None and sx is not None:
            if (d == -1 and not sx > rh) or (d == 1 and not sx < rl):
                p.append("sweep did not go beyond the range")
            if op["stop_type"].startswith("S1") and ((d == -1 and s < sx) or (d == 1 and s > sx)):
                p.append("stop inside the sweep extreme")
            if op["stop_type"] == "S2" and spread / abs(e - s) > LV.S2_MAX_COST_SHARE + 1e-9:
                p.append("tight stop with spread over its cap")
            if op["stop_type"] == "S2" and ((d == -1 and s < e) or (d == 1 and s > e)):
                p.append("tight stop on the wrong side")
        if (abs(tg - e) - spread) / (abs(e - s) + spread) < K.MIN_RR - 1e-6:
            p.append("reward to risk under 1:3")
    else:
        z = card["smc"]["zone"]
        if (d == -1 and s < z["high"] - 1e-9) or (d == 1 and s > z["low"] + 1e-9):
            p.append("stop inside the zone")
        if pd.Timestamp(z["start"]) > dec:
            p.append("zone starts after the decision")
        if card["strategy"] == "lingard" and not session_flags(dec):
            p.append("Lingard outside London/NY")
        mult = 5 if card["strategy"] == "lingard" else 3
        if card["strategy"] != "toni" and abs(abs(tg - e) - mult * abs(e - s)) > 1e-6 * max(1, abs(e)):
            p.append(f"target not {mult}R")
    return p


def run_pair(pair: str) -> pd.DataFrame:
    T = trades()
    T = T[T["pair"] == pair]
    sp = MKT[pair]["spread"]
    data = load(pair, pd.Timestamp("2022-06-01", tz="UTC"), False)
    raw, d1 = data["frames"], data["d1"]
    idx = {tf: df.index.as_unit("ns").asi8 for tf, df in raw.items()}
    M5 = raw["M5"]
    t5, h5, l5, c5 = M5.index.as_unit("ns").asi8, *(M5[k].to_numpy(float) for k in ("high", "low", "close"))
    m1 = clean(load_m1_csv(ROOT / MKT[pair]["file"]))[0]
    t1_, h1_, l1_, c1_ = m1.index.as_unit("ns").asi8, *(m1[k].to_numpy(float) for k in ("high", "low", "close"))
    fine = "M1" if np.median(np.diff(t1_[:5000])) == 60 * 10**9 else "M5"
    hidx = raw["H1"].index
    rc = {"H4": np.unique((hidx.floor("4h") + pd.Timedelta("4h")).as_unit("ns").asi8),
          "D1": np.unique((hidx.floor("1D") + pd.Timedelta("1D")).as_unit("ns").asi8)}

    news = pd.read_csv(NEWS) if NEWS.exists() else None
    news_days = set(pd.to_datetime(news.iloc[:, 0], utc=True, format="mixed").dt.date) if news is not None else set()
    H1 = raw["H1"]
    h1t = H1.index.as_unit("ns").asi8
    tr = (H1["high"] - H1["low"]).to_numpy()
    atr_h1 = pd.Series(tr).rolling(14).mean().to_numpy()
    rng = np.random.default_rng(62)
    rows = []

    def market_at(t, extra=pd.Timedelta(0)):
        fr = {}
        for tf, df in raw.items():
            k0 = int(np.searchsorted(idx[tf], t.value, side="left"))
            k1 = int(np.searchsorted(idx[tf], (t + extra).value, side="left"))
            fr[tf] = df.iloc[max(0, k0 - LIVE_N[tf]):k1]
        return Market.from_frames({**fr, "D1_hist": d1}, t)

    def find(mkt, strat, cid):
        cards = scan_pair(mkt, pair, sp) if strat == "crt" else scan_smc_pair(mkt, pair, sp, only=(strat,))
        return next((c for c in cards if c["id"] == cid), None)

    for r in T.itertuples():
        row = {"pair": pair, "strategy": r.strategy, "id": r.id, "option": r.option, "first_seen": r.first_seen,
               "fill_time": r.fill_time, "exit_time": r.exit_time, "R": r.R, "state": r.state, "direction": r.direction}
        audit = r.strategy in ACTIVE
        card = find(market_at(r.first_seen), r.strategy, r.id) if audit else None
        if audit and card is None:
            row["problems"] = "card not reproduced"
            rows.append(row)
            continue
        op = next((o for o in card["options"] if o["id"] == r.option), None) if card else None
        if audit:
            fut = find(market_at(r.first_seen, pd.Timedelta("1D")), r.strategy, r.id)
            op2 = next((o for o in fut["options"] if o["id"] == r.option), None) if fut else None
            same = op2 is not None and all(abs(op2[k] - op[k]) < 1e-9 for k in ("entry", "stop", "target"))
            probs = check_rules(card, op, pair, sp) + ([] if same else ["card changes when future candles are present"])
            row["problems"] = "; ".join(probs)
        d = 1 if r.direction == "long" else -1
        e, s, tg = float(r.entry), float(r.stop), float(r.target)
        risk = abs(e - s)
        row.update(entry=e, stop=s, target=tg, risk=risk, chance=risk / (risk + abs(tg - e)),
                   spread_share=sp / risk)
        # independent re-score (M5 = the tracker's candles; M1 where available)
        if op is not None:
            o = op["order"]
            t1 = op.get("t1")
            kw = dict(d=d, entry=op["entry"], stop=op["stop"], target=op["target"],
                      t1=(t1 if (card.get("strategy", "crt") == "crt" and t1 is not None) else None),
                      market=bool(op["market"]), t_dec=int(o["t_dec"]), t_end=int(o["t_end"]["2"]), spread=sp,
                      m2=op["mgmt"].startswith("M2"))
            for name, (tt, hh, ll, cc) in (("m5", (t5, h5, l5, c5)), ("m1", (t1_, h1_, l1_, c1_))):
                if name == "m1" and fine != "M1":
                    continue
                res = sim(tt, hh, ll, cc, hold_end=lambda i, tt=tt: hold_fn(card, op, rc)(i, tt), **kw)
                row[f"R_{name}"] = res.get("R")
                row[f"status_{name}"] = res["status"]
        # price path after the fill (finest data), in R before spread
        tt, hh, ll = (t1_, h1_, l1_)
        a = int(np.searchsorted(tt, r.fill_time.value - 5 * 60 * 10**9, side="left"))
        b = int(np.searchsorted(tt, r.exit_time.value, side="right"))
        hold_ns = (10 if r.strategy == "lingard" else 5) * 24 * 3600 * 10**9
        c_end = int(np.searchsorted(tt, r.fill_time.value + hold_ns, side="right"))
        fav = (hh[a:b].max() - e) if d == 1 else (e - ll[a:b].min()) if b > a else 0.0
        row["mfe"] = float(fav / risk) if b > a else 0.0
        if r.R < 0 and r.state == "stop":
            after = (hh[b:c_end] >= tg).any() if d == 1 else (ll[b:c_end] <= tg).any()
            mins = (r.exit_time - r.fill_time).total_seconds() / 60
            row["cause"] = ("F instant" if mins <= 15 else "A stopped, then target reached" if after else
                            "B reached +1R first" if row["mfe"] >= 1 else "C reached +0.5-1R" if row["mfe"] >= .5
                            else "D never worked")
        elif r.R <= 0:
            row["cause"] = "E time stop / breakeven"
        else:
            mae = ((e - ll[a:b].min()) if d == 1 else (hh[a:b].max() - e)) / risk if b > a else 0.0
            row["cause"] = "win: rough (went below -0.5R first)" if mae >= .5 else "win: clean"
        # random baselines: (a) same trade the other way from the fill; (b) same direction at a random time that week
        hold_end = lambda i, tt=tt: int(tt[min(max(i, 0), len(tt) - 1)]) + hold_ns
        k_tgt = abs(tg - e) / risk
        fp = e
        flip = sim(tt, hh, ll, c1_, d=-d, entry=fp, stop=fp + d * risk, target=fp - d * k_tgt * risk, t1=None,
                   market=True, t_dec=r.fill_time.value, t_end=r.fill_time.value, hold_end=hold_end, spread=sp)
        row["R_flip"] = flip.get("R")
        for _ in range(5):
            tr_ = r.fill_time + pd.Timedelta(minutes=int(rng.integers(-3 * 1440, 3 * 1440)))
            k = int(np.searchsorted(tt, tr_.value, side="left"))
            if 0 < k < len(tt) and abs(tt[k] - tr_.value) < 30 * 60 * 10**9:
                px = c1_[k - 1]
                rd = sim(tt, hh, ll, c1_, d=d, entry=px, stop=px - d * risk, target=px + d * k_tgt * risk, t1=None,
                         market=True, t_dec=int(tt[k]), t_end=int(tt[k]), hold_end=hold_end, spread=sp)
                row["R_random"] = rd.get("R")
                break
        # conditions known at the decision
        dec = pd.Timestamp(op["decision_time"]) if op is not None else r.first_seen
        row["hour"], row["weekday"] = dec.hour, dec.dayofweek
        row["news_day"] = dec.date() in news_days
        k = int(np.searchsorted(h1t, dec.value, side="right")) - 1
        if k > 300:
            atr_now = atr_h1[k]
            row["atr_pct"] = float((atr_h1[k - 250:k] < atr_now).mean())
            row["stop_atr"] = float(risk / atr_now) if atr_now > 0 else np.nan
        row["wait_h"] = (r.fill_time - dec).total_seconds() / 3600
        if card is not None:
            row["variant"] = (op["entry_type"] + "-" + op["stop_type"] + "-" + op["mgmt"]) if card.get("strategy", "crt") == "crt" \
                else card["smc"]["variant"]
            row["htf"] = card.get("htf", "")
            chk = {c["label"]: c["ok"] for c in card.get("checks", [])}
            row["weekly_with"] = next((v for kk, v in chk.items() if kk.startswith("Weekly direction") or
                                       kk.startswith("Not against the weekly")), None)
            row["killzone"] = bool(op.get("killzone"))
            row["h4_irl_with"] = next((v for kk, v in chk.items() if kk.startswith("IRL/ERL H4")), None)
            row["trend_struct"] = (card.get("features") or {}).get("trend_struct")
        rows.append(row)
    out = pd.DataFrame(rows)
    out.to_csv(OUT / f"v62_{pair}.csv", index=False)
    print(pair, len(out), flush=True)
    return out


# ------------------------------------------------------------------ report
SETS = {"main": ("GBPUSD", "XAUUSD"), "fresh": ("EURUSD",), "other": ("USDCHF", "GBPAUD", "AUDJPY", "EURNZD", "EURCAD")}


def boot_ci(x, n=4000, seed=1):
    x = np.asarray(x, float)
    if len(x) < 2:
        return np.nan, np.nan
    m = np.random.default_rng(seed).choice(x, (n, len(x))).mean(1)
    return float(np.quantile(m, 0.025)), float(np.quantile(m, 0.975))


def groups(g):
    """Conditions known at the decision -> {name: boolean mask over g}."""
    out = {}
    hr = g["hour"]
    for lab, m in (("Asia 00-07 UTC", hr < 7), ("London 07-12", (hr >= 7) & (hr < 12)), ("New York 12-17", (hr >= 12) & (hr < 17)),
                   ("late 17-24", hr >= 17)):
        out[f"session: {lab}"] = m
    for k, lab in enumerate(("Mon", "Tue", "Wed", "Thu", "Fri")):
        out[f"day: {lab}"] = g["weekday"] == k
    out["news day (US high impact)"] = g["news_day"].astype(bool)
    for col, lab in (("atr_pct", "volatility (H1 ATR vs last 250 h)"), ("stop_atr", "stop size in H1 ATRs"),
                     ("spread_share", "spread as share of risk"), ("wait_h", "hours from decision to fill")):
        if col in g and g[col].notna().sum() > 30:
            q1, q2 = g[col].quantile([1 / 3, 2 / 3])
            out[f"{lab}: lowest third"] = g[col] <= q1
            out[f"{lab}: middle third"] = (g[col] > q1) & (g[col] <= q2)
            out[f"{lab}: highest third"] = g[col] > q2
    for p in g["pair"].unique():
        out[f"pair: {p}"] = g["pair"] == p
    if "variant" in g:
        for v, n in g["variant"].value_counts().items():
            if n >= 15:
                out[f"setup type: {v}"] = g["variant"] == v
    for col, lab in (("killzone", "ICT killzone"), ("h4_irl_with", "H4 IRL/ERL agrees"), ("weekly_with", "weekly structure agrees")):
        if col in g and g[col].notna().sum() > 30:
            out[f"{lab}: yes"] = g[col] == True  # noqa: E712
            out[f"{lab}: no"] = g[col] == False  # noqa: E712
    if "trend_struct" in g and g["trend_struct"].notna().any():
        for v in ("with", "against", "none"):
            out[f"D1 trend: {v}"] = g["trend_struct"] == v
    return out


def v60_skip(g, m):
    """The spec v60 rule for 'skip the trades in mask m'."""
    new = g[~m]
    st = lambda x: (len(x), x["R"].mean() if len(x) else np.nan)
    ok = True
    for k, ps in SETS.items():
        a, b = st(g[g["pair"].isin(ps)]), st(new[new["pair"].isin(ps)])
        ok &= b[0] >= 20 and b[1] >= a[1]
    for h in (g["year"] < 2024, g["year"] >= 2024):
        a, b = st(g[h]), st(new[h[~m]])
        ok &= b[0] > 0 and b[1] >= a[1]
    ok &= new["R"].mean() - g["R"].mean() >= 0.05 and new["R"].sum() >= g["R"].sum() and len(new) >= len(g) / 2
    return bool(ok)


def report() -> int:
    d = pd.concat([pd.read_csv(f) for f in sorted(OUT.glob("v62_*.csv"))], ignore_index=True)
    d["fill_time"] = pd.to_datetime(d["fill_time"], utc=True, format="mixed")
    d["year"] = d["fill_time"].dt.year
    d["problems"] = d["problems"].fillna("")
    L = ["# Spec v62: what causes the wins and losses, and do the strategies work?", "",
         "Spec: `docs/spec-v62-win-loss-anatomy.md` (written before the results). Trades: engine v2.13 live-scanner "
         "replay, 8 live pairs, Jun 2022 - Nov 2026, after spreads.", "", "## 1. Were the rules followed and scored correctly?", "",
         "| Strategy | Trades checked | Rule problems | Same card with future candles present | Independent re-score = tracker (5-min) | Result changes on 1-minute data |",
         "|---|---|---|---|---|---|"]
    for s in ACTIVE:
        g = d[d["strategy"] == s]
        prob = g[g["problems"] != ""]
        fut = g["problems"].str.contains("future").sum()
        eq5 = (g["R_m5"].notna() & ((g["R_m5"] - g["R"]).abs() < 1e-6)).sum()
        m1 = g[g["R_m1"].notna()] if "R_m1" in g else g.iloc[:0]
        ch1 = ((m1["R_m1"] - m1["R"]).abs() > 1e-6).sum()
        L.append(f"| {NAMES[s]} | {len(g)} | {len(prob)} | {len(g) - fut} of {len(g)} | {eq5} of {len(g)} | "
                 f"{ch1} of {len(m1)} |")
    pr = d[d["problems"] != ""]
    if len(pr):
        L += ["", "Problems found:", ""] + [f"- {p}: {n}" for p, n in pr["problems"].str.split("; ").explode().value_counts().items()]
    L += ["", "## 2. Does each strategy work?", "",
          "Win = reached the target (or profit). Chance = the win rate a coin-flip market would give with these stops and "
          "targets. Baselines on the same trades: the same trade taken the other way, and the same trade at a random time "
          "that week.", "",
          "| Strategy | Trades | Win rate vs chance (z) | Avg R (95% range) | Total R | Same trade other way | Random time | Years positive | Without top 5 |",
          "|---|---|---|---|---|---|---|---|---|"]
    for s in NAMES:
        g = d[d["strategy"] == s]
        if not len(g):
            continue
        win = (g["R"] > 0)
        p = g["chance"]
        z = (win.sum() - p.sum()) / np.sqrt((p * (1 - p)).sum())
        lo, hi = boot_ci(g["R"])
        yrs = g.groupby("year")["R"].mean()
        top = g["R"].sort_values(ascending=False)
        L.append(f"| {NAMES[s]} | {len(g)} | {win.mean() * 100:.0f}% vs {p.mean() * 100:.0f}% (z {z:+.1f}) | "
                 f"{g['R'].mean():+.2f} ({lo:+.2f} to {hi:+.2f}) | {g['R'].sum():+.1f} | {g['R_flip'].mean():+.2f} | "
                 f"{g['R_random'].mean():+.2f} | {(yrs > 0).sum()} of {len(yrs)} | {top.iloc[5:].mean():+.2f} |")
    L += ["", "## 3. Why trades lost and won", "", "Every trade's price path after the fill (finest data available).", ""]
    for s in NAMES:
        g = d[d["strategy"] == s]
        if not len(g):
            continue
        L += [f"### {NAMES[s]}: {len(g)} trades, {(g['R'] > 0).sum()} won", "", "| Outcome | Trades | Share | Avg R |", "|---|---|---|---|"]
        for c, x in g.groupby("cause"):
            L.append(f"| {c} | {len(x)} | {len(x) / len(g) * 100:.0f}% | {x['R'].mean():+.2f} |")
        L += ["", "| Condition at the decision | Trades | Win rate | Avg R | vs strategy |", "|---|---|---|---|---|"]
        rows = []
        for name, m in groups(g).items():
            x = g[m]
            if len(x) >= 15:
                rows.append((name, len(x), (x["R"] > 0).mean() * 100, x["R"].mean(), x["R"].mean() - g["R"].mean()))
        for name, n, w, a, diff in sorted(rows, key=lambda r: r[4]):
            L.append(f"| {name} | {n} | {w:.0f}% | {a:+.2f} | {diff:+.2f} |")
        L.append("")
    L += ["## 4. Weak spots: skipping a group, judged by the spec v60 rule (replay)", "",
          "| Strategy | Skip | Trades skipped | Their avg R | Passes |", "|---|---|---|---|---|"]
    for s in ACTIVE:
        g = d[d["strategy"] == s]
        for name, m in groups(g).items():
            if m.sum() >= 15 and g[m]["R"].mean() < g["R"].mean():
                ok = v60_skip(g, m)
                if ok or g[m]["R"].mean() < g["R"].mean() - 0.25:
                    L.append(f"| {NAMES[s]} | {name} | {int(m.sum())} | {g[m]['R'].mean():+.2f} | {'**YES**' if ok else 'no'} |")
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        run_pair(sys.argv[1])
    else:
        sys.exit(report())
