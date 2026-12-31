"""Compare daily/hourly CPR with one simulated entry per day."""
import argparse
from collections import defaultdict
from pathlib import Path
from cpr_backtest import load_bars
from confirmed_cpr import daily_trend
from ema_cpr import ema_signals
from hourly_cpr import complete_hourly
from public_cpr import write_rows


def levels(bars):
    h, l, c = max(b[2] for b in bars), min(b[3] for b in bars), bars[-1][4]
    p, mid = (h+l+c)/3, (h+l)/2
    other = 2*p-mid
    return max(mid,other), min(mid,other)


def setup_signals(bars, daily, mode):
    pending = None
    for i in range(1,len(bars)-1):
        top, bottom = daily if mode=='daily' else levels(bars[i-1:i])
        _, _, high, low, close, _ = bars[i]
        prior = bars[i-1][4]
        if pending:
            direction, j, top0, bottom0 = pending
            pending = None
            if i == j+1:
                if direction == 1 and low <= top0*1.0005 and close > top0:
                    yield i, direction, low, 'retest'
                if direction == -1 and high >= bottom0*0.9995 and close < bottom0:
                    yield i, direction, high, 'retest'
        direction = 1 if prior <= top < close else -1 if prior >= bottom > close else 0
        if direction:
            yield i, direction, bottom if direction==1 else top, 'breakout'
            pending = direction, i, top, bottom


def exit_trade(bars, i, direction, stop, reward):
    entry = bars[i+1][1]
    risk = direction*(entry-stop)
    if risk <= 0:
        return None
    target = entry + direction*reward*risk
    exit_price, reason = bars[-1][4], 'session_close'
    for _,o,h,l,c,_ in bars[i+1:]:
        if direction*(o-stop)<=0:
            exit_price,reason=o,'stop_gap'
            break
        if direction*(o-target)>=0:
            exit_price,reason=target,'target_gap'
            break
        if (direction==1 and l<=stop) or (direction==-1 and h>=stop):
            exit_price,reason=stop,'stop'
            break
        if (direction==1 and h>=target) or (direction==-1 and l<=target):
            exit_price,reason=target,'target'
            break
    points=direction*(exit_price-entry)
    return dict(entry=round(entry,2),stop=round(stop,2),target=round(target,2),
                exit=round(exit_price,2),reason=reason,points=round(points,2),r=round(points/risk,3))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--directory',type=Path,required=True)
    p.add_argument('--output',type=Path,default=Path('cpr_results/multi'))
    a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    names=('NIFTY','BANKNIFTY')
    days={n:load_bars(a.directory/(n+'.csv')) for n in names}
    ema={n:ema_signals(days[n],20) for n in names}
    trend={n:daily_trend(days[n]) for n in names}
    dates=sorted(set(days[names[0]]) & set(days[names[1]]))
    ledger=[]
    for mode in ('daily','hourly'):
        for reward in (1.5,2):
            candidates=defaultdict(list)
            fallback={}
            for name,other in (names,names[::-1]):
                prev=None
                for day in dates:
                    bars=days[name][day]
                    date=str(day)
                    if not complete_hourly(bars):
                        prev=None
                        continue
                    old=prev
                    prev=bars
                    if old is None or date not in trend[name] or date not in trend[other]:
                        continue
                    daily=levels(old)
                    for i,d,stop,setup in setup_signals(bars,daily,mode):
                        stamp=bars[i][0].isoformat()
                        n=ema[name].get(stamp); b=ema[other].get(stamp)
                        if not n or not b:
                            continue
                        if not all(d*v>0 for v in (n[0]-n[1],n[2],b[0]-b[1],b[2],
                                                        trend[name][date][0],trend[other][date][0],
                                                        b[0]-trend[other][date][1])):
                            continue
                        result=exit_trade(bars,i,d,stop,reward)
                        if result:
                            candidates[day].append(dict(date=date,index=name,cpr=mode,reward=reward,
                                setup=setup,direction='long' if d==1 else 'short',
                                signal_time=stamp,entry_time=bars[i+1][0].isoformat(),**result))
                    # End-of-window fallback for the forced-daily scenario only.
                    stamp=bars[5][0].isoformat()
                    n=ema[name].get(stamp)
                    if name=='NIFTY' and n:
                        d=1 if n[0]>=n[1] else -1
                        entry=bars[6][1]
                        width=max(bars[5][2]-bars[5][3],entry*0.0005)
                        result=exit_trade(bars,5,d,entry-d*width,reward)
                        if result:
                            fallback[day]=dict(date=date,index=name,cpr=mode,reward=reward,setup='forced',
                                direction='long' if d==1 else 'short',signal_time=stamp,
                                entry_time=bars[6][0].isoformat(),**result)
            # Earliest qualifying signal across both indices, NIFTY wins ties.
            for day in sorted(set(candidates)|set(fallback)):
                if candidates[day]:
                    for name in names:
                        own=[x for x in candidates[day] if x['index']==name]
                        if own:
                            first=min(own,key=lambda x:(x['entry_time'],x['setup']!='breakout'))
                            ledger.append(dict(**first,policy='per_index'))
                    t=min(candidates[day],key=lambda x:(x['entry_time'],x['index']!='NIFTY',x['setup']!='breakout'))
                    ledger.append(dict(**t,policy='confirmed'))
                    ledger.append(dict(**t,policy='forced_daily'))
                elif day in fallback:
                    ledger.append(dict(**fallback[day],policy='forced_daily'))
    if not ledger:
        raise ValueError('No eligible sessions')
    fields=list(ledger[0])
    write_rows(a.output/'trades.csv',fields,ledger)
    summary=[]
    for mode in ('daily','hourly'):
        for reward in (1.5,2):
            for policy in ('confirmed','forced_daily','per_index'):
                for index in ('ALL',*names):
                    g=[t for t in ledger if t['cpr']==mode and t['reward']==reward and t['policy']==policy and (index=='ALL' or t['index']==index)]
                    summary.append(dict(cpr=mode,reward=reward,policy=policy,index=index,trades=len(g),
                        forced=sum(t['setup']=='forced' for t in g),
                        win_pct=round(100*sum(t['points']>0 for t in g)/len(g),1) if g else None,
                        points=round(sum(t['points'] for t in g),2),
                        mean_r=round(sum(t['r'] for t in g)/len(g),3) if g else None))
    write_rows(a.output/'summary.csv',list(summary[0]),summary)
    for row in summary:
        if row['index']=='ALL':
            print(row)


if __name__=='__main__':
    main()
