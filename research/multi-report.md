# Daily and hourly CPR comparison

The study uses Nifty and Bank Nifty hourly index candles from 23 December 2024 through 18 December 2026. Each index has 489 complete sessions. Four incomplete sessions are excluded. The fixed research window is 09:15–15:30 IST.

## Rules

Daily CPR uses the preceding complete session's high, low and close. Hourly CPR uses the preceding completed candle within the same session. Breakouts cross a boundary at candle close. Retests touch the frozen breakout boundary within the next candle and close outside it. Both indices must agree with their prior 20-session daily SMA trend and their hourly EMA 20 direction and slope. The supporting index must close on the matching side of its prior daily pivot. Entry is next candle open.

Stops use the opposite CPR boundary for breakouts and the signal candle extreme for retests. Targets are 1.5R and 2R. Stops take priority when both levels are touched in one candle. Positions close at the last candle close if neither is reached.

## One trade per day

The confirmed policy selects the earliest qualifying signal across both indices, with Nifty winning ties. Days without signals are skipped. The forced daily policy adds a late Nifty trade when no signal qualifies, using the 14:15 candle close versus EMA for direction and entering at 15:15. Its stop distance is the signal candle range, with a minimum of 0.05% of entry. These fallback trades lack the CPR and cross-index confirmations. Warmup and missing data still prevent a trade on every market day. The per-index policy independently selects one qualifying signal per index per day, so it can have two trades in a day.

## Results

| CPR | Target | Confirmed trades | Confirmed gross points | Forced daily trades | Forced daily gross points |
|---|---:|---:|---:|---:|---:|
| Daily | 1.5R | 57 | +149.37 | 409 | +95.00 |
| Daily | 2R | 57 | -20.97 | 409 | -51.07 |
| Hourly | 1.5R | 138 | -1640.22 | 409 | -1812.69 |
| Hourly | 2R | 138 | -1466.46 | 409 | -1614.66 |

The summary also includes separate index results under per_index. These are exploratory spot-index simulations. Points across indices are not comparable rupee returns. Contract prices, lot sizes, charges, slippage, margin and taxes are excluded. The linked video's exact rules remain unverified. This hourly CPR definition is our explicit research interpretation.

## Reproduce

Run `python3 multi_cpr.py --directory PATH --output cpr_results/multi` with the two hourly index CSVs. The output contains the summary and simulated trade ledger.
