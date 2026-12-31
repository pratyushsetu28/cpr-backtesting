# Extended hourly CPR optimization

The search adds a latest signal time, maximum CPR width relative to ATR, and optional previous-session 20-day SMA trend agreement to the previous EMA and ATR search. Both indices still need aligned hourly CPR and EMA direction. Target remains 1.5R. At most one entry per day.

Hill climbing uses adjacent parameter values and scores mean R minus half the maximum drawdown in R divided by trade count. At least 30 training trades are required. Four expanding-window tests start at 50%, 60%, 70% and 80% of complete sessions. Earlier sessions select each configuration. The baseline is EMA 20, ATR 14, stop 1.5 ATR.

## Walk-forward comparison

| Metric | Extended | Baseline |
|---|---:|---:|
| Trades | 143 | 152 |
| Win rate | 50.35% | 46.71% |
| Profit factor in R | 1.261 | 1.183 |
| Mean R | 0.059 | 0.041 |
| Maximum drawdown | 7.08% | 7.57% |
| Ending capital | ₹1,08,488 | ₹1,06,038 |

The selected extended rules used EMA 10, 1.5 ATR stops and a cutoff at the 13:15 signal candle. ATR periods varied by fold. Width and daily SMA filters were not selected. The last segment lost 0.343R with the extended rule.

## Cost sensitivity

At an assumed 0.05R cost per trade, extended capital is ₹1,01,004. At 0.10R it is ₹94,033. These are hypothetical costs. Capital starts at ₹1,00,000 with 1% of current equity at risk per trade. Spot fills and contract sizing are idealized. Taxes, actual brokerage and margin are excluded.

Repeated searches on the same history increase overfitting risk. The apparent improvement needs fresh forward data and realistic contract costs before any conclusion about tradability.

## Reproduce

Run `python3 optimize_extended.py --directory PATH --output cpr_results/extended` with the hourly index CSVs. Fold settings, trade ledgers and cost sensitivity are included.
