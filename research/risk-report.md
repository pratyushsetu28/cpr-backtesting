# Stop and target comparison

Same hourly CPR, trend, Bank Nifty and EMA 20 entries as the previous study. Initial stop is the opposite CPR boundary for breakout and the signal candle low/high for retest. Target distance is 1.5 or 2 times the entry-to-stop distance. Entries with nonpositive risk are skipped. Stops take priority when both stop and target are touched in the same candle. Positions otherwise close at the session end.

| Setup | Risk:reward | Signals | Gross index points | Mean R | Holdout points |
|---|---|---:|---:|---:|---:|
| Breakout | 1:1.5 | 35 | +223.93 | -0.001 | +130.13 |
| Breakout | 1:2 | 35 | +352.81 | +0.067 | +164.54 |
| Retest | 1:1.5 | 14 | +125.87 | +0.032 | -18.20 |
| Retest | 1:2 | 14 | +227.15 | +0.211 | +4.25 |

Holdout begins 19 May 2026. The sample is small and the comparison is exploratory. The 2R target performed better on gross points and mean R here. In an idealized stop-or-target-only system, break-even win rates before costs are 40% at 1.5R and 33.3% at 2R. Session exits, gaps and costs change those thresholds.

Index points are not rupee profit. Contract prices, lot sizes, slippage, brokerage and tax remain unmodeled. Stops can fill worse than expected in fast markets. Each setup is evaluated independently.

Run `python3 ema_cpr.py --directory PATH --reward-r 1.5 --output cpr_results/r15` or use `--reward-r 2` for the 2R case. Each folder contains a summary and trade ledger.
