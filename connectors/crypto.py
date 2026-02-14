import asyncio
from typing import Optional, Dict, Any, List
from datetime import datetime
from .base import BaseConnector


class CryptoConnector(BaseConnector):
    """Connector for cryptocurrency trading (NO BINANCE)."""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__("crypto", config)
        self.exchanges = config.get("crypto_exchanges", ["kraken", "coinbase", "bybit"])
        self._clients = {}
        self._connected = False
        
        # Validate no Binance
        for exchange in self.exchanges:
            if exchange.lower() in ["binance", "binanceus", "binanceusdm"]:
                raise ValueError("Binance is not allowed")
    
    async def connect(self) -> bool:
        try:
            from config import load_config
            cfg = load_config()
            if cfg.trading.mode.value == "VERIFIED_TEST":
                self._connected = True
                self._health.last_success = datetime.now()
                return True
            
            # Initialize CCXT clients for allowed exchanges
            import ccxt.async_support as ccxt
            for exchange in self.exchanges:
                try:
                    self._clients[exchange] = getattr(ccxt, exchange)()
                except AttributeError:
                    # Exchange not available
                    continue
            
            if self._clients:
                self._connected = True
                return True
            else:
                self.disable()
                return False
            
        except Exception as e:
            self._handle_failure(str(e))
            return False
    
    async def disconnect(self) -> None:
        for client in self._clients.values():
            await client.close()
        self._clients = {}
        self._connected = False
    
    async def get_price(self, symbol: str) -> Optional[float]:
        if not self._connected or not self._clients:
            return None
            
        async def _get_price():
            from config import load_config
            cfg = load_config()
            if cfg.trading.mode.value == "VERIFIED_TEST":
                base_prices = {"BTC/USD": 43500.0, "ETH/USD": 2250.0, "SOL/USD": 95.0}
                return base_prices.get(symbol, 1000.0)
            
            # Try each exchange until we get a price
            for exchange_name, client in self._clients.items():
                try:
                    ticker = await client.fetch_ticker(symbol)
                    return float(ticker["last"])
                except Exception:
                    continue
            
            return None
        
        return await self._execute_with_retry(_get_price)
    
    async def get_ohlcv(
        self, 
        symbol: str, 
        timeframe: str, 
        limit: int = 100
    ) -> Optional[List[Dict[str, Any]]]:
        if not self._connected or not self._clients:
            return None
            
        async def _get_ohlcv():
            from config import load_config
            cfg = load_config()
            if cfg.trading.mode.value == "VERIFIED_TEST":
                candles = []
                base_price = {"BTC/USD": 43500.0, "ETH/USD": 2250.0, "SOL/USD": 95.0}.get(symbol, 1000.0)
                import random
                for i in range(limit):
                    price = base_price * (1 + random.uniform(-0.02, 0.02))
                    candles.append({
                        "timestamp": i * 3600,
                        "open": price,
                        "high": price * 1.01,
                        "low": price * 0.99,
                        "close": price,
                        "volume": random.randint(100, 10000)
                    })
                return candles
            
            # Try each exchange
            for exchange_name, client in self._clients.items():
                try:
                    ohlcv = await client.fetch_ohlcv(symbol, timeframe, limit=limit)
                    return [
                        {
                            "timestamp": candle[0],
                            "open": candle[1],
                            "high": candle[2],
                            "low": candle[3],
                            "close": candle[4],
                            "volume": candle[5]
                        }
                        for candle in ohlcv
                    ]
                except Exception:
                    continue
            
            return None
        
        return await self._execute_with_retry(_get_ohlcv)
    
    async def get_orderbook(self, symbol: str, depth: int = 10) -> Optional[Dict[str, Any]]:
        if not self._connected or not self._clients:
            return None
            
        async def _get_orderbook():
            from config import load_config
            cfg = load_config()
            if cfg.trading.mode.value == "VERIFIED_TEST":
                # Simulated orderbook
                base_price = {"BTC/USD": 43500.0, "ETH/USD": 2250.0}.get(symbol, 1000.0)
                bids = []
                asks = []
                for i in range(depth):
                    bids.append([base_price * (1 - i * 0.0001), 10 * (depth - i)])
                    asks.append([base_price * (1 + i * 0.0001), 10 * (depth - i)])
                return {"bids": bids, "asks": asks}
            
            for exchange_name, client in self._clients.items():
                try:
                    orderbook = await client.fetch_order_book(symbol, depth)
                    return orderbook
                except Exception:
                    continue
            
            return None
        
        return await self._execute_with_retry(_get_orderbook)