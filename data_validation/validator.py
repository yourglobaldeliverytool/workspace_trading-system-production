import numpy as np
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from datetime import datetime


@dataclass
class ValidationResult:
    is_valid: bool
    confidence: float
    source: str
    issues: List[str]


class DataValidator:
    """Data validation layer for multi-source price validation."""
    
    def __init__(self):
        self.sources = {}
        self.price_history = {}
        self.max_history = 100
        self.deviation_threshold = 0.01  # 1%
        self.latency_threshold = 5000.0  # 5 seconds
        self.gap_threshold = 0.05  # 5% gap
    
    def validate_price(
        self,
        symbol: str,
        price: float,
        source: str,
        timestamp: Optional[float] = None
    ) -> ValidationResult:
        """Validate price from a source."""
        
        issues = []
        confidence = 1.0
        
        # Check timestamp drift
        if timestamp:
            now = datetime.now().timestamp()
            drift = abs(now - timestamp)
            
            if drift > self.latency_threshold:
                issues.append(f"High latency: {drift:.1f}s")
                confidence *= 0.5
        
        # Cross-validate with other sources
        if symbol in self.sources:
            other_prices = [
                (src, data["price"], data["timestamp"])
                for src, data in self.sources[symbol].items()
                if src != source
            ]
            
            if other_prices:
                avg_price = np.mean([p[1] for p in other_prices])
                deviation = abs(price - avg_price) / avg_price
                
                if deviation > self.deviation_threshold:
                    issues.append(f"Price deviation: {deviation:.2%}")
                    confidence *= (1.0 - deviation)
        
        # Check for price spikes
        if symbol in self.price_history and len(self.price_history[symbol]) > 0:
            last_price = self.price_history[symbol][-1]
            change = abs(price - last_price) / last_price
            
            if change > self.gap_threshold:
                issues.append(f"Price spike detected: {change:.2%}")
                confidence *= 0.3
        
        # Update sources
        if symbol not in self.sources:
            self.sources[symbol] = {}
        
        self.sources[symbol][source] = {
            "price": price,
            "timestamp": timestamp or datetime.now().timestamp()
        }
        
        # Update price history
        if symbol not in self.price_history:
            self.price_history[symbol] = []
        
        self.price_history[symbol].append(price)
        
        if len(self.price_history[symbol]) > self.max_history:
            self.price_history[symbol] = self.price_history[symbol][-self.max_history:]
        
        is_valid = len(issues) == 0 or confidence > 0.3
        
        return ValidationResult(
            is_valid=is_valid,
            confidence=confidence,
            source=source,
            issues=issues
        )
    
    def validate_ohlcv(
        self,
        symbol: str,
        ohlcv: List[Dict[str, Any]],
        source: str
    ) -> ValidationResult:
        """Validate OHLCV data."""
        
        issues = []
        confidence = 1.0
        
        if not ohlcv:
            issues.append("Empty OHLCV data")
            return ValidationResult(False, 0.0, source, issues)
        
        # Check candle validity
        for i, candle in enumerate(ohlcv):
            open_price = candle.get('open')
            high = candle.get('high')
            low = candle.get('low')
            close = candle.get('close')
            volume = candle.get('volume')
            
            # Check OHLC relationships
            if high < low:
                issues.append(f"Candle {i}: High < Low")
                confidence *= 0.5
            
            if close > high or close < low:
                issues.append(f"Candle {i}: Close outside H/L range")
                confidence *= 0.7
            
            if open_price > high or open_price < low:
                issues.append(f"Candle {i}: Open outside H/L range")
                confidence *= 0.7
            
            # Check for negative values
            if any(v is not None and v < 0 for v in [open_price, high, low, close, volume]):
                issues.append(f"Candle {i}: Negative values")
                confidence *= 0.3
            
            # Check candle gaps
            if i > 0:
                prev_close = ohlcv[i-1].get('close')
                if prev_close and open_price:
                    gap = abs(open_price - prev_close) / prev_close
                    if gap > self.gap_threshold:
                        issues.append(f"Candle {i}: Large gap {gap:.2%}")
                        confidence *= 0.6
        
        is_valid = len(issues) == 0 or confidence > 0.5
        
        return ValidationResult(
            is_valid=is_valid,
            confidence=confidence,
            source=source,
            issues=issues
        )
    
    def get_consensus_price(
        self,
        symbol: str
    ) -> Optional[float]:
        """Get consensus price from all sources."""
        
        if symbol not in self.sources or not self.sources[symbol]:
            return None
        
        prices = [
            data["price"]
            for data in self.sources[symbol].values()
        ]
        
        if not prices:
            return None
        
        # Use median for robustness
        return np.median(prices)
    
    def get_source_health(self, symbol: str) -> Dict[str, float]:
        """Get health scores for each source."""
        
        if symbol not in self.sources:
            return {}
        
        health = {}
        
        for source, data in self.sources[symbol].items():
            # Calculate latency score
            if data["timestamp"]:
                latency = abs(datetime.now().timestamp() - data["timestamp"])
                latency_score = max(0.0, 1.0 - (latency / self.latency_threshold))
            else:
                latency_score = 1.0
            
            # Calculate deviation score
            consensus = self.get_consensus_price(symbol)
            if consensus:
                deviation = abs(data["price"] - consensus) / consensus
                deviation_score = max(0.0, 1.0 - (deviation / self.deviation_threshold))
            else:
                deviation_score = 1.0
            
            health[source] = (latency_score + deviation_score) / 2
        
        return health
    
    def reject_outliers(
        self,
        symbol: str,
        prices: List[float]
    ) -> List[float]:
        """Reject outlier prices using statistical methods."""
        
        if len(prices) < 3:
            return prices
        
        # Use IQR method
        q1 = np.percentile(prices, 25)
        q3 = np.percentile(prices, 75)
        iqr = q3 - q1
        
        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr
        
        filtered = [
            p for p in prices
            if lower_bound <= p <= upper_bound
        ]
        
        return filtered if filtered else prices