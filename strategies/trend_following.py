import numpy as np
from typing import Dict, Any, Optional
from .base import BaseStrategy, Signal, SignalOutput


class EMACrossover(BaseStrategy):
    """EMA Crossover strategy."""
    
    def __init__(self, fast_period: int = 9, slow_period: int = 21):
        super().__init__("EMA_Crossover", {"fast": fast_period, "slow": slow_period})
        self.fast_period = fast_period
        self.slow_period = slow_period
    
    def generate_signal(
        self,
        data: Dict[str, np.ndarray],
        symbol: str
    ) -> Optional[SignalOutput]:
        from indicators import EMA
        
        close = data.get('close', [])
        if len(close) < self.slow_period:
            return None
        
        fast_ema = EMA(close, self.fast_period)
        slow_ema = EMA(close, self.slow_period)
        
        if np.isnan(fast_ema[-1]) or np.isnan(slow_ema[-1]):
            return None
        
        prev_fast = fast_ema[-2]
        prev_slow = slow_ema[-2]
        curr_fast = fast_ema[-1]
        curr_slow = slow_ema[-1]
        
        # Bullish crossover
        if prev_fast <= prev_slow and curr_fast > curr_slow:
            return SignalOutput(
                signal=Signal.BUY,
                confidence=0.7,
                reason=f"Fast EMA ({self.fast_period}) crossed above slow EMA ({self.slow_period})",
                metadata={"fast_ema": curr_fast, "slow_ema": curr_slow}
            )
        
        # Bearish crossover
        if prev_fast >= prev_slow and curr_fast < curr_slow:
            return SignalOutput(
                signal=Signal.SELL,
                confidence=0.7,
                reason=f"Fast EMA ({self.fast_period}) crossed below slow EMA ({self.slow_period})",
                metadata={"fast_ema": curr_fast, "slow_ema": curr_slow}
            )
        
        return None


class SMACrossover(BaseStrategy):
    """SMA Crossover strategy."""
    
    def __init__(self, fast_period: int = 10, slow_period: int = 50):
        super().__init__("SMA_Crossover", {"fast": fast_period, "slow": slow_period})
        self.fast_period = fast_period
        self.slow_period = slow_period
    
    def generate_signal(
        self,
        data: Dict[str, np.ndarray],
        symbol: str
    ) -> Optional[SignalOutput]:
        from indicators import SMA
        
        close = data.get('close', [])
        if len(close) < self.slow_period:
            return None
        
        fast_sma = SMA(close, self.fast_period)
        slow_sma = SMA(close, self.slow_period)
        
        if np.isnan(fast_sma[-1]) or np.isnan(slow_sma[-1]):
            return None
        
        prev_fast = fast_sma[-2]
        prev_slow = slow_sma[-2]
        curr_fast = fast_sma[-1]
        curr_slow = slow_sma[-1]
        
        if prev_fast <= prev_slow and curr_fast > curr_slow:
            return SignalOutput(
                signal=Signal.BUY,
                confidence=0.65,
                reason=f"Fast SMA ({self.fast_period}) crossed above slow SMA ({self.slow_period})",
                metadata={"fast_sma": curr_fast, "slow_sma": curr_slow}
            )
        
        if prev_fast >= prev_slow and curr_fast < curr_slow:
            return SignalOutput(
                signal=Signal.SELL,
                confidence=0.65,
                reason=f"Fast SMA ({self.fast_period}) crossed below slow SMA ({self.slow_period})",
                metadata={"fast_sma": curr_fast, "slow_sma": curr_slow}
            )
        
        return None


