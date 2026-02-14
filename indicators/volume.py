import numpy as np
from typing import Optional
from .trend import SMA


def VolumeSMA(volume: np.ndarray, period: int = 20) -> np.ndarray:
    """Volume Simple Moving Average."""
    return SMA(volume, period)


def VolumeSpike(
    volume: np.ndarray, 
    period: int = 20, 
    multiplier: float = 2.0
) -> np.ndarray:
    """Volume spike detection."""
    vol_sma = VolumeSMA(volume, period)
    spike = (volume / vol_sma) >= multiplier
    return spike.astype(float)


def OBV(close: np.ndarray, volume: np.ndarray) -> np.ndarray:
    """On-Balance Volume."""
    obv = np.zeros_like(close)
    obv[0] = volume[0]
    
    for i in range(1, len(close)):
        if close[i] > close[i - 1]:
            obv[i] = obv[i - 1] + volume[i]
        elif close[i] < close[i - 1]:
            obv[i] = obv[i - 1] - volume[i]
        else:
            obv[i] = obv[i - 1]
    
    return obv


def AccumulationDistribution(
    high: np.ndarray, 
    low: np.ndarray, 
    close: np.ndarray, 
    volume: np.ndarray
) -> np.ndarray:
    """Accumulation/Distribution Line."""
    clv = np.zeros_like(close)
    
    for i in range(len(close)):
        if high[i] == low[i]:
            clv[i] = 0
        else:
            clv[i] = ((close[i] - low[i]) - (high[i] - close[i])) / (high[i] - low[i])
    
    ad_line = np.zeros_like(close)
    ad_line[0] = clv[0] * volume[0]
    
    for i in range(1, len(close)):
        ad_line[i] = ad_line[i - 1] + (clv[i] * volume[i])
    
    return ad_line


def VolumeDelta(
    high: np.ndarray, 
    low: np.ndarray, 
    close: np.ndarray, 
    volume: np.ndarray
) -> np.ndarray:
    """Volume Delta (proxy)."""
    # Since we don't have actual buy/sell volume, use price movement as proxy
    price_change = np.diff(close)
    volume_delta = np.zeros_like(volume)
    
    for i in range(1, len(volume)):
        if price_change[i] > 0:
            volume_delta[i] = volume[i] * 0.6  # Approx 60% buying
        elif price_change[i] < 0:
            volume_delta[i] = -volume[i] * 0.6  # Approx 60% selling
    
    return volume_delta