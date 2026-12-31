# Hourly CPR agreement and stop study

Nifty and Bank Nifty must each close outside their own previous-hour CPR in the same direction, with price and slope agreeing with EMA 20. At least one index must cross its own CPR boundary. Enter at the next candle open, taking the earliest eligible signal across both indices, with Nifty winning ties. At most one trade per day. No forced entries.

The target is 1.5 times initial risk. Compare the opposite CPR boundary, signal candle extreme, and stops 1 or 1.5 times Wilder ATR 14 from entry. ATR includes the completed signal candle. Entries are paired across stop rules and skipped if either structural stop is invalid. ATR and EMA are reset after incomplete sessions. The 15:15 candle is treated as the final partial candle. Stops take priority if both levels are touched in one candle.

## Results

| Stop | Earlier mean R | Holdout trades | Holdout sum R | Full-period ending capital |
|---|---:|---:|---:|---:|
| CPR boundary | -0.121 | 95 | -16.578 | ₹65,050 |
| Candle extreme | -0.041 | 95 | -8.036 | ₹83,784 |
| 1 ATR | +0.004 | 95 | -3.233 | ₹96,758 |
| 1.5 ATR | +0.049 | 95 | +1.204 | ₹111,227 |

The earlier 70% selected 1.5 ATR by mean R. The holdout starts 19 May 2026 and returned +0.013R per trade on average with this stop. Its full-period 300 trades had 50% wins and 7.57% maximum closed-trade drawdown. This is exploratory research using previously examined data.

## Capital assumptions

Each variant starts with ₹1,00,000 and risks 1% of current equity per trade, compounding. The simulation uses spot index moves and idealized fills. It excludes contract sizing, futures basis, option premiums, charges, slippage and taxes. Rupee balances are hypothetical risk-normalized illustrations. The small holdout edge could disappear with costs. Index spot cannot be traded directly.

## Reproduce

Run `python3 hourly_agreement.py --directory PATH --output cpr_results/agreement` using the hourly NIFTY.csv and BANKNIFTY.csv files. The summary and trade ledger contain the results.
