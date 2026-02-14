import numpy as np
from typing import Dict, Any, Optional
from .base import BaseStrategy, Signal, SignalOutput


class ATRCompression(BaseStrategy):
    """ATR compression (squeeze) strategy."""
    
    def __init__(self, atr_period: int = 14, compression_period: int = 20, threshold: float = 0.5):
        super().__init__("ATR_Compression", {
            "atr_period": atr_period,
            "compression_period": compression_period,
            "threshold": threshold
        })
        self.atr_period = atr_period
        self.compression_period = compression_period
        self.threshold = threshold
    
    def generate_signal(
        self,
        data: Dict[str, np.ndarray],
        symbol: str
    ) -> Optional[SignalOutput]:
        from indicators import ATR
        
        high = data.get('high', [])
        low = data.get('low', [])
        close = data.get('close', [])
        
        if len(close) < self.atr_period + self.compression_period:
            return None
        
        atr = ATR(high, low, close, self.atr_period)
        
        if np.isnan(atr[-1]):
            return None
        
        # Calculate ATR percentile
        atr_values = atr[-self.compression_period:]
        atr_values = atr_values[~np.isnan(atr_values)]
        
        if len(atr_values) == 0:
            return None
        
        current_atr_percentile = (atr[-1] - np.min(atr_values)) / (np.max(atr_values) - np.min(atr_values))
        
        # Check for compression followed by expansion
        prev_compressed = current_atr_percentile < self.threshold
        
        # Look for breakout
        recent_range = np.max(close[-10:]) - np.min(close[-10:])
        current_range = high[-1] - low[-1]
        
        if prev_compressed and current_range > 1.5 * np.mean([high[i] - low[i] for i in range(-10, 0)]):
            direction = Signal.BUY if close[-1] > close[-2] else Signal.SELL
            return SignalOutput(
                signal=direction,
                confidence=0.65,
                reason=f"ATR compression breakout (percentile: {current_atr_percentile:.2f})",
                metadata={"atr_percentile": current_atr_percentile, "atr": atr[-1]}
            )
        
        return None


class BollingerSqueeze(BaseStrategy):
    """Bollinger Band squeeze strategy."""
    
    def __init__(self, period: int = 20, std_dev: float = 2.0, squeeze_threshold: float = 0.1):
        super().__init__("Bollinger_Squeeze", {
            "period": period,
            "std_dev": std_dev,
            "squeeze_threshold": squeeze_threshold
        })
        self.period = period
        self.std_dev = std_dev
        self.squeeze_threshold = squeeze_threshold
    
    def generate_signal(
        self,
        data: Dict[str, np.ndarray],
        symbol: str
    ) -> Optional[SignalOutput]:
        from indicators import BollingerBands
        
        close = data.get('close', [])
        high = data.get('high', [])
        low = data.get('low', [])
        
        if len(close) < self.period + 10:
            return None
        
        bb = BollingerBands(close, self.period, self.std_dev)
        bandwidth = bb['bandwidth']
        
        if np.isnan(bandwidth[-1]):
            return None
        
        # Check for squeeze (narrow bandwidth)
        avg_bandwidth = np.mean(bandwidth[-20:-1])
        is_squeeze = bandwidth[-1] < avg_bandwidth * (1 - self.squeeze_threshold)
        
        if is_squeeze:
            # Look for breakout direction
            prev_close = close[-2]
            curr_close = close[-1]
            
            if curr_close > prev_close + (close[-1] * 0.005):
                return SignalOutput(
                    signal=Signal.BUY,
                    confidence=0.7,
                    reason=f"Bollinger squeeze breakout upward (bandwidth: {bandwidth[-1]:.4f})",
                    metadata={"bandwidth": bandwidth[-1], "avg_bandwidth": avg_bandwidth}
                )
            
            if curr_close < prev_close - (close[-1] * 0.005):
                return SignalOutput(
                    signal=Signal.SELL,
                    confidence=0.7,
                    reason=f"Bollinger squeeze breakout downward (bandwidth: {bandwidth[-1]:.4f})",
                    metadata={"bandwidth": bandwidth[-1], "avg_bandwidth": avg_bandwidth}
                )
        
        return None


class VolatilityRegimeShift(BaseStrategy):
    """Volatility regime shift detection."""
    
    def __init__(self, atr_period: int = 14, lookback: int = 50, threshold: float = 1.5):
        super().__init__("Volatility_Regime_Shift", {
            "atr_period": atr_period,
            "lookback": lookback,
            "threshold": threshold
        })
        self.atr_period = atr_period
        self.lookback = lookback
        self.threshold = threshold
    
    def generate_signal(
        self,
        data: Dict[str, np.ndarray],
        symbol: str
    ) -> Optional[SignalOutput]:
        from indicators import ATR
        
        high = data.get('high', [])
        low = data.get('low', [])
        close = data.get('close', [])
        
        if len(close) < self.atr_period + self.lookback:
            return None
        
        atr = ATR(high, low, close, self.atr_period)
        
        if np.isnan(atr[-1]):
            return None
        
        # Calculate volatility regime
        recent_atr = np.mean(atr[-10:])
        historical_atr = np.mean(atr[-self.lookback:-10])
        
        # High volatility regime shift
        if recent_atr > historical_atr * self.threshold:
            # In high volatility, trade mean reversion
            return SignalOutput(
                signal=Signal.HOLD,
                confidence=0.5,
                reason="High volatility regime - reduce position sizing",
                metadata={"current_vol": recent_atr, "avg_vol": historical_atr}
            )
        
        # Low volatility regime shift
        if recent_atr < historical_atr / self.threshold:
            return SignalOutput(
                signal=Signal.HOLD,
                confidence=0.5,
                reason="Low volatility regime - watch for breakout",
                metadata={"current_vol": recent_atr, "avg_vol": historical_atr}
            )
        
        return None


class VolatilityPercentile(BaseStrategy):
    """Volatility percentile ranking strategy."""
    
    def __init__(self, atr_period: int = 14, percentile_lookback: int = 100):
        super().__init__("Volatility_Percentile", {
            "atr_period": atr_period,
            "percentile_lookback": percentile_lookback
        })
        self.atr_period = atr_period
        self.percentile_lookback = percentile_lookback
    
    def generate_signal(
        self,
        data: Dict[str, np.ndarray],
        symbol: str
    ) -> Optional[SignalOutput]:
        from indicators import ATR
        
        high = data.get('high', [])
        low = data.get('low', [])
        close = data.get('close', [])
        
        if len(close) < self.atr_period + self.percentile_lookback:
            return None
        
        atr = ATR(high, low, close, self.atr_period)
        
        if np.isnan(atr[-1]):
            return None
        
        # Calculate percentile
        atr_values = atr[-self.percentile_lookback:]
        atr_values = atr_values[~np.isnan(atr_values)]
        
        if len(atr_values) == 0:
            return None
        
        percentile = (len([x for x in atr_values if x <= atr[-1]]) / len(atr_values)) * 100
        
        # Very low volatility - prepare for breakout
        if percentile < 10:
            return SignalOutput(
                signal=Signal.HOLD,
                confidence=0.6,
                reason=f"Very low volatility ({percentile:.1f}th percentile) - squeeze",
                metadata={"percentile": percentile, "atr": atr[-1]}
            )
        
        # Very high volatility - reduce risk
        if percentile > 90:
            return SignalOutput(
                signal=Signal.HOLD,
                confidence=0.6,
                reason=f"Very high volatility ({percentile:.1f}th percentile) - reduce risk",
                metadata={"percentile": percentile, "atr": atr[-1]}
            )
        
        return None