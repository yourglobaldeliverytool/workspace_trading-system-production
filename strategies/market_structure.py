import numpy as np
from typing import Dict, Any, Optional, List
from .base import BaseStrategy, Signal, SignalOutput


class HigherHighLowerLow(BaseStrategy):
    """Higher High / Lower Low trend structure detection."""
    
    def __init__(self, swing_period: int = 5):
        super().__init__("HHLL_Detection", {"swing_period": swing_period})
        self.swing_period = swing_period
    
    def generate_signal(
        self,
        data: Dict[str, np.ndarray],
        symbol: str
    ) -> Optional[SignalOutput]:
        from indicators import SwingDetection
        
        high = data.get('high', [])
        low = data.get('low', [])
        close = data.get('close', [])
        
        if len(close) < self.swing_period * 4:
            return None
        
        swings = SwingDetection(high, low, self.swing_period)
        swing_highs = swings['highs']
        swing_lows = swings['lows']
        
        # Get recent swings
        recent_highs = swing_highs[swing_highs > 0]
        recent_lows = swing_lows[swing_lows > 0]
        
        if len(recent_highs) < 2 or len(recent_lows) < 2:
            return None
        
        # Check for bullish structure (HH + HL)
        last_high = recent_highs[-1]
        prev_high = recent_highs[-2]
        last_low = recent_lows[-1]
        prev_low = recent_lows[-2]
        
        if last_high > prev_high and last_low > prev_low:
            return SignalOutput(
                signal=Signal.BUY,
                confidence=0.75,
                reason="Higher High and Higher Low structure detected",
                metadata={"hh": last_high, "hl": last_low}
            )
        
        # Check for bearish structure (LH + LL)
        if last_high < prev_high and last_low < prev_low:
            return SignalOutput(
                signal=Signal.SELL,
                confidence=0.75,
                reason="Lower High and Lower Low structure detected",
                metadata={"lh": last_high, "ll": last_low}
            )
        
        return None


class BreakOfStructure(BaseStrategy):
    """Break of Structure (BOS) strategy."""
    
    def __init__(self, period: int = 20):
        super().__init__("BOS_Detection", {"period": period})
        self.period = period
    
    def generate_signal(
        self,
        data: Dict[str, np.ndarray],
        symbol: str
    ) -> Optional[SignalOutput]:
        from indicators import BOS
        
        high = data.get('high', [])
        low = data.get('low', [])
        close = data.get('close', [])
        
        if len(close) < self.period + 1:
            return None
        
        bos = BOS(high, low, close, self.period)
        bos_up = bos['up']
        bos_down = bos['down']
        
        # Bullish BOS
        if bos_up[-1] == 1:
            return SignalOutput(
                signal=Signal.BUY,
                confidence=0.7,
                reason=f"Bullish Break of Structure at {close[-1]:.2f}",
                metadata={"bos_level": close[-1]}
            )
        
        # Bearish BOS
        if bos_down[-1] == 1:
            return SignalOutput(
                signal=Signal.SELL,
                confidence=0.7,
                reason=f"Bearish Break of Structure at {close[-1]:.2f}",
                metadata={"bos_level": close[-1]}
            )
        
        return None


class LiquiditySweep(BaseStrategy):
    """Liquidity sweep detection."""
    
    def __init__(self, lookback: int = 10, sweep_threshold: float = 0.001):
        super().__init__("Liquidity_Sweep", {
            "lookback": lookback,
            "sweep_threshold": sweep_threshold
        })
        self.lookback = lookback
        self.sweep_threshold = sweep_threshold
    
    def generate_signal(
        self,
        data: Dict[str, np.ndarray],
        symbol: str
    ) -> Optional[SignalOutput]:
        high = data.get('high', [])
        low = data.get('low', [])
        close = data.get('close', [])
        
        if len(close) < self.lookback + 5:
            return None
        
        # Find recent equal highs/lows (liquidity pools)
        recent_highs = high[-self.lookback:]
        recent_lows = low[-self.lookback:]
        
        max_high = np.max(recent_highs)
        min_low = np.min(recent_lows)
        
        # Check for liquidity sweep above
        high_swept = False
        for i in range(2, min(5, len(close))):
            if (abs(high[-i] - max_high) / max_high < self.sweep_threshold and
                close[-i] < max_high and
                close[-1] > max_high):
                high_swept = True
                break
        
        if high_swept:
            return SignalOutput(
                signal=Signal.SELL,
                confidence=0.65,
                reason=f"Liquidity sweep above {max_high:.2f}",
                metadata={"liquidity_level": max_high}
            )
        
        # Check for liquidity sweep below
        low_swept = False
        for i in range(2, min(5, len(close))):
            if (abs(low[-i] - min_low) / min_low < self.sweep_threshold and
                close[-i] > min_low and
                close[-1] < min_low):
                low_swept = True
                break
        
        if low_swept:
            return SignalOutput(
                signal=Signal.BUY,
                confidence=0.65,
                reason=f"Liquidity sweep below {min_low:.2f}",
                metadata={"liquidity_level": min_low}
            )
        
        return None


