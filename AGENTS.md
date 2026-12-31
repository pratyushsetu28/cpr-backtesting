# Project context

This is a local research project for Nifty 50 and Bank Nifty index derivatives research. Focus new work on these two underlyings.

Keep index CPR signals and simulations in `index_cpr.py`. Signals may only use completed candles. Entries occur at the next candle open. Use actual contract prices for derivative P&L and `fo_report.py` for estimated charges. The older equity tools are retained for reference.

Keep credentials and downloaded data out of Git. Document strategy assumptions, transaction costs, data coverage and source licenses when changing research rules. No live order execution is implemented.
