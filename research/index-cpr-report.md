# Nifty and Bank Nifty CPR research

## Expanded sample

Public Yahoo Finance index candles, five minute interval, downloaded 19 December 2026. The requested window was 59 calendar days. Data ran from 21 October through 18 December, with 41 observed sessions per index. One incomplete session per index was skipped, and the first complete session supplies the next day's CPR. Trades ran from 23 October through 18 December.

| Index | Setup | Signals traded | Wins | Win rate | Gross points | Mean R |
|---|---|---:|---:|---:|---:|---:|
| Nifty | Breakout | 23 | 14 | 60.9% | 1,275.66 | 0.601 |
| Nifty | Retest | 22 | 5 | 22.7% | -239.50 | -0.318 |
| Bank Nifty | Breakout | 25 | 8 | 32.0% | 665.80 | -0.200 |
| Bank Nifty | Retest | 19 | 10 | 52.6% | 1,205.70 | 0.579 |

Each setup runs independently, with at most one trade per session. CPR uses the preceding complete session's high, low and close. A breakout requires a close crossing the CPR boundary. A retest must occur within six candles after a breakout, touch within 0.05% of the boundary and close on the breakout side. A close back inside invalidates the pending retest. Entry is the next candle's open. Breakout stops use the opposite CPR boundary. Retest stops use the retest candle's low or high. The target is twice the initial risk. If both stop and target are touched, the stop is assumed first unless the open already reaches the target. Remaining positions exit at the last candle close.

These are index point movements, not executable futures or options returns. The run omits spreads, slippage, brokerage, taxes and margin. Mean R is the average of each trade's gross points divided by its initial risk. It can be negative even when total points are positive. The sample is short, public data is unverified against Kite, and signals have not been validated out of sample.

To reproduce, use `python3 index_cpr.py --download --days 59`. The result files are under `cpr_results/index_research/`. Longer intraday history requires a source with sufficient licensed data.
