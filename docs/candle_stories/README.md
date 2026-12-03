# Candle stories: every shape, what traders say it means, and how we test it

Ore, 3 Dec 2026: "each candle is a story and the story unfolds into different stories but it is a repetitive pattern, each candlestick leaves behind its footprint ... a Daily candlestick can tell a lot of stories before we even look at the bigger picture."

This page is the research half. The test half is `docs/spec-v80-candle-stories.md` (pre-registered before any number was run) and its report `backtest/reports/candle_stories_v80.md`.

## 1. The four prices and what each one records

A candle is four prices from one period: open, high, low, close. Everything a candle "says" comes from where these four sit relative to each other, relative to earlier candles, and relative to the market's normal daily range (ATR).

| Part | Plain meaning | The story traders read |
|---|---|---|
| Open | First traded price of the period | Where the day's auction started. On forex the open is almost always yesterday's close (no overnight gap), so the open carries little news on its own. |
| High | Furthest buyers pushed | The edge where selling finally stopped the push. |
| Low | Furthest sellers pushed | The edge where buying finally stopped the push. |
| Close | Last price | Who was in control when the period ended. The most watched price. |
| Body (open to close) | Net move of the period | Long body = one side pushed and held. Short body = neither side got far. |
| Upper wick (high to top of body) | Prices tried and given back | "Rejection" of higher prices: buyers reached up, sellers pushed it back. |
| Lower wick (bottom of body to low) | Prices tried and given back | "Rejection" of lower prices: sellers reached down, buyers pushed it back. |
| Close location (where the close sits in the high-low range, 0 = at low, 1 = at high) | One number for "who won" | Close near the high = buyers won the day; near the low = sellers won; middle = a draw. |
| Size versus ATR | How big the day was compared with normal | A big day = strong participation or news; a small day = quiet, often before a bigger move. |

Caveat that matters for us: a candle shows outcome, not who traded. A long lower wick says price went down and came back; it does not show whether "smart money" bought. Every source that claims to read institutional intent from a candle alone is giving an interpretation, not a measurement (forex has no central volume).

## 2. Single-candle shapes

Definitions are the ones the test uses (numbers in share of the candle's range, R = high - low).

| Shape | Definition used | Story told in the books | Direction claimed |
|---|---|---|---|
| Marubozu (bull / bear) | Body at least 85% of the range | One side controlled from open to close, no fight back. | Continuation |
| Strong body | Body 60-85% | Clear control, small fight back. | Continuation |
| Doji | Body at most 10% | Open = close: buyers and sellers ended even. Indecision; after a long run, a warning. | Neutral (reversal after a trend) |
| Long-legged doji | Doji with both wicks at least 30% | Both sides pushed hard, both failed. Big indecision. | Neutral |
| Dragonfly doji | Doji with almost no upper wick (at most 10%) | Sellers drove price down, buyers took it all back to the open. | Bullish |
| Gravestone doji | Doji with almost no lower wick | Buyers drove price up, sellers took it all back. | Bearish |
| Spinning top | Body at most 35%, both wicks present | Small net move, both sides active. | Neutral |
| Hammer | Small body at the top (lower wick at least 2x body, upper wick at most 15%) after a fall | Sellers pushed lower, buyers rejected it hard by the close. | Bullish reversal |
| Hanging man | Same shape after a rise | Sellers showed they can push the price down: early warning. | Bearish reversal |
| Shooting star | Small body at the bottom (upper wick at least 2x body, lower wick at most 15%) after a rise | Buyers pushed higher, rejected hard. | Bearish reversal |
| Inverted hammer | Same shape after a fall | Buyers tried higher; a first sign of buying. | Bullish reversal |
| Pin bar (price-action name) | Hammer / shooting-star shapes regardless of trend | Rejection of one side. | Opposite the long wick |
| Big candle / small candle | Range at least 1.5x ATR / at most 0.6x ATR | Expansion / contraction. | Volatility story |
| NR4 / NR7 | Narrowest range of the last 4 / 7 days (Crabel) | Coiling before a release. | Bigger range next (no direction) |
| Wide-range day (WR7) | Widest of the last 7 | Exhaustion or the start of a move. | Disputed |

## 3. Two-candle stories (today against yesterday)

This is where most of the "story" lives, and where CRT and ICT sit.

| Story | Definition used | Story told | Direction claimed |
|---|---|---|---|
| Inside day | High below yesterday's high and low above yesterday's low | Market paused inside yesterday's range: balance, energy building. | Neutral, breakout expected |
| Outside day (bull / bear close) | Took both yesterday's high and low, closed up / down | Swept both sides, the closing side won. | Continuation of the close |
| Swept yesterday's high, closed back inside (CRT bearish) | High above yesterday's high, close back below it | Buyers above yesterday's high were trapped: a "turtle soup" / CRT. Romeo: candle 2 of a CRT. | Bearish, target yesterday's 50% and low |
| Same, close inside yesterday's body (Ore's rule) | As above but close inside yesterday's open-close | Stricter CRT (Ore's 23 Nov rule). | Bearish |
| Swept yesterday's low, closed back inside (CRT bullish) | Mirror | Sellers below the low trapped. | Bullish |
| Breakout close | Closed above yesterday's high (or below its low) | Acceptance above the old range: the level gave way. ICT: the draw continues. | Continuation |
| Bullish / bearish engulfing | Today's body covers yesterday's whole body, opposite colour | The other side took over everything yesterday built. | Reversal |
| Bullish / bearish harami | Today's body inside yesterday's body, opposite colour | The run lost its push. | Reversal (weak) |
| Piercing line / dark cloud cover | After a strong down (up) body, today closes past the middle of it but not past its open | Half of yesterday's move taken back. | Reversal |
| Tweezer bottom / top | Two lows (highs) within 0.05 ATR, first candle down, second up (mirror) | Same price defended twice. | Reversal |
| Gap patterns (kicker, abandoned baby, rising/falling windows) | Need a gap between candles | - | Not testable on forex: the open is yesterday's close. Skipped. |

