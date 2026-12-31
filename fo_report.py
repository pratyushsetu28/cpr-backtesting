"""Estimate Indian NSE F&O charges and annual income tax on closed contract trades."""
import argparse
import csv
from collections import defaultdict
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

D = Decimal
RATE_DATE = date(2026, 4, 1)
ZERO = D('0')


def money(value):
    return value.quantize(D('0.01'), rounding=ROUND_HALF_UP)


def estimate(row):
    day = date.fromisoformat(row['date'])
    if day < RATE_DATE:
        raise ValueError('Rate model only supports trades from 2026-04-01')
    kind, side = row['kind'].upper(), row['side'].upper()
    if kind not in ('FUT', 'OPT') or side not in ('LONG', 'SHORT'):
        raise ValueError('kind must be FUT or OPT; side must be LONG or SHORT')
    if row['underlying'].upper() not in ('NIFTY', 'BANKNIFTY'):
        raise ValueError('Only NIFTY and BANKNIFTY are supported')
    qty = int(row['quantity'])  # Units, including the contract lot multiplier.
    entry, exit_price = D(row['entry_price']), D(row['exit_price'])
    if qty <= 0 or min(entry, exit_price) < 0:
        raise ValueError('Quantity must be positive and prices nonnegative')
    buy = (entry if side == 'LONG' else exit_price) * qty
    sell = (exit_price if side == 'LONG' else entry) * qty
    gross = sell - buy
    if kind == 'FUT':
        brokerage = min(buy * D('0.0003'), D(20)) + min(sell * D('0.0003'), D(20))
        exchange = (buy + sell) * D('0.0000183')
        stt = (sell * D('0.0005')).quantize(D('1'), rounding=ROUND_HALF_UP)
        stamp = buy * D('0.00002')
    else:
        brokerage = D(40)  # Two executed orders, one per side.
        exchange = (buy + sell) * D('0.00035530')
        stt = (sell * D('0.0015')).quantize(D('1'), rounding=ROUND_HALF_UP)
        stamp = buy * D('0.00003')
    sebi = (buy + sell) * D('0.000001')
    gst = (brokerage + exchange + sebi) * D('0.18')
    estimated = sum((brokerage, exchange, stt, stamp, sebi, gst), ZERO)
    # Contract note charges can replace estimates, including additional levies.
    charges = D(row['actual_charges']) if row.get('actual_charges') else money(estimated)
    if charges < 0:
        raise ValueError('Charges cannot be negative')
    fy_start = day.year if day.month >= 4 else day.year - 1
    return dict(date=row['date'], financial_year=f'{fy_start}-{str(fy_start+1)[-2:]}',
                underlying=row['underlying'], kind=kind, side=side, gross=money(gross),
                brokerage=money(brokerage), exchange=money(exchange), stt=money(stt),
                stamp=money(stamp), sebi=money(sebi), gst=money(gst),
                charges_used=money(charges), net_before_income_tax=money(gross-charges))


def save(path, rows):
    if not rows:
        return
    with path.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('trades', type=Path, help='Closed trades CSV; see README')
    p.add_argument('--output', type=Path, default=Path('cpr_results/fo_report'))
    p.add_argument('--income-tax-rate', type=Decimal, help='Assumed incremental tax percent including cess and surcharge')
    a = p.parse_args()
    if a.income_tax_rate is not None and not ZERO <= a.income_tax_rate <= 100:
        p.error('Tax rate must be between 0 and 100')
    with a.trades.open(newline='', encoding='utf-8-sig') as f:
        trades = [estimate(r) for r in csv.DictReader(f)]
    groups = defaultdict(lambda: [ZERO, ZERO, ZERO])
    for t in trades:
        g = groups[t['financial_year']]
        g[0] += t['gross']
        g[1] += t['charges_used']
        g[2] += t['net_before_income_tax']
    annual = []
    for fy, (gross, charges, net) in sorted(groups.items()):
        tax = money(max(net, ZERO) * a.income_tax_rate / 100) if a.income_tax_rate is not None else None
        annual.append(dict(financial_year=fy, gross=gross, charges=charges, net_before_income_tax=net,
                           estimated_income_tax=tax, estimated_after_tax=net-tax if tax is not None else None))
    a.output.mkdir(parents=True, exist_ok=True)
    save(a.output / 'trades.csv', trades)
    save(a.output / 'annual.csv', annual)
    print(f'Wrote {len(trades)} trades and {len(annual)} financial year summaries to {a.output}')


if __name__ == '__main__':
    main()
