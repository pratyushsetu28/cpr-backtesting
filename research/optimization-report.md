# Hourly CPR hill-climbing study

Both Nifty and Bank Nifty must agree relative to their own previous-hour CPR and EMA direction. The earliest qualifying crossover is taken, with Nifty winning ties. At most one trade per day. Stop is a multiple of Wilder ATR from entry, and target is 1.5R.

## Search

Start at EMA 20, ATR 14, multiplier 1.5. Hill climb adjacent grid values for EMA 10/20/30/40, ATR 10/14/20, and multiplier 1/1.25/1.5/1.75/2. Score is mean R minus half the maximum drawdown in R divided by trade count, requiring 30 training trades. Stop when no adjacent move improves the score. This can find a local optimum.

Four expanding-window tests start after 50%, 60%, 70% and 80% of complete sessions. Each selection uses only earlier sessions. The baseline stays at EMA 20, ATR 14 and 1.5 ATR. Later periods were examined in earlier research, so these tests remain exploratory.

## Combined walk-forward results

| Metric | Hill climb | Baseline |
|---|---:|---:|
| Trades | 158 | 152 |
| Win rate | 48.73% | 46.71% |
| Mean R | 0.047 | 0.0405 |
| Profit factor in R | 1.215 | 1.183 |
| Maximum drawdown | 7.29% | 7.57% |
| Ending capital | ₹1,07,381 | ₹1,06,038 |

Capital starts at ₹1,00,000 and risks 1% of current equity per trade. Results use hypothetical spot fills and rounded R. The final walk-forward segment lost 1.697R for the optimized rule and 1.444R for the baseline.

## Cost sensitivity

At an assumed 0.05R round-trip cost per trade, optimized capital falls to ₹99,225 and baseline to ₹98,279. At 0.10R, they fall to ₹91,686 and ₹91,084. These are stress assumptions, not broker charges. Real contract prices, margin, taxes, slippage and lot sizing remain unmodeled.

The modest improvement does not establish a tradable edge. Further forward paper testing with actual contract prices and costs is needed.

## Reproduce

Run `python3 optimize_cpr.py --directory PATH --output cpr_results/optimization` with the hourly index CSVs. The output includes fold settings, trade ledgers and cost sensitivity.
