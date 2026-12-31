"""Independent, long-only intraday signal rules for completed 5-minute bars."""

STRATEGIES = ('cpr', 'orb', 'vwap', 'ema', 'bollinger', 'donchian', 'rsi')


def signal_indices(name, bars, previous):
    if name in ('ema', 'bollinger', 'donchian', 'rsi'):
        return indicator_signals(name, bars)
    if name == 'cpr':
        high = max(b[2] for b in previous)
        low = min(b[3] for b in previous)
        pivot = (high + low + previous[-1][4]) / 3
        midpoint = (high + low) / 2
        top = max(midpoint, 2 * pivot - midpoint)
        return [i for i in range(1, len(bars)) if bars[i-1][4] <= top < bars[i][4]]
    if name == 'orb':
        # First 15 minutes establish the range. Start evaluating at 09:30.
        top = max(b[2] for b in bars[:3])
        return [i for i in range(3, len(bars)) if bars[i-1][4] <= top < bars[i][4]]
    if name == 'vwap':
        # Candle typical price weighted by volume approximates trade-level VWAP.
        weighted = volume = 0.0
        previous_above = None
        signals = []
        for i, (_, _, high, low, close, size) in enumerate(bars):
            if size <= 0:
                previous_above = None
                continue
            weighted += (high + low + close) / 3 * size
            volume += size
            above = close > weighted / volume
            if previous_above is False and above:
                signals.append(i)
            previous_above = above
        return signals
    raise ValueError(f'Unknown strategy: {name}')


def indicator_signals(name, bars):
    # The MIT licensed ta package supplies the indicator calculations.
    import pandas as pd
    from ta.momentum import RSIIndicator
    from ta.trend import EMAIndicator
    from ta.volatility import BollingerBands, DonchianChannel

    close = pd.Series([b[4] for b in bars], dtype=float)
    high = pd.Series([b[2] for b in bars], dtype=float)
    low = pd.Series([b[3] for b in bars], dtype=float)
    if name == 'ema':
        difference = EMAIndicator(close, window=9).ema_indicator() - EMAIndicator(close, window=21).ema_indicator()
        signal = (difference.shift(1) <= 0) & (difference > 0)
    elif name == 'bollinger':
        upper = BollingerBands(close, window=20, window_dev=2).bollinger_hband().shift(1)
        signal = (close.shift(1) <= upper.shift(1)) & (close > upper)
    elif name == 'donchian':
        upper = DonchianChannel(high, low, close, window=20).donchian_channel_hband().shift(1)
        signal = (close.shift(1) <= upper.shift(1)) & (close > upper)
    elif name == 'rsi':
        rsi = RSIIndicator(close, window=14).rsi()
        signal = (rsi.shift(1) <= 30) & (rsi > 30)
    else:
        raise ValueError(f'Unknown indicator: {name}')
    return [i for i in range(len(bars)) if bool(signal.iloc[i])]
