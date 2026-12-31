"""Research CPR signals on Nifty 50 and Bank Nifty index candles."""
import argparse
import csv
import json
import time
import urllib.parse
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from cpr_backtest import complete, load_bars
from public_cpr import download, write_rows

IST = ZoneInfo('Asia/Kolkata')
INDEXES = {'NIFTY': '^NSEI', 'BANKNIFTY': '^NSEBANK'}
FIELDS = ['index', 'setup', 'date', 'direction', 'entry_time', 'exit_candle', 'entry',
          'stop', 'target', 'exit', 'reason', 'points', 'r_multiple']


def fetch_index(ticker, path, days):
    encoded = urllib.parse.quote(ticker, safe='')
    end = datetime.now(IST)
    start = end - timedelta(days=days)
    query = urllib.parse.urlencode(dict(period1=int(start.timestamp()), period2=int(end.timestamp()), interval='5m'))
    data = json.loads(download(f'https://query1.finance.yahoo.com/v8/finance/chart/{encoded}?{query}'))
    result = data['chart']['result'][0]
    q = result['indicators']['quote'][0]
    rows = []
    for i, stamp in enumerate(result['timestamp']):
        values = [q[k][i] for k in ('open', 'high', 'low', 'close')]
        if all(v is not None for v in values):
            rows.append(dict(timestamp=datetime.fromtimestamp(stamp, IST).isoformat(),
                             open=values[0], high=values[1], low=values[2], close=values[3]))
    if not rows:
        raise ValueError(f'No data for {ticker}')
    write_rows(path, ['timestamp', 'open', 'high', 'low', 'close'], rows)


def find_signal(bars, top, bottom, setup, max_retest_bars=6):
    pending = None
    for i in range(1, len(bars) - 1):
        _, _, high, low, close, _ = bars[i]
        prior_close = bars[i-1][4]
        if pending:
            direction, breakout = pending
            if i - breakout > max_retest_bars or (direction == 1 and close <= top) or (direction == -1 and close >= bottom):
                pending = None
            elif direction == 1 and low <= top * 1.0005 and close > top:
                return i, direction, low
            elif direction == -1 and high >= bottom * 0.9995 and close < bottom:
                return i, direction, high
        if pending is None:
            direction = 1 if prior_close <= top < close else -1 if prior_close >= bottom > close else 0
            if direction:
                if setup == 'breakout':
                    return i, direction, bottom if direction == 1 else top
                pending = direction, i
    return None


def simulate(index, days, setup, session_complete=complete, max_retest_bars=6, reward_r=2):
    trades, previous, skipped = [], None, 0
    for day, bars in sorted(days.items()):
        if not session_complete(bars):
            previous = None
            skipped += 1
            continue
        if previous is not None:
            high, low = max(b[2] for b in previous), min(b[3] for b in previous)
            pivot = (high + low + previous[-1][4]) / 3
            midpoint = (high + low) / 2
            other = 2 * pivot - midpoint
            top, bottom = max(midpoint, other), min(midpoint, other)
            signal = find_signal(bars, top, bottom, setup, max_retest_bars)
            if signal:
                i, direction, stop = signal
                entry_bar = bars[i+1]
                entry = entry_bar[1]
                risk = direction * (entry - stop)
                if risk > 0:
                    target = entry + direction * reward_r * risk
                    exit_price, exit_bar, reason = bars[-1][4], bars[-1], 'session_close'
                    for bar in bars[i+1:]:
                        _, o, h, l, _, _ = bar
                        if direction * (o - stop) <= 0:
                            exit_price, exit_bar, reason = o, bar, 'stop_gap'
                            break
                        if direction * (o - target) >= 0:
                            exit_price, exit_bar, reason = target, bar, 'target_gap'
                            break
                        if (direction == 1 and l <= stop) or (direction == -1 and h >= stop):
                            exit_price, exit_bar, reason = stop, bar, 'stop'
                            break
                        if (direction == 1 and h >= target) or (direction == -1 and l <= target):
                            exit_price, exit_bar, reason = target, bar, 'target'
                            break
                    points = direction * (exit_price - entry)
                    trades.append(dict(index=index, setup=setup, date=str(day), direction='long' if direction == 1 else 'short',
                                       entry_time=entry_bar[0].isoformat(), exit_candle=exit_bar[0].isoformat(),
                                       entry=round(entry, 2), stop=round(stop, 2), target=round(target, 2),
                                       exit=round(exit_price, 2), reason=reason, points=round(points, 2),
                                       r_multiple=round(points/risk, 3)))
        previous = bars
    return trades, skipped


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--directory', type=Path, default=Path('cpr_results/index_research'))
    p.add_argument('--download', action='store_true', help='Refresh public index candles')
    p.add_argument('--days', type=int, default=59, help='Calendar days of five minute history, maximum 59')
    a = p.parse_args()
    if not 1 <= a.days <= 59:
        p.error('days must be between 1 and 59')
    a.directory.mkdir(parents=True, exist_ok=True)
    all_trades, summary = [], []
    for index, ticker in INDEXES.items():
        path = a.directory / f'{index}.csv'
        if a.download:
            time.sleep(1)
            fetch_index(ticker, path, a.days)
        days = load_bars(path)
        for setup in ('breakout', 'retest'):
            trades, skipped = simulate(index, days, setup)
            all_trades.extend(trades)
            wins = sum(t['points'] > 0 for t in trades)
            summary.append(dict(index=index, setup=setup, trades=len(trades), wins=wins,
                                win_pct=round(100*wins/len(trades), 1) if trades else None,
                                points=round(sum(t['points'] for t in trades), 2),
                                mean_r=round(sum(t['r_multiple'] for t in trades)/len(trades), 3) if trades else None,
                                incomplete_sessions=skipped))
    write_rows(a.directory / 'trades.csv', FIELDS, all_trades)
    write_rows(a.directory / 'summary.csv', list(summary[0]), summary)
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
