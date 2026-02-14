import numpy as np
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from enum import Enum
import pandas as pd


class TrendDirection(str, Enum):
    BULLISH = "bullish"
    BEARISH = "bearish"
    RANGING = "ranging"


class VolatilityRegime(str, Enum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"


class RiskSentiment(str, Enum):
    RISK_ON = "risk_on"
    RISK_OFF = "risk_off"
    NEUTRAL = "neutral"


@dataclass
class MarketRegime:
    trend: TrendDirection
    trend_strength: float
    volatility: VolatilityRegime
    volatility_level: float
    risk_sentiment: RiskSentiment
    liquidity_condition: str
    timestamp: float


class MarketRegimeDetection:
    """Market regime detection and classification."""
    
    def __init__(self, lookback: int = 50):
        self.lookback = lookback
        self.current_regime: Optional[MarketRegime] = None
        self.regime_history: List[MarketRegime] = []
        self.max_history = 100
    
    def detect_regime(
        self,
        data: Dict[str, np.ndarray]
    ) -> MarketRegime:
        """Detect current market regime from price data."""
        
        close = data.get('close', [])
        high = data.get('high', [])
        low = data.get('low', [])
        volume = data.get('volume', [])
        
        if len(close) < self.lookback:
            # Default regime if not enough data
            return MarketRegime(
                trend=TrendDirection.RANGING,
                trend_strength=0.5,
                volatility=VolatilityRegime.NORMAL,
                volatility_level=0.02,
                risk_sentiment=RiskSentiment.NEUTRAL,
                liquidity_condition="normal",
                timestamp=0.0
            )
        
        # Analyze trend
        trend, trend_strength = self._detect_trend(close)
        
        # Analyze volatility
        volatility, volatility_level = self._detect_volatility(high, low, close)
        
        # Analyze risk sentiment
        risk_sentiment = self._detect_risk_sentiment(close, high, low)
        
        # Analyze liquidity
        liquidity = self._detect_liquidity(close, volume)
        
        # Create regime object
        import time
        regime = MarketRegime(
            trend=trend,
            trend_strength=trend_strength,
            volatility=volatility,
            volatility_level=volatility_level,
            risk_sentiment=risk_sentiment,
            liquidity_condition=liquidity,
            timestamp=time.time()
        )
        
        self.current_regime = regime
        self.regime_history.append(regime)
        
        # Trim history
        if len(self.regime_history) > self.max_history:
            self.regime_history = self.regime_history[-self.max_history:]
        
        return regime
    
    def _detect_trend(self, close: np.ndarray) -> tuple[TrendDirection, float]:
        """Detect trend direction and strength."""
        
        # Use linear regression on log prices
        x = np.arange(len(close))
        y = np.log(close)
        
        # Calculate slope
        slope = np.polyfit(x, y, 1)[0]
        
        # Calculate R-squared for trend strength
        y_pred = np.polyval(np.polyfit(x, y, 1), x)
        ss_res = np.sum((y - y_pred) ** 2)
        ss_tot = np.sum((y - np.mean(y)) ** 2)
        r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0
        
        # Determine trend direction
        price_change = (close[-1] - close[0]) / close[0]
        
        if abs(price_change) < 0.01 * len(close) / 100:  # Small price change relative to period
            trend = TrendDirection.RANGING
        elif slope > 0:
            trend = TrendDirection.BULLISH
        else:
            trend = TrendDirection.BEARISH
        
        # Trend strength based on R-squared and price movement
        trend_strength = min(1.0, r_squared * 2 + abs(price_change) * 10)
        
        return trend, trend_strength
    
    def _detect_volatility(
        self,
        high: np.ndarray,
        low: np.ndarray,
        close: np.ndarray
    ) -> tuple[VolatilityRegime, float]:
        """Detect volatility regime."""
        
        # Calculate daily returns
        returns = np.diff(np.log(close))
        
        # Calculate volatility (standard deviation of returns)
        volatility = np.std(returns)
        
        # Compare to historical volatility
        historical_vol = np.std(returns[:-10]) if len(returns) > 20 else volatility
        
        # Determine regime
        if historical_vol > 0:
            vol_ratio = volatility / historical_vol
            
            if vol_ratio < 0.7:
                regime = VolatilityRegime.LOW
            elif vol_ratio > 1.5:
                regime = VolatilityRegime.HIGH
            else:
                regime = VolatilityRegime.NORMAL
        else:
            regime = VolatilityRegime.NORMAL
        
        return regime, volatility
    
    def _detect_risk_sentiment(
        self,
        close: np.ndarray,
        high: np.ndarray,
        low: np.ndarray
    ) -> RiskSentiment:
        """Detect risk-on vs risk-off sentiment."""
        
        # Calculate price momentum
        momentum = (close[-1] - close[-10]) / close[-10] if len(close) >= 10 else 0
        
        # Calculate candle body sizes (proxy for conviction)
        recent_closes = close[-20:]
        recent_highs = high[-20:]
        recent_lows = low[-20:]
        
        body_sizes = []
        for i in range(len(recent_closes)):
            body = abs(recent_closes[i] - (recent_highs[i] + recent_lows[i]) / 2)
            body_sizes.append(body / recent_closes[i])
        
        avg_body_size = np.mean(body_sizes)
        
        # Determine sentiment
        if momentum > 0.01 and avg_body_size > 0.005:
            return RiskSentiment.RISK_ON
        elif momentum < -0.01 and avg_body_size > 0.005:
            return RiskSentiment.RISK_OFF
        else:
            return RiskSentiment.NEUTRAL
    
    def _detect_liquidity(
        self,
        close: np.ndarray,
        volume: np.ndarray
    ) -> str:
        """Detect liquidity conditions."""
        
        if len(volume) < self.lookback:
            return "normal"
        
        # Calculate average volume
        avg_volume = np.mean(volume[-self.lookback:])
        recent_volume = np.mean(volume[-10:])
        
        # Volume volatility (proxy for liquidity)
        volume_std = np.std(volume[-self.lookback:])
        volume_cv = volume_std / avg_volume if avg_volume > 0 else 0
        
        # Determine liquidity condition
        if recent_volume < avg_volume * 0.5 or volume_cv > 0.5:
            return "low"
        elif recent_volume > avg_volume * 1.5 and volume_cv < 0.3:
            return "high"
        else:
            return "normal"
    
    def get_regime_adjustment(self) -> Dict[str, float]:
        """Get regime-based adjustment factors for trading."""
        
        if not self.current_regime:
            return {
                "position_size_multiplier": 1.0,
                "risk_multiplier": 1.0,
                "confidence_multiplier": 1.0
            }
        
        regime = self.current_regime
        
        # Position size adjustment based on trend strength and volatility
        position_multiplier = 1.0
        
        if regime.trend_strength > 0.7:
            position_multiplier *= 1.2  # Strong trend, increase size
        
        if regime.volatility == VolatilityRegime.HIGH:
            position_multiplier *= 0.5  # High volatility, reduce size
        elif regime.volatility == VolatilityRegime.LOW:
            position_multiplier *= 1.1  # Low volatility, slight increase
        
        if regime.liquidity_condition == "low":
            position_multiplier *= 0.7  # Low liquidity, reduce size
        
        # Risk adjustment based on regime
        risk_multiplier = 1.0
        
        if regime.volatility == VolatilityRegime.HIGH:
            risk_multiplier *= 0.7  # Higher risk, reduce exposure
        
        if regime.risk_sentiment == RiskSentiment.RISK_OFF:
            risk_multiplier *= 0.8  # Risk-off, reduce exposure
        
        # Confidence adjustment based on trend
        confidence_multiplier = 1.0
        
        if regime.trend == TrendDirection.RANGING:
            confidence_multiplier *= 0.7  # Ranging market, reduce confidence
        elif regime.trend_strength > 0.8:
            confidence_multiplier *= 1.1  # Strong trend, increase confidence
        
        return {
            "position_size_multiplier": position_multiplier,
            "risk_multiplier": risk_multiplier,
            "confidence_multiplier": confidence_multiplier
        }
    
    def get_regime_summary(self) -> Dict[str, Any]:
        """Get current regime summary."""
        if not self.current_regime:
            return {
                "regime": "unknown",
                "trend": "unknown",
                "volatility": "unknown",
                "risk_sentiment": "unknown",
                "liquidity": "unknown"
            }
        
        return {
            "regime": f"{self.current_regime.trend.value}_{self.current_regime.volatility.value}",
            "trend": self.current_regime.trend.value,
            "trend_strength": self.current_regime.trend_strength,
            "volatility": self.current_regime.volatility.value,
            "volatility_level": self.current_regime.volatility_level,
            "risk_sentiment": self.current_regime.risk_sentiment.value,
            "liquidity": self.current_regime.liquidity_condition,
            "timestamp": self.current_regime.timestamp
        }