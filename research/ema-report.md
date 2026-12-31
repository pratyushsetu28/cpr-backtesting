# EMA confirmation study

The existing daily CPR, 20-session daily trend and Bank Nifty confirmation rules are retained. Add a 20-period EMA on hourly closes for both Nifty and Bank Nifty. At the signal candle close, longs require both closes above their EMA and both EMAs rising. Shorts require both closes below their EMA and both EMAs falling. Entry remains the next candle open. EMA is seeded with the first close and requires 20 candles after an incomplete session reset.

## Results

| Setup | Existing signals | Existing gross points | EMA signals | EMA gross points | EMA mean R |
|---|---:|---:|---:|---:|---:|
| Breakout | 37 | +321.11 | 35 | +352.81 | +0.067 |
| Retest | 16 | +223.85 | 14 | +227.15 | +0.211 |

The latest 30% starts 19 May 2026. EMA breakout: 15 signals, +164.54 points. EMA retest: 5 signals, +4.25 points. Results are exploratory and the sample is small. Breakout and retest can overlap. These are separate gross index point series, with no contract prices, charges, slippage or income tax. They do not establish rupee profit.

This study retains daily CPR on hourly candles. The exact rules of the linked video's hourly CPR setup have not been verified.

## Reproduce

Run `python3 ema_cpr.py --directory PATH --output cpr_results/ema` with NIFTY.csv and BANKNIFTY.csv from the hourly download. Use `--period` to change the EMA length. The summary includes the earlier and holdout periods.
