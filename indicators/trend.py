import numpy as np
from typing import Optional


def EMA(data: np.ndarray, period: int = 20) -> np.ndarray:
    """Exponential Moving Average."""
    if len(data) < period:
        return np.full_like(data, np.nan)
    
    ema = np.zeros_like(data)
    multiplier = 2 / (period + 1)
    ema[period - 1] = np.mean(data[:period])
    
    for i in range(period, len(data)):
        ema[i] = (data[i] * multiplier) + (ema[i - 1] * (1 - multiplier))
    
    ema[:period - 1] = np.nan
    return ema


def SMA(data: np.ndarray, period: int = 20) -> np.ndarray:
    """Simple Moving Average."""
    if len(data) < period:
        return np.full_like(data, np.nan)
    
    sma = np.convolve(data, np.ones(period) / period, mode='valid')
    result = np.full_like(data, np.nan)
    result[period - 1:] = sma
    return result


def WMA(data: np.ndarray, period: int = 20) -> np.ndarray:
    """Weighted Moving Average."""
    if len(data) < period:
        return np.full_like(data, np.nan)
    
    weights = np.arange(1, period + 1)
    wma = np.zeros_like(data)
    
    for i in range(period - 1, len(data)):
        wma[i] = np.sum(data[i - period + 1:i + 1] * weights) / np.sum(weights)
    
    wma[:period - 1] = np.nan
    return wma


def HMA(data: np.ndarray, period: int = 20) -> np.ndarray:
    """Hull Moving Average."""
    if len(data) < period:
        return np.full_like(data, np.nan)
    
    half_period = int(period / 2)
    sqrt_period = int(np.sqrt(period))
    
    wma_half = WMA(data, half_period)
    wma_full = WMA(data, period)
    
    raw_hma = 2 * wma_half - wma_full
    return WMA(raw_hma[~np.isnan(raw_hma)], sqrt_period)


def VWAP(high: np.ndarray, low: np.ndarray, close: np.ndarray, volume: np.ndarray) -> np.ndarray:
    """Volume Weighted Average Price."""
    typical_price = (high + low + close) / 3
    vwap = np.zeros_like(close)
    cumulative_tp = np.cumsum(typical_price)
    cumulative_vol = np.cumsum(volume)
    
    vwap = cumulative_tp / cumulative_vol
    return vwap


def Ichimoku(
    high: np.ndarray, 
    low: np.ndarray, 
    close: np.ndarray,
    tenkan_period: int = 9,
    kijun_period: int = 26,
    senkou_period: int = 52
) -> dict:
    """Ichimoku Cloud indicator."""
    tenkan_sen = (SMA(high, tenkan_period) + SMA(low, tenkan_period)) / 2
    kijun_sen = (SMA(high, kijun_period) + SMA(low, kijun_period)) / 2
    
    senkou_span_a = (tenkan_sen + kijun_sen) / 2
    senkou_span_b = (SMA(high, senkou_period) + SMA(low, senkou_period)) / 2
    
    chikou_span = np.roll(close, -26)
    
    return {
        'tenkan_sen': tenkan_sen,
        'kijun_sen': kijun_sen,
        'senkou_span_a': senkou_span_a,
        'senkou_span_b': senkou_span_b,
        'chikou_span': chikou_span
    }


def ADX(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> np.ndarray:
    """Average Directional Index."""
    if len(close) < period + 1:
        return np.full_like(close, np.nan)
    
    plus_dm = np.zeros_like(close)
    minus_dm = np.zeros_like(close)
    
    for i in range(1, len(close)):
        up = high[i] - high[i - 1]
        down = low[i - 1] - low[i]
        
        if up > down and up > 0:
            plus_dm[i] = up
        if down > up and down > 0:
            minus_dm[i] = down
    
    tr = np.zeros_like(close)
    for i in range(1, len(close)):
        hl = high[i] - low[i]
        hc = abs(high[i] - close[i - 1])
        lc = abs(low[i] - close[i - 1])
        tr[i] = max(hl, hc, lc)
    
    plus_dm_smooth = SMA(plus_dm, period)
    minus_dm_smooth = SMA(minus_dm, period)
    tr_smooth = SMA(tr, period)
    
    plus_di = 100 * (plus_dm_smooth / tr_smooth)
    minus_di = 100 * (minus_dm_smooth / tr_smooth)
    
    dx = 100 * abs(plus_di - minus_di) / (plus_di + minus_di)
    adx = SMA(dx, period)
    
    return adx


def Supertrend(
    high: np.ndarray, 
    low: np.ndarray, 
    close: np.ndarray,
    period: int = 10, 
    multiplier: float = 3.0
) -> dict:
    """Supertrend indicator."""
    atr = ATR(high, low, close, period)
    supertrend = np.zeros_like(close)
    direction = np.zeros_like(close)
    
    hl2 = (high + low) / 2
    upper_band = hl2 + (multiplier * atr)
    lower_band = hl2 - (multiplier * atr)
    
    supertrend[0] = lower_band[0]
    direction[0] = 1
    
    for i in range(1, len(close)):
        if close[i - 1] <= supertrend[i - 1]:
            supertrend[i] = min(lower_band[i], supertrend[i - 1])
            direction[i] = -1
        else:
            supertrend[i] = max(upper_band[i], supertrend[i - 1])
            direction[i] = 1
    
    return {
        'supertrend': supertrend,
        'direction': direction
    }