class SupportResistanceClustering(BaseStrategy):
    """Support/Resistance clustering strategy."""
    
    def __init__(self, lookback: int = 50, cluster_threshold: float = 0.002):
        super().__init__("SR_Clustering", {
            "lookback": lookback,
            "cluster_threshold": cluster_threshold
        })
        self.lookback = lookback
        self.cluster_threshold = cluster_threshold
    
    def generate_signal(
        self,
        data: Dict[str, np.ndarray],
        symbol: str
    ) -> Optional[SignalOutput]:
        from indicators import LiquidityZones
        
        high = data.get('high', [])
        low = data.get('low', [])
        close = data.get('close', [])
        
        if len(close) < self.lookback:
            return None
        
        zones = LiquidityZones(high, low, close, self.lookback)
        resistance = zones['resistance']
        support = zones['support']
        
        # Check for bounce off resistance
        if len(resistance) > 0:
            closest_resistance = resistance[np.argmin(np.abs(resistance - close[-1]))]
            if (abs(close[-2] - closest_resistance) / closest_resistance < self.cluster_threshold and
                close[-1] < closest_resistance):
                return SignalOutput(
                    signal=Signal.SELL,
                    confidence=0.65,
                    reason=f"Bounce off resistance cluster at {closest_resistance:.2f}",
                    metadata={"level": closest_resistance, "type": "resistance"}
                )
        
        # Check for bounce off support
        if len(support) > 0:
            closest_support = support[np.argmin(np.abs(support - close[-1]))]
            if (abs(close[-2] - closest_support) / closest_support < self.cluster_threshold and
                close[-1] > closest_support):
                return SignalOutput(
                    signal=Signal.BUY,
                    confidence=0.65,
                    reason=f"Bounce off support cluster at {closest_support:.2f}",
                    metadata={"level": closest_support, "type": "support"}
                )
        
        return None


class FibonacciConfluence(BaseStrategy):
    """Fibonacci confluence levels."""
    
    def __init__(self, lookback: int = 50):
        super().__init__("Fibonacci_Confluence", {"lookback": lookback})
        self.lookback = lookback
    
    def generate_signal(
        self,
        data: Dict[str, np.ndarray],
        symbol: str
    ) -> Optional[SignalOutput]:
        close = data.get('close', [])
        high = data.get('high', [])
        low = data.get('low', [])
        
        if len(close) < self.lookback:
            return None
        
        # Calculate Fibonacci levels from recent swing
        swing_high = np.max(high[-self.lookback:])
        swing_low = np.min(low[-self.lookback:])
        
        diff = swing_high - swing_low
        
        # Key Fibonacci levels
        fib_levels = {
            0.618: swing_high - (diff * 0.618),
            0.5: swing_high - (diff * 0.5),
            0.382: swing_high - (diff * 0.382),
        }
        
        # Check for confluence with current price
        for ratio, level in fib_levels.items():
            if abs(close[-2] - level) / level < 0.002:
                if close[-1] > level:
                    return SignalOutput(
                        signal=Signal.BUY,
                        confidence=0.6,
                        reason=f"Bounce off {ratio} Fibonacci level at {level:.2f}",
                        metadata={"level": level, "ratio": ratio}
                    )
                if close[-1] < level:
                    return SignalOutput(
                        signal=Signal.SELL,
                        confidence=0.6,
                        reason=f"Rejection from {ratio} Fibonacci level at {level:.2f}",
                        metadata={"level": level, "ratio": ratio}
                    )
        
        return None


