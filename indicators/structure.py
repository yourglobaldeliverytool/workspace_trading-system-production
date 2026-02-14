import numpy as np
from typing import Optional


def SwingDetection(
    high: np.ndarray, 
    low: np.ndarray, 
    period: int = 5
) -> dict:
    """Detect swing highs and lows."""
    swing_highs = np.zeros_like(high)
    swing_lows = np.zeros_like(low)
    
    for i in range(period, len(high) - period):
        if high[i] == max(high[i - period:i + period + 1]):
            swing_highs[i] = high[i]
        if low[i] == min(low[i - period:i + period + 1]):
            swing_lows[i] = low[i]
    
    return {
        'highs': swing_highs,
        'lows': swing_lows
    }


def Fractals(
    high: np.ndarray, 
    low: np.ndarray
) -> dict:
    """Bill Williams Fractals."""
    fractal_highs = np.zeros_like(high)
    fractal_lows = np.zeros_like(low)
    
    for i in range(2, len(high) - 2):
        # Bearish fractal (high point)
        if (high[i] > high[i-1] and high[i] > high[i-2] and
            high[i] > high[i+1] and high[i] > high[i+2]):
            fractal_highs[i] = high[i]
        
        # Bullish fractal (low point)
        if (low[i] < low[i-1] and low[i] < low[i-2] and
            low[i] < low[i+1] and low[i] < low[i+2]):
            fractal_lows[i] = low[i]
    
    return {
        'highs': fractal_highs,
        'lows': fractal_lows
    }


def PivotPoints(
    high: np.ndarray, 
    low: np.ndarray, 
    close: np.ndarray
) -> dict:
    """Standard Pivot Points."""
    # Calculate using last candle's data
    h = high[-1]
    l = low[-1]
    c = close[-1]
    
    pivot = (h + l + c) / 3
    r1 = (2 * pivot) - l
    r2 = pivot + (h - l)
    r3 = h + 2 * (pivot - l)
    s1 = (2 * pivot) - h
    s2 = pivot - (h - l)
    s3 = l - 2 * (h - pivot)
    
    return {
        'pivot': pivot,
        'r1': r1,
        'r2': r2,
        'r3': r3,
        's1': s1,
        's2': s2,
        's3': s3
    }


def BOS(
    high: np.ndarray, 
    low: np.ndarray, 
    period: int = 20
) -> dict:
    """Break of Structure detection."""
    bos_up = np.zeros_like(high)
    bos_down = np.zeros_like(low)
    
    # Find recent swing high/low
    swing_high = np.max(high[-period:])
    swing_low = np.min(low[-period:])
    
    # Check for breaks
    for i in range(period, len(high)):
        if high[i] > swing_high:
            bos_up[i] = 1
            swing_high = high[i]
        if low[i] < swing_low:
            bos_down[i] = 1
            swing_low = low[i]
    
    return {
        'up': bos_up,
        'down': bos_down
    }


def LiquidityZones(
    high: np.ndarray, 
    low: np.ndarray, 
    close: np.ndarray,
    lookback: int = 50
) -> dict:
    """Identify liquidity zones (areas with equal highs/lows)."""
    # Find areas of support and resistance
    resistance_levels = []
    support_levels = []
    
    for i in range(lookback, len(high) - lookback):
        # Check for resistance (multiple highs near same price)
        highs_in_range = high[i-lookback:i+lookback]
        if high[i] == np.percentile(highs_in_range, 95):
            resistance_levels.append(high[i])
        
        # Check for support (multiple lows near same price)
        lows_in_range = low[i-lookback:i+lookback]
        if low[i] == np.percentile(lows_in_range, 5):
            support_levels.append(low[i])
    
    # Cluster nearby levels
    def cluster_levels(levels, threshold=0.01):
        if not levels:
            return []
        levels = sorted(levels)
        clusters = []
        current_cluster = [levels[0]]
        
        for level in levels[1:]:
            if (level - current_cluster[0]) / current_cluster[0] < threshold:
                current_cluster.append(level)
            else:
                clusters.append(np.mean(current_cluster))
                current_cluster = [level]
        
        if current_cluster:
            clusters.append(np.mean(current_cluster))
        
        return clusters
    
    resistance = cluster_levels(resistance_levels)
    support = cluster_levels(support_levels)
    
    return {
        'resistance': np.array(resistance),
        'support': np.array(support)
    }