"""Fixed settings. Changing anything here after the Final run contaminates it."""
import os

# Exness MT5 server time is GMT+0 (Ore saw the Sunday candle, 20 Nov 2026).
DAY_CLOSE = "utc0"

# CRT: C2 must close back inside C1's BODY (open-close), Ore's rule of 23 Nov 2026.
# CRT_CLOSE=range reproduces the older (looser) tests, which accepted any close inside C1's high-low.
CRT_CLOSE = os.environ.get("CRT_CLOSE", "body")

# Spread per trade, in price units: Ore's Exness Standard spreads, London session (23 Nov 2026).
PAIRS = {
    "GBPUSD": {"spread": 0.00010, "pip": 0.0001, "file": "data/gbpusd-m1-bid-2021-11-01-2026-11-19.csv"},
    "XAUUSD": {"spread": 0.24, "pip": 0.1, "file": "data/xauusd-m1-bid-2021-11-01-2026-11-19.csv"},
}

# Pairs the LIVE scanner runs (28 Nov 2026, Ore: add EUR/USD and silver). PAIRS above stays the backtests' pair set.
# Silver (XAG/USD) is only on Twelve Data's paid Grow/Venture plans: move it into LIVE_PAIRS once the plan allows.
LIVE_PAIRS = {
    **PAIRS,
    "EURUSD": {"spread": 0.00010, "pip": 0.0001, "file": "data/eurusd-m1-bid-2021-11-01-2026-11-19.zip"},
    # 28 Nov 2026, Ore: add USD/CHF either way (spec v33 did not select it). Spread assumed 1.5 pips until Ore gives his.
    "USDCHF": {"spread": 0.00015, "pip": 0.0001, "file": "data/td/usdchf-m5.csv.gz"},
    # 28 Nov 2026, Ore: add GBP/AUD and AUD/JPY (spec v34 interim). Spreads assumed (2.5 / 2.0 pips) until Ore gives his.
    "GBPAUD": {"spread": 0.00025, "pip": 0.0001, "file": "data/td/gbpaud-m5.csv.gz"},
    "AUDJPY": {"spread": 0.020, "pip": 0.01, "file": "data/td/audjpy-m5.csv.gz"},
    # 29 Nov 2026, Ore: add EUR/NZD and EUR/CAD (spec v34 did not select them). Spreads assumed (3.5 / 2.5 pips).
    "EURNZD": {"spread": 0.00035, "pip": 0.0001, "file": "data/td/eurnzd-m5.csv.gz"},
    "EURCAD": {"spread": 0.00025, "pip": 0.0001, "file": "data/td/eurcad-m5.csv.gz"},
}
PAID_PLAN_PAIRS = {
    "XAGUSD": {"spread": 0.025, "pip": 0.01, "file": "data/xagusd-m1-bid-2021-11-01-2026-11-19.zip"},
}
NAMES = {"GBPUSD": "GBP/USD", "XAUUSD": "Gold", "EURUSD": "EUR/USD", "XAGUSD": "Silver", "USDCHF": "USD/CHF",
         "GBPAUD": "GBP/AUD", "AUDJPY": "AUD/JPY", "EURNZD": "EUR/NZD", "EURCAD": "EUR/CAD"}
METALS = ("XAU", "XAG", "XPT")

# Pairs to watch closely (Ore, 29 Nov 2026): live pairs added on Ore's decision that did NOT pass their
# pre-registered prop-plan test. Fact only, not a prediction; the live record decides. Numbers are from the re-run
# after the prop-simulator fix of 29 Nov 2026 (EUR/USD then passed spec v32; GBP/AUD no longer passed v34).
WATCH_PAIRS = {
    "USDCHF": "Did not pass spec v33: its own trades made +11.5R, but adding it lowered the prop pass rate "
              "(42.2% to 37.3%). Added on your decision.",
    "GBPAUD": "Did not pass spec v34: its own trades made +4.0R, but adding it lowered the prop pass rate "
              "(37.3% to 29.4%). Added on your decision.",
    "AUDJPY": "Did not pass spec v34: its own trades made +11.0R, but adding it lowered the prop pass rate "
              "(37.3% to 30.9%). Added on your decision.",
    "EURNZD": "Did not pass spec v34: its own trades made +13.5R, but adding it lowered the prop pass rate "
              "(37.3% to 24.0%). Added on your decision.",
    "EURCAD": "Did not pass spec v34: its own trades made +13.2R, but adding it lowered the prop pass rate "
              "(37.3% to 31.4%). Added on your decision.",
}


def pair_name(pair: str) -> str:
    return NAMES.get(pair, f"{pair[:3]}/{pair[3:]}")


def is_metal(pair: str) -> bool:
    return pair[:3] in METALS


