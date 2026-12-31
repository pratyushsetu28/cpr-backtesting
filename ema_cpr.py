"""Compare CPR confirmation with an additional hourly EMA filter."""
import argparse
from pathlib import Path
from cpr_backtest import load_bars
from confirmed_cpr import daily_trend
from hourly_cpr import complete_hourly
from index_cpr import simulate, FIELDS
from public_cpr import write_rows


def ema_signals(days, period):
    """Map completed candle timestamps to close, EMA and EMA change."""
    alpha = 2 / (period + 1)
    count, ema, result = 0, None, {}
    for _, bars in sorted(days.items()):
        if not complete_hourly(bars):
            count, ema = 0, None
            continue
        for stamp, _, _, _, close, _ in bars:
            previous = ema
            ema = close if ema is None else alpha * close + (1-alpha) * ema
            count += 1
            if count >= period and previous is not None:
                result[stamp.isoformat()] = (close, ema, ema-previous)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--directory', type=Path, required=True)
    p.add_argument('--output', type=Path, default=Path('cpr_results/ema'))
    p.add_argument('--period', type=int, default=20)
    p.add_argument('--reward-r', type=float, default=2, help='Target distance in units of initial risk')
    a = p.parse_args()
    if a.reward_r <= 0:
        p.error('reward-r must be positive')
    if a.period < 2:
        p.error('period must be at least 2')
    a.output.mkdir(parents=True, exist_ok=True)
    nifty, bank = (load_bars(a.directory / (n+'.csv')) for n in ('NIFTY','BANKNIFTY'))
    nt, bt = daily_trend(nifty), daily_trend(bank)
    ne, be = ema_signals(nifty,a.period), ema_signals(bank,a.period)
    bc = {b[0].isoformat(): b[4] for bars in bank.values() if complete_hourly(bars) for b in bars}
    signals = {}
    for bars in nifty.values():
        if complete_hourly(bars):
            for i in range(1,len(bars)):
                signals[bars[i][0].isoformat()] = bars[i-1][0].isoformat()
    dates = sorted(d for d,b in nifty.items() if complete_hourly(b))
    split = str(dates[int(len(dates)*0.7)])
    summary, ledger = [], []
    for setup in ('breakout','retest'):
        trades,_ = simulate('NIFTY',nifty,setup,complete_hourly,max_retest_bars=1,reward_r=a.reward_r)
        base, filtered = [], []
        for t in trades:
            date, stamp = t['date'], signals.get(t['entry_time'])
            sign = 1 if t['direction']=='long' else -1
            if not (date in nt and date in bt and stamp in bc):
                continue
            if not (sign*nt[date][0]>0 and sign*bt[date][0]>0 and sign*(bc[stamp]-bt[date][1])>0):
                continue
            base.append(t)
            if stamp not in ne or stamp not in be:
                continue
            n, b = ne[stamp], be[stamp]
            if all(sign*x>0 for x in (n[0]-n[1], n[2], b[0]-b[1], b[2])):
                filtered.append(t)
                ledger.append(dict(**t, signal_time=stamp, nifty_ema=round(n[1],2),
                                   bank_ema=round(b[1],2), period='holdout' if date>=split else 'earlier'))
        for mode, group in [('confirmed',base),('ema',filtered)]:
            for period in ('all','earlier','holdout'):
                g = group if period=='all' else [t for t in group if (t['date']>=split)==(period=='holdout')]
                summary.append(dict(setup=setup,mode=mode,period=period,ema_period=a.period,reward_r=a.reward_r,holdout_start=split,
                                    trades=len(g),win_pct=round(100*sum(t['points']>0 for t in g)/len(g),1) if g else None,
                                    gross_points=round(sum(t['points'] for t in g),2),
                                    mean_r=round(sum(t['r_multiple'] for t in g)/len(g),3) if g else None))
    write_rows(a.output/'summary.csv',list(summary[0]),summary)
    write_rows(a.output/'trades.csv', [*FIELDS,'signal_time','nifty_ema','bank_ema','period'],ledger)
    for r in summary:
        print(r)


if __name__ == '__main__':
    main()
