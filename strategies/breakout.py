import numpy as np
from typing import Dict, Any, Optional
from .base import BaseStrategy, Signal, SignalOutput


class ATRBreakout(BaseStrategy):
    """ATR-based breakout strategy."""
    
    def __init__(self, atr_period: int = 14, multiplier: float = 2.0, lookback: int = 20):
        super().__init__("ATR_Breakout", {
            "atr_period": atr_period, 
            "multiplier": multiplier,
            "lookback": lookback
        })
        self.atr_period = atr_period
        self.multiplier = multiplier
        self.lookback = lookback
    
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
        
        # Calculate breakout levels
        prev_highs = high[-self.lookback:-1]
        prev_lows = low[-self.lookback:-1]
        
        upper_breakout = np.max(prev_highs) + (self.multiplier * atr[-1])
        lower_breakout = np.min(prev_lows) - (self.multiplier * atr[-1])
        
        # Bullish breakout
        if close[-1] > upper_breakout:
            return SignalOutput(
                signal=Signal.BUY,
                confidence=0.7,
                reason=f"ATR breakout above {upper_breakout:.2f}",
                metadata={"breakout_level": upper_breakout, "atr": atr[-1]}
            )
        
        # Bearish breakout
        if close[-1] < lower_breakout:
            return SignalOutput(
                signal=Signal.SELL,
                confidence=0.7,
                reason=f"ATR breakout below {lower_breakout:.2f}",
                metadata={"breakout_level": lower_breakout, "atr": atr[-1]}
            )
        
        return None


class LondonNYRangeBreakout(BaseStrategy):
    """London/NY session range breakout."""
    
    def __init__(self, session_hours: int = 4, multiplier: float = 1.5):
        super().__init__("LondonNY_Breakout", {
            "session_hours": session_hours,
            "multiplier": multiplier
        })
        self.session_hours = session_hours
        self.multiplier = multiplier
    
    def generate_signal(
        self,
        data: Dict[str, np.ndarray],
        symbol: str
    ) -> Optional[SignalOutput]:
        high = data.get('high', [])
        low = data.get('low', [])
        close = data.get('close', [])
        
        candles_per_hour = 1  # Assuming hourly data
        range_candles = self.session_hours * candles_per_hour
        
        if len(close) < range_candles + 5:
            return None
        
        # Calculate session range
        session_high = np.max(high[-range_candles-5:-5])
        session_low = np.min(low[-range_candles-5:-5])
        session_range = session_high - session_low
        
        # Bullish breakout
        if close[-1] > session_high + (session_range * 0.1):
            return SignalOutput(
                signal=Signal.BUY,
                confidence=0.65,
                reason=f"Breakout above session range {session_high:.2f}",
                metadata={"high": session_high, "low": session_low, "range": session_range}
            )
        
        # Bearish breakout
        if close[-1] < session_low - (session_range * 0.1):
            return SignalOutput(
                signal=Signal.SELL,
                confidence=0.65,
                reason=f"Breakout below session range {session_low:.2f}",
                metadata={"high": session_high, "low": session_low, "range": session_range}
            )
        
        return None


class VolumeExpansionBreakout(BaseStrategy):
    """Volume expansion breakout strategy."""
    
    def __init__(self, volume_period: int = 20, volume_multiplier: float = 2.0):
        super().__init__("Volume_Expansion_Breakout", {
            "volume_period": volume_period,
            "volume_multiplier": volume_multiplier
        })
        self.volume_period = volume_period
        self.volume_multiplier = volume_multiplier
    
    def generate_signal(
        self,
        data: Dict[str, np.ndarray],
        symbol: str
    ) -> Optional[SignalOutput]:
        from indicators import VolumeSMA
        
        close = data.get('close', [])
        volume = data.get('volume', [])
        
        if len(close) < self.volume_period + 1:
            return None
        
        vol_sma = VolumeSMA(volume, self.volume_period)
        
        if np.isnan(vol_sma[-1]):
            return None
        
        # Check for volume expansion
        volume_expanded = volume[-1] > (vol_sma[-1] * self.volume_multiplier)
        
        if not volume_expanded:
            return None
        
        # Check for price breakout
        prev_high = np.max(close[-10:-1])
        prev_low = np.min(close[-10:-1])
        
        if close[-1] > prev_high:
            return SignalOutput(
                signal=Signal.BUY,
                confidence=0.7,
                reason=f"Volume expansion breakout above {prev_high:.2f}",
                metadata={"volume": volume[-1], "avg_volume": vol_sma[-1], "breakout": prev_high}
            )
        
        if close[-1] < prev_low:
            return SignalOutput(
                signal=Signal.SELL,
                confidence=0.7,
                reason=f"Volume expansion breakout below {prev_low:.2f}",
                metadata={"volume": volume[-1], "avg_volume": vol_sma[-1], "breakout": prev_low}
            )
        
        return None


