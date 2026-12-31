"""Hourly NIFTY CPR research with Bank Nifty and daily trend confirmation."""
import argparse
from pathlib import Path
from cpr_backtest import load_bars
from hourly_cpr import complete_hourly
from index_cpr import simulate
from public_cpr import write_rows


def daily_trend(days, lookback=20):
    """Use only sessions strictly before the signal date."""
    history, trends = [], {}
    for day, bars in sorted(days.items()):
        if not complete_hourly(bars):
            history = []
            continue
        if len(history) >= lookback:
            trends[str(day)] = (history[-1] - sum(history[-lookback:])/lookback,
                                (max(b[2] for b in previous) + min(b[3] for b in previous) + previous[-1][4])/3)
        history.append(bars[-1][4])
        previous = bars
    return trends


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--directory', type=Path, required=True, help='Hourly NIFTY.csv and BANKNIFTY.csv directory')
    p.add_argument('--output', type=Path, default=Path('cpr_results/confirmed'))
    a = p.parse_args()
    a.output.mkdir(parents=True, exist_ok=True)
    nifty = load_bars(a.directory/'NIFTY.csv')
    bank = load_bars(a.directory/'BANKNIFTY.csv')
    nt, bt = daily_trend(nifty), daily_trend(bank)
    bank_close = {b[0].isoformat(): b[4] for bars in bank.values() if complete_hourly(bars) for b in bars}
    signal_time = {}
    for bars in nifty.values():
        if complete_hourly(bars):
            for i in range(1, len(bars)):
                signal_time[bars[i][0].isoformat()] = bars[i-1][0].isoformat()
    ledger, summary = [], []
    dates = sorted(d for d, bars in nifty.items() if complete_hourly(bars))
    split = str(dates[int(len(dates)*0.7)])
    for setup in ('breakout', 'retest'):
        trades, _ = simulate('NIFTY', nifty, setup, complete_hourly, max_retest_bars=1)
        for t in trades:
            date = t['date']
            stamp = signal_time.get(t['entry_time'])
            close = bank_close.get(stamp)
            sign = 1 if t['direction'] == 'long' else -1
            ready = date in nt and date in bt and close is not None
            passed = ready and sign*nt[date][0] > 0 and sign*bt[date][0] > 0 and sign*(close-bt[date][1]) > 0
            if passed:
                ledger.append(dict(**t, signal_time=stamp, bank_signal_close=round(close,2),
                                   bank_pivot=round(bt[date][1],2), period='holdout' if date >= split else 'earlier'))
        for period in ('all', 'earlier', 'holdout'):
            for mode in ('unfiltered', 'confirmed'):
                subset = trades if mode == 'unfiltered' else [t for t in ledger if t['setup'] == setup]
                if period != 'all':
                    subset = [t for t in subset if (t['date'] >= split) == (period == 'holdout')]
                n = len(subset)
                summary.append(dict(setup=setup, mode=mode, period=period, holdout_start=split, trades=n,
                                    win_pct=round(100*sum(t['points'] > 0 for t in subset)/n,1) if n else None,
                                    gross_points=round(sum(t['points'] for t in subset),2),
                                    mean_r=round(sum(t['r_multiple'] for t in subset)/n,3) if n else None))
    write_rows(a.output/'summary.csv', list(summary[0]), summary)
    if ledger:
        write_rows(a.output/'trades.csv', list(ledger[0]), ledger)
    for r in summary:
        print(r)


if __name__ == '__main__':
    main()
