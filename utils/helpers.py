import numpy as np
import pandas as pd
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta


def calculate_returns(prices: List[float]) -> List[float]:
    """Calculate percentage returns."""
    returns = []
    for i in range(1, len(prices)):
        returns.append((prices[i] - prices[i-1]) / prices[i-1])
    return returns


def calculate_sharpe_ratio(returns: List[float], risk_free_rate: float = 0.02) -> float:
    """Calculate Sharpe ratio."""
    if not returns:
        return 0.0
    
    avg_return = np.mean(returns)
    std_return = np.std(returns)
    
    if std_return == 0:
        return 0.0
    
    # Annualize
    annual_return = avg_return * 252
    annual_std = std_return * np.sqrt(252)
    
    return (annual_return - risk_free_rate) / annual_std


def calculate_max_drawdown(prices: List[float]) -> float:
    """Calculate maximum drawdown."""
    if not prices:
        return 0.0
    
    peak = prices[0]
    max_dd = 0.0
    
    for price in prices:
        if price > peak:
            peak = price
        else:
            dd = (peak - price) / peak
            if dd > max_dd:
                max_dd = dd
    
    return max_dd


def calculate_win_rate(trades: List[Dict[str, Any]]) -> float:
    """Calculate win rate."""
    if not trades:
        return 0.0
    
    wins = sum(1 for t in trades if t.get("pnl", 0) > 0)
    return wins / len(trades)


def calculate_profit_factor(trades: List[Dict[str, Any]]) -> float:
    """Calculate profit factor."""
    if not trades:
        return 0.0
    
    gross_profit = sum(t.get("pnl", 0) for t in trades if t.get("pnl", 0) > 0)
    gross_loss = sum(abs(t.get("pnl", 0)) for t in trades if t.get("pnl", 0) < 0)
    
    if gross_loss == 0:
        return float('inf') if gross_profit > 0 else 0.0
    
    return gross_profit / gross_loss


def format_timestamp(timestamp: float, format_str: str = "%Y-%m-%d %H:%M:%S") -> str:
    """Format timestamp to string."""
    return datetime.fromtimestamp(timestamp).strftime(format_str)


def parse_timeframe(timeframe: str) -> int:
    """Parse timeframe string to minutes."""
    timeframe = timeframe.lower()
    
    if timeframe.endswith("m"):
        return int(timeframe[:-1])
    elif timeframe.endswith("h"):
        return int(timeframe[:-1]) * 60
    elif timeframe.endswith("d"):
        return int(timeframe[:-1]) * 60 * 24
    elif timeframe.endswith("w"):
        return int(timeframe[:-1]) * 60 * 24 * 7
    else:
        return 60  # Default to 1 hour


def resample_data(
    data: List[Dict[str, Any]],
    target_timeframe: str
) -> List[Dict[str, Any]]:
    """Resample OHLCV data to different timeframe."""
    if not data:
        return []
    
    df = pd.DataFrame(data)
    df['timestamp'] = pd.to_datetime(df['timestamp'], unit='s')
    df.set_index('timestamp', inplace=True)
    
    # Map timeframe to pandas resample rule
    tf_map = {
        "1m": "1T", "5m": "5T", "15m": "15T",
        "30m": "30T", "1h": "1H", "4h": "4H",
        "1d": "1D", "1w": "1W"
    }
    
    rule = tf_map.get(target_timeframe, "1H")
    
    resampled = df.resample(rule).agg({
        'open': 'first',
        'high': 'max',
        'low': 'min',
        'close': 'last',
        'volume': 'sum'
    }).dropna()
    
    result = []
    for idx, row in resampled.iterrows():
        result.append({
            'timestamp': int(idx.timestamp()),
            'open': row['open'],
            'high': row['high'],
            'low': row['low'],
            'close': row['close'],
            'volume': row['volume']
        })
    
    return result


def detect_market_hours(symbol: str, timestamp: float) -> bool:
    """Detect if market is open for given symbol and time."""
    dt = datetime.fromtimestamp(timestamp)
    
    # Crypto: 24/7
    if "/" in symbol and any(s in symbol.upper() for s in ["BTC", "ETH", "SOL"]):
        return True
    
    # Forex: Sunday 5 PM to Friday 5 PM EST
    if "/" in symbol and any(s in symbol for s in ["EUR", "GBP", "JPY", "CHF"]):
        weekday = dt.weekday()
        if weekday == 5:  # Saturday
            return False
        if weekday == 6 and dt.hour < 17:  # Sunday before 5 PM
            return False
        return True
    
    # Equities: Weekdays 9:30 AM - 4 PM EST
    if weekday := dt.weekday() < 5:
        return 9 <= dt.hour < 16
    
    return False


def sanitize_symbol(symbol: str) -> str:
    """Sanitize symbol for use in APIs."""
    return symbol.upper().replace("/", "").replace(" ", "_")