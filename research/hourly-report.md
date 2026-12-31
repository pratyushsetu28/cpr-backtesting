# Hourly CPR research

Source: Yahoo Finance hourly OHLC for NIFTY (^NSEI) and BANKNIFTY (^NSEBANK), downloaded 19 December 2026. Range 20 January 2025–18 December 2026. Each index has 470 complete sessions and 3 incomplete sessions excluded. A complete session requires seven candles starting at 09:15 through 15:15 IST. The last candle is treated as the final session candle.

## Results

Each row is a separate hypothetical index signal series. Points are gross index movements, summed without position sizing. They are not rupee profit or tradable futures/options returns.

| Index | Setup | Signals | Win rate | Gross points | Mean R | Holdout signals | Holdout points | Holdout mean R |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| NIFTY | breakout | 138 | 50.0% | 929.16 | 0.075 | 48 | 273.25 | 0.049 |
| NIFTY | retest | 66 | 39.4% | 178.5 | 0.029 | 22 | -221.45 | -0.237 |
| BANKNIFTY | breakout | 170 | 42.4% | -2491.19 | -0.094 | 53 | -1593.91 | -0.169 |
| BANKNIFTY | retest | 66 | 24.2% | -2507.1 | -0.34 | 21 | -733.9 | -0.364 |

## Method

The prior complete session supplies CPR levels. Breakout enters on the next candle open after a close crosses a CPR boundary. Retest requires a touch within 0.05% of that boundary and a close back outside it within one following hourly candle. The first qualifying signal per session is considered for each setup. Breakout stops at the opposite CPR boundary, retest at the signal candle extreme. Target is 2R. Stops take precedence when both stop and target are touched within one candle. Positions close at the session close if neither is reached. An incomplete session resets the prior-session reference.

The last 30% of complete sessions, beginning 27 May 2026, form the chronological holdout. Rules were fixed for this run. This is an exploratory split, without parameter optimization. Hourly results are a separate experiment from the earlier five-minute study. Intrabar price ordering is unknown. No fees, slippage, tax, lot sizes, futures basis or option premiums are modeled. Index points cannot establish net profit. Actual derivative contract fills and applicable charges and tax information are required for rupee reporting.

## Files and reproduction

`summary.csv` contains all, earlier and holdout results. `trades.csv` contains individual hypothetical trades. From the project directory run `python3 hourly_cpr.py --download --directory cpr_results/hourly` to fetch the latest available hourly history and rerun. To rerun against saved input CSVs, place NIFTY.csv and BANKNIFTY.csv in that directory and omit `--download`. Public history rolls forward and may change.
