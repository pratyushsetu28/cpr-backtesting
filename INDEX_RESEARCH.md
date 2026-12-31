# Index research and tax reporting

## Index signals

Run `python3 index_cpr.py --download --days 59`. Public five minute index history is limited to the recent window. For a longer licensed dataset, place `NIFTY.csv` and `BANKNIFTY.csv` in a directory and run `python3 index_cpr.py --directory PATH`. Each CSV needs timestamp, open, high, low and close, using India time or ISO timestamps with offsets.

For a longer Kite index run, install `requirements.txt` and run `python3 kite_index.py --days 365`. Complete the local Kite Connect login when prompted. The script downloads the two index series in chunks and runs the same signal study. Kite availability may vary. This downloads index candles, not expired derivative contracts.

The simulator uses the 09:15 through 15:25 candle starts and exits by the 15:30 boundary. The prior session close used for CPR is the last included candle close. This fixed research window does not model the closing auction or later derivative trading hours. NSE changed the closing auction and derivatives hours in December 2026. Check the relevant contract schedule before extending the window.

Index point moves are not tradable profit. For futures or options, use actual contract candles and select the contract using information available at entry. Option premiums depend on strike, expiry, volatility and time decay. Kite does not provide expired option intraday history; continuous futures history is daily only. A longer contract backtest needs an appropriate historical data provider or data collected in advance.

## Contract trade report

`fo_report.py` accepts a CSV of closed NSE trades. It estimates charges for trades dated 1 April 2026 onward. Each row needs `date,underlying,kind,side,quantity,entry_price,exit_price`. Use NIFTY or BANKNIFTY, FUT or OPT, LONG or SHORT. Quantity is total units including the lot multiplier. Prices must be actual contract prices or separately simulated contract fills. An optional `actual_charges` column overrides estimated total charges with the amount from the contract note. The model assumes two executed orders and does not handle exercise or expiry settlement.

Run `python3 fo_report.py trades.csv`. It writes trade and financial year reports under `cpr_results/fo_report/`. To illustrate income tax, add `--income-tax-rate PERCENT` using an assumed incremental rate including applicable cess and surcharge. Without this input, income tax and after tax profit are blank. This estimate applies the rate to positive net profit for each financial year. It does not calculate your slab, other income, deductions, loss offsets or carry forwards. It is not a tax return.

The charge estimates use Zerodha's NSE rates checked 19 December 2026. Futures STT is 0.05% of sell value and options STT is 0.15% of sell premium. Brokerage, exchange fees, SEBI fees, stamp duty and GST are included. Actual charges can differ due to order splitting, rounding, extra broker fees and rate changes. STT on exercise is 0.15% of intrinsic value and is outside this closed-trade model. Reconcile with contract notes.

Eligible exchange traded derivatives generally fall under non speculative business income. The applicable income tax depends on your overall circumstances and tax regime. A qualified tax adviser can assess turnover, expenses, losses and audit requirements.

Sources: [Zerodha charges](https://zerodha.com/charges/), [STT revision](https://zerodha.com/marketintel/bulletin/445377/revision-in-stt-securities-transaction-tax-from-1st-april-2026), [Income Tax Department](https://wm.incometaxindia.gov.in/w/business-or-profession), [NSE closing auction guidance](https://nsearchives.nseindia.com/web/mediaattachment/2026-11/FAQs_for_CM_and_FO_FOR_CAS_2.0_20261109152618.pdf), [Kite history limits](https://kite.trade/forum/discussion/15522/retrieving-expired-instrument-tokens).

## Expanded hourly study

Run `python3 hourly_cpr.py --download --directory cpr_results/hourly` for up to 700 calendar days of public hourly index data. See [hourly results](research/hourly-report.md). Hourly signals use a one-candle retest window and a chronological 30% holdout. The fixed session window ends at 15:30 IST and excludes later trading. Results are gross index points, with no contract pricing, costs or tax.

## Trend and Bank Nifty confirmation

See [confirmed research](research/confirmed-report.md). Run `python3 confirmed_cpr.py --directory PATH` with the hourly index CSVs.
