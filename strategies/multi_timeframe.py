import numpy as np
from typing import Dict, Any, Optional, List
from .base import BaseStrategy, Signal, SignalOutput


class MultiTimeframeConfirmation(BaseStrategy):
    """Multi-timeframe signal confirmation strategy."""
    
    def __init__(self, htf_weight: float = 0.6, ltf_weight: float = 0.4):
        super().__init__("Multi_Timeframe_Confirmation", {
            "htf_weight": htf_weight,
            "ltf_weight": ltf_weight
        })
        self.htf_weight = htf_weight
        self.ltf_weight = ltf_weight
    
    def generate_signal(
        self,
        data: Dict[str, np.ndarray],
        symbol: str
    ) -> Optional[SignalOutput]:
        close = data.get('close', [])
        
        if len(close) < 50:
            return None
        
        # HTF analysis (use last 50 candles for trend)
        htf_trend = self._analyze_trend(close[-50:])
        
        # LTF analysis (use last 10 candles for entry)
        ltf_signal = self._analyze_entry(close[-10:])
        
        # Conflict rejection
        if htf_trend["direction"] == "bearish" and ltf_signal["signal"] == Signal.BUY:
            return SignalOutput(
                signal=Signal.HOLD,
                confidence=0.5,
                reason="Conflict: HTF bearish, LTF bullish - rejecting",
                metadata={"htf": htf_trend, "ltf": ltf_signal}
            )
        
        if htf_trend["direction"] == "bullish" and ltf_signal["signal"] == Signal.SELL:
            return SignalOutput(
                signal=Signal.HOLD,
                confidence=0.5,
                reason="Conflict: HTF bullish, LTF bearish - rejecting",
                metadata={"htf": htf_trend, "ltf": ltf_signal}
            )
        
        # Agreement
        if htf_trend["direction"] == "bullish" and ltf_signal["signal"] == Signal.BUY:
            confidence = (self.htf_weight * htf_trend["confidence"]) + (self.ltf_weight * ltf_signal["confidence"])
            return SignalOutput(
                signal=Signal.BUY,
                confidence=confidence,
                reason=f"HTF/LTF bullish agreement (confidence: {confidence:.2f})",
                metadata={"htf": htf_trend, "ltf": ltf_signal}
            )
        
        if htf_trend["direction"] == "bearish" and ltf_signal["signal"] == Signal.SELL:
            confidence = (self.htf_weight * htf_trend["confidence"]) + (self.ltf_weight * ltf_signal["confidence"])
            return SignalOutput(
                signal=Signal.SELL,
                confidence=confidence,
                reason=f"HTF/LTF bearish agreement (confidence: {confidence:.2f})",
                metadata={"htf": htf_trend, "ltf": ltf_signal}
            )
        
        return None
    
    def _analyze_trend(self, data: np.ndarray) -> Dict[str, Any]:
        """Analyze higher timeframe trend."""
        from indicators import EMA, ADX
        
        ema_short = EMA(data, 20)
        ema_long = EMA(data, 50)
        
        if np.isnan(ema_short[-1]) or np.isnan(ema_long[-1]):
            return {"direction": "neutral", "confidence": 0.0}
        
        # Trend direction
        if ema_short[-1] > ema_long[-1] and data[-1] > ema_short[-1]:
            direction = "bullish"
        elif ema_short[-1] < ema_long[-1] and data[-1] < ema_short[-1]:
            direction = "bearish"
        else:
            direction = "neutral"
        
        # Trend strength (based on separation)
        separation = abs(ema_short[-1] - ema_long[-1]) / ema_long[-1]
        confidence = min(1.0, separation * 10)
        
        return {
            "direction": direction,
            "confidence": confidence,
            "ema_short": ema_short[-1],
            "ema_long": ema_long[-1]
        }
    
    def _analyze_entry(self, data: np.ndarray) -> Dict[str, Any]:
        """Analyze lower timeframe entry signal."""
        from indicators import RSI
        
        rsi = RSI(data, 14)
        
        if np.isnan(rsi[-1]):
            return {"signal": Signal.HOLD, "confidence": 0.0}
        
        # Simple momentum entry
        if data[-1] > data[-2] and rsi[-1] < 70:
            return {
                "signal": Signal.BUY,
                "confidence": 0.6,
                "rsi": rsi[-1]
            }
        
        if data[-1] < data[-2] and rsi[-1] > 30:
            return {
                "signal": Signal.SELL,
                "confidence": 0.6,
                "rsi": rsi[-1]
            }
        
        return {"signal": Signal.HOLD, "confidence": 0.0}


class TimeframeWeightScoring(BaseStrategy):
    """Timeframe weight scoring strategy."""
    
    def __init__(self, timeframes: List[str] = None):
        super().__init__("Timeframe_Weight_Scoring", {"timeframes": timeframes})
        self.timeframes = timeframes or ["1h", "4h", "1d"]
    
    def generate_signal(
        self,
        data: Dict[str, np.ndarray],
        symbol: str
    ) -> Optional[SignalOutput]:
        close = data.get('close', [])
        
        if len(close) < 100:
            return None
        
        # Analyze each timeframe
        scores = {}
        
        # 1h timeframe (last 20 candles)
        if len(close) >= 20:
            scores["1h"] = self._score_timeframe(close[-20:])
        
        # 4h timeframe (last 50 candles)
        if len(close) >= 50:
            scores["4h"] = self._score_timeframe(close[-50:])
        
        # 1d timeframe (last 100 candles)
        if len(close) >= 100:
            scores["1d"] = self._score_timeframe(close[-100:])
        
        if not scores:
            return None
        
        # Weighted scoring
        weights = {"1h": 0.25, "4h": 0.35, "1d": 0.4}
        total_score = 0.0
        total_weight = 0.0
        
        for tf, score in scores.items():
            if tf in weights:
                total_score += score * weights[tf]
                total_weight += weights[tf]
        
        if total_weight == 0:
            return None
        
        final_score = total_score / total_weight
        
        # Generate signal based on weighted score
        if final_score > 0.6:
            return SignalOutput(
                signal=Signal.BUY,
                confidence=final_score,
                reason=f"Bullish weighted score: {final_score:.2f}",
                metadata={"scores": scores, "final": final_score}
            )
        
        if final_score < -0.6:
            return SignalOutput(
                signal=Signal.SELL,
                confidence=abs(final_score),
                reason=f"Bearish weighted score: {final_score:.2f}",
                metadata={"scores": scores, "final": final_score}
            )
        
        return None
    
    def _score_timeframe(self, data: np.ndarray) -> float:
        """Score a single timeframe (-1 to 1)."""
        from indicators import EMA, RSI
        
        ema_short = EMA(data, 5)
        ema_long = EMA(data, 10)
        rsi = RSI(data, 14)
        
        score = 0.0
        
        # EMA alignment
        if not np.isnan(ema_short[-1]) and not np.isnan(ema_long[-1]):
            if ema_short[-1] > ema_long[-1]:
                score += 0.3
            else:
                score -= 0.3
        
        # Price vs EMA
        if not np.isnan(ema_short[-1]):
            if data[-1] > ema_short[-1]:
                score += 0.2
            else:
                score -= 0.2
        
        # RSI
        if not np.isnan(rsi[-1]):
            if rsi[-1] > 50:
                score += 0.2 * ((rsi[-1] - 50) / 50)
            else:
                score -= 0.2 * ((50 - rsi[-1]) / 50)
        
        # Trend
        if len(data) >= 3:
            if data[-1] > data[-3]:
                score += 0.1
            else:
                score -= 0.1
        
        return max(-1.0, min(1.0, score))