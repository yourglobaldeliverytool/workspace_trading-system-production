import numpy as np
from typing import Dict, Any, Optional
from .base import BaseStrategy, Signal, SignalOutput


class RSIReversal(BaseStrategy):
    """RSI Overbought/Oversold reversal strategy."""
    
    def __init__(self, period: int = 14, ob_level: int = 70, os_level: int = 30):
        super().__init__("RSI_Reversal", {
            "period": period, 
            "ob_level": ob_level, 
            "os_level": os_level
        })
        self.period = period
        self.ob_level = ob_level
        self.os_level = os_level
    
    def generate_signal(
        self,
        data: Dict[str, np.ndarray],
        symbol: str
    ) -> Optional[SignalOutput]:
        from indicators import RSI
        
        close = data.get('close', [])
        if len(close) < self.period:
            return None
        
        rsi = RSI(close, self.period)
        
        if np.isnan(rsi[-1]) or np.isnan(rsi[-2]):
            return None
        
        # Oversold bounce
        if rsi[-2] <= self.os_level and rsi[-1] > self.os_level:
            return SignalOutput(
                signal=Signal.BUY,
                confidence=0.65,
                reason=f"RSI bounced from oversold ({rsi[-1]:.2f})",
                metadata={"rsi": rsi[-1]}
            )
        
        # Overbought reversal
        if rsi[-2] >= self.ob_level and rsi[-1] < self.ob_level:
            return SignalOutput(
                signal=Signal.SELL,
                confidence=0.65,
                reason=f"RSI reversed from overbought ({rsi[-1]:.2f})",
                metadata={"rsi": rsi[-1]}
            )
        
        return None


class StochasticReversal(BaseStrategy):
    """Stochastic reversal strategy."""
    
    def __init__(self, k_period=14, d_period=3, ob_level=80, os_level=20):
        super().__init__("Stochastic_Reversal", {
            "k_period": k_period, 
            "d_period": d_period,
            "ob_level": ob_level, 
            "os_level": os_level
        })
        self.k_period = k_period
        self.d_period = d_period
        self.ob_level = ob_level
        self.os_level = os_level
    
    def generate_signal(
        self,
        data: Dict[str, np.ndarray],
        symbol: str
    ) -> Optional[SignalOutput]:
        from indicators import Stochastic
        
        high = data.get('high', [])
        low = data.get('low', [])
        close = data.get('close', [])
        
        if len(close) < self.k_period:
            return None
        
        stoch = Stochastic(high, low, close, self.k_period, self.d_period)
        k = stoch['k']
        d = stoch['d']
        
        if np.isnan(k[-1]) or np.isnan(d[-1]):
            return None
        
        # Bullish crossover from oversold
        if (k[-2] <= self.os_level and d[-2] <= self.os_level and 
            k[-1] > d[-1] and k[-2] <= d[-2]):
            return SignalOutput(
                signal=Signal.BUY,
                confidence=0.7,
                reason=f"Stochastic bullish crossover from oversold (K: {k[-1]:.2f}, D: {d[-1]:.2f})",
                metadata={"k": k[-1], "d": d[-1]}
            )
        
        # Bearish crossover from overbought
        if (k[-2] >= self.ob_level and d[-2] >= self.ob_level and 
            k[-1] < d[-1] and k[-2] >= d[-2]):
            return SignalOutput(
                signal=Signal.SELL,
                confidence=0.7,
                reason=f"Stochastic bearish crossover from overbought (K: {k[-1]:.2f}, D: {d[-1]:.2f})",
                metadata={"k": k[-1], "d": d[-1]}
            )
        
        return None


class BollingerReversion(BaseStrategy):
    """Bollinger Bands mean reversion strategy."""
    
    def __init__(self, period: int = 20, std_dev: float = 2.0):
        super().__init__("Bollinger_Reversion", {"period": period, "std_dev": std_dev})
        self.period = period
        self.std_dev = std_dev
    
    def generate_signal(
        self,
        data: Dict[str, np.ndarray],
        symbol: str
    ) -> Optional[SignalOutput]:
        from indicators import BollingerBands
        
        close = data.get('close', [])
        if len(close) < self.period:
            return None
        
        bb = BollingerBands(close, self.period, self.std_dev)
        upper = bb['upper']
        lower = bb['lower']
        middle = bb['middle']
        
        if np.isnan(upper[-1]) or np.isnan(lower[-1]):
            return None
        
        # Bounce off lower band
        if close[-2] <= lower[-2] and close[-1] > lower[-1]:
            return SignalOutput(
                signal=Signal.BUY,
                confidence=0.65,
                reason=f"Price bounced off Bollinger lower band ({lower[-1]:.2f})",
                metadata={"lower": lower[-1], "middle": middle[-1]}
            )
        
        # Bounce off upper band
        if close[-2] >= upper[-2] and close[-1] < upper[-1]:
            return SignalOutput(
                signal=Signal.SELL,
                confidence=0.65,
                reason=f"Price bounced off Bollinger upper band ({upper[-1]:.2f})",
                metadata={"upper": upper[-1], "middle": middle[-1]}
            )
        
        return None


