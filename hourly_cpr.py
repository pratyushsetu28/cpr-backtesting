"""Separate hourly CPR study with a chronological holdout."""
import argparse
import json
import time
import urllib.parse
from datetime import datetime, timedelta
from pathlib import Path

from cpr_backtest import load_bars
from index_cpr import INDEXES, FIELDS, IST, simulate
from public_cpr import download, write_rows


def complete_hourly(bars):
    return len(bars) == 7 and all(
        b[0].hour == 9 + i and b[0].minute == 15 and b[0].second == 0
        for i, b in enumerate(bars))


def fetch(ticker, path):
    end = datetime.now(IST)
    start = end - timedelta(days=729)
    query = urllib.parse.urlencode(dict(period1=int(start.timestamp()), period2=int(end.timestamp()), interval='60m'))
    encoded = urllib.parse.quote(ticker, safe='')
    result = json.loads(download(f'https://query1.finance.yahoo.com/v8/finance/chart/{encoded}?{query}'))['chart']['result'][0]
    q = result['indicators']['quote'][0]
    rows = []
    for i, stamp in enumerate(result['timestamp']):
        values = [q[k][i] for k in ('open','high','low','close')]
        if all(v is not None for v in values):
            rows.append(dict(timestamp=datetime.fromtimestamp(stamp, IST).isoformat(),
                             **dict(zip(('open','high','low','close'), values))))
    write_rows(path, ['timestamp','open','high','low','close'], rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--directory', type=Path, default=Path('cpr_results/hourly'))
    p.add_argument('--download', action='store_true')
    a = p.parse_args()
    a.directory.mkdir(parents=True, exist_ok=True)
    summary, ledger = [], []
    for index, ticker in INDEXES.items():
        path = a.directory / f'{index}.csv'
        if a.download:
            time.sleep(1)
            fetch(ticker, path)
        days = load_bars(path)
        dates = sorted(day for day, bars in days.items() if complete_hourly(bars))
        if len(dates) < 10:
            raise ValueError(f'Insufficient complete sessions for {index}')
        split = dates[int(len(dates) * 0.7)]
        for setup in ('breakout','retest'):
            trades, skipped = simulate(index, days, setup, complete_hourly, max_retest_bars=1)
            for t in trades:
                t['period'] = 'holdout' if t['date'] >= str(split) else 'earlier'
            ledger.extend(trades)
            for period in ('all','earlier','holdout'):
                selected = trades if period == 'all' else [t for t in trades if t['period'] == period]
                wins = sum(t['points'] > 0 for t in selected)
                summary.append(dict(index=index, setup=setup, period=period, first_date=str(min(days)),
                                    last_date=str(max(days)), holdout_start=str(split), trades=len(selected), wins=wins,
                                    win_pct=round(100*wins/len(selected),1) if selected else None,
                                    points=round(sum(t['points'] for t in selected),2),
                                    mean_r=round(sum(t['r_multiple'] for t in selected)/len(selected),3) if selected else None,
                                    incomplete_sessions=skipped, complete_sessions=len(dates)))
    write_rows(a.directory / 'summary.csv', list(summary[0]), summary)
    write_rows(a.directory / 'trades.csv', [*FIELDS, 'period'], ledger)
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
