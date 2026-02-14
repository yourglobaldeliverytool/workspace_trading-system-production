from abc import ABC, abstractmethod
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
from datetime import datetime
import time
import asyncio


@dataclass
class ConnectorHealth:
    score: float  # 0-100
    latency_ms: float
    last_success: Optional[datetime]
    last_failure: Optional[datetime]
    consecutive_failures: int
    is_circuit_open: bool
    retry_count: int


class BaseConnector(ABC):
    """Base connector enforcing all required functionality."""
    
    def __init__(self, name: str, config: Dict[str, Any]):
        self.name = name
        self.config = config
        self._health = ConnectorHealth(
            score=100.0,
            latency_ms=0.0,
            last_success=None,
            last_failure=None,
            consecutive_failures=0,
            is_circuit_open=False,
            retry_count=0
        )
        self._max_retries = 3
        self._retry_delay = 1.0
        self._circuit_breaker_threshold = 5
        self._circuit_breaker_timeout = 300  # 5 minutes
        self._timeout = 30.0
        self._enabled = True
        
    @abstractmethod
    async def connect(self) -> bool:
        """Establish connection to data provider."""
        pass
    
    @abstractmethod
    async def disconnect(self) -> None:
        """Close connection."""
        pass
    
    @abstractmethod
    async def get_price(self, symbol: str) -> Optional[float]:
        """Get current price for symbol."""
        pass
    
    @abstractmethod
    async def get_ohlcv(
        self, 
        symbol: str, 
        timeframe: str, 
        limit: int = 100
    ) -> Optional[List[Dict[str, Any]]]:
        """Get OHLCV data."""
        pass
    
    @abstractmethod
    async def get_orderbook(self, symbol: str, depth: int = 10) -> Optional[Dict[str, Any]]:
        """Get order book."""
        pass
    
    def health_score(self) -> float:
        """Get current health score."""
        return self._health.score
    
    def latency(self) -> float:
        """Get current latency in milliseconds."""
        return self._health.latency_ms
    
    def is_enabled(self) -> bool:
        """Check if connector is enabled."""
        return self._enabled
    
    def enable(self) -> None:
        """Enable connector."""
        self._enabled = True
        self._health.is_circuit_open = False
    
    def disable(self) -> None:
        """Disable connector."""
        self._enabled = False
    
    async def _execute_with_retry(
        self, 
        func: callable, 
        *args, 
        **kwargs
    ) -> Optional[Any]:
        """Execute function with retry logic and circuit breaker."""
        if not self._enabled:
            return None
            
        if self._health.is_circuit_open:
            # Check if circuit should be reset
            if self._health.last_failure:
                elapsed = (datetime.now() - self._health.last_failure).total_seconds()
                if elapsed > self._circuit_breaker_timeout:
                    self._health.is_circuit_open = False
                    self._health.consecutive_failures = 0
                else:
                    return None
        
        for attempt in range(self._max_retries):
            try:
                start_time = time.time()
                result = await asyncio.wait_for(
                    func(*args, **kwargs),
                    timeout=self._timeout
                )
                latency_ms = (time.time() - start_time) * 1000
                
                # Update health on success
                self._health.latency_ms = latency_ms
                self._health.last_success = datetime.now()
                self._health.consecutive_failures = 0
                self._health.retry_count = 0
                
                # Calculate health score
                self._health.score = min(100.0, 100.0 - latency_ms / 10.0)
                if self._health.score < 50.0:
                    self._health.score = 50.0
                
                return result
                
            except asyncio.TimeoutError:
                self._handle_failure(f"Timeout after {self._timeout}s")
            except Exception as e:
                # Don't retry on 401 or 403 errors
                if "401" in str(e) or "403" in str(e) or "unauthorized" in str(e).lower():
                    self._handle_failure(f"Auth error: {str(e)}")
                    self.disable()
                    return None
                self._handle_failure(str(e))
            
            if attempt < self._max_retries - 1:
                await asyncio.sleep(self._retry_delay * (attempt + 1))
        
        # All retries failed, check circuit breaker
        self._health.consecutive_failures += 1
        if self._health.consecutive_failures >= self._circuit_breaker_threshold:
            self._health.is_circuit_open = True
            
        return None
    
    def _handle_failure(self, error: str) -> None:
        """Handle connection failure."""
        self._health.last_failure = datetime.now()
        self._health.consecutive_failures += 1
        self._health.score = max(0.0, self._health.score - 20.0)
        
        # Log warning but don't crash
        import logging
        logger = logging.getLogger(__name__)
        logger.warning(f"{self.name} error: {error}")