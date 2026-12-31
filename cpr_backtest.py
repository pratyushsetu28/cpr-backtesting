"""Long-only intraday CPR backtest for 5-minute NSE equity OHLCV CSVs."""
import argparse
import csv
import json
from collections import defaultdict
from datetime import datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo
from strategies import signal_indices, STRATEGIES

IST = ZoneInfo('Asia/Kolkata')


def load_bars(path):
    days = defaultdict(list)
    with open(path, newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        for raw in reader:
            row = {k.strip().lower(): v for k, v in raw.items()}
            stamp = datetime.fromisoformat((row.get('timestamp') or row.get('date')).replace('Z', '+00:00'))
            stamp = stamp.replace(tzinfo=IST) if stamp.tzinfo is None else stamp.astimezone(IST)
            o, h, l, c = (float(row[k]) for k in ('open', 'high', 'low', 'close'))
            if not (0 < l <= min(o, c) <= max(o, c) <= h):
                raise ValueError(f'Invalid OHLC at {stamp}')
            if time(9, 15) <= stamp.time() <= time(15, 25):
                volume = float(row.get('volume') or 0)
                if volume < 0:
                    raise ValueError(f'Invalid volume at {stamp}')
                days[stamp.date()].append((stamp, o, h, l, c, volume))
    for bars in days.values():
        bars.sort()
        if len({b[0] for b in bars}) != len(bars):
            raise ValueError('Duplicate candle timestamps')
    return days


def complete(bars):
    # Standard 75-bar session, with candle timestamps marking their start.
    return len(bars) == 75 and all(
        b[0].hour * 60 + b[0].minute == 555 + 5 * i and b[0].second == 0
        for i, b in enumerate(bars))


def run(days, capital, stop_pct, target_pct, cost_bps, slip_bps, start_date=None, strategy='cpr'):
    trades = []
    equity = capital
    peak = capital
    max_dd = 0.0
    previous = None
    skipped = 0
    for day in sorted(days):
        bars = days[day]
        if not complete(bars):
            previous = None
            skipped += 1
            continue
        if previous is not None and equity > 0 and (start_date is None or day >= start_date):
            # Signal on a completed candle; enter at the next candle's open.
            for i in signal_indices(strategy, bars, previous):
                if i >= len(bars) - 1:
                    continue
                entry_bar = bars[i+1]
                entry = entry_bar[1] * (1 + slip_bps / 10000)
                qty = int(equity // (entry * (1 + cost_bps / 10000)))
                if qty < 1:
                    break
                stop = entry * (1 - stop_pct / 100)
                target = entry * (1 + target_pct / 100)
                exit_price, exit_bar, reason = bars[-1][4], bars[-1], 'session_close'
                for bar in bars[i+1:]:
                    _, o, h, l, c, _ = bar
                    # Gap through stop fills at open; target gaps use target.
                    if o <= stop:
                        exit_price, exit_bar, reason = o, bar, 'stop_gap'
                        break
                    if o >= target:
                        exit_price, exit_bar, reason = target, bar, 'target_gap'
                        break
                    if l <= stop:
                        exit_price, exit_bar, reason = stop, bar, 'stop'
                        break
                    if h >= target:
                        exit_price, exit_bar, reason = target, bar, 'target'
                        break
                exit_price *= 1 - slip_bps / 10000
                fees = (entry + exit_price) * qty * cost_bps / 10000
                pnl = (exit_price - entry) * qty - fees
                equity += pnl
                peak = max(peak, equity)
                max_dd = max(max_dd, (peak - equity) / peak * 100)
                trades.append(dict(date=str(day), entry_time=entry_bar[0].isoformat(),
                                   exit_candle=exit_bar[0].isoformat(), quantity=qty,
                                   entry=round(entry, 4), exit=round(exit_price, 4),
                                   reason=reason, fees=round(fees, 2), pnl=round(pnl, 2),
                                   equity=round(equity, 2)))
                break
        previous = bars
    wins = sum(t['pnl'] > 0 for t in trades)
    return trades, dict(trades=len(trades), win_rate_pct=round(100*wins/len(trades), 2) if trades else None,
                        ending_equity=round(equity, 2), return_pct=round((equity/capital-1)*100, 2),
                        max_closed_trade_drawdown_pct=round(max_dd, 2), incomplete_sessions_skipped=skipped)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('csv_file')
    p.add_argument('--capital', type=float, default=100000)
    p.add_argument('--strategy', choices=STRATEGIES, default='cpr')
    p.add_argument('--stop-pct', type=float, default=0.5)
    p.add_argument('--target-pct', type=float, default=1.0)
    p.add_argument('--cost-bps', type=float, default=10, help='Assumed all-in cost per side in basis points')
    p.add_argument('--slip-bps', type=float, default=5, help='Assumed adverse slippage per side in basis points')
    p.add_argument('--out', default='trades.csv')
    a = p.parse_args()
    if not (a.capital > 0 and 0 < a.stop_pct < 100 and a.target_pct > 0 and 0 <= a.cost_bps < 10000 and 0 <= a.slip_bps < 10000):
        p.error('Invalid capital, stop, target, cost or slippage')
    trades, summary = run(load_bars(a.csv_file), a.capital, a.stop_pct, a.target_pct, a.cost_bps, a.slip_bps, strategy=a.strategy)
    fields = ['date', 'entry_time', 'exit_candle', 'quantity', 'entry', 'exit', 'reason', 'fees', 'pnl', 'equity']
    with Path(a.out).open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(trades)
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