## 4. Three-candle stories

| Story | Definition used | Story told | Direction |
|---|---|---|---|
| Morning star / evening star | Strong body (at least 50%), then a small body (at most 30%), then a candle that closes past the middle of the first | Push, stall, reversal. | Reversal |
| Three white soldiers / three black crows | Three same-colour strong bodies (at least 50%), each closing beyond the last and near its extreme (close location at least 0.7) | Steady control three days running. | Continuation (books say reversal after long runs) |
| Three inside up / down | Harami, then a close beyond the first candle's open | Reversal confirmed. | Reversal |
| Three outside up / down | Engulfing, then a close beyond the engulfing candle | Reversal confirmed. | Reversal |
| CRT 3-candle (Romeo) | Candle 1 range, candle 2 sweeps one side and closes inside, candle 3 expands | Already tested 50+ times in this project (v1-v79): candle 2's close inside predicts the 50% only at about chance after spread. | (tested) |

## 5. The daily candle as one auction (ICT power of three, Larry Williams)

- ICT "power of three" (accumulation, manipulation, distribution): a bullish daily candle often opens, first drops below the open (manipulation, forming the low early), then rallies and closes near the high. Read: for a bullish day, the low tends to be made early (Asia / London) and the high late (New York); mirror for bearish. Traders use it to say "if today is bullish, buy below the open". The test checks whether yesterday's candle tells you today's direction at all, and whether the extreme that today takes first can be predicted. Conventions conflict between sources about the day's start (00:00 New York, 17:00 New York, the London open); we use GMT+0 (Exness MT5, Ore's broker) as everywhere else in this project.
- Previous day high / low as the day's draw: ICT and CRT traders expect price to run to the previous day's high or low; this project already measures that inside CRT and DOL (v76).

## 6. Context changes the reading

