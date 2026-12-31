"""Run an exploratory CPR backtest on publicly available Yahoo chart candles."""
import argparse
import csv
import io
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from cpr_backtest import load_bars, run

IST = ZoneInfo('Asia/Kolkata')
NSE_LIST = 'https://archives.nseindia.com/content/equities/EQUITY_L.csv'
NIFTY_LIST = 'https://www.niftyindices.com/IndexConstituent/ind_nifty50list.csv'


def download(url):
    request = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(request, timeout=20) as response:
        return response.read()


def write_rows(path, fields, rows):
    with path.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--universe', choices=('nse', 'nifty50'), default='nifty50')
    parser.add_argument('--output', type=Path, default=None)
    args = parser.parse_args()
    root = args.output or Path('cpr_results') / f'public_{args.universe}_{datetime.now(IST):%Y%m%d}'
    root.mkdir(parents=True, exist_ok=True)
    candles = root / 'candles'
    candles.mkdir(exist_ok=True)
    text = download(NSE_LIST if args.universe == 'nse' else NIFTY_LIST).decode('utf-8-sig')
    rows = csv.DictReader(io.StringIO(text), skipinitialspace=True)
    symbols = sorted({r['SYMBOL'] for r in rows if r['SERIES'] == 'EQ'}) if args.universe == 'nse' else sorted({r['Symbol'] for r in rows})
    summaries, errors = [], []
    fields = ['symbol', 'first_date', 'last_date', 'trades', 'win_rate_pct', 'ending_equity',
              'return_pct', 'max_closed_trade_drawdown_pct', 'incomplete_sessions_skipped']

    def save():
        write_rows(root / 'summary.csv', fields, summaries)
        write_rows(root / 'errors.csv', ['symbol', 'error'], errors)

    try:
        for index, symbol in enumerate(symbols, 1):
            filename = urllib.parse.quote(symbol, safe='') + '.csv'
            path = candles / filename
            try:
                if not path.exists():
                    time.sleep(1)
                    ticker = urllib.parse.quote(symbol + '.NS', safe='')
                    data = json.loads(download(f'https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?range=1mo&interval=5m'))
                    result = data['chart']['result'][0]
                    quote = result['indicators']['quote'][0]
                    records = []
                    for i, stamp in enumerate(result['timestamp']):
                        values = [quote[k][i] for k in ('open', 'high', 'low', 'close', 'volume')]
                        if all(v is not None for v in values):
                            records.append(dict(zip(['timestamp', 'open', 'high', 'low', 'close', 'volume'],
                                                    [datetime.fromtimestamp(stamp, IST).isoformat(), *values])))
                    if not records:
                        raise ValueError('No candles')
                    write_rows(path, ['timestamp', 'open', 'high', 'low', 'close', 'volume'], records)
                bars = load_bars(path)
                trades, stats = run(bars, 100000, 0.5, 1.0, 10, 5, strategy='cpr')
                dates = sorted(bars)
                summaries.append(dict(symbol=symbol, first_date=str(dates[0]), last_date=str(dates[-1]), **stats))
                ledger = root / 'trades'
                ledger.mkdir(exist_ok=True)
                write_rows(ledger / filename, ['date', 'entry_time', 'exit_candle', 'quantity',
                           'entry', 'exit', 'reason', 'fees', 'pnl', 'equity'], trades)
            except Exception as exc:
                errors.append(dict(symbol=symbol, error=str(exc)))
                if isinstance(exc, urllib.error.HTTPError) and exc.code == 429:
                    print('Rate limited. Stopping; rerun to reuse cached candles.', flush=True)
                    break
            if index % 25 == 0:
                save()
                print(f'{index}/{len(symbols)} processed', flush=True)
    except KeyboardInterrupt:
        print('Stopped. Cached candles will be reused.', flush=True)
    finally:
        save()
        print(f'{len(summaries)} completed, {len(errors)} errors. Results in {root}', flush=True)


if __name__ == '__main__':
    main()
