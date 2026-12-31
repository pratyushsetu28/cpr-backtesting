![Project banner](docs/assets/banner.svg)

# CPR Backtesting

Offline intraday strategy research for Nifty/Bank Nifty and earlier equity tools.
No live order execution is implemented.

```sh
git clone https://github.com/pratyushsetu28/cpr-backtesting.git
cd cpr-backtesting
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python cpr_backtest.py --help
```

Python 3.9+ is required. For an offline run, provide your own OHLCV CSV as described
below. Broker keys, downloaded candles and trade-ledger CSVs are excluded. The
reports describe local research, not verified trading performance. Data download
commands require the provider access and licenses described in the original notes.

---

# CPR backtest

## Current focus

Use `python3 index_cpr.py --download --days 59` for Nifty and Bank Nifty CPR signal research. See [expanded results](research/index-cpr-report.md) and [index research and tax reporting](INDEX_RESEARCH.md). The equity tools below are retained as earlier research.

This repository compares long-only intraday strategies. The batch runner defaults to all strategies. Use `--strategy cpr` or another name below to select one.

| Strategy | Signal on a completed five minute candle |
|---|---|
| CPR | Close crosses above the previous session's central pivot range top. |
| ORB | After the first 15 minutes, close crosses above the opening range high. |
| VWAP | Close crosses above the cumulative session VWAP approximation. Candle typical price is weighted by volume. Missing or zero volume resets the crossing condition. |
| EMA | 9 candle exponential average crosses above the 21 candle average. |
| Bollinger | Close crosses above the previous candle's upper 20 candle band, using two standard deviations. |
| Donchian | Close crosses above the previous 20 candle high. |
| RSI | 14 candle RSI crosses upward through 30. |