class OrderBlockDetection(BaseStrategy):
    """Order block detection strategy."""
    
    def __init__(self, lookback: int = 20):
        super().__init__("Order_Block_Detection", {"lookback": lookback})
        self.lookback = lookback
    
    def generate_signal(
        self,
        data: Dict[str, np.ndarray],
        symbol: str
    ) -> Optional[SignalOutput]:
        close = data.get('close', [])
        high = data.get('high', [])
        low = data.get('low', [])
        
        if len(close) < self.lookback + 5:
            return None
        
        # Find last bearish order block (last bullish candle before large drop)
        bearish_ob = None
        for i in range(10, min(self.lookback, len(close) - 1)):
            if (close[-i] > close[-i-1] and
                close[-i-1] - close[-i-2] > close[-i-1] * 0.02):
                bearish_ob = {
                    "high": high[-i],
                    "low": low[-i],
                    "close": close[-i]
                }
                break
        
        if bearish_ob:
            # Check if price returned to OB
            if (close[-2] <= bearish_ob["high"] and 
                close[-2] >= bearish_ob["low"] and
                close[-1] < bearish_ob["low"]):
                return SignalOutput(
                    signal=Signal.SELL,
                    confidence=0.65,
                    reason=f"Sell signal from bearish order block at {bearish_ob['low']:.2f}",
                    metadata={"ob": bearish_ob}
                )
        
        # Find last bullish order block (last bearish candle before large rise)
        bullish_ob = None
        for i in range(10, min(self.lookback, len(close) - 1)):
            if (close[-i] < close[-i-1] and
                close[-i-1] - close[-i-2] < -close[-i-1] * 0.02):
                bullish_ob = {
                    "high": high[-i],
                    "low": low[-i],
                    "close": close[-i]
                }
                break
        
        if bullish_ob:
            # Check if price returned to OB
            if (close[-2] >= bullish_ob["low"] and 
                close[-2] <= bullish_ob["high"] and
                close[-1] > bullish_ob["high"]):
                return SignalOutput(
                    signal=Signal.BUY,
                    confidence=0.65,
                    reason=f"Buy signal from bullish order block at {bullish_ob['high']:.2f}",
                    metadata={"ob": bullish_ob}
                )
        
        return None


class FairValueGap(BaseStrategy):
    """Fair Value Gap (FVG) detection."""
    
    def __init__(self):
        super().__init__("Fair_Value_Gap", {})
    
    def generate_signal(
        self,
        data: Dict[str, np.ndarray],
        symbol: str
    ) -> Optional[SignalOutput]:
        close = data.get('close', [])
        high = data.get('high', [])
        low = data.get('low', [])
        
        if len(close) < 3:
            return None
        
        # Bullish FVG: Gap between candle 1 high and candle 3 low
        if (high[-3] < low[-1]):
            gap_size = low[-1] - high[-3]
            if close[-2] > low[-1] and close[-1] > high[-3]:
                return SignalOutput(
                    signal=Signal.HOLD,
                    confidence=0.5,
                    reason=f"Bullish FVG filled at {close[-1]:.2f}",
                    metadata={"gap": gap_size, "type": "bullish"}
                )
            if close[-1] < high[-3]:
                return SignalOutput(
                    signal=Signal.BUY,
                    confidence=0.6,
                    reason=f"Entering bullish FVG at {close[-1]:.2f}",
                    metadata={"gap": gap_size, "top": high[-3], "bottom": low[-1]}
                )
        
        # Bearish FVG: Gap between candle 3 high and candle 1 low
        if (low[-3] > high[-1]):
            gap_size = low[-3] - high[-1]
            if close[-2] < high[-1] and close[-1] < low[-3]:
                return SignalOutput(
                    signal=Signal.HOLD,
                    confidence=0.5,
                    reason=f"Bearish FVG filled at {close[-1]:.2f}",
                    metadata={"gap": gap_size, "type": "bearish"}
                )
            if close[-1] > low[-3]:
                return SignalOutput(
                    signal=Signal.SELL,
                    confidence=0.6,
                    reason=f"Entering bearish FVG at {close[-1]:.2f}",
                    metadata={"gap": gap_size, "top": low[-3], "bottom": high[-1]}
                )
        
        return None