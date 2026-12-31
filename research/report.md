# CPR research report

## Nifty 50 exploratory run

Source: Yahoo Finance chart candles, five minute interval, downloaded 19 December 2026. Universe: current Nifty 50 constituent list from Nifty Indices. This is an exploratory sample.

50 symbols, 217 trades, 62 wins (28.6%). 7 symbols finished positive.
Mean independent return -1.29%, median -1.42%. Each symbol had its own ₹100,000 starting capital. These figures are not a combined portfolio return.

The downloaded range was 19 November through 18 December. The simulator skipped incomplete sessions and required a complete prior session. Trades occurred 8 through 18 December, only nine trading dates. There were 550 incomplete symbol sessions. Results are too short to establish an edge.

Rules: long only, previous session CPR top crossing on a completed candle, entry at next open, at most one trade per day, 0.5% stop, 1% target, exit at session close. Assumed costs 10 basis points per side and slippage 5 basis points per side. If both stop and target are touched in a candle, the stop is assumed first unless the open already reaches the target.

| Symbol | Return | Trades | Closed trade drawdown |
|---|---:|---:|---:|
| BSE | 1.47% | 2 | 0.00% |
| CIPLA | 1.15% | 6 | 0.75% |
| LT | 1.00% | 2 | 0.00% |
| INFY | 0.73% | 3 | 0.74% |
| ITC | 0.60% | 6 | 0.88% |

The current constituent list introduces survivorship bias. Yahoo intraday candles can be incomplete and are not verified against Kite. Fills and charges are approximations. Drawdown uses closed trades only. See the CSV files for the full symbol and trade breakdown.
