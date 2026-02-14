import numpy as np
from typing import Optional
from .trend import SMA


def ATR(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> np.ndarray:
    """Average True Range."""
    if len(close) < 2:
        return np.full_like(close, np.nan)
    
    tr = np.zeros_like(close)
    
    for i in range(1, len(close)):
        hl = high[i] - low[i]
        hc = abs(high[i] - close[i - 1])
        lc = abs(low[i] - close[i - 1])
        tr[i] = max(hl, hc, lc)
    
    atr = SMA(tr, period)
    atr[:period] = np.nan
    return atr


def BollingerBands(
    data: np.ndarray, 
    period: int = 20, 
    std_dev: float = 2.0
) -> dict:
    """Bollinger Bands."""
    sma = SMA(data, period)
    std = np.zeros_like(data)
    
    for i in range(period - 1, len(data)):
        std[i] = np.std(data[i - period + 1:i + 1])
    
    upper_band = sma + (std_dev * std)
    lower_band = sma - (std_dev * std)
    bandwidth = (upper_band - lower_band) / sma
    
    return {
        'middle': sma,
        'upper': upper_band,
        'lower': lower_band,
        'bandwidth': bandwidth
    }


def KeltnerChannels(
    high: np.ndarray, 
    low: np.ndarray, 
    close: np.ndarray,
    period: int = 20, 
    multiplier: float = 2.0
) -> dict:
    """Keltner Channels."""
    sma = SMA(close, period)
    atr = ATR(high, low, close, period)
    
    upper_band = sma + (multiplier * atr)
    lower_band = sma - (multiplier * atr)
    
    return {
        'middle': sma,
        'upper': upper_band,
        'lower': lower_band
    }


def StdDevBands(
    data: np.ndarray, 
    period: int = 20, 
    std_dev: float = 2.0
) -> dict:
    """Standard Deviation Bands."""
    sma = SMA(data, period)
    std = np.zeros_like(data)
    
    for i in range(period - 1, len(data)):
        std[i] = np.std(data[i - period + 1:i + 1])
    
    upper_band = sma + (std_dev * std)
    lower_band = sma - (std_dev * std)
    
    return {
        'middle': sma,
        'upper': upper_band,
        'lower': lower_band,
        'std': std
    }