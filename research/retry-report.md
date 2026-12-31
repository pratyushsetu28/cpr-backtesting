# Retry after a loss

At most two trades per day across both indices. Stop after a first win or breakeven. After a first loss, take a second trade only if a fresh qualifying signal occurs after the first exit. Position risk remains 1% of current equity on each trade. Both indices must agree on hourly CPR and EMA direction. Stop is 1.5 ATR and target is 1.5R. Signal cutoff is the 13:15 candle start.

## Full historical comparison

| EMA / ATR | Policy | Trades | Retries | Ending capital | Max drawdown |
|---|---|---:|---:|---:|---:|
| 10 / 10 | One | 275 | 0 | ₹1,18,393 | 7.08% |
| 10 / 10 | Retry after loss | 277 | 2 | ₹1,18,815 | 7.41% |
| 10 / 20 | One | 272 | 0 | ₹1,19,087 | 7.01% |
| 10 / 20 | Retry after loss | 274 | 2 | ₹1,19,516 | 7.39% |
| 20 / 14 | One | 253 | 0 | ₹1,14,108 | 7.31% |
| 20 / 14 | Retry after loss | 255 | 2 | ₹1,14,525 | 7.49% |

The later 30% for EMA 10 / ATR 10 ended at ₹1,04,263 with one trade and ₹1,03,677 with retry, starting each period at ₹1 lakh. Only one retry occurred in that period. This is exploratory and offers very little evidence about retries.

## Assumptions

Each full-period simulation starts at ₹1,00,000. Hypothetical spot fills exclude contract sizing, margin and taxes. Cost scenarios of 0.05R and 0.10R per trade are in summary.csv. The retry decision uses the scenario's net R. Intrabar stop takes precedence if both levels touch. A new signal can be evaluated at the close of the exit candle. No increase in risk after a loss is assumed.

Run `python3 recovery_cpr.py --directory PATH --output cpr_results/recovery` with the hourly index CSVs. The ledger contains each simulated trade.
