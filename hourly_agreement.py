"""Hourly CPR agreement study with stop comparison and chronological split."""
import argparse
from pathlib import Path
from cpr_backtest import load_bars
from ema_cpr import ema_signals
from hourly_cpr import complete_hourly
from multi_cpr import levels, exit_trade
from public_cpr import write_rows


def atr_values(days, period=14):
    result, atr, prev, seed = {}, None, None, []
    for _, bars in sorted(days.items()):
        if not complete_hourly(bars):
            atr, prev, seed = None, None, []
            continue
        for stamp, _, high, low, close, _ in bars:
            tr = high-low if prev is None else max(high-low,abs(high-prev),abs(low-prev))
            if atr is None:
                seed.append(tr)
                if len(seed)==period:
                    atr=sum(seed)/period
            else:
                atr=((period-1)*atr+tr)/period
            if atr is not None:
                result[stamp.isoformat()]=atr
            prev=close
    return result


def metrics(trades):
    equity=peak=100000.0
    drawdown=0.0
    total=0.0
    for t in trades:
        r=t['r']
        total+=r
        equity*=1+0.01*r
        peak=max(peak,equity)
        drawdown=max(drawdown,(peak-equity)/peak)
    n=len(trades)
    return dict(trades=n,win_pct=round(100*sum(t['r']>0 for t in trades)/n,1) if n else None,
                sum_r=round(total,3),mean_r=round(total/n,3) if n else None,
                ending_inr=round(equity,2),max_drawdown_pct=round(drawdown*100,2))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--directory',type=Path,required=True)
    p.add_argument('--output',type=Path,default=Path('cpr_results/agreement'))
    a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    names=('NIFTY','BANKNIFTY')
    days={n:load_bars(a.directory/(n+'.csv')) for n in names}
    ema={n:ema_signals(days[n],20) for n in names}
    atr={n:atr_values(days[n]) for n in names}
    dates=sorted(d for d in set(days[names[0]]) & set(days[names[1]])
                 if all(complete_hourly(days[n][d]) for n in names))
    split=str(dates[int(len(dates)*0.7)])
    ledger=[]
    for day in dates:
        bars={n:days[n][day] for n in names}
        candidate=None
        # Both indices must be outside their own previous-hour CPR.
        for i in range(1,6):
            stamp=bars[names[0]][i][0].isoformat()
            if any(stamp not in ema[n] or stamp not in atr[n] for n in names):
                continue
            direction=0
            for d in (1,-1):
                aligned=True
                for n in names:
                    top,bottom=levels(bars[n][i-1:i])
                    close=bars[n][i][4]
                    e=ema[n][stamp]
                    aligned &= (close>top if d==1 else close<bottom) and d*(close-e[1])>0 and d*e[2]>0
                if aligned:
                    direction=d
                    break
            if not direction:
                continue
            # Pick the first aligned index crossing its own hourly CPR.
            for n in names:
                top,bottom=levels(bars[n][i-1:i])
                prior=bars[n][i-1][4]
                close=bars[n][i][4]
                if (direction==1 and prior<=top<close) or (direction==-1 and prior>=bottom>close):
                    entry=bars[n][i+1][1]
                    volatility=atr[n][stamp]
                    stops={'cpr':bottom if direction==1 else top,
                           'candle':bars[n][i][3] if direction==1 else bars[n][i][2],
                           'atr1':entry-direction*volatility,
                           'atr1.5':entry-direction*1.5*volatility}
                    # Common valid entries keep stop comparisons paired.
                    if all(direction*(entry-stop)>0 for stop in stops.values()):
                        candidate=(n,i,direction,stops)
                        break
            if candidate:
                break
        if not candidate:
            continue
        n,i,d,stops=candidate
        for stop_name,stop in stops.items():
            trade=exit_trade(bars[n],i,d,stop,1.5)
            ledger.append(dict(date=str(day),period='holdout' if str(day)>=split else 'earlier',
                               index=n,signal_time=bars[n][i][0].isoformat(),
                               entry_time=bars[n][i+1][0].isoformat(),direction='long' if d==1 else 'short',
                               stop_rule=stop_name,**trade))
    if not ledger:
        raise ValueError('No eligible trades')
    write_rows(a.output/'trades.csv',list(ledger[0]),ledger)
    summary=[]
    for rule in ('cpr','candle','atr1','atr1.5'):
        for period in ('earlier','holdout','all'):
            g=[t for t in ledger if t['stop_rule']==rule and (period=='all' or t['period']==period)]
            summary.append(dict(stop_rule=rule,period=period,holdout_start=split,**metrics(g)))
    write_rows(a.output/'summary.csv',list(summary[0]),summary)
    eligible=[r for r in summary if r['period']=='earlier' and r['trades']>=30]
    if eligible:
        chosen=max(eligible,key=lambda r:r['mean_r'])
        print('Selected on earlier period:',chosen['stop_rule'])
    for r in summary:
        print(r)


if __name__=='__main__':
    main()
