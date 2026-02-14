import numpy as np
from typing import Optional


def RSI(data: np.ndarray, period: int = 14) -> np.ndarray:
    """Relative Strength Index."""
    if len(data) < period:
        return np.full_like(data, np.nan)
    
    delta = np.diff(data)
    gain = np.where(delta > 0, delta, 0)
    loss = np.where(delta < 0, -delta, 0)
    
    avg_gain = np.zeros_like(data)
    avg_loss = np.zeros_like(data)
    
    avg_gain[period - 1] = np.mean(gain[:period])
    avg_loss[period - 1] = np.mean(loss[:period])
    
    for i in range(period, len(data)):
        avg_gain[i] = ((avg_gain[i - 1] * (period - 1)) + gain[i]) / period
        avg_loss[i] = ((avg_loss[i - 1] * (period - 1)) + loss[i]) / period
    
    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    
    rsi[:period] = np.nan
    return rsi


def Stochastic(
    high: np.ndarray, 
    low: np.ndarray, 
    close: np.ndarray,
    k_period: int = 14,
    d_period: int = 3
) -> dict:
    """Stochastic Oscillator."""
    if len(close) < k_period:
        return {
            'k': np.full_like(close, np.nan),
            'd': np.full_like(close, np.nan)
        }
    
    lowest_low = np.zeros_like(close)
    highest_high = np.zeros_like(close)
    
    for i in range(k_period - 1, len(close)):
        lowest_low[i] = np.min(low[i - k_period + 1:i + 1])
        highest_high[i] = np.max(high[i - k_period + 1:i + 1])
    
    k_percent = 100 * ((close - lowest_low) / (highest_high - lowest_low))
    d_percent = SMA(k_percent, d_period)
    
    k_percent[:k_period] = np.nan
    
    return {
        'k': k_percent,
        'd': d_percent
    }


def MACD(
    close: np.ndarray,
    fast_period: int = 12,
    slow_period: int = 26,
    signal_period: int = 9
) -> dict:
    """Moving Average Convergence Divergence."""
    if len(close) < slow_period:
        return {
            'macd': np.full_like(close, np.nan),
            'signal': np.full_like(close, np.nan),
            'histogram': np.full_like(close, np.nan)
        }
    
    ema_fast = EMA(close, fast_period)
    ema_slow = EMA(close, slow_period)
    
    macd = ema_fast - ema_slow
    signal = EMA(macd[~np.isnan(macd)], signal_period)
    histogram = macd - signal
    
    return {
        'macd': macd,
        'signal': signal,
        'histogram': histogram
    }


def ROC(data: np.ndarray, period: int = 10) -> np.ndarray:
    """Rate of Change."""
    if len(data) < period:
        return np.full_like(data, np.nan)
    
    roc = ((data - np.roll(data, period)) / np.roll(data, period)) * 100
    roc[:period] = np.nan
    return roc


def CCI(
    high: np.ndarray, 
    low: np.ndarray, 
    close: np.ndarray, 
    period: int = 20
) -> np.ndarray:
    """Commodity Channel Index."""
    if len(close) < period:
        return np.full_like(close, np.nan)
    
    typical_price = (high + low + close) / 3
    sma_tp = SMA(typical_price, period)
    
    mad = np.zeros_like(close)
    for i in range(period - 1, len(close)):
        mad[i] = np.mean(np.abs(typical_price[i - period + 1:i + 1] - sma_tp[i]))
    
    cci = (typical_price - sma_tp) / (0.015 * mad)
    cci[:period] = np.nan
    return cci


def WilliamsR(
    high: np.ndarray, 
    low: np.ndarray, 
    close: np.ndarray, 
    period: int = 14
) -> np.ndarray:
    """Williams %R."""
    if len(close) < period:
        return np.full_like(close, np.nan)
    
    highest_high = np.zeros_like(close)
    lowest_low = np.zeros_like(close)
    
    for i in range(period - 1, len(close)):
        highest_high[i] = np.max(high[i - period + 1:i + 1])
        lowest_low[i] = np.min(low[i - period + 1:i + 1])
    
    williams_r = -100 * ((highest_high - close) / (highest_high - lowest_low))
    williams_r[:period] = np.nan
    return williams_r