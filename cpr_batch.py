"""Fetch Kite historical candles and run independent CPR backtests for NSE EQ instruments."""
import argparse
import csv
import getpass
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from cpr_backtest import load_bars, run
from strategies import STRATEGIES

IST = ZoneInfo('Asia/Kolkata')
FIELDS = ['timestamp', 'open', 'high', 'low', 'close', 'volume']
TRADE_FIELDS = ['date', 'entry_time', 'exit_candle', 'quantity', 'entry', 'exit', 'reason', 'fees', 'pnl', 'equity']


def write_csv(path, fields, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix('.tmp')
    with temp.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(rows)
    temp.replace(path)


def fetch_candles(kite, token, start, end):
    candles = []
    cursor = start
    while cursor <= end:
        last = min(cursor + timedelta(days=89), end)
        # Historical endpoint allows up to 3 requests per second.
        time.sleep(0.4)
        candles.extend(kite.historical_data(token, f'{cursor} 09:15:00', f'{last} 15:30:00', '5minute'))
        cursor = last + timedelta(days=1)
    return candles


def main(kite=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--days', type=int, default=90, help='Calendar days ending yesterday')
    p.add_argument('--end', type=date.fromisoformat, help='Fixed end date YYYY-MM-DD for resuming')
    p.add_argument('--capital', type=float, default=100000)
    p.add_argument('--strategy', choices=(*STRATEGIES, 'all'), default='all')
    p.add_argument('--directory', type=Path, default=Path('cpr_results'))
    a = p.parse_args()
    if a.days < 1 or a.capital <= 0:
        p.error('Days and capital must be positive')
    if kite is None:
        from kiteconnect import KiteConnect
        kite = KiteConnect(api_key=getpass.getpass('Kite API key: '))
        kite.set_access_token(getpass.getpass('Kite access token: '))
    instruments = sorted((i for i in kite.instruments('NSE')
                          if i['exchange'] == 'NSE' and i['instrument_type'] == 'EQ'),
                         key=lambda i: i['tradingsymbol'])
    yesterday = datetime.now(IST).date() - timedelta(days=1)
    end = a.end or yesterday
    if end > yesterday:
        p.error('End date must be yesterday or earlier')
    start = end - timedelta(days=a.days - 1)
    warmup = start - timedelta(days=10)
    root = a.directory / f'{start}_{end}'
    root.mkdir(parents=True, exist_ok=True)
    write_csv(root / 'universe.csv', ['tradingsymbol', 'instrument_token'], instruments)
    summaries, errors = [], []
    print(f'{len(instruments)} NSE EQ instruments, {start} to {end}. Press Ctrl+C to stop and resume later.')
    try:
        for n, instrument in enumerate(instruments, 1):
            token = instrument['instrument_token']
            symbol = instrument['tradingsymbol']
            cache = root / 'candles' / f'{token}.csv'
            try:
                if not cache.exists():
                    candles = fetch_candles(kite, token, warmup, end)
                    if not candles:
                        raise ValueError('No historical candles returned')
                    write_csv(cache, FIELDS, candles)
                bars = load_bars(cache)
                for strategy in (STRATEGIES if a.strategy == 'all' else (a.strategy,)):
                    trades, stats = run(bars, a.capital, 0.5, 1.0, 10, 5, start_date=start, strategy=strategy)
                    write_csv(root / 'trades' / strategy / f'{token}.csv', TRADE_FIELDS, trades)
                    summaries.append(dict(symbol=symbol, instrument_token=token, strategy=strategy, **stats))
            except Exception as exc:
                errors.append(dict(symbol=symbol, instrument_token=token, error=type(exc).__name__))
                if type(exc).__name__ == 'TokenException':
                    print('Kite session expired. Sign in again and rerun to resume.')
                    break
            if n % 25 == 0 or n == len(instruments):
                print(f'{n}/{len(instruments)} processed, {len(errors)} errors', flush=True)
                save_results(root, summaries, errors)
    except KeyboardInterrupt:
        print('Stopped. Downloaded candles are cached for the next run.')
    finally:
        save_results(root, summaries, errors)
        print(f'Results: {root.resolve()}')


def save_results(root, summaries, errors):
    fields = ['symbol', 'instrument_token', 'strategy', 'trades', 'win_rate_pct', 'ending_equity',
              'return_pct', 'max_closed_trade_drawdown_pct', 'incomplete_sessions_skipped']
    write_csv(root / 'summary.csv', fields, summaries)
    write_csv(root / 'errors.csv', ['symbol', 'instrument_token', 'error'], errors)


if __name__ == '__main__':
    main()
