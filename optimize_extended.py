"""Extended hill climbing with time, CPR width and trend filters."""
import argparse
import math
from pathlib import Path
from cpr_backtest import load_bars
from ema_cpr import ema_signals
from confirmed_cpr import daily_trend
from hourly_agreement import atr_values
from hourly_cpr import complete_hourly
from multi_cpr import levels, exit_trade
from public_cpr import write_rows

GRID=((10,20,30,40),(10,14,20),(1.0,1.25,1.5,1.75,2.0),(2,3,4,5),(0.1,0.25,0.5,1.0,99.0),(0,1))
BASE=(20,14,1.5,5,99.0,0)


def risk_metrics(rows):
    rs=[r['r'] for r in rows]
    n=len(rs)
    gain=sum(max(0,r) for r in rs)
    loss=-sum(min(0,r) for r in rs)
    cumulative=peak=dd=0.0
    equity=capital_peak=100000.0
    pct_dd=0.0
    for r in rs:
        cumulative+=r
        peak=max(peak,cumulative)
        dd=max(dd,peak-cumulative)
        equity*=1+0.01*r
        capital_peak=max(capital_peak,equity)
        pct_dd=max(pct_dd,(capital_peak-equity)/capital_peak)
    return dict(trades=n,win_pct=round(100*sum(r>0 for r in rs)/n,2) if n else None,
                mean_r=sum(rs)/n if n else None,sum_r=sum(rs),drawdown_r=dd,
                profit_factor=gain/loss if loss else None,ending_inr=equity,drawdown_pct=100*pct_dd)


def score(rows):
    m=risk_metrics(rows)
    if m['trades']<30:
        return -math.inf
    return m['mean_r']-0.5*m['drawdown_r']/m['trades']


def hill_climb(evaluate):
    current=BASE
    path=[current]
    while True:
        neighbors=[]
        for axis,values in enumerate(GRID):
            pos=values.index(current[axis])
            for next_pos in (pos-1,pos+1):
                if 0<=next_pos<len(values):
                    candidate=list(current)
                    candidate[axis]=values[next_pos]
                    neighbors.append(tuple(candidate))
        best=max([current,*neighbors],key=evaluate)
        if evaluate(best)<=evaluate(current):
            return current,path
        current=best
        path.append(current)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--directory',type=Path,required=True)
    p.add_argument('--output',type=Path,default=Path('cpr_results/optimization'))
    a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    names=('NIFTY','BANKNIFTY')
    days={n:load_bars(a.directory/(n+'.csv')) for n in names}
    dates=sorted(d for d in set(days[names[0]]) & set(days[names[1]])
                 if all(complete_hourly(days[n][d]) for n in names))
    if len(dates)<100:
        p.error('At least 100 complete common sessions required')
    emas={(n,k):ema_signals(days[n],k) for n in names for k in GRID[0]}
    atrs={(n,k):atr_values(days[n],k) for n in names for k in GRID[1]}
    trends={n:daily_trend(days[n]) for n in names}
    cache={}
    def trades_for(config):
        if config in cache:
            return cache[config]
        ep,ap,mult,last_bar,width_cap,use_trend=config
        trades=[]
        for day in dates:
            bars={n:days[n][day] for n in names}
            selected=None
            for i in range(1,last_bar+1):
                stamp=bars[names[0]][i][0].isoformat()
                if any(stamp not in emas[n,ep] or stamp not in atrs[n,ap] for n in names):
                    continue
                if any((levels(bars[n][i-1:i])[0]-levels(bars[n][i-1:i])[1])
                       > width_cap*atrs[n,ap][stamp] for n in names):
                    continue
                if use_trend and any(str(day) not in trends[n] for n in names):
                    continue
                for d in (1,-1):
                    if use_trend and any(d*trends[n][str(day)][0]<=0 for n in names):
                        continue
                    if not all(d*(bars[n][i][4]-emas[n,ep][stamp][1])>0 and
                               d*emas[n,ep][stamp][2]>0 and
                               (bars[n][i][4]>levels(bars[n][i-1:i])[0] if d==1
                                else bars[n][i][4]<levels(bars[n][i-1:i])[1])
                               for n in names):
                        continue
                    for n in names:
                        top,bottom=levels(bars[n][i-1:i])
                        prior,close=bars[n][i-1][4],bars[n][i][4]
                        if (d==1 and prior<=top<close) or (d==-1 and prior>=bottom>close):
                            entry=bars[n][i+1][1]
                            distance=mult*atrs[n,ap][stamp]
                            if distance>0:
                                result=exit_trade(bars[n],i,d,entry-d*distance,1.5)
                                if result:
                                    selected=dict(date=str(day),index=n,entry_time=bars[n][i+1][0].isoformat(),
                                                  direction='long' if d==1 else 'short',**result)
                                    break
                    if selected:
                        break
                if selected:
                    break
            if selected:
                trades.append(selected)
        cache[config]=trades
        return trades
    def period(config,start,end):
        return [t for t in trades_for(config) if start<=t['date']<end]
    folds=[]
    oos={'optimized':[],'baseline':[]}
    boundaries=[int(len(dates)*f) for f in (0.5,0.6,0.7,0.8,1)]
    end='9999-12-31'
    for left,right in zip(boundaries,boundaries[1:]):
        test_start=str(dates[left])
        test_end=str(dates[right]) if right<len(dates) else end
        def evaluate(config):
            return score(period(config,'0000-01-01',test_start))
        chosen,path=hill_climb(evaluate)
        for label,config in [('optimized',chosen),('baseline',BASE)]:
            train=period(config,'0000-01-01',test_start)
            test=period(config,test_start,test_end)
            oos[label].extend(test)
            folds.append(dict(fold_start=test_start,fold_end=test_end,rule=label,
                              ema=config[0],atr_period=config[1],atr_multiple=config[2],
                              last_signal_bar=config[3],width_cap=config[4],daily_trend=config[5],
                              train_score=round(score(train),5),steps=len(path)-1,
                              **{k:round(v,4) if isinstance(v,float) else v for k,v in risk_metrics(test).items()}))
    write_rows(a.output/'folds.csv',list(folds[0]),folds)
    overall=[dict(rule=k,**{f:round(v,4) if isinstance(v,float) else v for f,v in risk_metrics(vs).items()})
             for k,vs in oos.items()]
    write_rows(a.output/'out-of-sample.csv',list(overall[0]),overall)
    sensitivity=[]
    for label,rows in oos.items():
        for cost in (0.0,0.05,0.1):
            adjusted=[dict(r=r['r']-cost) for r in rows]
            sensitivity.append(dict(rule=label,assumed_cost_r=cost,
                                    **{k:round(v,4) if isinstance(v,float) else v
                                       for k,v in risk_metrics(adjusted).items()}))
    write_rows(a.output/'cost-sensitivity.csv',list(sensitivity[0]),sensitivity)
    for r in folds:
        print(r)
    print('Combined out of sample:',overall)
    for label,rows in oos.items():
        if rows:
            write_rows(a.output/(label+'-trades.csv'),list(rows[0]),rows)


if __name__=='__main__':
    main()
