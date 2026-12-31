"""Test stopping after a win and allowing one retry after a loss."""
import argparse
from pathlib import Path
from cpr_backtest import load_bars
from ema_cpr import ema_signals
from hourly_agreement import atr_values
from hourly_cpr import complete_hourly
from multi_cpr import levels
from optimize_cpr import risk_metrics
from public_cpr import write_rows


def fill(bars,i,d,atr,cost):
    entry=bars[i+1][1]
    risk=1.5*atr
    stop=entry-d*risk
    target=entry+d*1.5*risk
    exit_price,reason,j=bars[-1][4],'session_close',len(bars)-1
    for k in range(i+1,len(bars)):
        _,o,h,l,_,_=bars[k]
        if d*(o-stop)<=0:
            exit_price,reason,j=o,'stop_gap',k
            break
        if d*(o-target)>=0:
            exit_price,reason,j=target,'target_gap',k
            break
        if (d==1 and l<=stop) or (d==-1 and h>=stop):
            exit_price,reason,j=stop,'stop',k
            break
        if (d==1 and h>=target) or (d==-1 and l<=target):
            exit_price,reason,j=target,'target',k
            break
    gross=d*(exit_price-entry)/risk
    return dict(entry=round(entry,2),stop=round(stop,2),target=round(target,2),
                exit=round(exit_price,2),reason=reason,exit_candle=bars[j][0].isoformat(),
                gross_r=round(gross,4),r=round(gross-cost,4)),j


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--directory',type=Path,required=True)
    p.add_argument('--output',type=Path,default=Path('cpr_results/recovery'))
    a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    names=('NIFTY','BANKNIFTY')
    days={n:load_bars(a.directory/(n+'.csv')) for n in names}
    dates=sorted(d for d in set(days[names[0]]) & set(days[names[1]])
                 if all(complete_hourly(days[n][d]) for n in names))
    split=str(dates[int(len(dates)*0.7)])
    summary,ledger=[],[]
    # Compare fixed settings without selecting them on the test segment.
    for ep,ap in ((10,10),(10,20),(20,14)):
        emas={n:ema_signals(days[n],ep) for n in names}
        atrs={n:atr_values(days[n],ap) for n in names}
        for cost in (0.0,0.05,0.1):
            for policy in ('one','retry_after_loss'):
                trades=[]
                for day in dates:
                    bars={n:days[n][day] for n in names}
                    count=0
                    earliest=1
                    for i in range(1,5):
                        if i<earliest:
                            continue
                        stamp=bars[names[0]][i][0].isoformat()
                        if any(stamp not in emas[n] or stamp not in atrs[n] for n in names):
                            continue
                        signal=None
                        for d in (1,-1):
                            aligned=all(d*(bars[n][i][4]-emas[n][stamp][1])>0 and
                                        d*emas[n][stamp][2]>0 and
                                        (bars[n][i][4]>levels(bars[n][i-1:i])[0] if d==1
                                         else bars[n][i][4]<levels(bars[n][i-1:i])[1])
                                        for n in names)
                            if not aligned:
                                continue
                            for n in names:
                                top,bottom=levels(bars[n][i-1:i])
                                prior,close=bars[n][i-1][4],bars[n][i][4]
                                if (d==1 and prior<=top<close) or (d==-1 and prior>=bottom>close):
                                    signal=(n,d)
                                    break
                            if signal:
                                break
                        if not signal:
                            continue
                        n,d=signal
                        result,j=fill(bars[n],i,d,atrs[n][stamp],cost)
                        count+=1
                        trades.append(dict(date=str(day),period='holdout' if str(day)>=split else 'earlier',
                                           ema=ep,atr_period=ap,cost_r=cost,policy=policy,
                                           trade_number=count,index=n,direction='long' if d==1 else 'short',
                                           signal_time=stamp,entry_time=bars[n][i+1][0].isoformat(),**result))
                        if policy=='one' or count==2 or result['r']>=0:
                            break
                        # A new signal may be evaluated at the close of the exit candle.
                        earliest=j
                ledger.extend(trades)
                for period in ('all','earlier','holdout'):
                    g=trades if period=='all' else [t for t in trades if t['period']==period]
                    summary.append(dict(ema=ep,atr_period=ap,cost_r=cost,policy=policy,period=period,
                                        holdout_start=split,retries=sum(t['trade_number']==2 for t in g),
                                        **{k:round(v,4) if isinstance(v,float) else v
                                           for k,v in risk_metrics(g).items()}))
    write_rows(a.output/'summary.csv',list(summary[0]),summary)
    if ledger:
        write_rows(a.output/'trades.csv',list(ledger[0]),ledger)
    for r in summary:
        if r['period']=='all' and r['cost_r']==0:
            print(r)


if __name__=='__main__':
    main()
