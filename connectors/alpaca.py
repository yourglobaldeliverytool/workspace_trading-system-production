import asyncio
from typing import Optional, Dict, Any, List
from datetime import datetime
from .base import BaseConnector


class AlpacaConnector(BaseConnector):
    """Connector for Alpaca equities trading."""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__("alpaca", config)
        self.api_key = config.get("alpaca_api_key")
        self.secret_key = config.get("alpaca_secret_key")
        self.base_url = config.get("alpaca_base_url", "https://paper-api.alpaca.markets")
        self._client = None
        self._connected = False
        
        if not self.api_key or not self.secret_key:
            self.disable()
    
    async def connect(self) -> bool:
        if not self.is_enabled():
            return False
            
        try:
            # In VERIFIED_TEST mode, simulate connection
            from config import load_config
            cfg = load_config()
            if cfg.trading.mode.value == "VERIFIED_TEST":
                self._connected = True
                self._health.last_success = datetime.now()
                return True
            
            # Live connection would use alpaca-trade-api
            import alpaca_trade_api as tradeapi
            self._client = tradeapi.REST(
                self.api_key,
                self.secret_key,
                self.base_url,
                api_version='v2'
            )
            account = self._client.get_account()
            self._connected = True
            return True
            
        except Exception as e:
            self._handle_failure(str(e))
            return False
    
    async def disconnect(self) -> None:
        self._connected = False
        self._client = None
    
    async def get_price(self, symbol: str) -> Optional[float]:
        if not self._connected:
            return None
            
        async def _get_price():
            from config import load_config
            cfg = load_config()
            if cfg.trading.mode.value == "VERIFIED_TEST":
                # Simulated price
                base_prices = {"AAPL": 178.50, "SPY": 445.20, "TSLA": 245.30}
                return base_prices.get(symbol, 100.0)
            
            snapshot = self._client.get_snapshot(symbol)
            return float(snapshot.latestTrade.p)
        
        return await self._execute_with_retry(_get_price)
    
    async def get_ohlcv(
        self, 
        symbol: str, 
        timeframe: str, 
        limit: int = 100
    ) -> Optional[List[Dict[str, Any]]]:
        if not self._connected:
            return None
            
        async def _get_ohlcv():
            from config import load_config
            cfg = load_config()
            if cfg.trading.mode.value == "VERIFIED_TEST":
                # Simulated OHLCV
                candles = []
                base_price = {"AAPL": 178.50, "SPY": 445.20, "TSLA": 245.30}.get(symbol, 100.0)
                import random
                for i in range(limit):
                    price = base_price * (1 + random.uniform(-0.01, 0.01))
                    candles.append({
                        "timestamp": i * 3600,
                        "open": price,
                        "high": price * 1.005,
                        "low": price * 0.995,
                        "close": price,
                        "volume": random.randint(100000, 1000000)
                    })
                return candles
            
            bars = self._client.get_bars(
                symbol,
                timeframe,
                limit=limit
            )
            return [
                {
                    "timestamp": bar.t.timestamp(),
                    "open": bar.o,
                    "high": bar.h,
                    "low": bar.l,
                    "close": bar.c,
                    "volume": bar.v
                }
                for bar in bars
            ]
        
        return await self._execute_with_retry(_get_ohlcv)
    
    async def get_orderbook(self, symbol: str, depth: int = 10) -> Optional[Dict[str, Any]]:
        # Alpaca doesn't provide orderbook, return None
        return None