def decimals(pair: str) -> int:
    """Price decimals: gold 2, silver 3, JPY pairs 3, other FX 5."""
    return {"XAU": 2, "XAG": 3, "XPT": 2}.get(pair[:3], 3 if pair.endswith("JPY") else 5)


# Dollars per unit of a currency, used for crosses only when no live rate is known (approximate, Nov 2026).
FX_FALLBACK = {"EUR": 1.10, "GBP": 1.30, "AUD": 0.65, "NZD": 0.59, "CAD": 0.72, "CHF": 1.13, "JPY": 1 / 150}


def usd_rate(ccy: str, rates: dict | None = None) -> float:
    """Dollars per unit of `ccy`: the live rate from the scan when there is one, else the fixed fallback."""
    if ccy == "USD":
        return 1.0
    r = (rates or {}).get(ccy)
    return float(r) if r else FX_FALLBACK[ccy]


def to_usd(pair: str, amount: float, price: float, rates: dict | None = None) -> float:
    """An amount in the pair's quote currency, in USD: XXX/USD as is, USD/XXX divided by the price, crosses at the
    quote currency's dollar rate."""
    if pair.endswith("USD"):
        return amount
    if pair.startswith("USD"):
        return amount / price
    return amount * usd_rate(pair[3:], rates)


def notional_usd(pair: str, price: float, contract: float, rates: dict | None = None) -> float:
    """Value of one lot in USD: the contract for USD/XXX, price x contract for XXX/USD, contract x the base
    currency's dollar rate for crosses."""
    if pair.startswith("USD"):
        return contract
    if pair.endswith("USD"):
        return price * contract
    return contract * usd_rate(pair[:3], rates)


def usd_rates_from_prices(px: dict) -> dict:
    """Dollar rates implied by the live pairs' latest prices (no extra API calls), e.g. AUD = GBP/USD / GBP/AUD."""
    r = {}
    if px.get("EURUSD"):
        r["EUR"] = px["EURUSD"]
    if px.get("GBPUSD"):
        r["GBP"] = px["GBPUSD"]
    if px.get("USDCHF"):
        r["CHF"] = 1 / px["USDCHF"]
    if r.get("GBP") and px.get("GBPAUD"):
        r["AUD"] = r["GBP"] / px["GBPAUD"]
    if r.get("AUD") and px.get("AUDJPY"):
        r["JPY"] = r["AUD"] / px["AUDJPY"]
    if r.get("EUR") and px.get("EURNZD"):
        r["NZD"] = r["EUR"] / px["EURNZD"]
    if r.get("EUR") and px.get("EURCAD"):
        r["CAD"] = r["EUR"] / px["EURCAD"]
    return {k: float(v) for k, v in r.items()}


def fmt_price(pair: str, x) -> str:
    return "—" if x is None else f"{float(x):,.{decimals(pair)}f}"


def fmt_distance(pair: str, d: float) -> str:
    """'12.3 pips' for FX, '$4.20' for metals."""
    if is_metal(pair):
        return f"${abs(d):,.{max(2, decimals(pair))}f}"
    pip = (LIVE_PAIRS.get(pair) or PAID_PLAN_PAIRS.get(pair) or {}).get("pip") or (0.01 if pair.endswith("JPY") else 0.0001)
    return f"{abs(d) / pip:.1f} pips"


RANGE_TO_ENTRY = {"D1": ("H1", "M15"), "H4": ("M15", "M5")}
MID_TF = {"D1": "H4", "H4": "H1"}

# Range candle OPEN time must fall in [start, end). Data after `end` is never loaded.
PERIODS = {
    "design": ("2021-11-01", "2024-01-01"),
    "check": ("2024-01-01", "2025-01-01"),
    "final": ("2025-01-01", "2026-11-19"),
}

MIN_RR = 3.0
HOLD_RANGE_CANDLES = 5     # time stop after fill
HTF_LOOKBACK = 60          # range-TF candles searched for HTF FVG/OB/swings
SWING_N = 2                # candles each side for a swing
OB_SEARCH = 5              # entry-TF candles back from the sweep high to find the order block
MSNR_TOL_ATR = 0.10        # "at a level" = within 0.1 x D1 ATR(14)

# Pre-registered pass rule (spec section 6)
MIN_TRADES_DESIGN = 60
MIN_TRADES_CHECK = 25


# Spec v60 (30 Nov 2026, live by Ore's go-ahead): pairs where CRT setups no longer match the rules - CRT lost there in
# both halves of the 2022-26 live-scanner replay, also with the spread cap.
CRT_OFF_PAIRS = {"GBPAUD": "CRT lost on GBP/AUD before 2024 (-0.19R, 54 trades) and from 2024 (-0.10R, 117), and still "
                           "with the 30% spread cap (spec v60)."}
