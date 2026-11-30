"""Check (Ore, 30 Nov 2026): IRL/ERL trades must not be taken once the ERL they draw to has already been taken.

For every IRL/ERL trade of the current rules (spec v51 backtest trades, 9 markets) find the H4 liquidity event that set
its bias (the last one closed by the decision) and the ERL it points to (buy: the dealing-range high at that event;
sell: the low). Then check whether price had already gone beyond that ERL
  (1) on a closed H4 candle before the decision (the rule itself should make this impossible),
  (2) inside the H4 candle still forming at the decision (not yet visible to the rule),
  (3) after the decision but before the limit order filled.

    python -m backtest.check_irl_erl_taken      -> backtest/reports/check_irl_erl_taken.md
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backtest.advanced import START  # noqa: E402
from backtest.irl_fvg_v49 import SETS, closes, market  # noqa: E402
from backtest.ob_v21 import ohlc  # noqa: E402
from engine.candles import clean, load_m1_csv, resample  # noqa: E402
from engine.smc_structure import dealing_range, irl_erl_bias  # noqa: E402

OUT = ROOT / "backtest" / "out"
REPORT = ROOT / "backtest" / "reports" / "check_irl_erl_taken.md"


def check_pair(pair: str) -> pd.DataFrame:
    t = pd.read_csv(OUT / f"v51_{pair}.csv")
    t = t[(t["strategy"] == "irl_erl") & t["old"].astype(bool) & ~t["ranging"].astype(bool)]
    if t.empty:
        return pd.DataFrame()
    m1, _ = clean(load_m1_csv(ROOT / market(pair)["file"]))
    m1 = m1[m1.index >= START - pd.Timedelta("400D")]
    H4 = resample(m1, "H4", "utc0")
    o, h, l, c = ohlc(H4)
    bias, last = irl_erl_bias(o, h, l, c)
    rh, rl = dealing_range(o, h, l, c)
    cl, op = closes(H4), H4.index.as_unit("ns").asi8
    mt = m1.index.as_unit("ns").asi8
    mh, ml = m1["high"].to_numpy(float), m1["low"].to_numpy(float)
    rows = []
    for r in t.itertuples():
        i = int(np.searchsorted(cl, r.t_dec, side="right")) - 1          # last closed H4 candle
        assert bias[i] == r.dir, (pair, r.t_dec)                         # the trade's bias
        e = i
        while e > 0 and last[e - 1] == last[i] and bias[e - 1] == bias[i] and not _event_at(last, bias, e):
            e -= 1
        erl = rh[e] if r.dir == 1 else rl[e]
        beyond = (lambda x: x > erl) if r.dir == 1 else (lambda x: x < erl)
        ext = mh if r.dir == 1 else ml

        def taken(a_ns, b_ns):
            a, b = np.searchsorted(mt, a_ns, side="left"), np.searchsorted(mt, b_ns, side="left")
            seg = ext[a:b]
            if r.dir == 1:
                return bool(len(seg) and seg.max() > erl)
            return bool(len(seg) and seg.min() < erl)
        closed_h4 = any(beyond(h[k] if r.dir == 1 else l[k]) for k in range(e + 1, i + 1))
        forming = taken(int(op[i + 1]), int(r.t_dec)) if i + 1 < len(op) else False
        before_fill = taken(int(r.t_dec), int(r.time))
        rows.append({"pair": pair, "t_dec": r.t_dec, "dir": r.dir, "R": r.R, "event": last[i], "erl": erl,
                     "taken_closed_h4": closed_h4, "taken_forming_h4": forming, "taken_before_fill": before_fill})
    return pd.DataFrame(rows)


def _event_at(last, bias, e):
    """True if candle e itself made a liquidity event (approximation: the event label or bias changed at e)."""
    return e == 0 or last[e] != last[e - 1] or bias[e] != bias[e - 1]


def main() -> int:
    d = pd.concat([check_pair(p) for ps in SETS.values() for p in ps], ignore_index=True)
    any_taken = d["taken_closed_h4"] | d["taken_forming_h4"] | d["taken_before_fill"]
    f = lambda g: f"{len(g)} · {g['R'].mean():+.2f} · {g['R'].sum():+.1f}R" if len(g) else "0"
    L = ["# Check: IRL/ERL trades taken after their ERL was already taken?", "",
         "Trades: current IRL/ERL rules (spec v51 backtest, 9 markets, Nov 2021 - Nov 2026). ERL = the dealing-range "
         "extreme the bias points to when the bias was set. Cells: trades · avg R · total R.", "",
         "| Case | Trades |", "|---|---|",
         f"| All IRL/ERL trades | {f(d)} |",
         f"| (1) ERL taken on a closed H4 candle before the decision | {f(d[d['taken_closed_h4']])} |",
         f"| (2) ERL taken inside the H4 candle still forming at the decision | {f(d[d['taken_forming_h4']])} |",
         f"| (3) ERL taken after the decision, before the order filled | {f(d[d['taken_before_fill']])} |",
         f"| Any of these | {f(d[any_taken])} |",
         f"| None of these | {f(d[~any_taken])} |", ""]
    REPORT.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    d.to_csv(OUT / "check_irl_erl_taken.csv", index=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