The EMA, Bollinger, Donchian and RSI calculations use the MIT licensed [ta library](https://github.com/bukosabino/ta). Indicators restart each session. These settings are research hypotheses and have no measured profitability here.

These strategies enter at the next candle open and share the stop, target and cost assumptions described below. Each strategy and stock is simulated independently. The batch summary includes a strategy column and trade ledgers are separated by strategy. VWAP requires a `volume` column in CSV data.

## Sources and attribution

The Kite integration uses the official [PyKiteConnect](https://github.com/zerodha/pykiteconnect) package, distributed under MIT. Signal rules are original implementations of common indicator concepts informed by [Zerodha Varsity on CPR](https://zerodha.com/varsity/chapter/the-central-pivot-range/), [Zerodha on VWAP](https://zerodha.com/varsity/chapter/supplementary-notes-1/) and [range breakout](https://zerodha.com/varsity/wp-content/uploads/2015/05/module2.2.pdf). The [bt](https://github.com/pmorissette/bt) and [backtesting.py](https://github.com/kernc/backtesting.py) projects were reviewed as reference frameworks. bt is MIT and backtesting.py is AGPL. Their source code is not included here.

These rules are hypotheses for research. The repository contains no live order execution. An exploratory CPR result is documented below.

## Public historical CPR research

Run `python3 public_cpr.py --universe nifty50` for an exploratory run using Yahoo Finance five minute chart candles. Use `--universe nse` for the current NSE EQ list, which can take a long time. The program pauses between requests, stops on HTTP 429, and reuses cached candles on rerun with the same output directory. `--output PATH` selects a directory. Results and downloaded candles go under `cpr_results/` by default.

Yahoo coverage can be incomplete. The simulator skips incomplete sessions and requires a complete previous session. Check the errors and coverage before interpreting results. The current equity universe introduces survivorship bias. Use Kite data for a more reliable follow-up. Review the data provider's terms before reusing data.

An initial Nifty 50 report is in `research/`. It covers a short usable sample and does not establish profitability.

This is a local simulation for one NSE cash equity at a time. It does not connect to a broker or place orders. Python 3.9 or newer and the system timezone database are required.

## Data

Provide a CSV of five minute candles with columns `timestamp,open,high,low,close`. Extra columns are ignored. Use candle start times in India time or ISO timestamps with offsets. Include the prior trading session for the first day of signals. Standard sessions must contain all 75 candles from 09:15 through 15:25. Incomplete sessions are skipped and reset the prior session reference. Entirely missing sessions cannot be detected automatically, so check the exchange calendar and data coverage.

[Kite historical data documentation](https://kite.trade/docs/connect/v3/historical/) describes the candle fields and available intervals. Convert the returned records to CSV using the field names above. Use appropriately adjusted data around splits and other corporate actions, and check for missing candles.

## Run

From this directory, run `python3 cpr_backtest.py reliance_5min.csv --capital 100000 --out trades.csv`.

Optional settings include `--stop-pct 0.5`, `--target-pct 1`, `--cost-bps 10` and `--slip-bps 5`. One basis point is 0.01%. Costs and slippage are illustrative assumptions per side. Replace them with estimates appropriate to your orders and broker. The program prints a summary and writes a trade ledger.

## Rules

The previous session's high, low and close determine the pivot, raw bottom and raw top. The higher of the two central levels is used as the top. A long signal occurs when a completed five minute candle closes above the top and the preceding candle closed at or below it. Entry is simulated at the next open with adverse slippage. Only the first signal per session is traded, using available equity and whole shares. The default stop is 0.5% below entry and the target is 1% above entry. Any remaining position exits at the final close. If a candle touches both stop and target, the stop is assumed to occur first unless its open already reaches the target. Exit gaps through the stop fill at the open. Fees apply on both sides.

The simulation excludes shorts, leverage, taxes on profits and detailed order fills. It uses a flat cost estimate and reports drawdown at closed trades only. Real fills, fees and intraday drawdown may differ. A breakout can be entered at a different price after a gap. Results are for research and do not establish future profitability.

## Batch run with Kite

Install dependencies with `python3 -m pip install -r requirements.txt`. Run `python3 cpr_batch.py --days 90` from this directory. The program prompts locally for your Kite API key and current access token. Use a Kite Connect subscription that includes historical data. Obtain the session through the normal Kite Connect login flow. Never send credentials in chat.

Alternatively, run `python3 cpr_login.py --days 90`. This prompts locally for the app key and secret, opens the Kite login, and exchanges the redirected request token for a session in memory. Copy the redirected URL into the local prompt even if the localhost page fails to load. The batch then starts automatically. The launcher does not save credentials. See [Kite login flow](https://kite.trade/docs/connect/v3/user/).

The runner retrieves the current NSE EQ instrument list from Kite, downloads five minute candles in batches of at most 90 calendar days per request, and runs the same strategy independently for each instrument. The EQ list may include exchange traded funds. It does not include delisted instruments or reconstruct historical index membership. A full run may take a long time and use substantial disk space.

Results go to `cpr_results/<start>_<end>/` with a universe, candle files, individual trade ledgers, a summary and an error list. Each instrument starts with ₹1 lakh by default. The summary is not a combined portfolio return. Use `--capital` to change the starting amount per instrument.

To resume on a later date, use the same `--days` and `--end YYYY-MM-DD` shown in the results folder name, and reuse the same directory. Cached candles are reused. Failed downloads are retried on the next run. Data coverage and missing sessions still need review.

## Architecture at a glance

```mermaid
flowchart LR
  CSV["Your OHLCV CSV"] --> Validate["Session / candle validation"]
  Validate --> Signals["Completed-candle signals"]
  Signals --> Sim["Offline next-open simulation"]
  Costs["Costs + slippage assumptions"] --> Sim
  Sim --> Ledger["Trade ledger + summary"]
```

[Publication verification](VERIFICATION.md) · [GitHub profile](https://github.com/pratyushsetu28)

## Implementation walkthrough
### Read the code in this order

| File | Purpose |
| --- | --- |
| `cpr_backtest.py` | CSV loading, complete-session validation, core CPR simulation and trade-ledger output |
| `strategies.py` | Alternative indicator signal definitions |
| `cpr_batch.py` | Provider-backed instrument batch research |
| `cpr_login.py` | Optional interactive provider session launcher |
| `public_cpr.py` | Public-data download/cache research path |
| `index_cpr.py`, `kite_index.py` | Index-focused research paths |
| `research/`, `INDEX_RESEARCH.md` | Exploratory reports and methodological context |

### Why timing matters

The previous completed session supplies high, low and close. CPR levels are `P=(H+L+C)/3`, `BC=(H+L)/2` and `TC=2P-BC`; the upper central level is `max(BC, TC)`. A crossing is confirmed only after a five-minute candle closes. Entry is simulated at the **next** candle's open, preventing the signal from using a closing price as if it were known earlier.

That timing choice addresses one source of look-ahead bias. It does not resolve missing sessions, survivorship bias, corporate actions, parameter overfitting or uncertain within-candle stop/target ordering. The simulator's pessimistic stop-first assumption is explicit in the rules above. A 75-candle session requirement can skip real shortened sessions; review the calendar for your dataset.

### Minimal offline run

Supply your own schema-compatible CSV with at least two complete consecutive trading sessions: one session for reference levels and another for signal evaluation. For the broader strategies include volume as well:

```text
timestamp,open,high,low,close,volume
```

```sh
python cpr_backtest.py your_5min.csv --capital 100000 --out trades.csv
```

The command prints a summary and writes individual trade records. Starting equity is per instrument in batch runs, so adding instrument returns is not a capital-constrained portfolio backtest. Flat fee/slippage parameters are illustrative; profit taxes, market impact and precise order-book fills are outside the core model.

### Verification and references

A fresh dependency installation, CLI help and a synthetic **three-session, 75-candles-per-session** offline run passed. This checks the software path with controlled data. It does not verify provider downloads, market performance or live execution; this repository has no live order execution. Published exploratory reports use limited historical samples and should be read alongside their coverage assumptions.

The source references to the `ta` library, provider documentation and CPR/VWAP material above explain the implemented indicators. No new financial research paper or performance claim is asserted. [Publication verification](VERIFICATION.md) records the actual local checks, and [CI setup](.github/CI-SETUP.md) explains the inactive workflow example.