class TripleMA(BaseStrategy):
    """Triple Moving Average alignment strategy."""
    
    def __init__(self, short: int = 10, medium: int = 30, long: int = 50):
        super().__init__("Triple_MA", {"short": short, "medium": medium, "long": long})
        self.short = short
        self.medium = medium
        self.long = long
    
    def generate_signal(
        self,
        data: Dict[str, np.ndarray],
        symbol: str
    ) -> Optional[SignalOutput]:
        from indicators import EMA
        
        close = data.get('close', [])
        if len(close) < self.long:
            return None
        
        short_ema = EMA(close, self.short)
        medium_ema = EMA(close, self.medium)
        long_ema = EMA(close, self.long)
        
        if np.isnan(short_ema[-1]) or np.isnan(medium_ema[-1]) or np.isnan(long_ema[-1]):
            return None
        
        # Bullish alignment: short > medium > long
        if short_ema[-1] > medium_ema[-1] > long_ema[-1]:
            return SignalOutput(
                signal=Signal.BUY,
                confidence=0.75,
                reason="Triple MA bullish alignment",
                metadata={"short": short_ema[-1], "medium": medium_ema[-1], "long": long_ema[-1]}
            )
        
        # Bearish alignment: short < medium < long
        if short_ema[-1] < medium_ema[-1] < long_ema[-1]:
            return SignalOutput(
                signal=Signal.SELL,
                confidence=0.75,
                reason="Triple MA bearish alignment",
                metadata={"short": short_ema[-1], "medium": medium_ema[-1], "long": long_ema[-1]}
            )
        
        return None


class SupertrendStrategy(BaseStrategy):
    """Supertrend strategy."""
    
    def __init__(self, period: int = 10, multiplier: float = 3.0):
        super().__init__("Supertrend", {"period": period, "multiplier": multiplier})
        self.period = period
        self.multiplier = multiplier
    
    def generate_signal(
        self,
        data: Dict[str, np.ndarray],
        symbol: str
    ) -> Optional[SignalOutput]:
        from indicators import Supertrend
        
        high = data.get('high', [])
        low = data.get('low', [])
        close = data.get('close', [])
        
        if len(close) < self.period:
            return None
        
        result = Supertrend(high, low, close, self.period, self.multiplier)
        supertrend = result['supertrend']
        direction = result['direction']
        
        if np.isnan(supertrend[-1]):
            return None
        
        # Bullish signal when direction flips to 1
        if direction[-1] == 1 and direction[-2] != 1:
            return SignalOutput(
                signal=Signal.BUY,
                confidence=0.7,
                reason=f"Supertrend turned bullish at {supertrend[-1]:.2f}",
                metadata={"supertrend": supertrend[-1], "direction": direction[-1]}
            )
        
        # Bearish signal when direction flips to -1
        if direction[-1] == -1 and direction[-2] != -1:
            return SignalOutput(
                signal=Signal.SELL,
                confidence=0.7,
                reason=f"Supertrend turned bearish at {supertrend[-1]:.2f}",
                metadata={"supertrend": supertrend[-1], "direction": direction[-1]}
            )
        
        return None


class DonchianBreakout(BaseStrategy):
    """Donchian Channel breakout strategy."""
    
    def __init__(self, period: int = 20):
        super().__init__("Donchian_Breakout", {"period": period})
        self.period = period
    
    def generate_signal(
        self,
        data: Dict[str, np.ndarray],
        symbol: str
    ) -> Optional[SignalOutput]:
        high = data.get('high', [])
        low = data.get('low', [])
        close = data.get('close', [])
        
        if len(close) < self.period + 1:
            return None
        
        # Calculate Donchian channels
        upper = np.max(high[-self.period:])
        lower = np.min(low[-self.period:])
        
        prev_upper = np.max(high[-self.period-1:-1])
        prev_lower = np.min(low[-self.period-1:-1])
        
        # Breakout above upper
        if close[-2] <= prev_upper and close[-1] > upper:
            return SignalOutput(
                signal=Signal.BUY,
                confidence=0.65,
                reason=f"Close above {self.period}-period Donchian upper ({upper:.2f})",
                metadata={"upper": upper, "lower": lower}
            )
        
        # Breakout below lower
        if close[-2] >= prev_lower and close[-1] < lower:
            return SignalOutput(
                signal=Signal.SELL,
                confidence=0.65,
                reason=f"Close below {self.period}-period Donchian lower ({lower:.2f})",
                metadata={"upper": upper, "lower": lower}
            )
        
        return None