class KeltnerReversion(BaseStrategy):
    """Keltner Channels reversion strategy."""
    
    def __init__(self, period: int = 20, multiplier: float = 2.0):
        super().__init__("Keltner_Reversion", {"period": period, "multiplier": multiplier})
        self.period = period
        self.multiplier = multiplier
    
    def generate_signal(
        self,
        data: Dict[str, np.ndarray],
        symbol: str
    ) -> Optional[SignalOutput]:
        from indicators import KeltnerChannels
        
        high = data.get('high', [])
        low = data.get('low', [])
        close = data.get('close', [])
        
        if len(close) < self.period:
            return None
        
        keltner = KeltnerChannels(high, low, close, self.period, self.multiplier)
        upper = keltner['upper']
        lower = keltner['lower']
        
        if np.isnan(upper[-1]) or np.isnan(lower[-1]):
            return None
        
        # Bounce off lower channel
        if close[-2] <= lower[-2] and close[-1] > lower[-1]:
            return SignalOutput(
                signal=Signal.BUY,
                confidence=0.6,
                reason=f"Price bounced off Keltner lower channel ({lower[-1]:.2f})",
                metadata={"lower": lower[-1]}
            )
        
        # Bounce off upper channel
        if close[-2] >= upper[-2] and close[-1] < upper[-1]:
            return SignalOutput(
                signal=Signal.SELL,
                confidence=0.6,
                reason=f"Price bounced off Keltner upper channel ({upper[-1]:.2f})",
                metadata={"upper": upper[-1]}
            )
        
        return None


class ZScoreReversion(BaseStrategy):
    """Z-score deviation reversion strategy."""
    
    def __init__(self, period: int = 20, threshold: float = 2.0):
        super().__init__("ZScore_Reversion", {"period": period, "threshold": threshold})
        self.period = period
        self.threshold = threshold
    
    def generate_signal(
        self,
        data: Dict[str, np.ndarray],
        symbol: str
    ) -> Optional[SignalOutput]:
        close = data.get('close', [])
        if len(close) < self.period:
            return None
        
        mean = np.mean(close[-self.period:])
        std = np.std(close[-self.period:])
        
        if std == 0:
            return None
        
        z_score = (close[-1] - mean) / std
        prev_z_score = (close[-2] - mean) / std
        
        # Oversold reversion
        if prev_z_score <= -self.threshold and z_score > -self.threshold:
            return SignalOutput(
                signal=Signal.BUY,
                confidence=0.65,
                reason=f"Price reverted from oversold z-score ({z_score:.2f})",
                metadata={"z_score": z_score, "mean": mean, "std": std}
            )
        
        # Overbought reversion
        if prev_z_score >= self.threshold and z_score < self.threshold:
            return SignalOutput(
                signal=Signal.SELL,
                confidence=0.65,
                reason=f"Price reverted from overbought z-score ({z_score:.2f})",
                metadata={"z_score": z_score, "mean": mean, "std": std}
            )
        
        return None


class VWAPReversion(BaseStrategy):
    """VWAP reversion strategy."""
    
    def __init__(self, threshold: float = 0.01):
        super().__init__("VWAP_Reversion", {"threshold": threshold})
        self.threshold = threshold
    
    def generate_signal(
        self,
        data: Dict[str, np.ndarray],
        symbol: str
    ) -> Optional[SignalOutput]:
        from indicators import VWAP
        
        high = data.get('high', [])
        low = data.get('low', [])
        close = data.get('close', [])
        volume = data.get('volume', [])
        
        if len(close) < 20:
            return None
        
        vwap = VWAP(high, low, close, volume)
        
        if np.isnan(vwap[-1]):
            return None
        
        deviation = (close[-1] - vwap[-1]) / vwap[-1]
        prev_deviation = (close[-2] - vwap[-2]) / vwap[-2]
        
        # Reversion from below VWAP
        if prev_deviation <= -self.threshold and deviation > -self.threshold:
            return SignalOutput(
                signal=Signal.BUY,
                confidence=0.6,
                reason=f"Price reverted to VWAP from below ({deviation*100:.2f}%)",
                metadata={"vwap": vwap[-1], "deviation": deviation}
            )
        
        # Reversion from above VWAP
        if prev_deviation >= self.threshold and deviation < self.threshold:
            return SignalOutput(
                signal=Signal.SELL,
                confidence=0.6,
                reason=f"Price reverted to VWAP from above ({deviation*100:.2f}%)",
                metadata={"vwap": vwap[-1], "deviation": deviation}
            )
        
        return None