# CPR with market and Bank Nifty confirmation

This experiment uses hourly Nifty 50 signals and synchronized Bank Nifty candles from 20 January 2025 through 18 December 2026. It uses the same fixed 09:15–15:30 IST window as the earlier hourly study.

## Rules

For each Nifty breakout or retest, require the previous complete daily close of both indices to be above their respective trailing 20-session simple moving average for longs, or below for shorts. At the Nifty signal candle close, Bank Nifty must also close above its previous session CPR pivot for longs, or below it for shorts. Enter at the next Nifty candle open. Only the first qualifying signal of each setup per day is evaluated, so a rejected signal is not replaced by a later one.

The original stop and 2R target rules apply. Stops take precedence if both levels are touched in one candle. Daily averages and pivots use only prior sessions. Both hourly closes are assumed available at the same candle boundary. Missing confirmation data rejects the signal.

## Results

| Setup | Filter | Signals | Win rate | Gross index points | Mean R |
|---|---|---:|---:|---:|---:|
| Breakout | Unfiltered | 138 | 50.0% | +929.16 | +0.075 |
| Breakout | Confirmed | 36 | 44.4% | +196.81 | 0.000 |
| Retest | Unfiltered | 66 | 39.4% | +178.50 | +0.029 |
| Retest | Confirmed | 15 | 40.0% | +24.45 | +0.153 |

The chronological holdout starts 27 May 2026. Confirmed breakout had 16 signals, +191.64 points and +0.139 mean R. Confirmed retest had 6 signals, +52.75 points and +0.325 mean R. These small samples provide limited evidence. This filter was designed after viewing earlier results, so the holdout is exploratory.

## Accounting limits

These are hypothetical index point moves. Brokerage, exchange fees, STT, slippage, income tax, margin and lot sizes are excluded. Futures and options require actual contract prices and quantities for rupee P&L. Tax depends on financial-year net income and personal circumstances. Use the project's fo_report.py with actual closed contract trades and a specified tax assumption for estimates.

## Reproduce

Run `python3 confirmed_cpr.py --directory PATH --output cpr_results/confirmed` with NIFTY.csv and BANKNIFTY.csv from the hourly download. The summary includes the unfiltered comparison and chronological split. The trade ledger contains confirmed signals.