class IchimokuBreakout(BaseStrategy):
    """Ichimoku Cloud breakout strategy."""
    
    def __init__(self, tenkan=9, kijun=26, senkou=52):
        super().__init__("Ichimoku_Breakout", {"tenkan": tenkan, "kijun": kijun, "senkou": senkou})
        self.tenkan = tenkan
        self.kijun = kijun
        self.senkou = senkou
    
    def generate_signal(
        self,
        data: Dict[str, np.ndarray],
        symbol: str
    ) -> Optional[SignalOutput]:
        from indicators import Ichimoku
        
        high = data.get('high', [])
        low = data.get('low', [])
        close = data.get('close', [])
        
        if len(close) < self.senkou:
            return None
        
        ichimoku = Ichimoku(high, low, close, self.tenkan, self.kijun, self.senkou)
        
        span_a = ichimoku['senkou_span_a']
        span_b = ichimoku['senkou_span_b']
        
        if np.isnan(span_a[-1]) or np.isnan(span_b[-1]):
            return None
        
        cloud_top = max(span_a[-1], span_b[-1])
        cloud_bottom = min(span_a[-1], span_b[-1])
        
        # Breakout above cloud
        prev_cloud_top = max(span_a[-2], span_b[-2])
        if close[-2] <= prev_cloud_top and close[-1] > cloud_top:
            return SignalOutput(
                signal=Signal.BUY,
                confidence=0.7,
                reason=f"Close above Ichimoku cloud ({cloud_top:.2f})",
                metadata={"cloud_top": cloud_top, "cloud_bottom": cloud_bottom}
            )
        
        # Breakout below cloud
        prev_cloud_bottom = min(span_a[-2], span_b[-2])
        if close[-2] >= prev_cloud_bottom and close[-1] < cloud_bottom:
            return SignalOutput(
                signal=Signal.SELL,
                confidence=0.7,
                reason=f"Close below Ichimoku cloud ({cloud_bottom:.2f})",
                metadata={"cloud_top": cloud_top, "cloud_bottom": cloud_bottom}
            )
        
        return None


class ParabolicSAR(BaseStrategy):
    """Parabolic SAR continuation strategy."""
    
    def __init__(self, step=0.02, max_step=0.2):
        super().__init__("Parabolic_SAR", {"step": step, "max_step": max_step})
        self.step = step
        self.max_step = max_step
    
    def generate_signal(
        self,
        data: Dict[str, np.ndarray],
        symbol: str
    ) -> Optional[SignalOutput]:
        high = data.get('high', [])
        low = data.get('low', [])
        close = data.get('close', [])
        
        if len(close) < 10:
            return None
        
        # Simplified Parabolic SAR calculation
        psar = np.zeros_like(close)
        direction = np.zeros_like(close)
        
        psar[0] = low[0]
        direction[0] = 1
        ep = high[0]
        af = self.step
        
        for i in range(1, len(close)):
            if direction[i-1] == 1:
                psar[i] = psar[i-1] + af * (ep - psar[i-1])
                if low[i] < psar[i]:
                    direction[i] = -1
                    psar[i] = ep
                    ep = low[i]
                    af = self.step
                else:
                    direction[i] = 1
                    if high[i] > ep:
                        ep = high[i]
                        af = min(af + self.step, self.max_step)
            else:
                psar[i] = psar[i-1] + af * (ep - psar[i-1])
                if high[i] > psar[i]:
                    direction[i] = 1
                    psar[i] = ep
                    ep = high[i]
                    af = self.step
                else:
                    direction[i] = -1
                    if low[i] < ep:
                        ep = low[i]
                        af = min(af + self.step, self.max_step)
        
        # Signal on direction flip
        if direction[-1] != direction[-2]:
            if direction[-1] == 1:
                return SignalOutput(
                    signal=Signal.BUY,
                    confidence=0.65,
                    reason=f"Parabolic SAR flipped to bullish at {psar[-1]:.2f}",
                    metadata={"psar": psar[-1], "direction": direction[-1]}
                )
            else:
                return SignalOutput(
                    signal=Signal.SELL,
                    confidence=0.65,
                    reason=f"Parabolic SAR flipped to bearish at {psar[-1]:.2f}",
                    metadata={"psar": psar[-1], "direction": direction[-1]}
                )
        
        return None