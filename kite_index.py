"""Download Kite index candles and run the CPR signal study locally."""
import argparse
import csv
import getpass
import subprocess
import sys
import time
import webbrowser
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from zoneinfo import ZoneInfo

IST = ZoneInfo('Asia/Kolkata')
SYMBOLS = {'NIFTY': 'NIFTY 50', 'BANKNIFTY': 'NIFTY BANK'}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--days', type=int, default=365)
    p.add_argument('--end', type=date.fromisoformat, default=datetime.now(IST).date()-timedelta(days=1))
    p.add_argument('--directory', type=Path, default=Path('cpr_results/kite_index'))
    a = p.parse_args()
    if a.days < 1 or a.end >= datetime.now(IST).date():
        p.error('Use a positive day count and an end date before today')
    from kiteconnect import KiteConnect
    key = getpass.getpass('Kite API key: ').strip()
    secret = getpass.getpass('Kite API secret: ').strip()
    kite = KiteConnect(api_key=key)
    webbrowser.open(kite.login_url())
    value = getpass.getpass('After login, paste redirected URL or request token: ').strip()
    token = parse_qs(urlparse(value).query).get('request_token', [value])[0]
    kite.set_access_token(kite.generate_session(token, api_secret=secret)['access_token'])
    instruments = kite.instruments('NSE')
    a.directory.mkdir(parents=True, exist_ok=True)
    for name, symbol in SYMBOLS.items():
        matches = [i for i in instruments if i['tradingsymbol'] == symbol and i['segment'] == 'INDICES']
        if len(matches) != 1:
            raise ValueError(f'Cannot uniquely identify {symbol} in Kite instruments')
        cursor = a.end - timedelta(days=a.days-1)
        candles = []
        while cursor <= a.end:
            last = min(cursor + timedelta(days=89), a.end)
            time.sleep(0.4)
            candles.extend(kite.historical_data(matches[0]['instrument_token'],
                           f'{cursor} 09:15:00', f'{last} 15:45:00', '5minute'))
            cursor = last + timedelta(days=1)
        if not candles:
            raise ValueError(f'No candles returned for {symbol}')
        with (a.directory / f'{name}.csv').open('w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=['timestamp', 'open', 'high', 'low', 'close'])
            writer.writeheader()
            for c in candles:
                writer.writerow(dict(timestamp=c['date'].isoformat(), **{k: c[k] for k in ('open','high','low','close')}))
    subprocess.run([sys.executable, str(Path(__file__).with_name('index_cpr.py')),
                    '--directory', str(a.directory)], check=True)


if __name__ == '__main__':
    main()