Every serious source says the same candle means different things in different places: a hammer after a fall at support is not the same as a hammer in the middle of a range. The test therefore also splits each story by:
- prior move: last 5 days up or down (Nison's rule that a hammer needs a prior decline);
- location: close within the top or bottom 20% of the last 20 days' range;
- size: big / normal / small day.

## 7. What published evidence says (before our test)

- Bulkowski (Encyclopedia of Candlestick Charts, 2008, about 100 patterns on US stocks) measured how often each pattern reversed or continued and how far price moved over the next 10 days. His own ranking separates "reverses often" from "moves far": e.g. bullish engulfing reverses often but ranks low on how far price goes after. His site blocked automated reading here, so no figures are quoted.
- Marshall, Young & Rose (2006-07, Dow Jones stocks 1992-2002, 28 candlestick signals, bootstrap test): no signal predicted prices.
- Caginalp & Laurent (1998, S&P 500 stocks): some three-day reversal patterns gave small profits over two days.
- Studies on Asian stock markets (Taiwan, Thailand) report mixed or no predictive power after costs.
- I found no solid academic test of daily candlestick patterns on forex. Our test fills that gap for the 24 markets we hold (Nov 2021 - Nov 2026).

Sources: [Bulkowski, The Pattern Site, candle performance](https://www.thepatternsite.com/CandlePerformers.html) (not readable automatically); [Bulkowski in Traders.com, 2011](https://www.traders.com/Documentation/FEEDbk_docs/2011/11/Bulkowski.html); [Fidelity: the eight best candles](https://fidelity.com/bin-public/060_www_fidelity_com/documents/EightBestCandles.pdf); [StockCharts: candlestick scans ranked](https://articles.stockcharts.com/article/stockcharts-insider-every-candlestick-scan-in-the-library-ranked-and-why-the-popular-ones-may-fall-short/); [Marshall, Young & Rose, Market Timing with Candlestick Technical Analysis](https://c.mql5.com/forextsd/forum/211/Market%20Timing%20with%20Candlestick%20Technical%20Analysis.pdf); [CXO Advisory, Candlesticks or fiddlesticks](https://www.cxoadvisory.com/technical-trading/candlesticks-fiddlesticks/); [Caginalp & Laurent, The Predictive Power of Price Patterns](https://c.mql5.com/forextsd/forum/210/The%20Predictive%20Power%20of%20Price%20Patterns.pdf); [TradingView, power of three ideas](https://www.tradingview.com/ideas/powerofthree/); [TradingView, inside a candle: hidden order flow](https://www.tradingview.com/chart/EURUSD/BGrWydB4-Inside-a-Candle-How-to-Read-Hidden-Order-Flow-Without-a-DOM); Nison, Japanese Candlestick Charting Techniques (definitions; from memory, standard); Crabel, Day Trading with Short Term Price Patterns (NR4/NR7; from memory, standard).

## 8. Going deeper: candles as context on every timeframe (added 3 Dec 2026, after v80)

Ore after v80: candle reading "goes for every timeframe and it is not a strategy of its own, it is to boost confidence and add confluence and context". So the question changes from "does a candle predict tomorrow?" to "at the moment a setup appears, does the story the candles are telling on each timeframe agree with the trade, and are agreeing trades better?".

How experienced candle readers use this (Nison's "candles need context"; Al Brooks' bar-by-bar reading; ICT's daily/weekly "power of three"; Romeo's CRT):

1. **Nesting.** Every higher-timeframe candle is made of lower ones: one H4 candle = four H1 candles = sixteen M15. A hammer on H4 is a fall then a recovery on H1, a breakdown then a reclaim on M15. The same move is a different story depending on which candle you read, so a reader checks the stack: W1 -> D1 -> H4 -> H1 -> M15.
2. **The last closed candle on each timeframe** says who won its period: where it closed in its range (close location), which prices it rejected (wicks), what it did against the candle before (broke out, swept and closed back inside, stayed inside), and whether it was a displacement (big body, much bigger than normal).
3. **The forming candle** is the story in progress. Two readings:
   - *Open as the reference (power of three).* A bullish day usually trades below its open first, then rallies; a bearish day trades above the open first. Buying below the forming candle's open (or selling above it) is buying the "manipulation" part of the candle.
   - *The sweep in progress (CRT).* If the forming candle has already run the previous candle's low and is back above it, a bullish CRT is forming; mirror for bearish.
4. **Failed patterns.** A pattern whose extreme is broken the other way is a story too: a hammer followed by a close below the hammer's low says buyers failed; traders read that as a signal the other way (Bulkowski reports failed patterns separately for this reason).
5. **Compression and expansion.** Small/inside/NR7 candles are coiling; a big candle after them is the release. v80 showed this part is real for size (quiet follows quiet relative to normal, big follows big).
6. **Agreement across the stack** is what readers call confluence: when W1, D1, H4, H1 and M15 last candles all closed strong in the trade's direction, the story is aligned; when the daily rejected higher prices but the M15 entry is a buy, the story conflicts.

This is what spec v81 measures: every one of these readings on five timeframes at the decision moment of every live-strategy trade, turned into agree / against votes, and whether agreeing trades did better.