class MACDHistogramExpansion(BaseStrategy):
    """MACD histogram expansion strategy."""
    
    def __init__(self, fast=12, slow=26, signal=9):
        super().__init__("MACD_Histogram_Expansion", {
            "fast": fast, "slow": slow, "signal": signal
        })
        self.fast = fast
        self.slow = slow
        self.signal = signal
    
    def generate_signal(
        self,
        data: Dict[str, np.ndarray],
        symbol: str
    ) -> Optional[SignalOutput]:
        from indicators import MACD
        
        close = data.get('close', [])
        if len(close) < self.slow + self.signal:
            return None
        
        macd_result = MACD(close, self.fast, self.slow, self.signal)
        histogram = macd_result['histogram']
        
        if np.isnan(histogram[-1]) or np.isnan(histogram[-2]):
            return None
        
        # Expanding positive histogram
        if histogram[-1] > 0 and histogram[-1] > histogram[-2] > histogram[-3]:
            return SignalOutput(
                signal=Signal.BUY,
                confidence=0.6,
                reason=f"MACD histogram expanding positive ({histogram[-1]:.4f})",
                metadata={"histogram": histogram[-1]}
            )
        
        # Expanding negative histogram
        if histogram[-1] < 0 and histogram[-1] < histogram[-2] < histogram[-3]:
            return SignalOutput(
                signal=Signal.SELL,
                confidence=0.6,
                reason=f"MACD histogram expanding negative ({histogram[-1]:.4f})",
                metadata={"histogram": histogram[-1]}
            )
        
        return None


class MomentumDivergence(BaseStrategy):
    """Momentum divergence detection."""
    
    def __init__(self, lookback: int = 20, rsi_period: int = 14):
        super().__init__("Momentum_Divergence", {
            "lookback": lookback,
            "rsi_period": rsi_period
        })
        self.lookback = lookback
        self.rsi_period = rsi_period
    
    def generate_signal(
        self,
        data: Dict[str, np.ndarray],
        symbol: str
    ) -> Optional[SignalOutput]:
        from indicators import RSI
        
        close = data.get('close', [])
        if len(close) < self.lookback + self.rsi_period:
            return None
        
        rsi = RSI(close, self.rsi_period)
        
        if np.isnan(rsi[-1]):
            return None
        
        # Find recent swing high/low
        recent_high_idx = np.argmax(close[-self.lookback:]) - self.lookback + len(close)
        recent_low_idx = np.argmin(close[-self.lookback:]) - self.lookback + len(close)
        
        # Bullish divergence: Price makes lower low, RSI makes higher low
        if (recent_low_idx > 0 and recent_low_idx > 5 and
            close[recent_low_idx] < close[-5] and
            rsi[recent_low_idx] > rsi[-5]):
            return SignalOutput(
                signal=Signal.BUY,
                confidence=0.7,
                reason="Bullish divergence detected",
                metadata={"price_ll": close[recent_low_idx], "rsi_hl": rsi[recent_low_idx]}
            )
        
        # Bearish divergence: Price makes higher high, RSI makes lower high
        if (recent_high_idx > 0 and recent_high_idx > 5 and
            close[recent_high_idx] > close[-5] and
            rsi[recent_high_idx] < rsi[-5]):
            return SignalOutput(
                signal=Signal.SELL,
                confidence=0.7,
                reason="Bearish divergence detected",
                metadata={"price_hh": close[recent_high_idx], "rsi_lh": rsi[recent_high_idx]}
            )
        
        return None